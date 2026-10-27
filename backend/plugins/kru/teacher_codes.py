"""Teacher-code generation/backfill shared by every ingestion path.

Excel imports (staff batch-save + timetable workbook import) create teachers
from files that often have no รหัสครู column at all — yet downstream flows
(co-teacher / คาบคู่ references, merge, reporting) work better when every
teacher carries a stable code. Rules:

* Code supplied by the file wins (validated, never silently renumbered).
* Missing codes are generated per school as ``T###`` — the next free suffix
  after the max existing ``T<digits>`` code. Generation only touches teachers
  whose code is empty, so re-imports never renumber existing codes.
* A code claimed by a *different* teacher inside the same school is a data
  error (ADR-0002 — never guess); callers turn that into a row-level error.
"""
from __future__ import annotations

import re
import uuid
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

# Circular-import guard — same pattern as plugins/kru/timetable/excel_parser.py.
import app.models  # noqa: F401
from plugins.kru.models import Teacher

CODE_PREFIX = "T"
CODE_PATTERN = re.compile(r"^T(\d+)$")
CODE_WIDTH = 3

# ── Thai/English name-title normalization ────────────────────────────────────
# School Excel files mix คำนำหน้าชื่อ (อ.สมชาย, นายสมชาย, ครูสมชาย, ว่าที่ ร.ต.
# สมชาย) with bare names (สมชาย). Identifier-conflict checks must compare names
# *after* stripping titles so a legit code isn't rejected just because the file
# carries a title. Prefix-token strip only — never a substring — so a name that
# legitimately starts with a token (e.g. nickname ครู) isn't mangled.
_NAME_TITLES = [
    "ว่าที่ ร.ต.อ.", "ว่าที่ ร.ต.ท.", "ว่าที่ ร.ต.ต.", "ว่าที่ ร.ต.",
    "ร.ต.อ.", "ร.ต.ท.", "ร.ต.ต.", "ร.ต.", "ร.ท.", "ร.อ.",
    "พ.ต.อ.", "พ.ต.ท.", "พ.ต.ต.", "พ.ท.", "พ.อ.",
    "อาจารย์", "ดร.", "ผศ.", "รศ.", "ศ.",
    "นางสาว", "นาย", "นาง", "เด็กชาย", "เด็กหญิง",
    "ด.ช.", "ด.ญ.", "ด.ต.", "ส.ต.", "ด.อ.",
    "ครู", "อ.",
    "mr.", "mrs.", "ms.", "miss", "prof.", "dr.", "ajarn", "mr", "mrs",
]


def strip_name_title(name) -> str:
    """Remove leading title tokens (prefix only, case-insensitive), strip."""
    s = re.sub(r"\s+", " ", str(name or "")).strip()
    if not s:
        return ""
    lowered = s.lower()
    for title in _NAME_TITLES:
        if lowered.startswith(title.lower()):
            rest = s[len(title):].lstrip(" .\u200b")
            if rest:
                return rest
    return s


def _norm_person_name(name) -> str:
    """Strip title + whitespace + case → comparable person-name key."""
    return re.sub(r"\s+", "", strip_name_title(name)).casefold()


def names_agree(file_name, stored_first, stored_last=None) -> bool:
    """True when a file-supplied name matches the stored teacher name.

    Compares the file token against the stored first name and the stored full
    name (first+last) after title stripping — so `อ.สมชาย` vs stored สมชาย/ใจดี
    agrees, while `Dono` vs สุรีรัตน์ correctly disagrees.
    """
    file_key = _norm_person_name(file_name)
    if not file_key:
        return True  # no name to disagree with — never blocks a match
    first_key = _norm_person_name(stored_first)
    full_key = _norm_person_name(stored_first) + _norm_person_name(stored_last)
    return file_key == first_key or file_key == full_key


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def normalize_code(value) -> Optional[str]:
    """Clean a file-supplied code: strip, truncate at the column width."""
    if value is None:
        return None
    code = str(value).strip()[:50]
    return code or None


async def next_teacher_code(db: AsyncSession, school_id) -> str:
    """Next free ``T###`` inside the school (max existing suffix + 1)."""
    sid = _u(school_id)
    result = await db.execute(
        select(Teacher.teacher_code).where(
            Teacher.school_id == sid,
            Teacher.is_active == True,  # noqa: E712
            Teacher.teacher_code.isnot(None),
        )
    )
    max_n = 0
    for (code,) in result:
        if not code:
            continue
        m = CODE_PATTERN.fullmatch(code.strip())
        if m:
            max_n = max(max_n, int(m.group(1)))
    return f"{CODE_PREFIX}{max_n + 1:0{CODE_WIDTH}d}"


async def assert_code_free(
    db: AsyncSession,
    school_id,
    code: str,
    exclude_teacher_id=None,
) -> Optional[Teacher]:
    """Return the other teacher already claiming ``code`` in this school.

    ``None`` means the code is free to use. Caller decides how to surface the
    conflict (per-row error — deterministic, never a silent overwrite).
    """
    sid = _u(school_id)
    lookup = (code or "").strip().lower()
    if not lookup:
        return None
    result = await db.execute(
        select(Teacher).where(
            Teacher.school_id == sid,
            Teacher.is_active == True,  # noqa: E712
            or_(
                func.lower(Teacher.teacher_code) == lookup,
                func.lower(Teacher.employee_id) == lookup,
            ),
        )
    )
    for t in result.scalars():
        if exclude_teacher_id and str(t.id) == str(exclude_teacher_id):
            continue
        return t
    return None


async def ensure_teacher_code(
    db: AsyncSession, teacher: Teacher, school_id=None
) -> str:
    """Guarantee ``teacher`` carries a code — generates ``T###`` when empty.

    Idempotent: an existing code (from the file or a previous import) is kept
    verbatim, so re-imports never renumber teachers.
    """
    existing = normalize_code(teacher.teacher_code)
    if existing:
        return existing
    code = await next_teacher_code(db, school_id or teacher.school_id)
    teacher.teacher_code = code
    return code
