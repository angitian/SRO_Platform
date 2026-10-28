"""Subject catalog service — lookup, get-or-create, code generation, CRUD.

Matching is deterministic (never guesses — ADR-0002):

* ``get_or_create_subject`` resolves a (name, code, grade) triple against the
  catalog by exact rules: name+code → name+grade → name only → create.
* ``generate_subject_code`` allocates sequential ``SUBJ-###`` per school,
  continuing after the max existing suffix across the catalog AND
  ``teacher_subject_assignments.subject_code`` — collision-proof, no
  ministry-number guessing.
* ``auto_link_teacher`` grows the ครูประจำวิชา pool idempotently whenever a
  workload save assigns the subject to a teacher.
"""
from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401 — shared Base registry (circular-import guard)
from plugins.kru.models import AcademicContext, Teacher
from plugins.kru.staff.models import TeacherSubjectAssignment, TeacherTermAssignment

from .models import SchoolSubject, SchoolSubjectTeacher

GENERATED_CODE_PREFIX = "SUBJ"
_GENERATED_CODE_RE = re.compile(r"^SUBJ-(\d+)$")
GENERATED_CODE_WIDTH = 3


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def normalize_subject_name(value) -> Optional[str]:
    """Clean a subject name: collapse whitespace, truncate at column width."""
    s = re.sub(r"\s+", " ", str(value or "")).strip()
    return s[:200] or None


def normalize_subject_code(value) -> Optional[str]:
    """Clean a subject code: strip, truncate at the column width."""
    code = str(value or "").strip()[:50]
    return code or None


# ── grade normalisation ─────────────────────────────────────────────────────
# The catalog keeps grades on ONE scale: ป.1-6 = 1-6, ม.1-6 = 7-12, อ.1-3 =
# 13-15. Kindergarten gets +12 so it can never collide with ป.1-3 (the legacy
# classrooms/academic_contexts columns mix conventions — อ. and ป. both store
# 1-3 — so callers must normalise through these helpers, never pass raw ints).
KINDERGARTEN_GRADE_OFFSET = 12

_CLASSROOM_GRADE_RE = re.compile(r"^(ป|ม|อ)\s*\.?\s*(\d+)")


def catalog_grade_from_classroom_name(name: Optional[str]) -> Optional[int]:
    """Grade on the CATALOG scale derived from a Thai classroom token.

    ``ป.4/1`` → 4 · ``ม.1/3`` → 7 · ``อ.2/1`` → 14. The classroom NAME is
    authoritative — the stored ``classrooms.grade_level`` int is ambiguous
    (legacy picker scale stores ป.=4-9, ม.=10-15 while import paths store
    ป.=1-6, ม.=7-12).
    """
    m = _CLASSROOM_GRADE_RE.match((name or "").strip())
    if not m:
        return None
    prefix, num = m.group(1), int(m.group(2))
    if prefix == "อ":
        return KINDERGARTEN_GRADE_OFFSET + num
    if prefix == "ม":
        return 6 + num
    return num


def normalize_catalog_grade(
    grade_level: Optional[int], academic_level: Optional[str] = None
) -> Optional[int]:
    """Normalise an academic-context grade onto the catalog scale.

    ``academic_contexts.grade_level`` stores อ./ป. as 1-3/1-6 — only the
    ``academic_level`` field tells them apart, so kindergarten rows get the
    +12 offset while primary/secondary pass through unchanged.
    """
    if grade_level is None:
        return None
    level = str(academic_level or "").lower()
    if "kindergarten" in level or "อนุบาล" in level:
        return KINDERGARTEN_GRADE_OFFSET + int(grade_level)
    return int(grade_level)


# ── code generation ──────────────────────────────────────────────────────────

