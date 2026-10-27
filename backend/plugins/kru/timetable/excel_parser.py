"""
Excel/CSV lesson-block importer (timetable.md §3 — excel_parser port).

Reads a spreadsheet of lesson blocks and resolves teacher/classroom names to
database ids within one school. Deterministic matching (ADR-0002):

* teacher  — teacher_code / employee_id / email / exact full name ("First Last")
             → unique first_name fallback (real Course_Mapping files use first
             names only, e.g. "สุรีรัตน์" / "Dono"); when a first name is shared
             by several teachers the row is reported as ambiguous — never a guess.
* classroom — exact `name` within the school

Thai header aliases cover the school's real workbook
(``ลงตารางสอน2 15.10.69.xlsx`` → Course_Mapping) and the POC Fixed_Slots sheet
(``คาบ.xlsx``). Header matching lowercases, strips spaces/underscores and drops
parenthetical suffixes (``คาบคู่ (ใช่/ไม่ใช่)`` → ``คาบคู่``).

Duplicate rows are merged POC-style (same subject + teacher + classroom +
room + double flag → periods summed) and reported in ``merged_rows`` so the
import summary always satisfies::

    แถวทั้งหมด = นำเข้าสำเร็จ + รวมแถวซ้ำ + ข้อผิดพลาด   (zero silent drops)

Returns a :class:`BlockParseResult` with per-row Thai errors (never guesses —
the UI shows the report and lets the user fix rows, then re-imports).
"""
from __future__ import annotations

import csv
import io
import re
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

# Circular-import guard: app/models/__init__ imports plugins.kru.models, so
# plugins.kru.models must be loaded AFTER the app.models package is in
# sys.modules (pre-existing codebase-wide pattern — see app/main.py import
# order). Preload it here so this module also works on a cold import.
import app.models  # noqa: F401
from plugins.kru.models import Classroom, Room, Teacher
from plugins.kru.teacher_codes import (
    assert_code_free,
    ensure_teacher_code,
    names_agree,
    normalize_code,
)

# Accepted header aliases (lowercased, stripped, parenthetical text removed).
# NOTE: one raw header may legitimately feed several canonical keys (file B's
# `คาบ` column = both the multi-period list and a period count source), so a
# header can map to more than one canonical key.
COL_ALIASES = {
    "classroom": [
        "classroom", "ห้อง", "ชั้น", "room", "ห้องเรียน",
        "ช่วงชั้น/ห้อง", "ชั้น/ห้อง", "class", "ห้องที่สอน",
    ],
    "subject_area": [
        "subject_area", "subject", "วิชา", "subjectarea", "ชื่อวิชา",
        "ชื่อกิจกรรม", "กิจกรรม", "activity",
    ],
    "teacher": ["teacher", "teacher_id", "ครู", "ชื่อครู", "ชื่อ-นามสกุล", "name"],
    "teacher_code": ["teacher_code", "teachercode", "รหัสครู", "รหัส", "code"],
    "teacher_email": ["teacher_email", "email", "อีเมล", "e-mail", "e_mail"],
    "periods_per_week": [
        "periods_per_week", "periods", "คาบ/สัปดาห์", "คาบต่อสัปดาห์",
        "คาบ", "จำนวนคาบ", "จำนวนคาบ/สัปดาห์",
    ],
    "is_double_period": [
        "is_double_period", "double", "คาบคู่", "double_period",
        "คาบคู่(ใช่/ไม่ใช่)",
    ],
    "fixed_day": ["fixed_day", "วัน", "day"],
    "fixed_period": ["fixed_period", "คาบที่", "period_no", "period"],
    # Multi-period fixed lists (file B: "คาบ" = "6,7" / "5,6,7"). Same raw
    # header also feeds periods_per_week — the fixed-slot importer reads this
    # key for the slot list.
    "fixed_periods": ["fixed_periods", "คาบ", "period_list", "คาบตรึง"],
    "is_homeroom": ["is_homeroom", "homeroom", "โฮมรูม", "ประจำชั้น"],
    "grade_group": ["grade_group", "ช่วงชั้น", "gradegroup", "band"],
    "secondary_teacher": [
        "secondary_teacher", "ครูคู่", "co_teacher", "secondary",
        "ครูผู้สอนร่วม", "ครูร่วมสอน", "coteacher",
    ],
    "class_teachers": [
        "class_teachers", "ครูทั้งหมด", "teachers", "classteachers",
        "ครูผู้สอน", "ครูผู้ดูแล", "ครูดูแล",
    ],
    "academic_year": ["academic_year", "ปีการศึกษา", "year"],
    "semester": ["semester", "ภาคเรียน", "term"],
    "room": [
        "room", "ห้องเรียนพิเศษ", "ห้องพิเศษ", "facility", "lab",
        "computerroom", "ห้องปฏิบัติการ", "ห้องแล็บ", "ห้องlab",
    ],
    "lab_periods": ["lab_periods", "คาบแล็บ", "labperiods", "คาบปฏิบัติการ"],
    "is_outdoor_pe": ["is_outdoor_pe", "พละกลางแจ้ง", "outdoor", "outdoorpe"],
    "is_heavy_subject": ["is_heavy_subject", "วิชาหนัก", "heavy", "heavysubject"],
    # Fixed-slot pin flag (file B: `ตรึงคาบ` = True).
    "pinned": ["pinned", "ตรึงคาบ", "fixed", "lock", "ล็อกคาบ"],
}

