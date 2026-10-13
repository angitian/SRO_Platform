"""
Excel/CSV lesson-block importer (timetable.md §3 — excel_parser port).

Reads a spreadsheet of lesson blocks and resolves teacher/classroom names to
database ids within one school. Deterministic matching (ADR-0002):

* teacher  — teacher_code / employee_id / email / exact full name ("First Last")
* classroom — exact `name` within the school

Returns a :class:`BlockParseResult` with per-row errors (never guesses — the
UI shows the report and lets the user fix rows, then re-imports).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Circular-import guard: app/models/__init__ imports plugins.kru.models, so
# plugins.kru.models must be loaded AFTER the app.models package is in
# sys.modules (pre-existing codebase-wide pattern — see app/main.py import
# order). Preload it here so this module also works on a cold import.
import app.models  # noqa: F401
from plugins.kru.models import Classroom, Teacher

# Accepted header aliases (lowercased, stripped).
COL_ALIASES = {
    "classroom": ["classroom", "ห้อง", "ชั้น", "room"],
    "subject_area": ["subject_area", "subject", "วิชา", "subjectarea"],
    "teacher": ["teacher", "teacher_id", "ครู", "ชื่อครู"],
    "periods_per_week": ["periods_per_week", "periods", "คาบ/สัปดาห์", "คาบต่อสัปดาห์", "คาบ"],
    "is_double_period": ["is_double_period", "double", "คาบคู่", "double_period"],
    "fixed_day": ["fixed_day", "วัน", "day"],
    "fixed_period": ["fixed_period", "คาบที่", "period_no", "period"],
    "is_homeroom": ["is_homeroom", "homeroom", "โฮมรูม", "ประจำชั้น"],
    "grade_group": ["grade_group", "ช่วงชั้น", "gradegroup", "band"],
    "secondary_teacher": ["secondary_teacher", "ครูคู่", "co_teacher", "secondary"],
    "class_teachers": ["class_teachers", "ครูทั้งหมด", "teachers", "classteachers"],
    "academic_year": ["academic_year", "ปีการศึกษา", "year"],
    "semester": ["semester", "ภาคเรียน", "term"],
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
    is_homeroom: bool = False
    grade_group: Optional[str] = None
    secondary_teacher_id: Optional[str] = None
    class_teacher_ids: List[str] = field(default_factory=list)
    academic_year: Optional[str] = None
    semester: Optional[str] = None


@dataclass
class BlockParseResult:
    blocks: List[ParsedBlock] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _parse_bool(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "ใช่", "คู่", "x"}


def _parse_int(value) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None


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


def _normalize_headers(row: Dict) -> Dict[str, str]:
    """Map aliases → canonical keys (lowercased, spaces stripped)."""
    out: Dict[str, str] = {}
    canonical = {}
    for key, aliases in COL_ALIASES.items():
        for a in aliases:
            canonical[a.lower().replace(" ", "").replace("_", "")] = key
    for raw_key, value in row.items():
        k = str(raw_key or "").strip().lower().replace(" ", "").replace("_", "")
        if k in canonical:
            out[canonical[k]] = value
    return out


async def _resolve_teacher(db: AsyncSession, school_id, name: str) -> Optional[str]:
    """Resolve one teacher reference within the school (uuid string or None)."""
    name = (name or "").strip()
    if not name:
        return None
    # Direct uuid pass-through.
    if re.fullmatch(r"[0-9a-fA-F-]{32,36}", name):
        return str(name)
    lookup = name.lower()
    result = await db.execute(
        select(Teacher).where(
            Teacher.school_id == school_id,
            Teacher.is_active == True,  # noqa: E712
        )
    )
    for teacher in result.scalars():
        if teacher.email and teacher.email.lower() == lookup:
            return str(teacher.id)
        if teacher.teacher_code and teacher.teacher_code.strip().lower() == lookup:
            return str(teacher.id)
        if teacher.employee_id and teacher.employee_id.strip().lower() == lookup:
            return str(teacher.id)
        if teacher.full_name and teacher.full_name.strip().lower() == lookup:
            return str(teacher.id)
    return None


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
    rows = _read_rows(filename, content)
    if not rows:
        result.errors.append("File is empty or has no data rows.")
        return result

    for idx, raw_row in enumerate(rows, start=2):
        row = _normalize_headers(raw_row)
        errors = []

        classroom_name = str(row.get("classroom") or "").strip()
        subject = str(row.get("subject_area") or "").strip()
        teacher_ref = str(row.get("teacher") or "").strip()
        periods = _parse_int(row.get("periods_per_week"))

        if not classroom_name:
            errors.append(f"row {idx}: missing 'classroom'")
        if not subject:
            errors.append(f"row {idx}: missing 'subject_area'")
        if not teacher_ref:
            errors.append(f"row {idx}: missing 'teacher'")
        if periods is None or periods < 1:
            errors.append(f"row {idx}: missing/invalid 'periods_per_week'")

        classroom_id = await _resolve_classroom(db, school_id, classroom_name) if classroom_name else None
        teacher_id = await _resolve_teacher(db, school_id, teacher_ref) if teacher_ref else None
        if classroom_name and not classroom_id:
            errors.append(f"row {idx}: classroom '{classroom_name}' not found in school")
        if teacher_ref and not teacher_id:
            errors.append(f"row {idx}: teacher '{teacher_ref}' not found in school")

        secondary_id = None
        if row.get("secondary_teacher"):
            secondary_id = await _resolve_teacher(db, school_id, str(row["secondary_teacher"]))
            if not secondary_id:
                errors.append(f"row {idx}: secondary teacher '{row['secondary_teacher']}' not found")

        class_teacher_ids: List[str] = []
        if row.get("class_teachers"):
            for ref in str(row["class_teachers"]).split(","):
                ref = ref.strip()
                if not ref:
                    continue
                tid = await _resolve_teacher(db, school_id, ref)
                if tid:
                    class_teacher_ids.append(tid)
                else:
                    errors.append(f"row {idx}: class teacher '{ref}' not found")

        if errors:
            result.errors.extend(errors)
            continue

        result.blocks.append(ParsedBlock(
            row=idx,
            classroom_id=classroom_id,
            teacher_id=teacher_id,
            subject_area=subject,
            periods_per_week=periods,
            is_double_period=_parse_bool(row.get("is_double_period")),
            fixed_day=_parse_int(row.get("fixed_day")),
            fixed_period=_parse_int(row.get("fixed_period")),
            is_homeroom=_parse_bool(row.get("is_homeroom")),
            grade_group=str(row["grade_group"]).strip() or None if row.get("grade_group") else None,
            secondary_teacher_id=secondary_id,
            class_teacher_ids=class_teacher_ids,
            academic_year=str(row["academic_year"]).strip() or default_year if row.get("academic_year") else default_year,
            semester=str(row["semester"]).strip() or default_semester if row.get("semester") else default_semester,
        ))
    return result