async def generate_subject_code(db: AsyncSession, school_id) -> str:
    """Next free ``SUBJ-###`` inside the school (max existing suffix + 1).

    Scans both the catalog and the free-text ``subject_code`` columns used by
    term assignments so a generated code can never collide with a code already
    in use — placeholders like a repeated ``ค21101`` never silently merge
    subjects again.
    """
    sid = _u(school_id)
    max_n = 0

    def _track(code) -> None:
        nonlocal max_n
        m = _GENERATED_CODE_RE.fullmatch((code or "").strip())
        if m:
            max_n = max(max_n, int(m.group(1)))

    result = await db.execute(
        select(SchoolSubject.subject_code).where(
            SchoolSubject.school_id == sid,
            SchoolSubject.subject_code.isnot(None),
        )
    )
    for (code,) in result:
        _track(code)

    result = await db.execute(
        select(TeacherSubjectAssignment.subject_code)
        .join(
            TeacherTermAssignment,
            TeacherSubjectAssignment.term_assignment_id == TeacherTermAssignment.id,
        )
        .where(
            TeacherTermAssignment.school_id == sid,
            TeacherSubjectAssignment.subject_code.isnot(None),
        )
    )
    for (code,) in result:
        _track(code)

    return f"{GENERATED_CODE_PREFIX}-{max_n + 1:0{GENERATED_CODE_WIDTH}d}"


async def _code_owner(
    db: AsyncSession, school_id, code: str
) -> Optional[SchoolSubject]:
    """The catalog subject already claiming ``code`` in this school (or None)."""
    lookup = (code or "").strip()
    if not lookup:
        return None
    return (
        await db.execute(
            select(SchoolSubject).where(
                SchoolSubject.school_id == _u(school_id),
                SchoolSubject.is_active == True,  # noqa: E712
                func.lower(SchoolSubject.subject_code) == lookup.lower(),
            )
        )
    ).scalars().first()


# ── get-or-create (import/save path) ─────────────────────────────────────────

async def get_or_create_subject(
    db: AsyncSession,
    school_id,
    name: Optional[str],
    code: Optional[str] = None,
    subject_area: Optional[str] = None,
    grade_level: Optional[int] = None,
    auto_link_teacher_id=None,
    warnings_out: Optional[List[str]] = None,
) -> Tuple[Optional[SchoolSubject], bool]:
    """Resolve a file/grid subject against the catalog; create when missing.

    Match priority (deterministic):
      1. name + code exact;
      2. name + grade_levels containing ``grade_level``;
      3. name with NULL code (auto-created rows awaiting curation);
      4. name only (single row — pick it only when unambiguous);
      else create (``auto_created=True``).

    A file code already claimed by a *different-named* subject is unreliable
    (placeholder repeat, e.g. every row carries ค21101) → the code is dropped,
    a warning is emitted, and the subject keeps/makes a NULL or generated
    code — different subjects never collapse into one code.
    """
    sid = _u(school_id)
    name = normalize_subject_name(name)
    if not name:
        return None, False
    code = normalize_subject_code(code)
    subject_area = (subject_area or "").strip()[:100] or None

    candidates = (
        await db.execute(
            select(SchoolSubject).where(
                SchoolSubject.school_id == sid,
                SchoolSubject.is_active == True,  # noqa: E712
                func.lower(SchoolSubject.name) == name.lower(),
            )
        )
    ).scalars().all()

    async def _hit(s: SchoolSubject) -> Tuple[SchoolSubject, bool]:
        if grade_level is not None:
            _append_grade(s, grade_level)
        if auto_link_teacher_id:
            await auto_link_teacher(db, s.id, auto_link_teacher_id)
        return s, False

    # 1) name + code exact
    if code:
        for s in candidates:
            if s.subject_code and s.subject_code.strip().lower() == code.lower():
                return await _hit(s)
        # code claimed by a different-named subject → placeholder, always
        # drop it (two subjects must never share one code); report only when
        # the caller collects warnings.
        owner = await _code_owner(db, sid, code)
        if owner is not None:
            if warnings_out is not None:
                warnings_out.append(
                    f"รหัสวิชา '{code}' เป็นของวิชา '{owner.name}' ไม่ตรงกับ "
                    f"'{name}' — ข้ามรหัสนี้"
                )
            code = None

    # 2) name + grade match
    if grade_level is not None:
        for s in candidates:
            if grade_level in (s.grade_levels or []):
                if code and not s.subject_code and not await _code_owner(db, sid, code):
                    s.subject_code = code
                return await _hit(s)

    # 3) name with NULL code — mergeable row (collects grades until curated)
    for s in candidates:
        if not s.subject_code:
            if code and not await _code_owner(db, sid, code):
                s.subject_code = code
            return await _hit(s)

    # 4) single same-named row (any code) — unambiguous, reuse it
    if len(candidates) == 1 and grade_level is None:
        return await _hit(candidates[0])

    # 5) create — keep NULL when the file code was absent/dropped; a NULL-code
    # row stays mergeable (rule 3) until a real/generated code lands on it.
    subject = SchoolSubject(
        school_id=sid,
        name=name,
        subject_code=code,
        subject_area=subject_area,
        grade_levels=[grade_level] if grade_level is not None else [],
        auto_created=True,
    )
    db.add(subject)
    await db.flush()

    if auto_link_teacher_id:
        await auto_link_teacher(db, subject.id, auto_link_teacher_id)
    return subject, True