# Short + full Thai weekday names → solver day number (1 = จันทร์ … 7 = อาทิตย์).
THAI_DAY_ALIASES = {
    "จันทร์": 1, "จ.": 1, "จ": 1, "mon": 1, "monday": 1,
    "อังคาร": 2, "อ.": 2, "อ": 2, "tue": 2, "tuesday": 2,
    "พุธ": 3, "พ.": 3, "พ": 3, "wed": 3, "wednesday": 3,
    "พฤหัส": 4, "พฤหัสบดี": 4, "พฤ.": 4, "พฤ": 4, "thu": 4, "thursday": 4,
    "ศุกร์": 5, "ศ.": 5, "ศ": 5, "fri": 5, "friday": 5,
    "เสาร์": 6, "ส.": 6, "ส": 6, "sat": 6, "saturday": 6,
    "อาทิตย์": 7, "อา.": 7, "อา": 7, "sun": 7, "sunday": 7,
}


@dataclass
class ParsedBlock:
    row: int
    classroom_id: str
    teacher_id: str
    subject_area: str
    periods_per_week: int
    is_double_period: bool = False
    fixed_day: Optional[int] = None
    fixed_period: Optional[int] = None
    # Multi-slot pins (e.g. [{day: 5, period: 6}, {day: 5, period: 7}]).
    fixed_slots: List[dict] = field(default_factory=list)
    is_homeroom: bool = False
    grade_group: Optional[str] = None
    secondary_teacher_id: Optional[str] = None
    class_teacher_ids: List[str] = field(default_factory=list)
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    room_id: Optional[str] = None
    lab_periods: int = 0
    is_outdoor_pe: bool = False
    is_heavy_subject: bool = False


@dataclass
class TeacherMatch:
    """Result of a deterministic teacher lookup."""
    teacher_id: Optional[str]
    status: str               # "ok" | "not_found" | "ambiguous"
    candidates: List[str] = field(default_factory=list)  # full names on ambiguity


@dataclass
class BlockParseResult:
    blocks: List[ParsedBlock] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    # Placeholder identifiers ignored (code/email matched a different-named
    # teacher → identifier skipped, teacher matched by name). Not failures —
    # the row still imports; surfaced so the user can fix the file later.
    warnings: List[str] = field(default_factory=list)
    # Rows merged into another block (dedupe) — kept so the import summary can
    # account for every input row (zero silent drops).
    merged_rows: List[int] = field(default_factory=list)
    total_rows: int = 0


def _parse_bool(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "ใช่", "คู่", "x", "ตรึง"}


def _parse_int(value) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None


def _parse_int_list(value) -> List[int]:
    """Parse a multi-period cell ("6,7" / "5,6,7" / 6) → [6, 7] / [5, 6, 7]."""
    if value is None:
        return []
    if isinstance(value, (int, float)):
        return [int(value)]
    out: List[int] = []
    for tok in re.split(r"[,;\s]+", str(value).strip()):
        if not tok:
            continue
        m = re.fullmatch(r"\d+", tok)
        if not m:
            return []  # a non-numeric token invalidates the whole list
        out.append(int(tok))
    return out


