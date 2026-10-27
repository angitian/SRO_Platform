"""
Schedule workbook importer — multi-sheet Excel (SRO_Timetable POC parity).

Supported sheets (Thai / English aliases):

* ``Course_Mapping`` | ``Blocks`` | ``CourseMapping`` | ``ตารางสอน`` | ``บล็อก``
    lesson blocks — the school's real file
    (``ลงตารางสอน2 15.10.69.xlsx``) uses headers
    ชื่อครู / ครูผู้สอนร่วม / วิชา / ห้องเรียน / คาบ/สัปดาห์ /
    คาบคู่ (ใช่/ไม่ใช่) / ห้องปฏิบัติการ / คาบแล็บ
* ``Fixed_Slots`` | ``FixedSlots`` | ``คาบพิเศษ`` — special-period activities
    (``คาบ.xlsx``): ชื่อกิจกรรม / ช่วงชั้น/ห้อง / วัน / คาบ / จำนวนคาบ /
    ครูผู้สอน / ตรึงคาบ
* ``Classrooms`` | ``ห้องเรียน`` — schedule classroom snapshot
* ``Rooms`` | ``ห้องพิเศษ`` — school-scoped facility upsert
* ``Teacher_Constraints`` | ``ข้อจำกัดครู`` — per-teacher solver constraints
    stored on the schedule (unavailable slots, admin roles, workload bounds)

Real-file semantics (POC — the school actually schedules from these files):

* Missing teachers / classrooms / rooms are **upserted** (created), not
  dropped — every input row either imports, merges, or errors explicitly.
* Class lists (``ช่วงชั้น/ห้อง`` = ``ป.1,ป.2,ป.3`` or partial ``ม.1,ม.2`` /
  single ``ม.3``) expand to one block per schedule classroom **sharing one
  activity_group + one identical fixed_slots set** (P2 slot synchronization —
  supervisors oversee the whole activity at once).
* Zero silent drops (P1): every sheet reports
  ``total_rows == imported + merged + skipped + errors`` and the response
  carries per-sheet summaries + Thai row-level messages.

Sheet kind is detected from **header signatures**, not names — the school's
real fixed-slots file is literally ``Sheet1``.

A single-sheet blocks workbook (or CSV — the caller converts) is treated as
one ``Course_Mapping`` sheet for backward compatibility.
"""
from __future__ import annotations

import io
import re
import uuid
from typing import Dict, List, Optional, Tuple

from openpyxl import load_workbook
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from plugins.kru.models import (
    Classroom,
    Room,
    TimetableLessonBlock,
    TimetableSchedule,
    TimetableScheduleClassroom,
)
from .excel_parser import (
    _canonical_key,
    _looks_like_blocks_sheet,
    _looks_like_fixed_slots_sheet,
    _normalize_headers,
    _parse_bool,
    _parse_day,
    _parse_int,
    _parse_int_list,
    _read_rows,
    _split_names,
    _resolve_or_create_teacher,
    _resolve_room,
)

# ── sheet detection ──────────────────────────────────────────────────────────
BLOCK_SHEET_NAMES = {"course_mapping", "coursemapping", "blocks", "ตารางสอน", "บล็อก"}
CLASSROOM_SHEET_NAMES = {"classrooms", "ห้องเรียน", "rooms_classrooms"}
ROOM_SHEET_NAMES = {"rooms", "ห้องพิเศษ", "facilities"}
FIXED_SLOT_SHEET_NAMES = {"fixed_slots", "fixedslots", "คาบพิเศษ"}
CONSTRAINT_SHEET_NAMES = {
    "teacher_constraints", "teacherconstraints", "ข้อจำกัดครู", "constraints",
}
# A fixed-slots header signature beats plain name matching — the school's real
# คาบ.xlsx lives in a sheet called "Sheet1", while a blocks sheet named
# "Fixed_Slots" would still parse as blocks by signature.

# facility_type guesses for upserted rooms (ห้องปฏิบัติการ column values)
_FACILITY_TYPE_HINTS = {
    "คอมพิวเตอร์": "computer_room",
    "computer": "computer_room",
    "com": "computer_room",
    "ห้องปฏิบัติการ": "lab",
    "แล็บ": "lab",
    "lab": "lab",
    "วิทยาศาสตร์": "lab",
    "ยิม": "gym",
    "gym": "gym",
    "สนาม": "outdoor",
    "ดนตรี": "music",
    "music": "music",
    "ห้องสมุด": "library",
    "library": "library",
}