def _append_grade(subject: SchoolSubject, grade_level: int) -> None:
    levels = list(subject.grade_levels or [])
    if grade_level not in levels:
        levels.append(grade_level)
        subject.grade_levels = sorted(levels)


async def auto_link_teacher(db: AsyncSession, subject_id, teacher_id) -> None:
    """Add a teacher to the subject's ครูประจำวิชา pool (idempotent)."""
    if not subject_id or not teacher_id:
        return
    exists = (
        await db.execute(
            select(SchoolSubjectTeacher.id).where(
                SchoolSubjectTeacher.subject_id == _u(subject_id),
                SchoolSubjectTeacher.teacher_id == _u(teacher_id),
            )
        )
    ).scalar_one_or_none()
    if exists is None:
        db.add(SchoolSubjectTeacher(subject_id=_u(subject_id), teacher_id=_u(teacher_id)))


# ── list / read (API path) ───────────────────────────────────────────────────

async def list_subjects(
    db: AsyncSession,
    school_id,
    include_inactive: bool = False,
) -> List[dict]:
    """Catalog rows + teacher pool + card usage count."""
    sid = _u(school_id)
    q = select(SchoolSubject).where(SchoolSubject.school_id == sid)
    if not include_inactive:
        q = q.where(SchoolSubject.is_active == True)  # noqa: E712
    subjects = (await db.execute(q.order_by(SchoolSubject.name))).scalars().all()
    if not subjects:
        return []

    subject_ids = [s.id for s in subjects]
    links = (
        await db.execute(
            select(SchoolSubjectTeacher).where(
                SchoolSubjectTeacher.subject_id.in_(subject_ids)
            )
        )
    ).scalars().all()
    teacher_ids = list({l.teacher_id for l in links})
    teachers = (
        await db.execute(select(Teacher).where(Teacher.id.in_(teacher_ids)))
    ).scalars().all() if teacher_ids else []
    teacher_map = {str(t.id): t for t in teachers}
    pool_map: dict = {}
    for l in links:
        t = teacher_map.get(str(l.teacher_id))
        if t:
            pool_map.setdefault(str(l.subject_id), []).append(t)

    card_rows = (
        await db.execute(
            select(AcademicContext.subject_id, func.count(AcademicContext.id))
            .where(AcademicContext.subject_id.in_(subject_ids))
            .group_by(AcademicContext.subject_id)
        )
    ).all()
    card_map = {str(sid_): cnt for sid_, cnt in card_rows}

    return [
        {
            "id": str(s.id),
            "name": s.name,
            "subject_code": s.subject_code,
            "subject_area": s.subject_area,
            "grade_levels": s.grade_levels or [],
            "tags": s.tags or [],
            "auto_created": bool(s.auto_created),
            "is_active": bool(s.is_active),
            "card_count": card_map.get(str(s.id), 0),
            "teachers": [
                {
                    "id": str(t.id),
                    "teacher_code": t.teacher_code,
                    "first_name": t.first_name,
                    "last_name": t.last_name,
                }
                for t in pool_map.get(str(s.id), [])
            ],
        }
        for s in subjects
    ]


