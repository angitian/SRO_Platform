"""
Timetable service layer — DB reads/writes shared by the API router.

Keeps the router thin; all queries are scoped by school_id + is_active
(AGENTS 4) and UUID columns are queried both-format where the raw value may
arrive as 32-char hex (AGENTS 9).
"""
from __future__ import annotations

import uuid
from datetime import date as date_cls
from datetime import datetime, time, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (circular-import guard — see excel_parser)
from plugins.kru.models import (
    Classroom,
    Room,
    School,
    SubstituteLog,
    Teacher,
    TimetableEntry,
    TimetableLessonBlock,
    TimetablePublishLog,
    TimetableShareLink,
    TimetableVariantDay,
    TimetableVariantEntry,
)
from plugins.kru.timetable.solver import BlockSpec, SlotAssignment, solve_day_timetable

# Thai academic-year term date ranges (approximation for ledger queries):
#   term 1 ≈ 16 May – 15 Oct · term 2 ≈ 16 Nov – 30 Apr (next calendar year)
_TERM_RANGES = {
    "1": lambda y: (date_cls(y, 5, 16), date_cls(y, 10, 15)),
    "2": lambda y: (date_cls(y, 11, 16), date_cls(y + 1, 4, 30)),
}


def term_date_range(academic_year: str, semester: str) -> Tuple[date_cls, date_cls]:
    """Return (start, end) dates for a Thai academic year/term.

    ``academic_year`` may be Buddhist Era (e.g. "2569" = 2026 CE) — auto-convert
    (subtract 543) so ledger date ranges land on real calendar dates.
    """
    year = int(academic_year)
    if year >= 2500:
        year -= 543  # พ.ศ. → ค.ศ.
    fn = _TERM_RANGES.get(str(semester), _TERM_RANGES["1"])
    return fn(year)