def _u(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


_COUNT_ALIASES = {
    "จำนวนคาบ", "จำนวนคาบ/สัปดาห์", "คาบ/สัปดาห์", "คาบต่อสัปดาห์",
    "periods", "periodsperweek", "count",
}


def _period_count(raw: Dict, row: Dict) -> int:
    """Read the period COUNT column (``จำนวนคาบ``) from the raw row — distinct
    from the ``คาบ`` period-list column which normalizes to periods_per_week."""
    for rk, v in raw.items():
        if _canonical_key(rk) in _COUNT_ALIASES:
            return _parse_int(v) or 0
    return _parse_int(row.get("periods_per_week")) or 0


def _read_workbook(content: bytes) -> List[Tuple[str, List[Dict]]]:
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    sheets: List[Tuple[str, List[Dict]]] = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        headers = [str(h).strip() if h is not None else "" for h in rows[0]]
        data = [
            dict(zip(headers, row))
            for row in rows[1:]
            if any(v is not None for v in row)
        ]
        if data:
            sheets.append((ws.title, data))
    return sheets


# ── upsert helpers (POC real-file mode — create missing master data) ─────────
def _infer_facility_type(name: str) -> str:
    low = (name or "").strip().lower()
    for hint, ftype in _FACILITY_TYPE_HINTS.items():
        if hint in low:
            return ftype
    return "special"


async def _get_or_create_room(
    db: AsyncSession, school_id, name: str, summary: Dict
) -> Optional[str]:
    """Resolve a room by name; create it when missing (POC upsert)."""
    rid = await _resolve_room(db, school_id, name)
    if rid and _u(rid):
        return rid
    room = Room(
        school_id=_u(school_id),
        name=name.strip()[:100],
        capacity=40,
        facility_type=_infer_facility_type(name),
    )
    db.add(room)
    await db.flush()
    summary["upserted_rooms"] = summary.get("upserted_rooms", 0) + 1
    return str(room.id)


async def _get_or_create_teacher(
    db: AsyncSession,
    school_id,
    name: str,
    summary: Dict,
    code: Optional[str] = None,
    email: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """Resolve a teacher; create a minimal record when missing.

    A file-supplied ``code`` (รหัสครู column) is stored verbatim; teachers
    without one get a generated ``T###`` (shared helper — never renumbers on
    re-import). Returns (teacher_id, error_message). Ambiguous first names
    are an error — never a guess (P1 ambiguity rule).
    """
    row_warnings: List[str] = []
    teacher, err, created = await _resolve_or_create_teacher(
        db, school_id, name, code=code, email=email,
        warnings_out=row_warnings,
    )
    if created:
        summary["upserted_teachers"] = summary.get("upserted_teachers", 0) + 1
    for w in row_warnings:
        summary.setdefault("warnings", []).append(w)
    return (str(teacher.id) if teacher is not None else None), err


def _parse_grade_level(class_name: str) -> Optional[int]:
    """ป.3/1 → 3, ม.2/4 → 8 (secondary = 6 + level)."""
    m = re.match(r"\s*ป\s*\.?\s*(\d)", class_name)
    if m:
        return int(m.group(1))
    m = re.match(r"\s*ม\s*\.?\s*(\d)", class_name)
    if m:
        return 6 + int(m.group(1))
    return None


async def _get_or_create_classroom(
    db: AsyncSession,
    school_id,
    schedule: TimetableSchedule,
    name: str,
    owner_teacher_id: Optional[str],
    summary: Dict,
) -> Optional[str]:
    """Resolve a central classroom by exact name; create it (plus a schedule
    snapshot row) when missing — the real file references classrooms that may
    not exist centrally yet."""
    clean = (name or "").strip()
    if not clean:
        return None
    result = await db.execute(
        select(Classroom).where(
            Classroom.school_id == _u(school_id),
            Classroom.is_active == True,  # noqa: E712
        )
    )
    for c in result.scalars():
        if c.name and c.name.strip().lower() == clean.lower():
            return str(c.id)

    classroom = Classroom(
        school_id=_u(school_id),
        teacher_id=_u(owner_teacher_id),  # Classroom.teacher_id is NOT NULL
        name=clean[:100],
        grade_level=_parse_grade_level(clean),
        semester=schedule.semester,
        academic_year=schedule.academic_year,
    )
    db.add(classroom)
    await db.flush()
    summary["upserted_classrooms"] = summary.get("upserted_classrooms", 0) + 1
    return str(classroom.id)


def _schedule_snapshot_lookup(schedule: TimetableSchedule) -> Dict[str, uuid.UUID]:
    """Schedule-classroom snapshot: name.lower() → central classroom uuid."""
    lookup: Dict[str, uuid.UUID] = {}
    for c in (schedule.schedule_classrooms or []):
        if c.is_active and c.name:
            lookup[c.name.strip().lower()] = c.classroom_id
    return lookup


def _expand_class_span(
    span: str, schedule: TimetableSchedule
) -> List[TimetableScheduleClassroom]:
    """Expand a POC class-list expression (``ป.1,ป.2,ป.3`` / ``ม.1,ม.2`` /
    ``ม.3`` / ``ม.1-ม.3`` / ``ทุกห้อง``) to matching schedule classrooms.

    Grade matching uses grade_level when set, else parses the classroom name.
    ``ทุกห้อง``/``all`` → every active snapshot classroom.
    """
    active = [
        c for c in (schedule.schedule_classrooms or []) if c.is_active and c.name
    ]
    raw = (span or "").strip()
    if not raw:
        return []
    if raw.lower() in {"ทุกห้อง", "ทุกชั้น", "all", "*"}:
        return active

    # Ranges "ม.1-ม.3" → expand.
    range_m = re.fullmatch(r"\s*([ปม])\s*\.?\s*(\d)\s*[-–]\s*[ปม]?\s*\.?\s*(\d)\s*", raw)
    if range_m:
        prefix, lo, hi = range_m.group(1), int(range_m.group(2)), int(range_m.group(3))
        grades = {g + (6 if prefix == "ม" else 0) for g in range(min(lo, hi), max(lo, hi) + 1)}
        return [c for c in active if (c.grade_level or _parse_grade_level(c.name)) in grades]

    # Comma-separated grade/class tokens → collect grade levels + explicit names.
    tokens = [t.strip() for t in re.split(r"[,;]", raw) if t.strip()]
    grades = set()
    names = set()
    for tok in tokens:
        m = re.fullmatch(r"[ปม]\s*\.?\s*(\d)", tok)
        if m:
            grades.add(_parse_grade_level(tok))
            continue
        g = _parse_grade_level(tok)
        if g is not None and re.fullmatch(r"[ปม]\s*\.?\s*\d\s*/?\s*\d*", tok):
            names.add(tok.replace(" ", "").lower())
        else:
            names.add(tok.lower())
    out = []
    for c in active:
        g = c.grade_level or _parse_grade_level(c.name)
        if g in grades or c.name.strip().lower() in names or c.name.replace(" ", "").lower() in names:
            out.append(c)
    return out


# ── sheet importers ──────────────────────────────────────────────────────────
async def _import_classrooms(
    db: AsyncSession,
    schedule: TimetableSchedule,
    rows: List[Dict],
    sheet_errors: List[str],
) -> int:
    """Classrooms sheet → snapshot rows. Columns: classroom/ห้อง (name) +
    optional grade_level."""
    added = 0
    existing = {str(c.classroom_id) for c in schedule.schedule_classrooms if c.classroom_id}
    existing_names = {c.name.strip().lower() for c in schedule.schedule_classrooms if c.name}
    for idx, raw in enumerate(rows, start=2):
        row = _normalize_headers(raw)
        name = str(row.get("classroom") or "").strip()
        if not name:
            sheet_errors.append(f"แถว {idx}: ไม่มีชื่อห้องเรียน")
            continue
        central_id = None
        result = await db.execute(
            select(Classroom).where(
                Classroom.school_id == schedule.school_id,
                Classroom.is_active == True,  # noqa: E712
                func.lower(Classroom.name) == name.lower(),
            )
        )
        central = result.scalar_one_or_none()
        if central:
            central_id = central.id
        if (central_id and str(central_id) in existing) or name.lower() in existing_names:
            continue
        db.add(TimetableScheduleClassroom(
            schedule_id=schedule.id,
            classroom_id=central_id,
            name=name,
            grade_level=_parse_int(row.get("grade_level")) or _parse_grade_level(name),
            is_extra=central_id is None,
        ))
        existing_names.add(name.lower())
        if central_id:
            existing.add(str(central_id))
        added += 1
    return added


async def _import_rooms(
    db: AsyncSession, school_id, rows: List[Dict], sheet_errors: List[str]
) -> int:
    """Rooms sheet — school-scoped upsert by name (idempotent)."""
    count = 0
    for idx, raw in enumerate(rows, start=2):
        row = _normalize_headers(raw)
        name = str(row.get("room") or "").strip()
        if not name:
            sheet_errors.append(f"แถว {idx}: ไม่มีชื่อห้องพิเศษ")
            continue
        if await _resolve_room(db, school_id, name):
            continue
        db.add(Room(
            school_id=_u(school_id),
            name=name[:100],
            capacity=_parse_int(row.get("capacity")) or 40,
            facility_type=str(row.get("facility_type") or "").strip() or _infer_facility_type(name),
        ))
        count += 1
    return count


async def _resolve_teacher_list(
    db: AsyncSession,
    school_id,
    names: List[str],
    summary: Dict,
    idx: int,
    sheet_errors: List[str],
    label: str = "ครู",
) -> List[str]:
    """Resolve a comma-separated teacher cell → ids (upserting missing)."""
    ids: List[str] = []
    for name in names:
        tid, err = await _get_or_create_teacher(db, school_id, name, summary)
        if tid:
            if tid not in ids:
                ids.append(tid)
        else:
            sheet_errors.append(f"แถว {idx}: {label}{err}")
    return ids


async def _import_blocks_rows(
    db: AsyncSession,
    school_id,
    schedule: TimetableSchedule,
    rows: List[Dict],
    sheet_summary: Dict,
    snap_lookup: Dict[str, uuid.UUID],
) -> int:
    """Course_Mapping rows → TimetableLessonBlock linked to the schedule.

    Real-file mode: missing teachers / classrooms / rooms are upserted;
    ambiguous teacher names are Thai row errors (never guessed).
    """
    errors: List[str] = sheet_summary["errors"]
    # POC-style dedupe — same (subject, teacher, co-teacher, classroom, room,
    # double flag) rows fold into one block with summed periods (reported via
    # sheet_summary["merged"] so no row disappears silently).
    seen: Dict[tuple, TimetableLessonBlock] = {}
    for idx, raw in enumerate(rows, start=2):
        row = _normalize_headers(raw)
        row_errors: List[str] = []

        classroom_name = str(row.get("classroom") or "").strip()
        subject = str(row.get("subject_area") or "").strip()
        teacher_ref = str(row.get("teacher") or "").strip()
        teacher_code = str(row.get("teacher_code") or "").strip() or None
        teacher_email = str(row.get("teacher_email") or "").strip() or None
        periods = _parse_int(row.get("periods_per_week"))

        if not classroom_name:
            row_errors.append(f"แถว {idx}: ไม่มีชื่อห้องเรียน")
        if not subject:
            row_errors.append(f"แถว {idx}: ไม่มีชื่อวิชา/กิจกรรม")
        if not teacher_ref and not teacher_code:
            row_errors.append(f"แถว {idx}: ไม่มีชื่อครู")
        if periods is None or periods < 1:
            row_errors.append(f"แถว {idx}: จำนวนคาบ/สัปดาห์ไม่ถูกต้อง")
        if row_errors:
            errors.extend(row_errors)
            continue

        # Teachers — upsert when missing, error on ambiguity (never guess).
        teacher_id, terr = await _get_or_create_teacher(
            db, school_id, teacher_ref, sheet_summary,
            code=teacher_code, email=teacher_email,
        )
        if terr:
            errors.append(f"แถว {idx}: {terr}")
            continue
        secondary_id = None
        if row.get("secondary_teacher"):
            ref = str(row["secondary_teacher"]).strip()
            secondary_id, serr = await _get_or_create_teacher(db, school_id, ref, sheet_summary)
            if serr:
                errors.append(f"แถว {idx}: {serr}")
                continue
        class_teacher_ids: List[str] = []
        if row.get("class_teachers"):
            class_teacher_ids = await _resolve_teacher_list(
                db, school_id, _split_names(row["class_teachers"]),
                sheet_summary, idx, errors,
            )

        # Classroom — prefer the schedule snapshot, else central (upsert both).
        central_id = snap_lookup.get(classroom_name.lower())
        if not central_id:
            new_id = await _get_or_create_classroom(
                db, school_id, schedule, classroom_name, teacher_id, sheet_summary
            )
            if not new_id:
                errors.append(f"แถว {idx}: สร้างห้องเรียน '{classroom_name}' ไม่สำเร็จ")
                continue
            central_id = _u(new_id)
            # Keep the snapshot + lookup in sync so later rows resolve.
            db.add(TimetableScheduleClassroom(
                schedule_id=schedule.id,
                classroom_id=central_id,
                name=classroom_name,
                grade_level=_parse_grade_level(classroom_name),
                is_extra=False,
            ))
            snap_lookup[classroom_name.lower()] = central_id

        # Subject catalog link (advisory — never fails an import): auto-create
        # the วิชา in ทะเบียนวิชาเรียน + add the teacher to its pool.
        try:
            from plugins.kru.subjects.service import (
                catalog_grade_from_classroom_name,
                get_or_create_subject,
            )
            await get_or_create_subject(
                db, school_id, subject,
                grade_level=(
                    catalog_grade_from_classroom_name(classroom_name)
                    or _parse_grade_level(classroom_name)
                ),
                auto_link_teacher_id=teacher_id,
            )
        except Exception:
            pass

        # Special room — upsert (ห้องปฏิบัติการ e.g. "คอมพิวเตอร์").
        room_id = None
        if row.get("room"):
            room_id = await _get_or_create_room(db, school_id, str(row["room"]), sheet_summary)

        day = _parse_day(row.get("fixed_day"))
        period_list = _parse_int_list(row.get("fixed_periods"))
        single_period = _parse_int(row.get("fixed_period"))
        fixed_slots = (
            [{"day": day, "period": p} for p in period_list]
            if day and period_list else []
        )
        if day and not period_list and single_period:
            fixed_slots = [{"day": day, "period": single_period}]

        dedupe_key = (
            central_id, teacher_id, secondary_id,
            subject.strip().lower(), room_id,
            _parse_bool(row.get("is_double_period")),
        )
        if dedupe_key in seen:
            seen[dedupe_key].periods_per_week += periods
            sheet_summary["merged"] += 1
            continue

        block = TimetableLessonBlock(
            school_id=_u(school_id),
            teacher_id=_u(teacher_id),
            secondary_teacher_id=_u(secondary_id),
            class_teachers=class_teacher_ids or None,
            classroom_id=central_id,
            subject_area=subject,
            periods_per_week=periods,
            is_double_period=_parse_bool(row.get("is_double_period")),
            fixed_day=day if not period_list else None,
            fixed_period=single_period if not period_list else None,
            fixed_slots=fixed_slots or None,
            lab_periods=_parse_int(row.get("lab_periods")) or None,
            is_homeroom=_parse_bool(row.get("is_homeroom")),
            grade_group=str(row["grade_group"]).strip() or None if row.get("grade_group") else None,
            room_id=_u(room_id),
            is_outdoor_pe=_parse_bool(row.get("is_outdoor_pe")),
            is_heavy_subject=_parse_bool(row.get("is_heavy_subject")),
            schedule_id=schedule.id,
        )
        db.add(block)
        seen[dedupe_key] = block
        sheet_summary["imported"] += 1
    return 0


async def _import_fixed_slots(
    db: AsyncSession,
    school_id,
    schedule: TimetableSchedule,
    rows: List[Dict],
    sheet_summary: Dict,
    snap_lookup: Dict[str, uuid.UUID],
) -> int:
    """Fixed_Slots / คาบ.xlsx rows → per-classroom pinned activity blocks.

    P2 (slot synchronization): ONE activity row builds ONE fixed_slots list and
    ONE activity_group key, then maps the identical set to every expanded
    classroom — partial bands (``ม.1,ม.2`` / ``ม.3``) can never drift apart.
    """
    errors: List[str] = sheet_summary["errors"]
    for idx, raw in enumerate(rows, start=2):
        row = _normalize_headers(raw)

        activity = str(row.get("subject_area") or "").strip()
        span = str(row.get("classroom") or row.get("grade_group") or "").strip()
        day = _parse_day(row.get("fixed_day"))
        period_list = _parse_int_list(row.get("fixed_periods"))
        count = _period_count(raw, row)
        pinned = _parse_bool(row.get("pinned")) if row.get("pinned") is not None else True
        teacher_refs = _split_names(row.get("class_teachers"))
        if not teacher_refs and row.get("teacher"):
            teacher_refs = _split_names(row["teacher"])

        # Multi-period expansion — `คาบ` may hold fewer entries than
        # `จำนวนคาบ` ("6" + 3 periods → 6,7,8).
        if period_list and count > len(period_list):
            start = period_list[-1]
            period_list = period_list + [start + k for k in range(1, count - len(period_list) + 1)]
        elif not period_list and row.get("fixed_period"):
            p0 = _parse_int(row.get("fixed_period"))
            if p0:
                period_list = [p0 + k for k in range(count or 1)]

        row_errors: List[str] = []
        if not activity:
            row_errors.append(f"แถว {idx}: ไม่มีชื่อกิจกรรม")
        if not span:
            row_errors.append(f"แถว {idx}: ไม่มีช่วงชั้น/ห้อง")
        if day is None:
            row_errors.append(f"แถว {idx}: วัน '{row.get('fixed_day')}' ไม่ถูกต้อง")
        if not period_list:
            row_errors.append(f"แถว {idx}: ไม่มีคาบที่ตรึง")
        if row_errors:
            errors.extend(row_errors)
            continue

        target_classrooms = _expand_class_span(span, schedule)
        if not target_classrooms:
            errors.append(
                f"แถว {idx}: ไม่พบห้องเรียนจากช่วงชั้น '{span}' "
                f"ในตารางนี้ (กรุณาเพิ่มห้องเรียนก่อน)"
            )
            continue

        teacher_ids = await _resolve_teacher_list(
            db, school_id, teacher_refs, sheet_summary, idx, errors
        )
        if not teacher_ids:
            errors.append(f"แถว {idx}: ไม่มีครูผู้สอนที่ระบุได้")
            continue

        # P2 — build the slot set + group key ONCE, map to every classroom.
        n_slots = count if count > 0 else len(period_list)
        periods = period_list[:n_slots] if n_slots <= len(period_list) else period_list
        slot_set = [{"day": day, "period": p} for p in periods] if pinned else []
        group_key = (
            f"act:{activity}:{day}:{','.join(str(p) for p in periods)}:{span.lower()}"
        )[:50]

        for c in target_classrooms:
            # Upsert central classroom when the snapshot row isn't linked.
            central_id = c.classroom_id
            if not central_id:
                central_id = _u(await _get_or_create_classroom(
                    db, school_id, schedule, c.name, teacher_ids[0], sheet_summary
                ))
                c.classroom_id = central_id
                db.add(c)
            db.add(TimetableLessonBlock(
                school_id=_u(school_id),
                teacher_id=_u(teacher_ids[0]),
                class_teachers=teacher_ids[1:] or None,
                classroom_id=central_id,
                subject_area=activity,
                periods_per_week=len(periods),
                is_double_period=False,
                fixed_day=None,
                fixed_period=None,
                fixed_slots=slot_set or None,
                activity_group=group_key,
                is_homeroom=False,
                schedule_id=schedule.id,
            ))
        sheet_summary["imported"] += 1  # one activity row imported
    return 0


async def _import_teacher_constraints(
    db: AsyncSession,
    school_id,
    schedule: TimetableSchedule,
    rows: List[Dict],
    sheet_summary: Dict,
) -> None:
    """POC Teacher_Constraints sheet → schedule.teacher_constraints JSON.

    Columns (aliases): teacher/ชื่อครู · unavailable_slots (e.g. "1-1,3-5" or
    Thai "จันทร์-1") · admin_role · min/max_periods_per_week ·
    max_periods_per_day · no_first_period · no_last_period ·
    max_consecutive_teaching · spread_free_periods.
    """
    errors: List[str] = sheet_summary["errors"]
    constraints = dict(schedule.teacher_constraints or {})

    def _aliases(raw: Dict, *keys: str):
        norm = _normalize_headers(raw)
        for k in keys:
            if norm.get(k) is not None:
                return norm[k]
        # direct lookup for constraint-only keys not in COL_ALIASES
        for rk, v in raw.items():
            kk = re.sub(r"[（(].*?[)）]", "", str(rk).strip().lower()).replace(" ", "").replace("_", "")
            for k in keys:
                if kk == k.lower().replace("_", ""):
                    return v
        return None

    def _slot_list(value) -> List[dict]:
        """Parse "1-1,3-5" / "พุธ-6,พุธ-7" → [{"day":…,"period":…}]."""
        out = []
        if value is None:
            return out
        for tok in re.split(r"[,;]", str(value)):
            tok = tok.strip()
            if not tok:
                continue
            m = re.fullmatch(r"(.+?)\s*[-:คาบ]+\s*(\d+)", tok)
            if m:
                d = _parse_day(m.group(1))
                if d:
                    out.append({"day": d, "period": int(m.group(2))})
        return out

    for idx, raw in enumerate(rows, start=2):
        row = _normalize_headers(raw)
        tref = str(row.get("teacher") or _aliases(raw, "teacher", "ชื่อครู", "ครู") or "").strip()
        if not tref:
            errors.append(f"แถว {idx}: ไม่มีชื่อครู")
            continue
        tid, terr = await _get_or_create_teacher(db, school_id, tref, sheet_summary)
        if terr:
            errors.append(f"แถว {idx}: {terr}")
            continue

        entry = constraints.setdefault(tid, {})
        slots = _slot_list(
            _aliases(raw, "unavailable_slots", "unavailable", "คาบที่ไม่ว่าง", "ไม่ว่าง")
        )
        if slots:
            entry["unavailable_slots"] = slots
        for key, aliases in (
            ("admin_role", ("admin_role", "บทบาทพิเศษ", "บทบาท")),
            ("min_periods_per_week", ("min_periods_per_week", "คาบขั้นต่ำ", "min_periods")),
            ("max_periods_per_week", ("max_periods_per_week", "คาบสูงสุด", "max_periods")),
            ("max_periods_per_day", ("max_periods_per_day", "คาบต่อวันสูงสุด")),
            ("max_consecutive_teaching", ("max_consecutive_teaching", "สอนติดกันสูงสุด")),
        ):
            v = _aliases(raw, *aliases)
            if v is not None and str(v).strip() != "":
                entry[key] = _parse_int(v) if key != "admin_role" else str(v).strip().lower()
        for key, aliases in (
            ("no_first_period", ("no_first_period", "ไม่สอนคาบแรก")),
            ("no_last_period", ("no_last_period", "ไม่สอนคาบสุดท้าย")),
            ("spread_free_periods", ("spread_free_periods", "กระจายคาบว่าง")),
        ):
            v = _aliases(raw, *aliases)
            if v is not None:
                entry[key] = _parse_bool(v)
        sheet_summary["imported"] += 1

    schedule.teacher_constraints = constraints
    db.add(schedule)


# ── public entry ─────────────────────────────────────────────────────────────
async def import_schedule_workbook(
    db: AsyncSession,
    school_id,
    schedule: TimetableSchedule,
    content: bytes,
    filename: str = "",
) -> Dict:
    """Import a schedule workbook — dict result with P1 accounting fields."""
    is_xlsx = filename.lower().endswith((".xlsx", ".xls"))
    sheets: List[Tuple[str, List[Dict]]] = (
        _read_workbook(content) if is_xlsx else [("blocks", _read_rows(filename, content))]
    )
    if not sheets:
        return {
            "parsed": 0,
            "errors": ["ไฟล์ว่างหรือไม่มีแถวข้อมูล"],
            "classrooms_created": 0, "rooms_created": 0,
            "total_rows": 0, "imported": 0, "merged": 0, "skipped": 0,
            "upserted_teachers": 0, "upserted_classrooms": 0, "upserted_rooms": 0,
            "sheets": [], "blocks": [],
        }

    if len(sheets) == 1:
        name, data = sheets[0]
        lname = name.strip().lower()
        # Sheet-kind detection by header signature, not name — the real
        # fixed-slots file is "Sheet1". Check the more-specific signature
        # (fixed slots: has วัน + pinned/teachers) BEFORE blocks.
        if _looks_like_fixed_slots_sheet(data[0]) or lname in FIXED_SLOT_SHEET_NAMES:
            kind = "fixed_slots"
        elif lname in BLOCK_SHEET_NAMES or _looks_like_blocks_sheet(data[0]):
            kind = "blocks"
        else:
            kind = "blocks"
        sheets = [(kind, data)]
    else:
        labelled: List[Tuple[str, List[Dict]]] = []
        for name, data in sheets:
            lname = name.strip().lower()
            if lname in BLOCK_SHEET_NAMES:
                kind = "blocks"
            elif lname in CLASSROOM_SHEET_NAMES:
                kind = "classrooms"
            elif lname in ROOM_SHEET_NAMES:
                kind = "rooms"
            elif lname in FIXED_SLOT_SHEET_NAMES or _looks_like_fixed_slots_sheet(data[0]):
                kind = "fixed_slots"
            elif lname in CONSTRAINT_SHEET_NAMES:
                kind = "teacher_constraints"
            elif _looks_like_blocks_sheet(data[0]):
                kind = "blocks"
            else:
                kind = "skip"
            labelled.append((kind, data))
        sheets = labelled

    summary = {
        "parsed": 0, "errors": [], "classrooms_created": 0, "rooms_created": 0,
        "total_rows": 0, "imported": 0, "merged": 0, "skipped": 0,
        "upserted_teachers": 0, "upserted_classrooms": 0, "upserted_rooms": 0,
        "sheets": [],
    }
    snap_lookup = _schedule_snapshot_lookup(schedule)

    for kind, rows in sheets:
        sheet_summary = {
            "sheet": kind, "total_rows": len(rows),
            "imported": 0, "merged": 0, "upserted": 0, "skipped": 0,
            "errors": [],
        }
        summary["total_rows"] += len(rows)

        if kind == "skip":
            sheet_summary["skipped"] = len(rows)
            summary["skipped"] += len(rows)
            summary["sheets"].append(sheet_summary)
            continue
        if kind == "blocks":
            await _import_blocks_rows(db, school_id, schedule, rows, sheet_summary, snap_lookup)
            n_err_rows = len(sheet_summary["errors"])
            # P1 accounting: imported + merged + skipped + errors == total_rows
            accounted = sheet_summary["imported"] + sheet_summary["merged"] + sheet_summary["skipped"] + n_err_rows
            if accounted < sheet_summary["total_rows"]:
                sheet_summary["skipped"] += sheet_summary["total_rows"] - accounted
            summary["imported"] += sheet_summary["imported"]
            summary["merged"] += sheet_summary["merged"]
            summary["skipped"] += sheet_summary["skipped"]
            summary["upserted_teachers"] += sheet_summary.get("upserted_teachers", 0)
            summary["upserted_classrooms"] += sheet_summary.get("upserted_classrooms", 0)
            summary["upserted_rooms"] += sheet_summary.get("upserted_rooms", 0)
        elif kind == "classrooms":
            n = await _import_classrooms(db, schedule, rows, sheet_summary["errors"])
            sheet_summary["imported"] = n
            summary["classrooms_created"] += n
            summary["imported"] += n
            summary["skipped"] += len(rows) - n - len(sheet_summary["errors"])
        elif kind == "rooms":
            n = await _import_rooms(db, school_id, rows, sheet_summary["errors"])
            sheet_summary["imported"] = n
            summary["rooms_created"] += n
            summary["imported"] += n
            summary["skipped"] += len(rows) - n - len(sheet_summary["errors"])
        elif kind == "fixed_slots":
            await _import_fixed_slots(db, school_id, schedule, rows, sheet_summary, snap_lookup)
            accounted = sheet_summary["imported"] + len(sheet_summary["errors"])
            if accounted < sheet_summary["total_rows"]:
                sheet_summary["skipped"] += sheet_summary["total_rows"] - accounted
            summary["imported"] += sheet_summary["imported"]
            summary["skipped"] += sheet_summary["skipped"]
            summary["upserted_teachers"] += sheet_summary.get("upserted_teachers", 0)
            summary["upserted_classrooms"] += sheet_summary.get("upserted_classrooms", 0)
            summary["upserted_rooms"] += sheet_summary.get("upserted_rooms", 0)
        elif kind == "teacher_constraints":
            await _import_teacher_constraints(db, school_id, schedule, rows, sheet_summary)
            summary["imported"] += sheet_summary["imported"]
            summary["skipped"] += sheet_summary["skipped"]

        summary["errors"].extend(sheet_summary["errors"])
        summary["sheets"].append(sheet_summary)
        summary["parsed"] += sheet_summary["imported"]

    await db.commit()

    # Response blocks list — the blocks created for this schedule.
    blocks = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.schedule_id == schedule.id,
                TimetableLessonBlock.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    summary["blocks"] = [
        {
            "id": str(b.id),
            "school_id": str(b.school_id),
            "teacher_id": str(b.teacher_id),
            "secondary_teacher_id": str(b.secondary_teacher_id) if b.secondary_teacher_id else None,
            "class_teachers": b.class_teachers,
            "classroom_id": str(b.classroom_id),
            "subject_area": b.subject_area,
            "periods_per_week": b.periods_per_week,
            "is_double_period": bool(b.is_double_period),
            "fixed_day": b.fixed_day,
            "fixed_period": b.fixed_period,
            "fixed_slots": b.fixed_slots,
            "activity_group": b.activity_group,
            "lab_periods": b.lab_periods,
            "is_homeroom": bool(b.is_homeroom),
            "grade_group": b.grade_group,
            "room_id": str(b.room_id) if b.room_id else None,
            "is_outdoor_pe": bool(b.is_outdoor_pe),
            "is_heavy_subject": bool(b.is_heavy_subject),
            "schedule_id": str(b.schedule_id) if b.schedule_id else None,
            "is_active": bool(b.is_active),
        }
        for b in blocks
    ]
    return summary