async def get_subject(db: AsyncSession, school_id, subject_id) -> Optional[SchoolSubject]:
    return (
        await db.execute(
            select(SchoolSubject).where(
                SchoolSubject.id == _u(subject_id),
                SchoolSubject.school_id == _u(school_id),
            )
        )
    ).scalar_one_or_none()


async def create_subject(
    db: AsyncSession,
    school_id,
    name: str,
    subject_code: Optional[str] = None,
    subject_area: Optional[str] = None,
    grade_levels: Optional[List[int]] = None,
    teacher_ids: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
) -> SchoolSubject:
    """Admin-curated create — file path uses get_or_create_subject instead."""
    sid = _u(school_id)
    name = normalize_subject_name(name)
    if not name:
        raise ValueError("ต้องระบุชื่อวิชา")
    code = normalize_subject_code(subject_code)
    if code:
        owner = await _code_owner(db, sid, code)
        if owner is not None:
            raise ValueError(f"รหัสวิชา '{code}' ถูกใช้โดยวิชา '{owner.name}' แล้ว")
        same_name = (
            await db.execute(
                select(SchoolSubject).where(
                    SchoolSubject.school_id == sid,
                    func.lower(SchoolSubject.name) == name.lower(),
                    func.lower(SchoolSubject.subject_code) == code.lower(),
                )
            )
        ).scalar_one_or_none()
        if same_name is not None:
            raise ValueError(f"วิชา '{name}' รหัส '{code}' มีอยู่แล้ว")
    else:
        code = await generate_subject_code(db, sid)
    subject = SchoolSubject(
        school_id=sid,
        name=name,
        subject_code=code,
        subject_area=(subject_area or "").strip()[:100] or None,
        grade_levels=sorted({g for g in (grade_levels or []) if isinstance(g, int)}),
        tags=[t for t in (tags or []) if isinstance(t, str) and t.strip()][:20],
        auto_created=False,
    )
    db.add(subject)
    await db.flush()
    for tid in teacher_ids or []:
        await auto_link_teacher(db, subject.id, tid)
    return subject


async def update_subject(
    db: AsyncSession,
    school_id,
    subject_id,
    *,
    name=None,
    subject_code=None,
    subject_area=None,
    grade_levels=None,
    tags=None,
    is_active=None,
    auto_created=None,
    teacher_ids=None,
) -> Optional[SchoolSubject]:
    subject = await get_subject(db, school_id, subject_id)
    if subject is None:
        return None
    if name is not None:
        cleaned = normalize_subject_name(name)
        if not cleaned:
            raise ValueError("ต้องระบุชื่อวิชา")
        subject.name = cleaned
    if subject_code is not None:
        code = normalize_subject_code(subject_code)
        if code:
            owner = await _code_owner(db, school_id, code)
            if owner is not None and str(owner.id) != str(subject.id):
                raise ValueError(f"รหัสวิชา '{code}' ถูกใช้โดยวิชา '{owner.name}' แล้ว")
        subject.subject_code = code
    if subject_area is not None:
        subject.subject_area = subject_area.strip()[:100] or None
    if grade_levels is not None:
        subject.grade_levels = sorted({g for g in grade_levels if isinstance(g, int)})
    if tags is not None:
        subject.tags = [t for t in tags if isinstance(t, str) and t.strip()][:20]
    if is_active is not None:
        subject.is_active = bool(is_active)
    if auto_created is not None:
        subject.auto_created = bool(auto_created)
    if teacher_ids is not None:
        await db.execute(
            SchoolSubjectTeacher.__table__.delete().where(
                SchoolSubjectTeacher.subject_id == subject.id
            )
        )
        for tid in teacher_ids:
            await auto_link_teacher(db, subject.id, tid)
    return subject


async def clear_subjects(db: AsyncSession, school_id) -> dict:
    """Soft-delete วิชาทั้งหมดของโรงเรียน (คลังวิชาไม่ผูกเทอม) — เพื่ออัปโหลดใหม่."""
    rows = (
        await db.execute(
            select(SchoolSubject).where(
                SchoolSubject.school_id == _u(school_id),
                SchoolSubject.is_active.is_(True),
            )
        )
    ).scalars().all()
    for r in rows:
        r.is_active = False
    if rows:
        await db.commit()
    return {"removed": len(rows)}