def _u(value) -> Optional[uuid.UUID]:
    """Normalize a uuid value (both-format tolerant)."""
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def load_blocks(
    db: AsyncSession,
    school_id,
    academic_year: str,
    semester: str,
    block_ids: Optional[List[str]] = None,
    schedule_id=None,
) -> List[TimetableLessonBlock]:
    """Active lesson blocks for a school + term (term comes from classrooms).

    When ``schedule_id`` is given, only blocks owned by that timetable are
    loaded; otherwise blocks are scoped to the term (legacy behaviour —
    includes NULL-schedule rows).
    """
    # Classroom ids for the term.
    classrooms = (
        await db.execute(
            select(Classroom).where(
                Classroom.school_id == _u(school_id),
                Classroom.academic_year == academic_year,
                Classroom.semester == semester,
                Classroom.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    classroom_ids = [c.id for c in classrooms]
    if not classroom_ids:
        return []

    query = select(TimetableLessonBlock).where(
        TimetableLessonBlock.school_id == _u(school_id),
        TimetableLessonBlock.is_active == True,  # noqa: E712
        TimetableLessonBlock.classroom_id.in_(classroom_ids),
    )
    if schedule_id:
        query = query.where(TimetableLessonBlock.schedule_id == _u(schedule_id))
    if block_ids:
        norm = [_u(b) for b in block_ids]
        query = query.where(TimetableLessonBlock.id.in_(norm))
    return list((await db.execute(query)).scalars().all())


def blocks_to_specs(blocks: List[TimetableLessonBlock]) -> List[BlockSpec]:
    """Expand teacher set: primary + secondary + class_teachers (checkpoint #1)."""
    specs: List[BlockSpec] = []
    for b in blocks:
        teachers = [str(b.teacher_id)]
        if b.secondary_teacher_id:
            teachers.append(str(b.secondary_teacher_id))
        for raw in (b.class_teachers or []):
            u = _u(raw)
            if u and str(u) not in teachers:
                teachers.append(str(u))
        # Multi-slot pins take precedence; legacy fixed_day/fixed_period fold
        # into the same list for the solver.
        fixed_slots = [
            {"day": int(s["day"]), "period": int(s["period"])}
            for s in (b.fixed_slots or [])
            if isinstance(s, dict) and s.get("day") and s.get("period")
        ]
        if not fixed_slots and b.fixed_day and b.fixed_period:
            fixed_slots = [{"day": b.fixed_day, "period": b.fixed_period}]
        specs.append(BlockSpec(
            id=str(b.id),
            teacher_ids=teachers,
            classroom_id=str(b.classroom_id),
            subject_area=b.subject_area,
            periods_per_week=b.periods_per_week,
            is_double_period=bool(b.is_double_period),
            fixed_day=b.fixed_day,
            fixed_period=b.fixed_period,
            fixed_slots=fixed_slots,
            activity_group=b.activity_group,
            lab_periods=b.lab_periods,
            is_homeroom=bool(b.is_homeroom),
            grade_group=b.grade_group,
            room_id=str(b.room_id) if b.room_id else None,
            is_outdoor_pe=bool(b.is_outdoor_pe),
            is_heavy_subject=bool(b.is_heavy_subject),
        ))
    return specs


async def persist_entries(
    db: AsyncSession,
    school_id,
    academic_year: str,
    semester: str,
    assignments,
    blocks: List[TimetableLessonBlock],
    published_by,
    result_status: str,
    schedule_id=None,
) -> TimetablePublishLog:
    """Replace the schedule's master entries with a new solver output
    (transactional) and record a publish log with the block snapshot.

    Deletion is scoped to ``schedule_id`` so sibling timetables of the same
    term are untouched; ``schedule_id=None`` deletes only legacy
    (NULL-schedule) entries, preserving the pre-schedule behaviour."""
    block_by_id: Dict[str, TimetableLessonBlock] = {str(b.id): b for b in blocks}
    sched_u = _u(schedule_id)

    # Replace baseline (re-publish = regenerate; rolling horizon never touches
    # this table — it materializes daily_schedule_instances instead).
    delete_filter = [
        TimetableEntry.school_id == _u(school_id),
        TimetableEntry.academic_year == academic_year,
        TimetableEntry.semester == semester,
    ]
    delete_filter.append(
        TimetableEntry.schedule_id == sched_u
        if sched_u
        else TimetableEntry.schedule_id.is_(None)
    )
    await db.execute(delete(TimetableEntry).where(*delete_filter))

    entries = []
    for a in assignments:
        block = block_by_id.get(a.block_id)
        if block is None:
            continue
        entries.append(TimetableEntry(
            school_id=_u(school_id),
            academic_year=academic_year,
            semester=semester,
            day_of_week=a.day,
            period_number=a.period,
            lesson_block_id=block.id,
            classroom_id=block.classroom_id,
            teacher_id=block.teacher_id,
            secondary_teacher_id=block.secondary_teacher_id,
            schedule_id=block.schedule_id or sched_u,
        ))
    if entries:
        db.add_all(entries)

    snapshot = [
        {
            "id": str(b.id),
            "teacher_id": str(b.teacher_id),
            "secondary_teacher_id": str(b.secondary_teacher_id) if b.secondary_teacher_id else None,
            "class_teachers": b.class_teachers,
            "classroom_id": str(b.classroom_id),
            "subject_area": b.subject_area,
            "periods_per_week": b.periods_per_week,
            "is_double_period": bool(b.is_double_period),
            "fixed_day": b.fixed_day,
            "fixed_period": b.fixed_period,
            "is_homeroom": bool(b.is_homeroom),
            "grade_group": b.grade_group,
        }
        for b in blocks
    ]
    log = TimetablePublishLog(
        school_id=_u(school_id),
        academic_year=academic_year,
        semester=semester,
        published_by=_u(published_by),
        entries_count=len(entries),
        constraints_snapshot=snapshot,
        result=result_status,
    )
    db.add(log)
    await db.flush()
    return log


async def teacher_busy_at(
    db: AsyncSession, school_id, teacher_ids: List[str], day: int, period: int
) -> List[str]:
    """Published entries where any of teacher_ids teaches (day, period) → block ids."""
    norms = [_u(t) for t in teacher_ids if _u(t)]
    if not norms:
        return []
    rows = (
        await db.execute(
            select(TimetableEntry).where(
                TimetableEntry.school_id == _u(school_id),
                TimetableEntry.day_of_week == day,
                TimetableEntry.period_number == period,
                TimetableEntry.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    hits = []
    for e in rows:
        e_teachers = {str(e.teacher_id)}
        if e.secondary_teacher_id:
            e_teachers.add(str(e.secondary_teacher_id))
        if any(str(t) in e_teachers for t in norms):
            hits.append(str(e.lesson_block_id))
    return hits


async def classroom_busy_at(db: AsyncSession, school_id, classroom_id, day: int, period: int) -> bool:
    e = (
        await db.execute(
            select(TimetableEntry.id).where(
                TimetableEntry.school_id == _u(school_id),
                TimetableEntry.classroom_id == _u(classroom_id),
                TimetableEntry.day_of_week == day,
                TimetableEntry.period_number == period,
                TimetableEntry.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    return e is not None


async def find_substitute_candidates(
    db: AsyncSession,
    school_id,
    target_date: date_cls,
    period: int,
    subject_area: Optional[str] = None,
    exclude_teacher_id: Optional[str] = None,
) -> List[dict]:
    """Deterministic substitute matching (timetable.md §3): teachers in the same
    subject area (or any active teacher when no subject given) who are FREE at
    (day, period) — ordered by accumulated approved substitute hours ascending
    (fairness — least-loaded first)."""
    day_of_week = target_date.isoweekday()  # 1=Mon..5=Fri
    if day_of_week > 5:
        return []
    teachers = (
        await db.execute(
            select(Teacher).where(
                Teacher.school_id == _u(school_id),
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()

    busy_rows = (
        await db.execute(
            select(TimetableEntry).where(
                TimetableEntry.school_id == _u(school_id),
                TimetableEntry.day_of_week == day_of_week,
                TimetableEntry.period_number == period,
                TimetableEntry.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    busy_teacher_ids = set()
    for e in busy_rows:
        busy_teacher_ids.add(str(e.teacher_id))
        if e.secondary_teacher_id:
            busy_teacher_ids.add(str(e.secondary_teacher_id))

    ledger_hours = await approved_hours(db, school_id, date_from=target_date, date_to=target_date)

    candidates = []
    for t in teachers:
        tid = str(t.id)
        if exclude_teacher_id and tid == exclude_teacher_id:
            continue
        subjects = t.subjects or []
        if subject_area and subject_area not in subjects:
            continue
        candidates.append({
            "teacher_id": tid,
            "teacher_name": t.full_name,
            "subject_areas": subjects if isinstance(subjects, list) else [subjects],
            "free": tid not in busy_teacher_ids,
            "ledger_hours": ledger_hours.get(tid, 0.0),
        })
    candidates.sort(key=lambda c: (c["free"] is False, c["ledger_hours"]))
    return candidates


async def approved_hours(
    db: AsyncSession,
    school_id,
    teacher_id: Optional[str] = None,
    year: Optional[str] = None,
    semester: Optional[str] = None,
    date_from: Optional[date_cls] = None,
    date_to: Optional[date_cls] = None,
) -> Dict[str, float]:
    """Approved substitute hours per teacher (ledger). Supports both term and
    explicit date-range filters."""
    if year and semester:
        date_from, date_to = term_date_range(year, semester)

    query = select(SubstituteLog).where(
        SubstituteLog.school_id == _u(school_id),
        SubstituteLog.status == "approved",
        SubstituteLog.is_active == True,  # noqa: E712
    )
    if teacher_id:
        query = query.where(SubstituteLog.substitute_teacher_id == _u(teacher_id))
    if date_from and date_to:
        start = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        end = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        query = query.where(SubstituteLog.date >= start, SubstituteLog.date <= end)

    rows = (await db.execute(query)).scalars().all()
    hours: Dict[str, float] = {}
    for r in rows:
        key = str(r.substitute_teacher_id)
        hours[key] = hours.get(key, 0.0) + 1.0  # 1 period = 1 hour (workload unit)
    return hours


async def entries_view(
    db: AsyncSession,
    school_id,
    academic_year: Optional[str] = None,
    semester: Optional[str] = None,
    classroom_id: Optional[str] = None,
    teacher_id: Optional[str] = None,
    schedule_id=None,
) -> List[dict]:
    """Join entries ↔ blocks ↔ classroom/teacher names for the grid view."""
    query = (
        select(TimetableEntry, TimetableLessonBlock, Classroom, Teacher, Room)
        .join(TimetableLessonBlock, TimetableEntry.lesson_block_id == TimetableLessonBlock.id)
        .join(Classroom, TimetableEntry.classroom_id == Classroom.id)
        .join(Teacher, TimetableEntry.teacher_id == Teacher.id)
        .outerjoin(Room, TimetableLessonBlock.room_id == Room.id)
        .where(TimetableEntry.school_id == _u(school_id), TimetableEntry.is_active == True)  # noqa: E712
    )
    if academic_year:
        query = query.where(TimetableEntry.academic_year == academic_year)
    if semester:
        query = query.where(TimetableEntry.semester == semester)
    if classroom_id:
        query = query.where(TimetableEntry.classroom_id == _u(classroom_id))
    if teacher_id:
        query = query.where(
            (TimetableEntry.teacher_id == _u(teacher_id))
            | (TimetableEntry.secondary_teacher_id == _u(teacher_id))
        )
    if schedule_id:
        query = query.where(TimetableEntry.schedule_id == _u(schedule_id))
    rows = (await db.execute(query)).all()
    secondary_names: Dict[str, str] = {}
    if any(r[0].secondary_teacher_id for r in rows):
        sec_ids = list({str(r[0].secondary_teacher_id) for r in rows if r[0].secondary_teacher_id})
        secs = (
            await db.execute(select(Teacher).where(Teacher.id.in_([_u(s) for s in sec_ids])))
        ).scalars().all()
        secondary_names = {str(s.id): s.full_name for s in secs}

    return [
        {
            "entry_id": str(e.id),
            "day": e.day_of_week,
            "period": e.period_number,
            "block_id": str(b.id),
            "classroom_id": str(e.classroom_id),
            "classroom_name": c.name,
            "teacher_id": str(e.teacher_id),
            "teacher_name": t.full_name,
            "secondary_teacher_id": str(e.secondary_teacher_id) if e.secondary_teacher_id else None,
            "secondary_teacher_name": secondary_names.get(str(e.secondary_teacher_id)) if e.secondary_teacher_id else None,
            "subject_area": b.subject_area,
            "is_double_period": bool(b.is_double_period),
            "is_homeroom": bool(b.is_homeroom),
            "grade_group": b.grade_group,
            "room_id": str(b.room_id) if b.room_id else None,
            "room_name": r.name if r else None,
            "is_outdoor_pe": bool(b.is_outdoor_pe),
            "is_heavy_subject": bool(b.is_heavy_subject),
        }
        for e, b, c, t, r in rows
    ]


# ═══════════════════════════════════════════════════════════════════════════
# Variant days — per-date master overrides (master stays untouched)
# ═══════════════════════════════════════════════════════════════════════════

def _block_meta_maps(db_blocks: List[TimetableLessonBlock], teacher_rows, room_rows):
    """Shared metadata maps for variant rendering: block→classroom/teacher/room."""
    tname = {str(t.id): t.full_name for t in teacher_rows}
    rname = {str(r.id): r.name for r in room_rows}
    meta: Dict[str, dict] = {}
    for b in db_blocks:
        meta[str(b.id)] = {
            "classroom_id": str(b.classroom_id),
            "subject_area": b.subject_area,
            "teacher_name": tname.get(str(b.teacher_id), ""),
            "is_double_period": bool(b.is_double_period),
            "is_homeroom": bool(b.is_homeroom),
            "room_name": rname.get(str(b.room_id)) if b.room_id else None,
            "is_outdoor_pe": bool(b.is_outdoor_pe),
            "is_heavy_subject": bool(b.is_heavy_subject),
        }
    return meta


async def _variant_block_meta(db: AsyncSession, db_blocks: List[TimetableLessonBlock]) -> Dict[str, dict]:
    teacher_ids: set = set()
    room_ids: set = set()
    for b in db_blocks:
        teacher_ids.add(str(b.teacher_id))
        if b.secondary_teacher_id:
            teacher_ids.add(str(b.secondary_teacher_id))
        if b.room_id:
            room_ids.add(str(b.room_id))
    teacher_rows = []
    if teacher_ids:
        teacher_rows = list((await db.execute(
            select(Teacher).where(Teacher.id.in_([_u(t) for t in teacher_ids]))
        )).scalars().all())
    room_rows = []
    if room_ids:
        room_rows = list((await db.execute(
            select(Room).where(Room.id.in_([_u(r) for r in room_ids]))
        )).scalars().all())
    return _block_meta_maps(db_blocks, teacher_rows, room_rows)


async def variant_day_detail(
    db: AsyncSession,
    school_id,
    variant_day: TimetableVariantDay,
) -> dict:
    """Merged (classroom × period) view of a variant day.

    Master slots of the weekday are the base; variant entries (pinned/solved)
    override their block everywhere, cut blocks are removed, and solved blocks
    may land in previously free periods.
    """
    year, sem, dow = variant_day.academic_year, variant_day.semester, variant_day.day_of_week
    master = await entries_view(db, school_id, year, sem)
    master = [e for e in master if e["day"] == dow]
    db_blocks = await load_blocks(db, school_id, year, sem)
    meta = await _variant_block_meta(db, db_blocks)

    ventries = list((await db.execute(
        select(TimetableVariantEntry).where(
            TimetableVariantEntry.variant_day_id == variant_day.id,
        )
    )).scalars().all())
    vmap: Dict[str, TimetableVariantEntry] = {str(e.block_id): e for e in ventries}
    overridden = set(vmap.keys())  # blocks represented by a variant entry

    # classroom list: from master entries ∪ blocks (ordered by name).
    classrooms: Dict[str, str] = {}
    for e in master:
        classrooms[e["classroom_id"]] = e["classroom_name"]
    for b in db_blocks:
        classrooms.setdefault(str(b.classroom_id), str(b.classroom_id))

    cells: Dict[Tuple[str, int], dict] = {}
    for e in master:
        if e["block_id"] in overridden:
            continue  # this block is placed (or cut) by the variant
        cells[(e["classroom_id"], e["period"])] = {
            "block_id": e["block_id"],
            "subject_area": e["subject_area"],
            "teacher_name": e["teacher_name"],
            "mode": "master",
            "is_double_period": e["is_double_period"],
            "is_homeroom": e["is_homeroom"],
            "room_name": e.get("room_name"),
            "is_outdoor_pe": e["is_outdoor_pe"],
            "is_heavy_subject": e["is_heavy_subject"],
        }

    # Place variant entries (pinned/solved) — double blocks occupy p and p+1.
    for bid, ve in vmap.items():
        if ve.mode == "cut" or ve.period is None:
            continue
        m = meta.get(bid)
        if not m:
            continue
        cid = m["classroom_id"]
        for p in (ve.period, ve.period + 1 if m["is_double_period"] else ve.period):
            if p < 1 or p > 8:
                continue
            cells[(cid, p)] = {
                "block_id": bid,
                "subject_area": m["subject_area"],
                "teacher_name": m["teacher_name"],
                "mode": ve.mode,
                "is_double_period": m["is_double_period"],
                "is_homeroom": m["is_homeroom"],
                "room_name": m["room_name"],
                "is_outdoor_pe": m["is_outdoor_pe"],
                "is_heavy_subject": m["is_heavy_subject"],
            }

    slots: List[dict] = []
    for cid in sorted(classrooms):
        for p in range(1, 9):
            cell = cells.get((cid, p))
            slots.append({
                "classroom_id": cid,
                "classroom_name": classrooms[cid],
                "period": p,
                "block_id": cell["block_id"] if cell else None,
                "subject_area": cell["subject_area"] if cell else None,
                "teacher_name": cell["teacher_name"] if cell else None,
                "mode": cell["mode"] if cell else None,
                "is_double_period": bool(cell["is_double_period"]) if cell else False,
                "is_homeroom": bool(cell["is_homeroom"]) if cell else False,
                "room_name": cell["room_name"] if cell else None,
                "is_outdoor_pe": bool(cell["is_outdoor_pe"]) if cell else False,
                "is_heavy_subject": bool(cell["is_heavy_subject"]) if cell else False,
            })

    return {
        "variant": {
            "id": str(variant_day.id),
            "school_id": str(variant_day.school_id),
            "academic_year": variant_day.academic_year,
            "semester": variant_day.semester,
            "variant_date": variant_day.variant_date.date().isoformat(),
            "day_of_week": variant_day.day_of_week,
            "label": variant_day.label,
            "reason": variant_day.reason,
            "status": variant_day.status,
            "created_at": variant_day.created_at,
        },
        "slots": slots,
        "master_entries": master,
        "conflicts": [],
        "solved": any(v.mode == "solved" for v in ventries),
    }


async def variant_blocks_for_day(
    db: AsyncSession,
    school_id,
    variant_day: TimetableVariantDay,
    schedule_id=None,
):
    """BlockSpecs + per-block occurrence counts for the day solver.

    Occurrences = number of slots the block occupies in the master on that
    weekday (double-period blocks collapse consecutive pairs to one double
    slot). ``schedule_id`` limits to one timetable's master entries."""
    year, sem, dow = variant_day.academic_year, variant_day.semester, variant_day.day_of_week
    db_blocks = await load_blocks(db, school_id, year, sem, schedule_id=schedule_id)
    specs = blocks_to_specs(db_blocks)
    master = await entries_view(db, school_id, year, sem, schedule_id=schedule_id)
    master = [e for e in master if e["day"] == dow]

    occ: Dict[str, int] = {}
    for e in master:
        occ[e["block_id"]] = occ.get(e["block_id"], 0) + 1
    for s in specs:
        if s.is_double_period and occ.get(s.id):
            occ[s.id] = (occ[s.id] + 1) // 2
    return specs, occ


async def upsert_variant_entry(
    db: AsyncSession,
    variant_day_id,
    block_id: str,
    period: Optional[int],
    mode: str,
) -> TimetableVariantEntry:
    """Create or reactivate a variant entry for (variant_day, block)."""
    e = (
        await db.execute(
            select(TimetableVariantEntry).where(
                TimetableVariantEntry.variant_day_id == variant_day_id,
                TimetableVariantEntry.block_id == _u(block_id),
            )
        )
    ).scalar_one_or_none()
    if e is None:
        e = TimetableVariantEntry(
            variant_day_id=variant_day_id,
            block_id=_u(block_id),
        )
        db.add(e)
    e.period = period
    e.mode = mode
    e.is_active = True
    await db.commit()
    return e


async def replace_solved_entries(
    db: AsyncSession,
    variant_day_id,
    assignments: List[SlotAssignment],
) -> int:
    """Replace previous SOLVED output with a fresh day-solver result.

    Uses a bulk DELETE (not ORM ``session.delete``) so no deleted instances
    linger in the identity map — the (variant_day_id, block_id) unique
    constraint makes delete-then-reinsert in one session fragile otherwise.
    """
    await db.execute(
        delete(TimetableVariantEntry).where(
            TimetableVariantEntry.variant_day_id == variant_day_id,
            TimetableVariantEntry.mode == "solved",
        )
    )
    await db.commit()
    count = 0
    for a in assignments:
        await upsert_variant_entry(db, variant_day_id, a.block_id, a.period, "solved")
        count += 1
    return count


# ═══════════════════════════════════════════════════════════════════════════
# Teacher workload (ภาระงานครู — logic.md §3.2) + public share links (§6.2/6.3)
# ═══════════════════════════════════════════════════════════════════════════

async def compute_teacher_workload(
    db: AsyncSession,
    school_id,
    academic_year: str,
    semester: str,
    periods_per_day: int = 8,
    schedule_id=None,
) -> dict:
    """Aggregate published timetable entries into a per-teacher workload report.

    Computed live from ``timetable_entries`` (no new table): periods/week,
    max periods/day, max consecutive periods, isolated gaps, plus a
    5×``periods_per_day`` busy mask per teacher for the UI heatmap.
    ``schedule_id`` limits the report to one timetable.
    """
    filters = [
        TimetableEntry.school_id == _u(school_id),
        TimetableEntry.is_active == True,  # noqa: E712
        TimetableEntry.academic_year == academic_year,
        TimetableEntry.semester == semester,
    ]
    if schedule_id:
        filters.append(TimetableEntry.schedule_id == _u(schedule_id))
    rows = (
        await db.execute(
            select(TimetableEntry, Teacher)
            .join(Teacher, TimetableEntry.teacher_id == Teacher.id)
            .where(*filters)
        )
    ).all()
    if not rows:
        return {
            "academic_year": academic_year,
            "semester": semester,
            "published": False,
            "rows": [],
        }

    by_teacher: Dict[str, dict] = {}
    for e, t in rows:
        tid = str(t.id)
        cell = by_teacher.setdefault(
            tid,
            {
                "teacher_id": tid,
                "teacher_name": t.full_name,
                "periods_per_week": 0,
                "max_per_day": 0,
                "consecutive_max": 0,
                "gaps": 0,
                "daily": [[False] * periods_per_day for _ in range(5)],
            },
        )
        cell["periods_per_week"] += 1
        if e.period_number - 1 < periods_per_day:
            cell["daily"][e.day_of_week - 1][e.period_number - 1] = True

    for cell in by_teacher.values():
        per_day: List[int] = []
        consecutive_max = 0
        gaps = 0
        for day in cell["daily"]:
            busy = sum(1 for p in day if p)
            per_day.append(busy)
            # consecutive run
            run = best = 0
            for p in day:
                run = run + 1 if p else 0
                best = max(best, run)
            consecutive_max = max(consecutive_max, best)
            # isolated gaps (busy p-1 and p+1, free p)
            for i in range(1, 7):
                if day[i - 1] and day[i + 1] and not day[i]:
                    gaps += 1
        cell["max_per_day"] = max(per_day) if per_day else 0
        cell["consecutive_max"] = consecutive_max
        cell["gaps"] = gaps

    return {
        "academic_year": academic_year,
        "semester": semester,
        "published": True,
        "rows": sorted(by_teacher.values(), key=lambda r: (-r["periods_per_week"], r["teacher_name"])),
    }


async def upsert_share_link(
    db: AsyncSession,
    school_id,
    academic_year: str,
    semester: str,
    created_by,
    label: Optional[str] = None,
) -> TimetableShareLink:
    """Find-or-create the active share link for a term (one per school/term).

    Re-activates a soft-deleted link if one exists (same behavior as variant
    reactivation — unique constraint on (school, year, semester) otherwise).
    """
    existing = (
        await db.execute(
            select(TimetableShareLink).where(
                TimetableShareLink.school_id == _u(school_id),
                TimetableShareLink.academic_year == academic_year,
                TimetableShareLink.semester == semester,
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.is_active = True
        if label:
            existing.label = label
        existing.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(existing)
        return existing

    import secrets

    link = TimetableShareLink(
        school_id=_u(school_id),
        token=secrets.token_urlsafe(32),
        academic_year=academic_year,
        semester=semester,
        label=label or f"ตารางสอน {academic_year} เทอม {semester}",
        created_by=_u(created_by) if created_by else None,
    )
    db.add(link)
    await db.commit()
    await db.refresh(link)
    return link


async def find_share_link(db: AsyncSession, token: str) -> Optional[TimetableShareLink]:
    return (
        await db.execute(
            select(TimetableShareLink).where(
                TimetableShareLink.token == token,
                TimetableShareLink.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()


async def public_schedule_payload(
    db: AsyncSession,
    link: TimetableShareLink,
) -> dict:
    """Public (no-auth) schedule payload — school name + entries only.

    Exposes ONLY classroom / subject / teacher / period. No student names,
    no scores, no personal data (PDPA). ``version`` is a stable hash of the
    entries for client-side cache invalidation (time_table.md §6.3).
    """
    school = (
        await db.execute(select(School).where(School.id == link.school_id))
    ).scalar_one_or_none()
    entries = await entries_view(
        db,
        link.school_id,
        link.academic_year,
        link.semester,
    )
    import hashlib

    version = hashlib.sha256(
        "|".join(sorted(f"{e['day']}-{e['period']}-{e['block_id']}" for e in entries)).encode()
    ).hexdigest()[:12]
    return {
        "token": link.token,
        "school_name": school.name if school else "",
        "academic_year": link.academic_year,
        "semester": link.semester,
        "version": version,
        "entries": entries,
    }


async def public_schedule_meta(
    db: AsyncSession,
    link: TimetableShareLink,
) -> dict:
    """Public meta (filters + version) without the full entries payload."""
    payload = await public_schedule_payload(db, link)
    classrooms = sorted({e["classroom_name"] for e in payload["entries"]})
    teachers = sorted({e["teacher_name"] for e in payload["entries"]})
    payload["classrooms"] = classrooms
    payload["teachers"] = teachers
    return payload