def _parse_day(value) -> Optional[int]:
    """Day cell → 1..7. Accepts numbers, short/full Thai names, English."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if 1 <= n <= 7 else None
    raw = str(value).strip()
    n = _parse_int(raw)
    if n is not None and str(n) == raw:
        return n if 1 <= n <= 7 else None
    key = raw.lower().replace(" ", "")
    return THAI_DAY_ALIASES.get(key) or THAI_DAY_ALIASES.get(key + ".")


def _split_names(value) -> List[str]:
    """Split a comma-separated teacher list cell into trimmed names."""
    if value is None:
        return []
    return [p.strip() for p in re.split(r"[,;]", str(value)) if p.strip()]


def _read_rows(filename: str, content: bytes) -> List[Dict]:
    if filename.lower().endswith((".xlsx", ".xls")):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h).strip() if h is not None else "" for h in rows[0]]
        return [dict(zip(headers, row)) for row in rows[1:] if any(v is not None for v in row)]
    # CSV (accepts utf-8-sig + cp874/utf-8 fallbacks)
    raw = content
    for enc in ("utf-8-sig", "utf-8", "cp874", "tis-620"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    return [row for row in reader if any((v or "").strip() for v in row.values())]


def _canonical_key(raw_header: str) -> str:
    """Normalize a header cell: lowercase, drop spaces/underscores and any
    parenthetical suffix (``คาบคู่ (ใช่/ไม่ใช่)`` → ``คาบคู่``)."""
    k = str(raw_header or "").strip().lower()
    k = re.sub(r"[（(].*?[)）]", "", k)          # strip parenthetical text
    k = k.replace(" ", "").replace("_", "")
    return k


def _normalize_headers(row: Dict) -> Dict[str, str]:
    """Map aliases → canonical keys. One raw header may feed several canonical
    keys (e.g. `คาบ` → both periods_per_week and fixed_periods)."""
    out: Dict[str, str] = {}
    canonical: Dict[str, List[str]] = {}
    for key, aliases in COL_ALIASES.items():
        for a in aliases:
            canonical.setdefault(_canonical_key(a), []).append(key)
    for raw_key, value in row.items():
        for key in canonical.get(_canonical_key(raw_key), []):
            out.setdefault(key, value)
    return out


def _looks_like_blocks_sheet(row: Dict) -> bool:
    """Header signature check — does this sheet carry block rows?"""
    norm = _normalize_headers(row)
    return "classroom" in norm and "subject_area" in norm


def _looks_like_fixed_slots_sheet(row: Dict) -> bool:
    """Header signature for the POC Fixed_Slots / คาบ.xlsx layout — detected
    from headers, not the sheet name (the real file is `Sheet1`).

    Requires activity + class-span + a day column + at least one
    activity-specific column (pinned flag / supervisor list / period list).
    A plain blocks sheet never carries `วัน`, so Course_Mapping stays a
    blocks sheet."""
    norm = _normalize_headers(row)
    has_activity = "subject_area" in norm
    has_span = "classroom" in norm or "grade_group" in norm
    has_day = "fixed_day" in norm
    has_activity_cols = (
        "pinned" in norm or "class_teachers" in norm or "fixed_periods" in norm
    )
    return has_activity and has_span and has_day and has_activity_cols


async def _match_teacher(db: AsyncSession, school_id, name: str) -> TeacherMatch:
    """Deterministic teacher lookup (never guesses).

    Match order: uuid pass-through → email / teacher_code / employee_id /
    exact full name → unique first_name. When several teachers share the first
    name the result is ``ambiguous`` with the candidate list — the caller turns
    that into a row-level Thai error.
    """
    name = (name or "").strip()
    if not name:
        return TeacherMatch(None, "not_found")
    if re.fullmatch(r"[0-9a-fA-F-]{32,36}", name):
        return TeacherMatch(str(name), "ok")
    lookup = name.lower()
    result = await db.execute(
        select(Teacher).where(
            Teacher.school_id == school_id,
            Teacher.is_active == True,  # noqa: E712
        )
    )
    teachers = list(result.scalars())
    for teacher in teachers:
        if teacher.email and teacher.email.lower() == lookup:
            return TeacherMatch(str(teacher.id), "ok")
        if teacher.teacher_code and teacher.teacher_code.strip().lower() == lookup:
            return TeacherMatch(str(teacher.id), "ok")
        if teacher.employee_id and teacher.employee_id.strip().lower() == lookup:
            return TeacherMatch(str(teacher.id), "ok")
        if teacher.full_name and teacher.full_name.strip().lower() == lookup:
            return TeacherMatch(str(teacher.id), "ok")
    # First-name fallback — real Course_Mapping files use first names only.
    hits = [
        t for t in teachers
        if (t.first_name or "").strip().lower() == lookup
    ]
    if len(hits) == 1:
        return TeacherMatch(str(hits[0].id), "ok")
    if len(hits) > 1:
        return TeacherMatch(
            None, "ambiguous",
            candidates=[t.full_name or t.first_name for t in hits],
        )
    return TeacherMatch(None, "not_found")


async def _resolve_teacher(db: AsyncSession, school_id, name: str) -> Optional[str]:
    """Backward-compatible wrapper → uuid string or None (ambiguity hidden)."""
    m = await _match_teacher(db, school_id, name)
    return m.teacher_id


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _email_taken(db: AsyncSession, email: str) -> bool:
    """Teacher.email is globally unique — check before using a file value."""
    if not email:
        return False
    result = await db.execute(
        select(Teacher.id).where(func.lower(Teacher.email) == email.strip().lower())
    )
    return result.scalar_one_or_none() is not None


async def _resolve_or_create_teacher(
    db: AsyncSession,
    school_id,
    name: str,
    code: Optional[str] = None,
    email: Optional[str] = None,
    warnings_out: Optional[List[str]] = None,
) -> Tuple[Optional[Teacher], Optional[str], bool]:
    """Real-file upsert: match by teacher_code → name, create when missing.

    Returns ``(teacher, error, created)`` — ambiguity stays an error (never
    guessed). A file-supplied code is stored verbatim; missing codes get a
    generated ``T###`` so every imported teacher is reference-able by code
    (ครูร่วมสอน / คาบคู่). Codes already on the teacher are never overwritten.

    Placeholder guard: when a code/email is claimed by a teacher whose name
    disagrees (beyond คำนำหน้า — `names_agree` strips titles) the identifier
    is treated as unreliable: the match is skipped, the row falls back to the
    name match, and a warning is appended to ``warnings_out`` — duplicated
    placeholder codes (K001 for everyone) can never collapse teachers.
    """
    code = normalize_code(code)
    email = (email or "").strip() or None
    use_code = code
    use_email = email
    if code:
        owner = await assert_code_free(db, school_id, code)
        if owner is not None:
            if names_agree(name, owner.first_name, owner.last_name):
                return owner, None, False
            use_code = None
            if warnings_out is not None:
                warnings_out.append(
                    f"รหัสครู '{code}' เป็นของครู "
                    f"'{owner.first_name} {owner.last_name or ''}' "
                    f"แต่แถวนี้คือ '{name}' — ข้ามรหัสนี้แล้วจับคู่ตามชื่อ"
                )
    match = await _match_teacher(db, school_id, name)
    if match.status == "ok":
        teacher = await db.get(Teacher, _u(match.teacher_id))
        if teacher is not None:
            if use_code and not teacher.teacher_code:
                teacher.teacher_code = use_code
            else:
                await ensure_teacher_code(db, teacher, school_id)
            return teacher, None, False
    if match.status == "ambiguous":
        return None, _teacher_error(name, match), False
    if use_email and await _email_taken(db, use_email):
        use_email = None
    teacher = Teacher(
        school_id=_u(school_id),
        first_name=(name or "").strip()[:100],
        last_name="",
        email=use_email or f"imported.{uuid.uuid4().hex[:12]}@pending.local",
        teacher_code=use_code,
    )
    db.add(teacher)
    await db.flush()
    await ensure_teacher_code(db, teacher, school_id)
    return teacher, None, True


def _teacher_error(ref: str, match: TeacherMatch) -> str:
    """Thai row-level teacher error text (P1 — zero silent drops)."""
    if match.status == "ambiguous":
        names = " / ".join(match.candidates[:5])
        return (
            f"ชื่อครู '{ref}' มีซ้ำกันหลายคนในระบบ ({names}) "
            f"กรุณาระบุให้ชัดเจน"
        )
    return f"ไม่พบครู '{ref}' ในระบบ"


async def _resolve_classroom(db: AsyncSession, school_id, name: str) -> Optional[str]:
    name = (name or "").strip()
    if not name:
        return None
    result = await db.execute(
        select(Classroom).where(
            Classroom.school_id == school_id,
            Classroom.is_active == True,  # noqa: E712
        )
    )
    for classroom in result.scalars():
        if classroom.name and classroom.name.strip().lower() == name.lower():
            return str(classroom.id)
    return None


async def _resolve_room(db: AsyncSession, school_id, name: str) -> Optional[str]:
    """Resolve a room by exact name within the school (uuid pass-through)."""
    name = (name or "").strip()
    if not name:
        return None
    if re.fullmatch(r"[0-9a-fA-F-]{32,36}", name):
        return str(name)
    result = await db.execute(
        select(Room).where(
            Room.school_id == school_id,
            Room.is_active == True,  # noqa: E712
        )
    )
    for room in result.scalars():
        if room.name and room.name.strip().lower() == name.lower():
            return str(room.id)
    return None


def _dedupe_blocks(blocks: List[ParsedBlock]) -> Tuple[List[ParsedBlock], List[int]]:
    """POC-style merge: same (subject, teacher, co-teacher, classroom, room,
    double flag) rows collapse into one block with summed periods.

    Returns (kept blocks, merged row numbers) — the merge list feeds the
    import summary so no input row disappears silently.
    """
    seen: Dict[tuple, ParsedBlock] = {}
    merged_rows: List[int] = []
    out: List[ParsedBlock] = []
    for b in blocks:
        key = (
            b.classroom_id, b.teacher_id, b.secondary_teacher_id,
            b.subject_area.strip().lower(), b.room_id, b.is_double_period,
        )
        prev = seen.get(key)
        if prev is None:
            seen[key] = b
            out.append(b)
            continue
        prev.periods_per_week += b.periods_per_week
        if b.fixed_slots:
            merged = {(s["day"], s["period"]) for s in prev.fixed_slots}
            for s in b.fixed_slots:
                if (s["day"], s["period"]) not in merged:
                    prev.fixed_slots.append(s)
                    merged.add((s["day"], s["period"]))
        merged_rows.append(b.row)
    return out, merged_rows


async def parse_blocks_file(
    db: AsyncSession,
    school_id,
    filename: str,
    content: bytes,
    default_year: Optional[str] = None,
    default_semester: Optional[str] = None,
) -> BlockParseResult:
    """Parse + resolve a block spreadsheet. Errors are per-row and never fatal
    to the whole file (the UI shows them)."""
    result = BlockParseResult()
    try:
        rows = _read_rows(filename, content)
    except Exception:
        result.errors.append(f"อ่านไฟล์ '{filename}' ไม่สำเร็จ — ตรวจสอบว่าเป็น .xlsx/.csv ที่เปิดได้")
        return result
    if not rows:
        result.errors.append("ไฟล์ว่างหรือไม่มีแถวข้อมูล")
        return result
    result.total_rows = len(rows)

    for idx, raw_row in enumerate(rows, start=2):
        row = _normalize_headers(raw_row)
        errors = []

        classroom_name = str(row.get("classroom") or "").strip()
        subject = str(row.get("subject_area") or "").strip()
        teacher_ref = str(row.get("teacher") or "").strip()
        teacher_code = normalize_code(row.get("teacher_code"))
        teacher_email = str(row.get("teacher_email") or "").strip() or None
        periods = _parse_int(row.get("periods_per_week"))

        if not classroom_name:
            errors.append(f"แถว {idx}: ไม่มีคอลัมน์ห้องเรียน")
        if not subject:
            errors.append(f"แถว {idx}: ไม่มีชื่อวิชา/กิจกรรม")
        if not teacher_ref and not teacher_code:
            errors.append(f"แถว {idx}: ไม่มีชื่อครู")
        if periods is None or periods < 1:
            errors.append(f"แถว {idx}: จำนวนคาบ/สัปดาห์ไม่ถูกต้อง")

        classroom_id = await _resolve_classroom(db, school_id, classroom_name) if classroom_name else None
        teacher_id = None
        row_warnings: List[str] = []
        if teacher_ref or teacher_code:
            t_obj, terr, _tc = await _resolve_or_create_teacher(
                db, school_id, teacher_ref, teacher_code, teacher_email,
                warnings_out=row_warnings,
            )
            if t_obj is not None:
                teacher_id = str(t_obj.id)
            else:
                errors.append(f"แถว {idx}: {terr}")
        if classroom_name and not classroom_id:
            errors.append(f"แถว {idx}: ไม่พบห้องเรียน '{classroom_name}' ในระบบ")

        secondary_id = None
        if row.get("secondary_teacher"):
            ref = str(row["secondary_teacher"]).strip()
            s_obj, serr, _sc = await _resolve_or_create_teacher(db, school_id, ref)
            if s_obj is not None:
                secondary_id = str(s_obj.id)
            else:
                errors.append(f"แถว {idx}: {serr}")

        room_id = None
        if row.get("room"):
            room_id = await _resolve_room(db, school_id, str(row["room"]))
            if not room_id:
                errors.append(f"แถว {idx}: ไม่พบห้องพิเศษ '{row['room']}' ในระบบ")

        class_teacher_ids: List[str] = []
        if row.get("class_teachers"):
            for ref in _split_names(row["class_teachers"]):
                c_obj, cerr, _cc = await _resolve_or_create_teacher(db, school_id, ref)
                if c_obj is not None:
                    if str(c_obj.id) not in class_teacher_ids:
                        class_teacher_ids.append(str(c_obj.id))
                else:
                    errors.append(f"แถว {idx}: {cerr}")

        result.warnings.extend(f"แถว {idx}: {w}" for w in row_warnings)
        if errors:
            result.errors.extend(errors)
            continue

        # Subject catalog link (advisory — never fails an import): auto-create
        # the วิชา in ทะเบียนวิชาเรียน + add the teacher to its ครูประจำวิชา pool.
        try:
            from plugins.kru.subjects.service import (
                catalog_grade_from_classroom_name,
                get_or_create_subject,
            )
            room_grade = None
            if classroom_id:
                cls = await db.get(Classroom, _u(classroom_id))
                room_grade = catalog_grade_from_classroom_name(
                    getattr(cls, "name", None)
                )
            wlen = len(row_warnings)
            await get_or_create_subject(
                db, school_id, subject, grade_level=room_grade,
                auto_link_teacher_id=teacher_id,
                warnings_out=row_warnings,
            )
            result.warnings.extend(f"แถว {idx}: {w}" for w in row_warnings[wlen:])
        except Exception:
            pass

        result.blocks.append(ParsedBlock(
            row=idx,
            classroom_id=classroom_id,
            teacher_id=teacher_id,
            subject_area=subject,
            periods_per_week=periods,
            is_double_period=_parse_bool(row.get("is_double_period")),
            fixed_day=_parse_day(row.get("fixed_day")),
            fixed_period=_parse_int(row.get("fixed_period")),
            is_homeroom=_parse_bool(row.get("is_homeroom")),
            grade_group=str(row["grade_group"]).strip() or None if row.get("grade_group") else None,
            secondary_teacher_id=secondary_id,
            class_teacher_ids=class_teacher_ids,
            academic_year=str(row["academic_year"]).strip() or default_year if row.get("academic_year") else default_year,
            semester=str(row["semester"]).strip() or default_semester if row.get("semester") else default_semester,
            room_id=room_id,
            lab_periods=_parse_int(row.get("lab_periods")) or 0,
            is_outdoor_pe=_parse_bool(row.get("is_outdoor_pe")),
            is_heavy_subject=_parse_bool(row.get("is_heavy_subject")),
        ))

    # POC-style duplicate merge — every merged row is reported (P1).
    result.blocks, result.merged_rows = _dedupe_blocks(result.blocks)
    return result
