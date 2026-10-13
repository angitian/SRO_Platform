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
    SubstituteLog,
    Teacher,
    TimetableEntry,
    TimetableLessonBlock,
    TimetablePublishLog,
)
from plugins.kru.timetable.solver import BlockSpec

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
) -> List[TimetableLessonBlock]:
    """Active lesson blocks for a school + term (term comes from classrooms)."""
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
        specs.append(BlockSpec(
            id=str(b.id),
            teacher_ids=teachers,
            classroom_id=str(b.classroom_id),
            subject_area=b.subject_area,
            periods_per_week=b.periods_per_week,
            is_double_period=bool(b.is_double_period),
            fixed_day=b.fixed_day,
            fixed_period=b.fixed_period,
            is_homeroom=bool(b.is_homeroom),
            grade_group=b.grade_group,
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
) -> TimetablePublishLog:
    """Replace the term's master entries with a new solver output (transactional)
    and record a publish log with the block snapshot for audit."""
    block_by_id: Dict[str, TimetableLessonBlock] = {str(b.id): b for b in blocks}

    # Replace baseline (re-publish = regenerate; rolling horizon never touches
    # this table — it materializes daily_schedule_instances instead).
    await db.execute(
        delete(TimetableEntry).where(
            TimetableEntry.school_id == _u(school_id),
            TimetableEntry.academic_year == academic_year,
            TimetableEntry.semester == semester,
        )
    )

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
) -> List[dict]:
    """Join entries ↔ blocks ↔ classroom/teacher names for the grid view."""
    query = (
        select(TimetableEntry, TimetableLessonBlock, Classroom, Teacher)
        .join(TimetableLessonBlock, TimetableEntry.lesson_block_id == TimetableLessonBlock.id)
        .join(Classroom, TimetableEntry.classroom_id == Classroom.id)
        .join(Teacher, TimetableEntry.teacher_id == Teacher.id)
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
        }
        for e, b, c, t in rows
    ]
