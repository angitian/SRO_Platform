"""
Staff assignment service layer — DB reads/writes shared by the API router.

All queries are scoped by school_id + is_active (AGENTS 4); UUID columns are
queried both-format where the raw value may arrive as 32-char hex (AGENTS 9).
Deterministic matching only (ADR-0002): teachers resolve by teacher_code →
email → exact full name within the school; classrooms resolve by exact name
within (school, year, term). Never guess.

Read views (roster / term workload) live in ``views.py`` to keep this module
under the 600-line cap (AGENTS 13).
"""
from __future__ import annotations

import re
import uuid
from typing import Dict, List, Optional, Tuple

from sqlalchemy import bindparam, func, or_, select, text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import app.models  # noqa: F401 — circular-import guard (see plugins/kru/timetable/excel_parser.py)
from plugins.kru.models import Classroom, School, Teacher, TeacherClassroomAssignment
from plugins.kru.teacher_codes import (
    ensure_teacher_code,
    names_agree,
    normalize_code,
)
from plugins.kru.staff.models import (
    TeacherHomeroomAssignment,
    TeacherSubjectAssignment,
    TeacherTermAssignment,
    TermSnapshot,
)
from plugins.kru.staff.schemas import (
    AssignmentSaveRequest,
    BatchSaveRequest,
    CloneTermRequest,
    GridRowIn,
    ProfileSaveRequest,
    SingleSaveRequest,
)

DEFAULT_MAX_WEEKLY_PERIODS = 22


# ── วิชา → กลุ่มสาระ auto-map (ADR-0020 v3 — ไฟล์ตารางสอนจริงไม่มีคอลัมน์สาระ) ──
_SUBJECT_DEPT_RULES: list = [
    (["ภาษาไทย", "ไทย"], "ภาษาไทย"),
    (["คณิต", "math", "mathematic"], "คณิตศาสตร์"),
    (["วิทย", "science"], "วิทยาศาสตร์"),
    (["อังกฤษ", "english", "conversation", "communication"], "ภาษาต่างประเทศ"),
    (["สังคม", "ประวัติ", "social"], "สังคมศึกษา ศาสนาและวัฒนธรรม"),
    (["ศิลปะ", "ดนตรี", "นาฏ"], "ศิลปะ"),
    (["พลศึกษา", "สุขภาพ", "สุข", "physical", "pe"], "สุขศึกษาและพลศึกษา"),
    (["การงาน", "occupation"], "การงานอาชีพ"),
    (["coding", "คอมพิวเตอร์", "คอม", "technology", "วิทยาการ"], "เทคโนโลยี"),
    (["ลูกเสือ", "บูรณาการ", "club", "แนะแนว", "หน้าที่", "เสริมศักยภาพ", "กิจกรรม"], "กิจกรรมพัฒนาผู้เรียน"),
]


def map_subject_to_department(subject_name: Optional[str]) -> Optional[str]:
    """Map วิชา → กลุ่มสาระ (deterministic keyword match; unknown → 'อื่นๆ')."""
    if not subject_name:
        return None
    n = subject_name.strip().lower()
    for keywords, dept in _SUBJECT_DEPT_RULES:
        if any(k in n for k in keywords):
            return dept
    return "อื่นๆ"


def derive_subject_code(subject_name: str) -> str:
    """Deterministic subject code from the name (ไฟล์ตารางสอนจริงไม่มีรหัสวิชา).

    Same name → same code → unique constraint (term, classroom, code) dedupes
    re-imports correctly. Truncated to 50 chars (schema limit). Kept as the
    last-resort fallback — save paths resolve through the subject catalog
    first (``_resolve_subject_catalog_code``) which is school-scoped unique.
    """
    code = re.sub(r"[^ก-๙a-zA-Z0-9]", "", subject_name or "").strip()[:50]
    return code or f"SUB{uuid.uuid4().hex[:6]}"


async def _resolve_subject_catalog_code(
    db: AsyncSession,
    school_id,
    subject_name,
    file_code=None,
    classroom_name=None,
    subject_area=None,
    teacher_id=None,
    warnings_out: Optional[List[str]] = None,
) -> str:
    """Catalog-first subject code (ทะเบียนวิชาเรียน — school_subjects).

    Effective code = catalog code → file code (when free per school) →
    generated ``SUBJ-###``. Resolving through the catalog means:

    * identical names across grades keep their own OBEC codes (per-grade rows);
    * placeholder repeats (every row carries ``ค21101``) can never collapse
      different subjects — the catalog row for each name gets its own code;
    * re-imports hit the same catalog row → the same code → idempotent;
    * the teacher is auto-added to the subject's ครูประจำวิชา pool.

    The catalog is advisory — any failure falls back to the file code /
    ``derive_subject_code`` so a workload save never breaks on it.
    """
    try:
        from plugins.kru.subjects.service import (
            catalog_grade_from_classroom_name,
            generate_subject_code,
            get_or_create_subject,
        )

        subject, _created = await get_or_create_subject(
            db, school_id, subject_name,
            code=file_code,
            subject_area=subject_area,
            # Classroom NAME carries the true grade — the stored
            # ``classrooms.grade_level`` int mixes two legacy scales.
            grade_level=catalog_grade_from_classroom_name(classroom_name),
            auto_link_teacher_id=teacher_id,
            warnings_out=warnings_out,
        )
        if subject is not None:
            if subject.subject_code:
                return subject.subject_code
            # NULL-code catalog row → stamp a generated code so this subject
            # has a stable identity (re-imports reuse it via name+code /
            # name+grade matching — assignment codes stay idempotent).
            subject.subject_code = await generate_subject_code(db, school_id)
            return subject.subject_code
    except Exception:
        pass
    return normalize_code(file_code) or derive_subject_code(subject_name)


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def _grade_from_classroom_name(name: str) -> Optional[int]:
    """Heuristic grade_level from a Thai classroom token.

    ป.4/1 → 4 · ม.1/3 → 7 · อ.2/1 → 2 (matches the classrooms-table convention
    used by the timetable fixtures: ม.1 = 7). ชื่อที่ไม่มีชั้น (lab/พิเศษ/อื่น ๆ)
    → None (ไม่ใช่ 1) เพื่อไม่ให้แสดงเป็น ป.1 ผิด ๆ
    """
    m = re.match(r"^(ป|ม|อ)\s*\.?\s*(\d+)", (name or "").strip())
    if not m:
        return None
    prefix, num = m.group(1), int(m.group(2))
    return 6 + num if prefix == "ม" else num


# ── school resolution (shared — app/services/school_context.py; ADR-0020/21) ──
# Delegate: staff module and require_feature must resolve the SAME school_id
# (teacher profile → fallback to the unique school-mode school for managers),
# otherwise per-school feature overrides miss manager accounts without a
# Teacher record.
from app.services.school_context import resolve_school_scope as resolve_school_context  # noqa: E402


# ── deterministic lookups / upserts ──────────────────────────────────────────
async def find_teacher_by_code(db: AsyncSession, school_id, code: str) -> Optional[Teacher]:
    if not code:
        return None
    code = code.strip()
    return (
        await db.execute(
            select(Teacher).where(
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
                or_(Teacher.teacher_code == code, Teacher.employee_id == code),
            )
        )
    ).scalar_one_or_none()


def _register_teacher_in_batch(batch_map: dict, teacher: Teacher) -> None:
    """Register a teacher's identity keys so later rows can reference it as
    co-teacher without a DB round-trip (ไฟล์จริงอ้างครูแถวหลัง — ADR-0020 v3)."""
    if teacher.id is None:
        return
    if teacher.teacher_code:
        batch_map["codes"][teacher.teacher_code] = teacher.id
    if teacher.employee_id:
        batch_map["codes"][teacher.employee_id] = teacher.id
    if teacher.email:
        batch_map["codes"][teacher.email] = teacher.id
    name = f"{teacher.first_name} {teacher.last_name}".strip()
    if name:
        batch_map["names"][name] = teacher.id
    if not teacher.last_name and teacher.first_name:
        # ครูชื่อเดียว (ไม่มีนามสกุล) — อ้างด้วยชื่อจริงได้
        batch_map["names"][teacher.first_name] = teacher.id


async def _resolve_co_teacher(
    db: AsyncSession,
    school_id,
    batch_map: dict,
    value: str,
) -> Optional[uuid.UUID]:
    """Resolve a co-teacher reference by code/email/name — batch map first
    (teachers created earlier in the same batch), then DB."""
    v = (value or "").strip()
    if not v:
        return None
    if v in batch_map["codes"]:
        return batch_map["codes"][v]
    norm = re.sub(r"\s+", " ", v)
    if norm in batch_map["names"]:
        return batch_map["names"][norm]
    sec = await find_teacher_by_code(db, school_id, v)
    if sec:
        return sec.id
    # DB name fallback: full name → first-name (single-name teachers)
    parts = v.split(" ", 1)
    stmt = select(Teacher).where(
        Teacher.school_id == school_id,
        Teacher.first_name == parts[0],
        Teacher.is_active == True,  # noqa: E712
    )
    if len(parts) > 1:
        stmt = stmt.where(Teacher.last_name == parts[1])
    sec = (await db.execute(stmt)).scalars().first()
    return sec.id if sec else None


async def _upsert_teacher_by_fields(
    db: AsyncSession,
    school_id,
    teacher_code: Optional[str],
    first_name: str,
    last_name: str,
    email: Optional[str] = None,
    department: Optional[str] = None,
    program_type: Optional[str] = None,
    academic_rank: Optional[str] = None,
    title: Optional[str] = None,
    academic_roles: Optional[List[str]] = None,
    status: Optional[str] = None,
    employee_id: Optional[str] = None,
    warnings_out: Optional[List[str]] = None,
) -> Tuple[Teacher, bool]:
    """Find an existing teacher within the school; create one if missing.

    Match order (deterministic, ADR-0002): teacher_code/employee_id → email →
    exact first+last name. Returns (teacher, created_flag).

    Placeholder-identifier guard: a code/email match whose stored name differs
    from the file name (beyond คำนำหน้า — `names_agree` strips titles) is
    *unreliable* — the match is dropped and the disputed identifier is never
    attached to anyone else, so a file repeating `K001`/one email for every
    teacher can never collapse rows into one teacher. Callers collect
    ``warnings_out`` (per-row warning text; import still succeeds).

    Auto-link (ADR-0020 v2): when an email is provided, link ``Teacher.user_id``
    to the matching ``users`` row (1:1 — Single Teacher Profile Rule) so the
    teacher's own login finds the HR-uploaded profile instead of creating a
    duplicate in the UNASSIGNED school. A User already bound to another
    Teacher raises ValueError (per-row soft-fail in batch-save).
    """
    from app.models.user import User

    file_person = f"{first_name} {last_name or ''}".strip() or first_name
    code_conflict = False
    email_conflict = False

    existing: Optional[Teacher] = None
    if teacher_code:
        owner = await find_teacher_by_code(db, school_id, teacher_code)
        if owner is not None and names_agree(file_person, owner.first_name, owner.last_name):
            existing = owner
        elif owner is not None:
            code_conflict = True
            if warnings_out is not None:
                warnings_out.append(
                    f"รหัสครู '{normalize_code(teacher_code)}' เป็นของครู "
                    f"'{owner.first_name} {owner.last_name or ''}' แต่แถวนี้คือ "
                    f"'{file_person}' — ข้ามรหัสนี้แล้วจับคู่ตามชื่อ"
                )
    if not existing and email:
        em_owner = (
            await db.execute(
                select(Teacher).where(Teacher.school_id == school_id, Teacher.email == email)
            )
        ).scalar_one_or_none()
        if em_owner is not None and names_agree(file_person, em_owner.first_name, em_owner.last_name):
            existing = em_owner
        elif em_owner is not None:
            email_conflict = True
            if warnings_out is not None:
                warnings_out.append(
                    f"อีเมล '{email}' เป็นของครู '{em_owner.first_name} "
                    f"{em_owner.last_name or ''}' แต่แถวนี้คือ '{file_person}' "
                    f"— ข้ามอีเมลนี้แล้วจับคู่ตามชื่อ"
                )
    if not existing:
        existing = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school_id,
                    Teacher.first_name == first_name,
                    Teacher.last_name == last_name,
                    Teacher.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
    if not existing:
        # normalized-name fallback — title/whitespace differences on re-upload
        # must not spawn a second roster row. Only merge when unambiguous.
        cands = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school_id,
                    Teacher.is_active == True,  # noqa: E712
                )
            )
        ).scalars().all()
        matches = [
            t for t in cands
            if names_agree(file_person, t.first_name, t.last_name)
            or names_agree(f"{t.first_name} {t.last_name or ''}", first_name, last_name)
        ]
        if len(matches) == 1:
            existing = matches[0]

    # Disputed identifiers are never re-attached: a placeholder code stays off
    # every other teacher, a claimed email isn't stored on the new person.
    use_code = None if code_conflict else teacher_code
    use_email = None if email_conflict else email

    eid = (employee_id or "").strip() or None
    if eid:
        # employee_id is globally unique — pre-check for a readable 400
        _nil = _u("00000000-0000-0000-0000-000000000000")
        clash = (
            await db.execute(
                select(Teacher.id).where(
                    Teacher.employee_id == eid,
                    Teacher.id != (existing.id if existing else _nil),
                )
            )
        ).scalar_one_or_none()
        if clash is not None:
            raise ValueError(f"รหัสพนักงาน {eid} ถูกใช้โดยครูท่านอื่นแล้ว")

    if existing:
        if eid:
            existing.employee_id = eid
        if use_code and not existing.teacher_code:
            # match came from email/name — the file's code is free (the code
            # lookup above already proved nobody else claims it)
            existing.teacher_code = normalize_code(use_code)
        if department:
            existing.department = department
        if program_type:
            existing.program_type = program_type
        if academic_rank is not None:
            existing.academic_rank = academic_rank or None
        if title is not None:
            existing.title = title or None
        if academic_roles is not None:
            existing.academic_roles = academic_roles
        if status is not None:
            existing.status = status or None
        if use_email and existing.user_id is None:
            user = (
                await db.execute(select(User).where(User.email == use_email))
            ).scalar_one_or_none()
            if user is not None:
                await _link_user_to_teacher(db, user, existing, use_email)
        await ensure_teacher_code(db, existing, school_id)
        return existing, False

    new = Teacher(
        school_id=school_id,
        first_name=first_name,
        last_name=last_name,
        email=use_email or f"staff-{uuid.uuid4().hex[:12]}@local",
        teacher_code=normalize_code(use_code),
        employee_id=eid,
        department=department,
        program_type=program_type or "regular",
        academic_rank=academic_rank,
        title=title or None,
        academic_roles=academic_roles,
        status=status or "active",
    )
    if use_email:
        user = (
            await db.execute(select(User).where(User.email == use_email))
        ).scalar_one_or_none()
        if user is not None:
            await _link_user_to_teacher(db, user, new, use_email)
            new.user_id = user.id
    db.add(new)
    await db.flush()
    await ensure_teacher_code(db, new, school_id)
    return new, True


async def _link_user_to_teacher(db: AsyncSession, user, teacher: Teacher, email: str) -> None:
    """Guard the 1:1 Teacher.user_id ↔ users.id rule before linking.

    ``teacher.id`` may still be None (new row, not yet flushed) — the bound
    check ignores the teacher itself either way.
    """
    if teacher.user_id is not None and teacher.user_id != user.id:
        return  # already linked to another user — keep existing link
    stmt = select(Teacher).where(Teacher.user_id == user.id)
    if teacher.id is not None:
        stmt = stmt.where(Teacher.id != teacher.id)
    bound = (await db.execute(stmt)).scalar_one_or_none()
    if bound is not None:
        raise ValueError(f"อีเมล {email} ถูกผูกกับครูคนอื่นแล้ว (ไม่สามารถ link ได้)")


async def resolve_or_create_classroom(
    db: AsyncSession,
    school_id,
    name: str,
    academic_year: str,
    term: str,
    teacher_id,
    room_type: Optional[str] = None,
) -> Tuple[Classroom, bool]:
    """Exact-name classroom lookup within (school, year, term); create if missing."""
    name = (name or "").strip()
    if not name:
        raise ValueError("ต้องระบุชื่อห้องเรียน")
    room = (
        await db.execute(
            select(Classroom).where(
                Classroom.school_id == school_id,
                Classroom.name == name,
                Classroom.academic_year == academic_year,
                Classroom.semester == term,
                Classroom.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if room:
        return room, False
    grade_level = _grade_from_classroom_name(name)
    if grade_level is None:
        # Lab/special rooms carry no grade token in the name but the
        # classrooms.grade_level column is NOT NULL — fall back to the
        # teacher's homeroom grade for this term, else 0.
        grade_level = (
            await db.execute(
                select(Classroom.grade_level)
                .join(TeacherHomeroomAssignment, TeacherHomeroomAssignment.classroom_id == Classroom.id)
                .join(TeacherTermAssignment, TeacherTermAssignment.id == TeacherHomeroomAssignment.term_assignment_id)
                .where(
                    TeacherTermAssignment.school_id == school_id,
                    TeacherTermAssignment.teacher_id == teacher_id,
                    TeacherTermAssignment.academic_year == academic_year,
                    TeacherTermAssignment.term == term,
                    Classroom.grade_level.isnot(None),
                )
                .order_by(Classroom.grade_level)
                .limit(1)
            )
        ).scalar_one_or_none()
        if grade_level is None:
            grade_level = 0
    new = Classroom(
        school_id=school_id,
        teacher_id=teacher_id,
        name=name,
        grade_level=grade_level,
        room_type=room_type,
        semester=term,
        academic_year=academic_year,
    )
    db.add(new)
    await db.flush()
    return new, True


async def _get_or_create_term_assignment(
    db: AsyncSession,
    school_id,
    teacher: Teacher,
    academic_year: str,
    term: str,
    department: Optional[str] = None,
    program_type: Optional[str] = None,
) -> TeacherTermAssignment:
    ta = (
        await db.execute(
            select(TeacherTermAssignment).where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.teacher_id == teacher.id,
                TeacherTermAssignment.academic_year == academic_year,
                TeacherTermAssignment.term == term,
            )
        )
    ).scalar_one_or_none()
    if ta:
        if department:
            ta.department = department
        if program_type:
            ta.program_type = program_type
        return ta
    ta = TeacherTermAssignment(
        school_id=school_id,
        teacher_id=teacher.id,
        academic_year=academic_year,
        term=term,
        department=department or teacher.department,
        program_type=program_type or teacher.program_type or "regular",
        max_weekly_periods=DEFAULT_MAX_WEEKLY_PERIODS,
    )
    db.add(ta)
    await db.flush()
    return ta


# ── term snapshot versioning (ADR-0020 v4 — ประวัติเทอม) ─────────────────────
async def get_or_create_snapshot(
    db: AsyncSession,
    school_id,
    academic_year: str,
    term: str,
    created_by=None,
    created_by_name: Optional[str] = None,
    note: Optional[str] = None,
) -> TermSnapshot:
    """Create a NEW revision for (school, year, term).

    ทุกครั้งที่บันทึกแก้ข้อมูลเทอม → version ใหม่ (เทอม 1, 1-1, 1-2...);
    เทอมที่ยังไม่เคยบันทึก → revision 1. (ADR-0020 v4)
    """
    max_rev = (
        await db.execute(
            select(func.max(TermSnapshot.revision_no)).where(
                TermSnapshot.school_id == school_id,
                TermSnapshot.academic_year == academic_year,
                TermSnapshot.term == term,
            )
        )
    ).scalar()
    snap = TermSnapshot(
        school_id=school_id,
        academic_year=academic_year,
        term=term,
        revision_no=(max_rev or 0) + 1,
        note=note,
        created_by=created_by,
        created_by_name=created_by_name,
    )
    db.add(snap)
    await db.flush()
    return snap


async def latest_snapshot(
    db: AsyncSession,
    school_id,
    academic_year: str,
    term: str,
) -> Optional[TermSnapshot]:
    return (
        await db.execute(
            select(TermSnapshot)
            .where(
                TermSnapshot.school_id == school_id,
                TermSnapshot.academic_year == academic_year,
                TermSnapshot.term == term,
            )
            .order_by(TermSnapshot.revision_no.desc())
        )
    ).scalars().first()


async def _new_term_assignment_for_snapshot(
    db: AsyncSession,
    school_id,
    teacher: Teacher,
    academic_year: str,
    term: str,
    snapshot_id,
    department: Optional[str] = None,
    program_type: Optional[str] = None,
) -> TeacherTermAssignment:
    """Create a NEW ta row belonging to a snapshot revision.

    Versioning model (ADR-0020 v4): each save creates fresh ta rows attached
    to the new snapshot — old revisions keep their own rows untouched.
    ``max_weekly_periods`` is inherited from the prior revision if any.
    """
    prior = (
        await db.execute(
            select(TeacherTermAssignment)
            .where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.teacher_id == teacher.id,
                TeacherTermAssignment.academic_year == academic_year,
                TeacherTermAssignment.term == term,
            )
            .order_by(TeacherTermAssignment.created_at.desc())
        )
    ).scalars().first()
    ta = TeacherTermAssignment(
        school_id=school_id,
        teacher_id=teacher.id,
        snapshot_id=snapshot_id,
        academic_year=academic_year,
        term=term,
        department=department or (prior.department if prior else None),
        program_type=program_type or (prior.program_type if prior else "regular"),
        max_weekly_periods=prior.max_weekly_periods if prior else DEFAULT_MAX_WEEKLY_PERIODS,
    )
    db.add(ta)
    await db.flush()
    return ta


# ── shared children helpers (two-tier flow + batch) ─────────────────────────
async def _resolve_classrooms_by_names(
    db: AsyncSession,
    school_id,
    names: List[str],
    academic_year: str,
    term: str,
    teacher_id,
    room_type: Optional[str] = None,
) -> List[Classroom]:
    """Exact-name resolve/create for a list of classroom names (deduped)."""
    rooms: List[Classroom] = []
    seen_names: set = set()
    for raw in names:
        name = (raw or "").strip()
        if not name or name in seen_names:
            continue
        seen_names.add(name)
        room, _ = await resolve_or_create_classroom(
            db, school_id, name, academic_year, term, teacher_id,
            room_type=room_type,
        )
        rooms.append(room)
    return rooms


async def _replace_homeroom_children(
    db: AsyncSession,
    ta: TeacherTermAssignment,
    rooms: List[Classroom],
) -> int:
    """Replace a ta's homeroom children with the given classrooms."""
    await db.execute(
        TeacherHomeroomAssignment.__table__.delete().where(
            TeacherHomeroomAssignment.term_assignment_id == ta.id
        )
    )
    seen: set = set()
    for room in rooms:
        if room.id in seen:
            continue
        seen.add(room.id)
        db.add(TeacherHomeroomAssignment(
            term_assignment_id=ta.id, classroom_id=room.id, is_primary=True,
        ))
    return len(seen)


def _insert_subject_rows(
    db: AsyncSession,
    ta: TeacherTermAssignment,
    flat_rows: List[dict],
    seen: Optional[set] = None,
) -> int:
    """Insert flat subject child rows, deduped on (classroom_id, subject_code)."""
    if seen is None:
        seen = set()
    count = 0
    for s in flat_rows:
        key = (str(s["classroom_id"]), s["subject_code"])
        if key in seen:
            continue
        seen.add(key)
        db.add(TeacherSubjectAssignment(
            term_assignment_id=ta.id,
            subject_code=s["subject_code"],
            subject_name=s["subject_name"],
            classroom_id=s["classroom_id"],
            periods_per_week=s["periods_per_week"],
            is_double_period=s["is_double_period"],
            secondary_teacher_id=s.get("secondary_teacher_id"),
            secondary_teacher_ids=s.get("secondary_teacher_ids"),
            lab_classroom_id=s.get("lab_classroom_id"),
        ))
        count += 1
    return count


async def _latest_ta_with_children(
    db: AsyncSession,
    school_id,
    teacher_id,
    academic_year: str,
    term: str,
    exclude_id=None,
) -> Optional[TeacherTermAssignment]:
    """Most recent ta (children loaded) for a teacher in (year, term)."""
    tas = (
        await db.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.teacher_id == teacher_id,
                TeacherTermAssignment.academic_year == academic_year,
                TeacherTermAssignment.term == term,
            )
            .order_by(TeacherTermAssignment.created_at.desc())
        )
    ).scalars().all()
    for ta in tas:
        if exclude_id is not None and ta.id == exclude_id:
            continue
        return ta
    return None


def _copy_children(
    db: AsyncSession,
    src: TeacherTermAssignment,
    dst: TeacherTermAssignment,
    homerooms: bool = True,
    subjects: bool = True,
) -> None:
    """Copy child rows verbatim (same year/term → classroom ids stay valid)."""
    if homerooms:
        for h in src.homeroom_assignments:
            db.add(TeacherHomeroomAssignment(
                term_assignment_id=dst.id,
                classroom_id=h.classroom_id,
                is_primary=h.is_primary,
            ))
    if subjects:
        for s in src.subject_assignments:
            db.add(TeacherSubjectAssignment(
                term_assignment_id=dst.id,
                subject_code=s.subject_code,
                subject_name=s.subject_name,
                classroom_id=s.classroom_id,
                periods_per_week=s.periods_per_week,
                is_double_period=s.is_double_period,
                secondary_teacher_id=s.secondary_teacher_id,
                secondary_teacher_ids=s.secondary_teacher_ids,
                lab_classroom_id=s.lab_classroom_id,
            ))


async def _carry_over_snapshot_teachers(
    db: AsyncSession,
    school_id,
    prior_snapshot: Optional[TermSnapshot],
    new_snapshot: TermSnapshot,
    exclude_teacher_id,
) -> None:
    """Copy every OTHER teacher's ta + children into the new snapshot.

    A snapshot = the complete term state (ADR-0020). Single-teacher saves
    (profile/drawer/single) only replace the edited teacher's children —
    without carry-over the workload view would drop everyone else.
    """
    if prior_snapshot is None:
        return
    prior_tas = (
        await db.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.snapshot_id == prior_snapshot.id,
                TeacherTermAssignment.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    for old in prior_tas:
        if exclude_teacher_id is not None and old.teacher_id == exclude_teacher_id:
            continue
        new_ta = TeacherTermAssignment(
            school_id=school_id,
            teacher_id=old.teacher_id,
            snapshot_id=new_snapshot.id,
            academic_year=old.academic_year,
            term=old.term,
            department=old.department,
            program_type=old.program_type,
            max_weekly_periods=old.max_weekly_periods,
        )
        db.add(new_ta)
        await db.flush()
        _copy_children(db, old, new_ta)


# ── teacher_classroom_assignments projection (Solver + classroom RBAC) ───────
async def sync_classroom_projection(
    db: AsyncSession,
    school_id,
    academic_year: str,
    term: str,
) -> dict:
    """Rebuild teacher_classroom_assignments for (school, year, term) from the
    latest staff snapshot — union of homeroom (is_primary) + subject rooms.

    Full replace per school term: rows for the school's teachers in this
    (year, term) that are not in the desired set are removed. Nothing is
    touched when the staff module has never saved this term (snapshot=None)
    so solver/admin-created rows survive untouched.
    """
    snapshot = await latest_snapshot(db, school_id, academic_year, term)
    if snapshot is None:
        return {"synced": 0, "removed": 0}

    tas = (
        await db.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.snapshot_id == snapshot.id,
                TeacherTermAssignment.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()

    classrooms = (
        await db.execute(
            select(Classroom).where(Classroom.school_id == school_id)
        )
    ).scalars().all()
    cmap = {c.id: c for c in classrooms}

    # desired: teacher_id -> {classroom_name: is_primary}
    desired: Dict[object, Dict[str, bool]] = {}
    for ta in tas:
        rooms = desired.setdefault(ta.teacher_id, {})
        for h in ta.homeroom_assignments:
            c = cmap.get(h.classroom_id)
            if c:
                rooms[c.name] = True
        for s in ta.subject_assignments:
            c = cmap.get(s.classroom_id)
            if c and c.name not in rooms:
                rooms[c.name] = False

    school_teacher_ids = (
        await db.execute(
            select(Teacher.id).where(Teacher.school_id == school_id)
        )
    ).scalars().all()
    if not school_teacher_ids:
        return {"synced": 0, "removed": 0}

    existing = (
        await db.execute(
            select(TeacherClassroomAssignment).where(
                TeacherClassroomAssignment.teacher_id.in_(school_teacher_ids),
                TeacherClassroomAssignment.academic_year == academic_year,
                TeacherClassroomAssignment.semester == term,
            )
        )
    ).scalars().all()

    synced = 0
    removed = 0
    by_teacher: Dict[object, Dict[str, TeacherClassroomAssignment]] = {}
    for ca in existing:
        by_teacher.setdefault(ca.teacher_id, {})[ca.classroom] = ca

    for tid in school_teacher_ids:
        rooms = desired.get(tid, {})
        cur = by_teacher.get(tid, {})
        for name, is_primary in rooms.items():
            ca = cur.get(name)
            if ca is None:
                db.add(TeacherClassroomAssignment(
                    teacher_id=tid,
                    classroom=name,
                    grade_level=_grade_from_classroom_name(name),
                    academic_year=academic_year,
                    semester=term,
                    is_primary=is_primary,
                ))
                synced += 1
            elif is_primary and not ca.is_primary:
                ca.is_primary = True
                synced += 1
        for name, ca in cur.items():
            if name not in rooms:
                await db.delete(ca)
                removed += 1

    await db.flush()
    return {"synced": synced, "removed": removed}


# ── grid batch save (four-pass, atomic, per-row soft-fail) ───────────────────
async def save_batch(
    db: AsyncSession,
    school_id,
    payload: BatchSaveRequest,
    created_by=None,
    created_by_name: Optional[str] = None,
) -> dict:
    """Upsert grid rows atomically (one DB transaction).

    Pass 1 — upsert ALL teachers first (each in its own savepoint, soft-fail)
    and register their identity keys in a batch map — so a row may reference a
    co-teacher that appears LATER in the same file (ไฟล์ตารางสอนจริง).
    Pass 2 — create a NEW term snapshot revision (versioning — ADR-0020 v4) +
    term assignments (fresh ta per teacher) + homeroom + subject per row.
    Pass 3 — insert children into the new tas (deduped), commit once.
    Old revisions keep their own rows untouched (ประวัติไม่หาย).
    """
    planned: List[dict] = []          # {ta, homeroom_classroom_id, subject}
    errors: List[dict] = []
    warnings: List[dict] = []
    new_teachers = 0
    batch_map: Dict[str, dict] = {"codes": {}, "names": {}}
    teachers_by_row: Dict[int, Teacher] = {}

    # ── Pass 1: teachers ────────────────────────────────────────────────────
    for idx, row in enumerate(payload.rows, start=1):
        row_warnings: List[str] = []
        try:
            async with db.begin_nested():
                dept = row.department or map_subject_to_department(row.subject_name)
                teacher, created = await _upsert_teacher_by_fields(
                    db, school_id, row.teacher_code, row.first_name, row.last_name,
                    email=row.email,
                    department=dept, program_type=row.program_type,
                    warnings_out=row_warnings,
                )
                teachers_by_row[idx] = teacher
                if created:
                    new_teachers += 1
            _register_teacher_in_batch(batch_map, teacher)
        except Exception as exc:
            errors.append({"row": idx, "message": str(exc)})
        warnings.extend({"row": idx, "message": w} for w in row_warnings)

    # ── Pass 2: snapshot revision + term assignments + homeroom + subject ───
    snapshot = await get_or_create_snapshot(
        db, school_id, payload.academic_year, payload.term,
        created_by=created_by, created_by_name=created_by_name,
        note=f"บันทึก {len(payload.rows)} แถว",
    )
    ta_by_teacher: Dict[str, TeacherTermAssignment] = {}
    for idx, row in enumerate(payload.rows, start=1):
        teacher = teachers_by_row.get(idx)
        if teacher is None:
            continue  # teacher failed in pass 1 — already reported
        row_warnings: List[str] = []
        try:
            async with db.begin_nested():
                dept = row.department or map_subject_to_department(row.subject_name)
                ta = ta_by_teacher.get(str(teacher.id))
                if ta is None:
                    ta = await _new_term_assignment_for_snapshot(
                        db, school_id, teacher, payload.academic_year, payload.term,
                        snapshot.id, department=dept, program_type=row.program_type,
                    )
                    # Flush the fresh TA inside THIS savepoint — otherwise a
                    # later row's autoflush would pull the still-pending TA
                    # into its own savepoint and a soft-fail rollback there
                    # would silently drop it (FK violation in pass 3).
                    await db.flush()
                    ta_by_teacher[str(teacher.id)] = ta

                homeroom_classroom_id = None
                if row.homeroom_classroom:
                    room, _ = await resolve_or_create_classroom(
                        db, school_id, row.homeroom_classroom,
                        payload.academic_year, payload.term, teacher.id,
                        room_type="homeroom",
                    )
                    homeroom_classroom_id = room.id

                subject = None
                lab_classroom_id = None
                if row.lab_classroom_name and row.lab_classroom_name.strip():
                    lab, _ = await resolve_or_create_classroom(
                        db, school_id, row.lab_classroom_name.strip(),
                        payload.academic_year, payload.term, teacher.id,
                        room_type="lab",
                    )
                    lab_classroom_id = lab.id
                if row.subject_code or row.classroom_name or row.subject_name:
                    if not (row.subject_name and row.classroom_name):
                        raise ValueError("ต้องระบุ ชื่อวิชา และห้องที่สอน ครบถ้วน (รหัสวิชา auto-generate ได้)")
                    room, _ = await resolve_or_create_classroom(
                        db, school_id, row.classroom_name,
                        payload.academic_year, payload.term, teacher.id,
                    )
                    secondary_teacher_id = None
                    if row.secondary_teacher_code:
                        sec = await _resolve_co_teacher(db, school_id, batch_map, row.secondary_teacher_code)
                        if not sec:
                            raise ValueError(f"ไม่พบครูร่วมสอน '{row.secondary_teacher_code}' ในโรงเรียนนี้ (ตรวจชื่อ/รหัสครู)")
                        secondary_teacher_id = sec
                    subject = {
                        "subject_code": await _resolve_subject_catalog_code(
                            db, school_id, row.subject_name, row.subject_code,
                            classroom_name=room.name,
                            subject_area=row.department,
                            teacher_id=teacher.id,
                            warnings_out=row_warnings,
                        ),
                        "subject_name": row.subject_name,
                        "classroom_id": room.id,
                        "periods_per_week": row.periods_per_week,
                        "is_double_period": row.is_double_period,
                        "secondary_teacher_id": secondary_teacher_id,
                        # v5 — grid carries single co-teacher; mirror into the
                        # canonical list so reads treat all rows uniformly.
                        "secondary_teacher_ids": [str(_u(secondary_teacher_id))] if secondary_teacher_id else None,
                        "lab_classroom_id": lab_classroom_id,
                    }

                planned.append({
                    "row": idx,
                    "ta_id": str(ta.id),
                    "homeroom_classroom_id": homeroom_classroom_id,
                    "subject": subject,
                })
        except Exception as exc:  # per-row soft-fail — savepoint rolled back
            errors.append({"row": idx, "message": str(exc)})
            # The TA created in this row's savepoint was rolled back — drop
            # the cached id so a later row of the same teacher builds a fresh
            # TA instead of referencing the dead one.
            if teacher is not None:
                ta_by_teacher.pop(str(teacher.id), None)
        warnings.extend({"row": idx, "message": w} for w in row_warnings)

    # Pass 3 — replace children of every affected term assignment.
    if planned:
        ta_ids = list({p["ta_id"] for p in planned})
        # Keep only TAs that actually persisted — a rolled-back savepoint can
        # silently drop one, and referencing it here would 500 the batch.
        existing_ta_ids = set(
            (await db.execute(
                select(TeacherTermAssignment.id).where(
                    TeacherTermAssignment.id.in_([_u(t) for t in ta_ids])
                )
            )).scalars().all()
        )
        valid_ta_ids = {str(t) for t in existing_ta_ids}
        skipped_rows = {
            p["row"] for p in planned if p["ta_id"] not in valid_ta_ids
        }
        if skipped_rows:
            errors.extend(
                {"row": r, "message": "term assignment ถูกยกเลิกจากแถวก่อนหน้า — ลองนำเข้าใหม่อีกครั้ง"}
                for r in sorted(skipped_rows)
            )
            planned = [p for p in planned if p["ta_id"] in valid_ta_ids]
            ta_ids = [t for t in ta_ids if t in valid_ta_ids]
        # delete old children
        for tid in ta_ids:
            await db.execute(
                TeacherHomeroomAssignment.__table__.delete().where(
                    TeacherHomeroomAssignment.term_assignment_id == _u(tid)
                )
            )
            await db.execute(
                TeacherSubjectAssignment.__table__.delete().where(
                    TeacherSubjectAssignment.term_assignment_id == _u(tid)
                )
            )
        # insert new children (deduped; per-row savepoint — a bad row
        # soft-fails instead of 500-ing the whole batch)
        seen_home: set = set()
        seen_subj: set = set()
        for p in planned:
            try:
                async with db.begin_nested():
                    if p["homeroom_classroom_id"]:
                        key = (p["ta_id"], str(p["homeroom_classroom_id"]))
                        if key not in seen_home:
                            seen_home.add(key)
                            db.add(TeacherHomeroomAssignment(
                                term_assignment_id=_u(p["ta_id"]),
                                classroom_id=_u(p["homeroom_classroom_id"]),
                                is_primary=True,
                            ))
                    if p["subject"]:
                        s = p["subject"]
                        key = (p["ta_id"], str(s["classroom_id"]), s["subject_code"])
                        if key not in seen_subj:
                            seen_subj.add(key)
                            db.add(TeacherSubjectAssignment(
                                term_assignment_id=_u(p["ta_id"]),
                                subject_code=s["subject_code"],
                                subject_name=s["subject_name"],
                                classroom_id=_u(s["classroom_id"]),
                                periods_per_week=s["periods_per_week"],
                                is_double_period=s["is_double_period"],
                                secondary_teacher_id=_u(s["secondary_teacher_id"]) if s["secondary_teacher_id"] else None,
                                secondary_teacher_ids=s.get("secondary_teacher_ids"),
                                lab_classroom_id=_u(s["lab_classroom_id"]) if s.get("lab_classroom_id") else None,
                            ))
                    await db.flush()
            except Exception as exc:  # per-row soft-fail
                errors.append({"row": p["row"], "message": str(exc)})

    await db.flush()
    await sync_classroom_projection(db, school_id, payload.academic_year, payload.term)
    await db.commit()
    return {
        "saved_teachers": new_teachers,
        "saved_assignments": len(planned),
        "errors": errors,
        "warnings": warnings,
    }


# ── clone term ───────────────────────────────────────────────────────────────
async def clone_term(
    db: AsyncSession,
    school_id,
    req: CloneTermRequest,
    created_by=None,
    created_by_name: Optional[str] = None,
) -> dict:
    """1-click duplicate of a whole term's assignments.

    Creates a NEW snapshot revision of the target term (v1 ถ้ายังไม่มี —
    ADR-0020 v4) and copies every active source teacher into it. Teachers that
    already have a row in the target term's LATEST revision are skipped.
    """
    if req.source_year == req.target_year and req.source_term == req.target_term:
        raise ValueError("Source และ Target ต้องไม่ใช่เทอมเดียวกัน")

    source = (
        await db.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.academic_year == req.source_year,
                TeacherTermAssignment.term == req.source_term,
                TeacherTermAssignment.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    if not source:
        return {"cloned_teachers": 0, "cloned_assignments": 0, "target_exists": 0, "skipped_inactive": 0, "skipped_teachers": []}

    # Teachers already in the target's LATEST revision — skip (ไม่ทับการแก้ล่าสุด)
    latest_target = await latest_snapshot(db, school_id, req.target_year, req.target_term)
    existing_target_ids: set = set()
    if latest_target is not None:
        rows = (
            await db.execute(
                select(TeacherTermAssignment.teacher_id).where(
                    TeacherTermAssignment.school_id == school_id,
                    TeacherTermAssignment.snapshot_id == latest_target.id,
                )
            )
        ).scalars().all()
        existing_target_ids = {str(t) for t in rows}

    target_snapshot = await get_or_create_snapshot(
        db, school_id, req.target_year, req.target_term,
        created_by=created_by, created_by_name=created_by_name,
        note=f"โคลนจากเทอม {req.source_term}/{req.source_year}",
    )

    cloned_teachers = 0
    cloned_assignments = 0
    target_exists = 0
    skipped_inactive = 0
    skipped_teachers: List[str] = []

    # Classroom name lookup — cloned children re-resolve each classroom in the
    # TARGET (year, term) so a "ม.4/1" in term 2 points at the term-2 row
    # (classrooms are scoped by semester), creating it if missing.
    classrooms = (
        await db.execute(select(Classroom).where(Classroom.school_id == school_id))
    ).scalars().all()
    classroom_map = {c.id: c for c in classrooms}

    async def _target_room(src_classroom_id) -> uuid.UUID:
        src = classroom_map.get(src_classroom_id)
        if src is None:
            return src_classroom_id
        room, _ = await resolve_or_create_classroom(
            db, school_id, src.name, req.target_year, req.target_term, ta.teacher_id,
        )
        return room.id

    for ta in source:
        teacher = (
            await db.execute(
                select(Teacher).where(
                    Teacher.id == ta.teacher_id,
                    Teacher.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
        if not teacher:
            skipped_inactive += 1
            skipped_teachers.append(str(ta.teacher_id))
            continue
        if str(ta.teacher_id) in existing_target_ids:
            target_exists += 1
            skipped_teachers.append(str(ta.teacher_id))
            continue

        new_ta = TeacherTermAssignment(
            school_id=school_id,
            teacher_id=ta.teacher_id,
            snapshot_id=target_snapshot.id,
            academic_year=req.target_year,
            term=req.target_term,
            department=ta.department,
            program_type=ta.program_type,
            max_weekly_periods=ta.max_weekly_periods,
        )
        db.add(new_ta)
        await db.flush()
        for h in ta.homeroom_assignments:
            db.add(TeacherHomeroomAssignment(
                term_assignment_id=new_ta.id,
                classroom_id=await _target_room(h.classroom_id),
                is_primary=h.is_primary,
            ))
        for s in ta.subject_assignments:
            db.add(TeacherSubjectAssignment(
                term_assignment_id=new_ta.id,
                subject_code=s.subject_code,
                subject_name=s.subject_name,
                classroom_id=await _target_room(s.classroom_id),
                periods_per_week=s.periods_per_week,
                is_double_period=s.is_double_period,
                secondary_teacher_id=s.secondary_teacher_id,
                secondary_teacher_ids=s.secondary_teacher_ids,
                lab_classroom_id=await _target_room(s.lab_classroom_id) if s.lab_classroom_id else None,
            ))
        cloned_teachers += 1
        cloned_assignments += len(ta.subject_assignments)

    await db.flush()
    await sync_classroom_projection(db, school_id, req.target_year, req.target_term)
    await db.commit()
    return {
        "cloned_teachers": cloned_teachers,
        "cloned_assignments": cloned_assignments,
        "target_exists": target_exists,
        "skipped_inactive": skipped_inactive,
        "skipped_teachers": skipped_teachers,
    }


# ── single teacher CRUD (TeacherFormModal) ───────────────────────────────────
async def save_single(
    db: AsyncSession,
    school_id,
    payload: SingleSaveRequest,
    created_by=None,
    created_by_name: Optional[str] = None,
) -> dict:
    t = payload.teacher
    roles = t.academic_roles if "academic_roles" in t.model_fields_set else None
    teacher, created = await _upsert_teacher_by_fields(
        db, school_id,
        t.teacher_code, t.first_name, t.last_name,
        email=t.email, department=t.department,
        program_type=t.program_type, academic_rank=t.academic_rank,
        title=t.title, academic_roles=roles, status=t.status,
        employee_id=t.employee_id,
    )
    prior_snapshot = await latest_snapshot(db, school_id, payload.academic_year, payload.term)
    # versioning (ADR-0020 v4): สร้าง snapshot revision + ta ใหม่เสมอ
    snapshot = await get_or_create_snapshot(
        db, school_id, payload.academic_year, payload.term,
        created_by=created_by, created_by_name=created_by_name, note="บันทึกครูเดี่ยว",
    )
    ta = await _new_term_assignment_for_snapshot(
        db, school_id, teacher, payload.academic_year, payload.term, snapshot.id,
        department=payload.teacher.department, program_type=payload.teacher.program_type,
    )
    await _carry_over_snapshot_teachers(db, school_id, prior_snapshot, snapshot, teacher.id)
    if payload.homeroom_classroom:
        room, _ = await resolve_or_create_classroom(
            db, school_id, payload.homeroom_classroom,
            payload.academic_year, payload.term, teacher.id,
        )
        db.add(TeacherHomeroomAssignment(term_assignment_id=ta.id, classroom_id=room.id, is_primary=True))
    saved_subjects = 0
    for s in payload.subjects:
        room, _ = await resolve_or_create_classroom(
            db, school_id, s.classroom_name,
            payload.academic_year, payload.term, teacher.id,
        )
        # v5 — multi co-teacher: secondary_teacher_codes is canonical;
        # legacy single code stays as a fallback entry.
        co_codes = list(getattr(s, "secondary_teacher_codes", []) or [])
        if not co_codes and s.secondary_teacher_code:
            co_codes = [s.secondary_teacher_code]
        co_ids: List[str] = []
        for code in co_codes:
            if not (code or "").strip():
                continue
            sec = await find_teacher_by_code(db, school_id, code.strip())
            if not sec:
                raise ValueError(f"ไม่พบครูร่วมสอน รหัส {code} ในโรงเรียนนี้")
            co_ids.append(str(sec.id))
        secondary_teacher_id = uuid.UUID(co_ids[0]) if co_ids else None
        lab_id = None
        lab_name = getattr(s, "lab_classroom_name", None)
        if lab_name:
            lab, _ = await resolve_or_create_classroom(
                db, school_id, lab_name,
                payload.academic_year, payload.term, teacher.id,
                room_type="lab",
            )
            lab_id = lab.id
        db.add(TeacherSubjectAssignment(
            term_assignment_id=ta.id,
            subject_code=await _resolve_subject_catalog_code(
                db, school_id, s.subject_name, s.subject_code,
                classroom_name=room.name,
                subject_area=payload.teacher.department,
                teacher_id=teacher.id,
            ),
            subject_name=s.subject_name,
            classroom_id=room.id,
            periods_per_week=s.periods_per_week,
            is_double_period=s.is_double_period,
            secondary_teacher_id=secondary_teacher_id,
            secondary_teacher_ids=co_ids or None,
            lab_classroom_id=lab_id,
        ))
        saved_subjects += 1
    await db.flush()
    await sync_classroom_projection(db, school_id, payload.academic_year, payload.term)
    await db.commit()
    return {"teacher_id": str(teacher.id), "term_assignment_id": str(ta.id), "saved_subjects": saved_subjects}


# ── two-tier entry flow: Step 1 profile / Step 2 assignments ────────────────
async def save_profile(
    db: AsyncSession,
    school_id,
    payload: ProfileSaveRequest,
    created_by=None,
    created_by_name: Optional[str] = None,
) -> dict:
    """Step 1 — upsert teacher profile + replace homeroom duties.

    Profile fields write straight to ``teachers`` (no versioning). A new
    snapshot revision is created ONLY when homeroom state can change: the
    teacher already has a ta in this (year, term), or homerooms were
    provided. Subject children carry over from the prior revision so a
    profile save never wipes the workload.
    """
    t = payload.teacher
    roles = t.academic_roles if "academic_roles" in t.model_fields_set else None
    teacher, created = await _upsert_teacher_by_fields(
        db, school_id,
        t.teacher_code, t.first_name, t.last_name,
        email=t.email, department=t.department,
        program_type=t.program_type, academic_rank=t.academic_rank,
        title=t.title, academic_roles=roles, status=t.status,
        employee_id=t.employee_id,
    )

    homeroom_names = [n.strip() for n in payload.homeroom_classrooms if (n or "").strip()]
    prior_snapshot = await latest_snapshot(db, school_id, payload.academic_year, payload.term)
    prior_ta = await _latest_ta_with_children(
        db, school_id, teacher.id, payload.academic_year, payload.term,
    )
    if not homeroom_names and prior_ta is None:
        # profile-only save — ไม่แตะเทอม ไม่สร้าง revision
        await db.commit()
        return {
            "teacher_id": str(teacher.id),
            "term_assignment_id": None,
            "homeroom_saved": 0,
            "revision_no": None,
        }

    snapshot = await get_or_create_snapshot(
        db, school_id, payload.academic_year, payload.term,
        created_by=created_by, created_by_name=created_by_name, note="บันทึกโปรไฟล์ครู",
    )
    ta = await _new_term_assignment_for_snapshot(
        db, school_id, teacher, payload.academic_year, payload.term, snapshot.id,
        department=payload.teacher.department, program_type=payload.teacher.program_type,
    )
    await _carry_over_snapshot_teachers(db, school_id, prior_snapshot, snapshot, teacher.id)
    rooms = await _resolve_classrooms_by_names(
        db, school_id, homeroom_names, payload.academic_year, payload.term, teacher.id,
        room_type="homeroom",
    )
    homeroom_saved = await _replace_homeroom_children(db, ta, rooms)
    if prior_ta is not None:
        _copy_children(db, prior_ta, ta, homerooms=False, subjects=True)

    await db.flush()
    await sync_classroom_projection(db, school_id, payload.academic_year, payload.term)
    await db.commit()
    return {
        "teacher_id": str(teacher.id),
        "term_assignment_id": str(ta.id),
        "homeroom_saved": homeroom_saved,
        "revision_no": snapshot.revision_no,
    }


async def save_teacher_assignments(
    db: AsyncSession,
    school_id,
    teacher_id,
    payload: AssignmentSaveRequest,
    created_by=None,
    created_by_name: Optional[str] = None,
) -> dict:
    """Step 2 — replace the teacher's subject load for one (year, term).

    Each SubjectAssignmentIn row carries ``classrooms: List[str]`` — expanded
    to one flat row per classroom. ``homeroom_classrooms=None`` keeps the
    prior revision's homeroom duties (the drawer does not manage them).
    """
    teacher = (
        await db.execute(
            select(Teacher).where(
                Teacher.id == _u(teacher_id),
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not teacher:
        raise ValueError("ไม่พบครูในโรงเรียนนี้")

    prior_snapshot = await latest_snapshot(db, school_id, payload.academic_year, payload.term)
    prior_ta = await _latest_ta_with_children(
        db, school_id, teacher.id, payload.academic_year, payload.term,
    )
    snapshot = await get_or_create_snapshot(
        db, school_id, payload.academic_year, payload.term,
        created_by=created_by, created_by_name=created_by_name, note="จัดการภาระงานสอน",
    )
    ta = await _new_term_assignment_for_snapshot(
        db, school_id, teacher, payload.academic_year, payload.term, snapshot.id,
    )
    await _carry_over_snapshot_teachers(db, school_id, prior_snapshot, snapshot, teacher.id)

    if payload.homeroom_classrooms is not None:
        rooms = await _resolve_classrooms_by_names(
            db, school_id, payload.homeroom_classrooms,
            payload.academic_year, payload.term, teacher.id,
            room_type="homeroom",
        )
        await _replace_homeroom_children(db, ta, rooms)
    elif prior_ta is not None:
        _copy_children(db, prior_ta, ta, homerooms=True, subjects=False)

    flat_rows: List[dict] = []
    for s in payload.subjects:
        # v5 — multi co-teacher: secondary_teacher_codes[] is canonical,
        # legacy single code fills in as the first entry.
        co_codes = list(s.secondary_teacher_codes or [])
        if not co_codes and s.secondary_teacher_code:
            co_codes = [s.secondary_teacher_code]
        co_ids: List[str] = []
        for code in co_codes:
            if not (code or "").strip():
                continue
            sec = await find_teacher_by_code(db, school_id, code.strip())
            if not sec:
                raise ValueError(f"ไม่พบครูร่วมสอน รหัส {code} ในโรงเรียนนี้")
            co_ids.append(str(sec.id))
        secondary_teacher_id = uuid.UUID(co_ids[0]) if co_ids else None
        # v2 — ห้องปฏิบัติการ (resolve/auto-create by name)
        lab_id = None
        if s.lab_classroom_name and s.lab_classroom_name.strip():
            lab, _ = await resolve_or_create_classroom(
                db, school_id, s.lab_classroom_name.strip(),
                payload.academic_year, payload.term, teacher.id,
                room_type="lab",
            )
            lab_id = lab.id
        rooms = await _resolve_classrooms_by_names(
            db, school_id, s.classrooms, payload.academic_year, payload.term, teacher.id,
            room_type="homeroom",
        )
        for room in rooms:
            flat_rows.append({
                "subject_code": await _resolve_subject_catalog_code(
                    db, school_id, s.subject_name, s.subject_code,
                    classroom_name=room.name,
                    teacher_id=teacher.id,
                ),
                "subject_name": s.subject_name,
                "classroom_id": room.id,
                "periods_per_week": s.periods_per_week,
                "is_double_period": s.is_double_period,
                "secondary_teacher_id": secondary_teacher_id,
                "secondary_teacher_ids": co_ids or None,
                "lab_classroom_id": lab_id,
            })
    saved_subjects = _insert_subject_rows(db, ta, flat_rows)

    await db.flush()
    await sync_classroom_projection(db, school_id, payload.academic_year, payload.term)
    await db.commit()
    return {
        "teacher_id": str(teacher.id),
        "term_assignment_id": str(ta.id),
        "saved_subjects": saved_subjects,
        "total_periods": sum(r["periods_per_week"] for r in flat_rows),
        "revision_no": snapshot.revision_no,
    }


# ── merge duplicate teachers (ADR-0020 v3 — แก้ชื่อผิดแล้วรวมภาระงาน) ─────────
async def merge_teachers(
    db: AsyncSession,
    school_id,
    target_id,
    source_ids: List[str],
) -> dict:
    """Merge duplicate teachers into one canonical target.

    - term snapshots: target ยังไม่มี (year, term) → ย้ายทั้ง snapshot; มีทั้งคู่
      → deep-merge children (subject/homeroom ตาม unique key, ข้ามซ้ำ + นับ)
    - TeacherClassroomAssignment → ย้าย (ข้ามซ้ำ)
    - user_id (1:1) → ย้ายเฉพาะเมื่อ target ยังไม่มี
    - source → soft-delete (is_active=False)
    """
    target = (
        await db.execute(
            select(Teacher).where(
                Teacher.id == _u(target_id),
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not target:
        raise ValueError("ไม่พบครูเป้าหมาย (target) ในโรงเรียนนี้")

    target_tas = {
        (ta.snapshot_id, ta.academic_year, ta.term): ta
        for ta in (
            await db.execute(
                select(TeacherTermAssignment).where(
                    TeacherTermAssignment.teacher_id == target.id
                )
            )
        ).scalars().all()
    }

    result = {
        "moved_snapshots": 0,
        "merged_children": 0,
        "skipped_children": 0,
        "moved_classrooms": 0,
        "moved_user": False,
        "deleted_sources": 0,
    }

    for sid in source_ids:
        source = (
            await db.execute(
                select(Teacher).where(
                    Teacher.id == _u(sid),
                    Teacher.school_id == school_id,
                    Teacher.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
        if not source or source.id == target.id:
            continue

        # 1) term snapshots + children
        source_tas = (
            await db.execute(
                select(TeacherTermAssignment)
                .options(
                    selectinload(TeacherTermAssignment.homeroom_assignments),
                    selectinload(TeacherTermAssignment.subject_assignments),
                )
                .where(TeacherTermAssignment.teacher_id == source.id)
            )
        ).scalars().all()
        for ta in source_tas:
            # รวมทีละ revision: target มี ta ใน snapshot เดียวกัน + (year, term) ไหม
            key = (ta.snapshot_id, ta.academic_year, ta.term)
            tta = target_tas.get(key)
            if tta is None:
                ta.teacher_id = target.id
                target_tas[key] = ta
                result["moved_snapshots"] += 1
                continue
            # deep-merge children into target snapshot
            for s in ta.subject_assignments:
                exists = (
                    await db.execute(
                        select(TeacherSubjectAssignment).where(
                            TeacherSubjectAssignment.term_assignment_id == tta.id,
                            TeacherSubjectAssignment.classroom_id == s.classroom_id,
                            TeacherSubjectAssignment.subject_code == s.subject_code,
                        )
                    )
                ).scalar_one_or_none()
                if exists is not None:
                    result["skipped_children"] += 1
                    continue
                db.add(TeacherSubjectAssignment(
                    term_assignment_id=tta.id,
                    subject_code=s.subject_code,
                    subject_name=s.subject_name,
                    classroom_id=s.classroom_id,
                    periods_per_week=s.periods_per_week,
                    is_double_period=s.is_double_period,
                    secondary_teacher_id=s.secondary_teacher_id,
                    secondary_teacher_ids=s.secondary_teacher_ids,
                    lab_classroom_id=s.lab_classroom_id,
                ))
                result["merged_children"] += 1
            for h in ta.homeroom_assignments:
                exists = (
                    await db.execute(
                        select(TeacherHomeroomAssignment).where(
                            TeacherHomeroomAssignment.term_assignment_id == tta.id,
                            TeacherHomeroomAssignment.classroom_id == h.classroom_id,
                        )
                    )
                ).scalar_one_or_none()
                if exists is not None:
                    result["skipped_children"] += 1
                    continue
                db.add(TeacherHomeroomAssignment(
                    term_assignment_id=tta.id,
                    classroom_id=h.classroom_id,
                    is_primary=h.is_primary,
                ))
                result["merged_children"] += 1

        # 2) classroom assignments
        for ca in (
            await db.execute(
                select(TeacherClassroomAssignment).where(
                    TeacherClassroomAssignment.teacher_id == source.id
                )
            )
        ).scalars().all():
            dup = (
                await db.execute(
                    select(TeacherClassroomAssignment).where(
                        TeacherClassroomAssignment.teacher_id == target.id,
                        TeacherClassroomAssignment.classroom == ca.classroom,
                        TeacherClassroomAssignment.academic_year == ca.academic_year,
                        TeacherClassroomAssignment.semester == ca.semester,
                    )
                )
            ).scalar_one_or_none()
            if dup is None:
                ca.teacher_id = target.id
                result["moved_classrooms"] += 1

        # 3) user link (1:1 — only if target has none)
        if source.user_id is not None and target.user_id is None:
            target.user_id = source.user_id
            result["moved_user"] = True

        source.is_active = False
        result["deleted_sources"] += 1

    await db.commit()
    return result


# ── permanent delete (ลบถาวร — ADR-0020 v4) ─────────────────────────────────
async def delete_teacher(db: AsyncSession, school_id, teacher_id) -> dict:
    """ลบถาวร: ลบครู + term assignments + children + classroom assignments.

    ต่างจาก deactivate (soft — ปิดใช้งาน) — ใช้เมื่อต้องการลบข้อมูลจริง ๆ.
    ลบแบบ explicit ตามลำดับ (children → tas → classroom assignments → teacher)
    เพื่อเลี่ยง ORM cascade ที่ async/SQLite FK ไม่เสถียร.
    term_snapshots ยังอยู่เป็นประวัติเทอม.
    """
    teacher = (
        await db.execute(
            select(Teacher).where(
                Teacher.id == _u(teacher_id),
                Teacher.school_id == school_id,
            )
        )
    ).scalar_one_or_none()
    if not teacher:
        raise ValueError("ไม่พบครูในโรงเรียนนี้")

    # UUID both-format (AGENTS 9): raw SQL on SQLite stores 32-hex — pass .hex
    teacher_key = teacher.id.hex if hasattr(teacher.id, "hex") else str(teacher.id).replace("-", "")
    ta_ids = [
        t.hex if hasattr(t, "hex") else str(t).replace("-", "")
        for t in (
            await db.execute(
                select(TeacherTermAssignment.id).where(
                    TeacherTermAssignment.teacher_id == teacher.id
                )
            )
        ).scalars().all()
    ]
    if ta_ids:
        ids_param = bindparam("ids", expanding=True)
        await db.execute(
            sa_text(
                "DELETE FROM teacher_subject_assignments WHERE term_assignment_id IN :ids"
            ).bindparams(ids_param),
            {"ids": ta_ids},
        )
        await db.execute(
            sa_text(
                "DELETE FROM teacher_homeroom_assignments WHERE term_assignment_id IN :ids"
            ).bindparams(ids_param),
            {"ids": ta_ids},
        )
        await db.execute(
            sa_text("DELETE FROM teacher_term_assignments WHERE id IN :ids").bindparams(ids_param),
            {"ids": ta_ids},
        )
    await db.execute(
        sa_text("DELETE FROM teacher_classroom_assignments WHERE teacher_id = :tid"),
        {"tid": teacher_key},
    )
    # Re-point classrooms owned by this teacher (classrooms are shared
    # structure — FKs must not break). Keeper = first other active teacher;
    # if none remains, the classrooms are deleted too.
    keeper = (
        await db.execute(
            select(Teacher.id)
            .where(
                Teacher.school_id == school_id,
                Teacher.id != teacher.id,
                Teacher.is_active == True,  # noqa: E712
            )
            .order_by(Teacher.created_at)
        )
    ).scalars().first()
    if keeper is not None:
        keeper_key = keeper.hex if hasattr(keeper, "hex") else str(keeper).replace("-", "")
        await db.execute(
            sa_text("UPDATE classrooms SET teacher_id = :keeper WHERE teacher_id = :tid"),
            {"keeper": keeper_key, "tid": teacher_key},
        )
    else:
        await db.execute(
            sa_text("DELETE FROM classrooms WHERE teacher_id = :tid"),
            {"tid": teacher_key},
        )
    await db.execute(
        sa_text("DELETE FROM teachers WHERE id = :tid"),
        {"tid": teacher_key},
    )
    await db.commit()
    return {"deleted": str(teacher.id)}


# ── Phase-2 seam (not wired in V1 — ADR-0020) ────────────────────────────────
async def sync_lesson_blocks(db: AsyncSession, school_id, academic_year: str, term: str) -> dict:
    """Propagate subject assignments into TimetableLessonBlock.

    Deferred to Phase 2: TimetableLessonBlock has no year/term scoping today,
    so cross-term sync would need a schema change + solver/preflight updates.
    """
    return {
        "synced": 0,
        "skipped_reason": "phase-2 seam — TimetableLessonBlock lacks year/term scoping (ADR-0020)",
    }


# ── ตารางครูเวร (contract v6 — soft-delete ตาม PDPA) ─────────────────────────
from plugins.kru.staff.models import DutyLocation, SchoolActivity, TeacherDuty  # noqa: E402
from plugins.kru.staff.schemas import BulkDutyRequest, DutyIn  # noqa: E402

_DAY_TOKENS = {"จันทร์": 1, "อังคาร": 2, "พุธ": 3, "พฤหัส": 4, "ศุกร์": 5, "เสาร์": 6, "อาทิตย์": 7}


def _derive_day(duty_date: Optional[str]) -> Optional[int]:
    """ชื่อวัน/วันที่ → day 1-7 (best-effort; None ถ้าไม่รู้จัก)."""
    if not duty_date:
        return None
    text = duty_date.strip()
    for token, num in _DAY_TOKENS.items():
        if token in text:
            return num
    return None


async def resolve_or_create_duty_location(
    db: AsyncSession, school_id, name: Optional[str],
) -> Optional[DutyLocation]:
    """Exact-name lookup; auto-create (mock parity) — unique (school_id, name)."""
    if not (name or "").strip():
        return None
    name = name.strip()
    loc = (
        await db.execute(
            select(DutyLocation).where(
                DutyLocation.school_id == school_id,
                func.lower(DutyLocation.name) == name.lower(),
            )
        )
    ).scalar_one_or_none()
    if loc:
        if not loc.is_active:
            loc.is_active = True
            await db.flush()
        return loc
    loc = DutyLocation(school_id=school_id, name=name)
    db.add(loc)
    await db.flush()
    return loc


async def _resolve_duty_teacher(db: AsyncSession, school_id, item: DutyIn) -> Teacher:
    """ครูเวร resolve: teacher_code → exact full name (deterministic เท่านั้น)."""
    if item.teacher_code and item.teacher_code.strip():
        t = await find_teacher_by_code(db, school_id, item.teacher_code.strip())
        if t:
            return t
        raise ValueError(f"ไม่พบครูรหัส '{item.teacher_code}' ในโรงเรียนนี้")
    if item.teacher_name and item.teacher_name.strip():
        name = re.sub(r"\s+", " ", item.teacher_name.strip())
        t = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school_id,
                    Teacher.is_active == True,  # noqa: E712
                    func.lower(func.concat(Teacher.first_name, " ", Teacher.last_name)) == name.lower(),
                )
            )
        ).scalar_one_or_none()
        if t:
            return t
        raise ValueError(f"ไม่พบครูชื่อ '{item.teacher_name}' ในโรงเรียนนี้")
    raise ValueError("ต้องระบุ teacher_code หรือ teacher_name")


def _duty_to_read(d: TeacherDuty, teacher: Teacher, loc: Optional[DutyLocation]) -> dict:
    return {
        "id": str(d.id),
        "teacher_id": str(d.teacher_id),
        "teacher_code": teacher.teacher_code,
        "teacher_name": teacher.full_name,
        "location_id": str(d.location_id) if d.location_id else None,
        "location": loc.name if loc else None,
        "time_slot": d.time_slot,
        "duty_date": d.duty_date,
        "day": d.day,
        "notes": d.notes,
        "is_active": bool(d.is_active),
    }


async def list_duties(
    db: AsyncSession, school_id, academic_year: str, term: str,
) -> dict:
    rows = (
        await db.execute(
            select(TeacherDuty)
            .options(
                selectinload(TeacherDuty.teacher),
                selectinload(TeacherDuty.location),
            )
            .where(
                TeacherDuty.school_id == school_id,
                TeacherDuty.academic_year == academic_year,
                TeacherDuty.term == term,
                TeacherDuty.is_active == True,  # noqa: E712
            )
            .order_by(TeacherDuty.day, TeacherDuty.time_slot, TeacherDuty.created_at)
        )
    ).scalars().all()
    return {
        "items": [_duty_to_read(d, d.teacher, d.location) for d in rows],
        "total": len(rows),
    }


async def save_duty(
    db: AsyncSession, school_id, academic_year: str, term: str,
    duty: DutyIn,
) -> dict:
    """Create/update one duty row — soft-delete semantics preserved."""
    teacher = await _resolve_duty_teacher(db, school_id, duty)
    loc = await resolve_or_create_duty_location(db, school_id, duty.location)
    day = duty.day if duty.day is not None else _derive_day(duty.duty_date)
    if duty.id:
        existing = (
            await db.execute(
                select(TeacherDuty).where(
                    TeacherDuty.id == _u(duty.id),
                    TeacherDuty.school_id == school_id,
                )
            )
        ).scalar_one_or_none()
        if existing:
            existing.teacher_id = teacher.id
            existing.location_id = loc.id if loc else None
            existing.time_slot = duty.time_slot
            existing.duty_date = duty.duty_date
            existing.day = day
            existing.notes = duty.notes
            existing.is_active = True
            await db.commit()
            return {"id": str(existing.id), "created": False}
    row = TeacherDuty(
        school_id=school_id,
        teacher_id=teacher.id,
        location_id=loc.id if loc else None,
        academic_year=academic_year,
        term=term,
        time_slot=duty.time_slot,
        duty_date=duty.duty_date,
        day=day,
        notes=duty.notes,
    )
    db.add(row)
    await db.commit()
    return {"id": str(row.id), "created": True}


async def bulk_create_duties(
    db: AsyncSession, school_id, payload: BulkDutyRequest,
) -> dict:
    """Paste/import many duty rows — per-row soft-fail (matches save_batch)."""
    created = 0
    errors: List[dict] = []
    warnings: List[dict] = []
    for idx, item in enumerate(payload.items, start=1):
        sp = await db.begin_nested()
        try:
            teacher = await _resolve_duty_teacher(db, school_id, item)
            known_loc = None
            if item.location and item.location.strip():
                known_loc = (
                    await db.execute(
                        select(DutyLocation).where(
                            DutyLocation.school_id == school_id,
                            func.lower(DutyLocation.name) == item.location.strip().lower(),
                        )
                    )
                ).scalar_one_or_none()
            loc = await resolve_or_create_duty_location(db, school_id, item.location)
            if item.location and item.location.strip() and known_loc is None and loc:
                warnings.append({"row": idx, "message": f"สร้างจุดเวรใหม่ '{loc.name}'"})
            day = item.day if item.day is not None else _derive_day(item.duty_date)
            db.add(TeacherDuty(
                school_id=school_id,
                teacher_id=teacher.id,
                location_id=loc.id if loc else None,
                academic_year=payload.academic_year,
                term=payload.term,
                time_slot=item.time_slot,
                duty_date=item.duty_date,
                day=day,
                notes=item.notes,
            ))
            created += 1
        except Exception as exc:
            await sp.rollback()
            errors.append({"row": idx, "message": str(exc)})
    await db.commit()
    return {"created": created, "skipped": len(errors), "errors": errors, "warnings": warnings}


async def delete_duty(db: AsyncSession, school_id, duty_id: str) -> dict:
    """Soft-delete (PDPA) — keeps the row for audit."""
    row = (
        await db.execute(
            select(TeacherDuty).where(
                TeacherDuty.id == _u(duty_id),
                TeacherDuty.school_id == school_id,
            )
        )
    ).scalar_one_or_none()
    if not row:
        raise ValueError("ไม่พบรายการเวรนี้")
    row.is_active = False
    await db.commit()
    return {"deleted": str(row.id)}


# ── ทะเบียนห้องเรียน (rooms registry → classrooms, additive fields) ────────────
async def list_rooms(
    db: AsyncSession, school_id, academic_year: str, semester: str,
) -> dict:
    """All active classrooms for the term + registry fields (room_type/building…)."""
    rows = (
        await db.execute(
            select(Classroom, Teacher)
            .join(Teacher, Teacher.id == Classroom.teacher_id, isouter=True)
            .where(
                Classroom.school_id == school_id,
                Classroom.academic_year == academic_year,
                Classroom.semester == semester,
            )
            .order_by(Classroom.name)
        )
    ).all()
    items = [
        {
            "id": str(c.id),
            "name": c.name,
            "room_type": c.room_type,
            "grade_level": c.grade_level,
            "building": c.building,
            "floor": c.floor,
            "tags": c.tags,
            "teacher_id": str(c.teacher_id) if c.teacher_id else None,
            "teacher_name": f"{t.first_name} {t.last_name}".strip() if t else None,
            "teacher_code": t.teacher_code if t else None,
            "class_size": c.class_size,
            "academic_year": c.academic_year,
            "semester": c.semester,
            "is_active": c.is_active,
        }
        for c, t in rows
    ]
    # used_grades + usages — ระดับชั้น/วิชา/ครู ที่ห้องนี้ถูกใช้สอนจริง
    # (badge หลายชั้น + แถวย่อ-ขยาย): lab/special อ้าง lab_classroom_id,
    # homeroom อ้าง classroom_id
    room_ids = [c.id for c, _ in rows]
    used: dict[str, set[int]] = {}
    usages: dict[str, dict[tuple, dict]] = {}
    if room_ids:
        res = await db.execute(
            select(
                TeacherSubjectAssignment.lab_classroom_id,
                TeacherSubjectAssignment.classroom_id,
                TeacherSubjectAssignment.subject_name,
                TeacherSubjectAssignment.periods_per_week,
                Classroom.grade_level,
                Teacher.first_name,
                Teacher.last_name,
                Teacher.teacher_code,
            )
            .join(Classroom, Classroom.id == TeacherSubjectAssignment.classroom_id)
            .join(TeacherTermAssignment, TeacherTermAssignment.id == TeacherSubjectAssignment.term_assignment_id)
            .join(Teacher, Teacher.id == TeacherTermAssignment.teacher_id)
            .where(
                or_(
                    TeacherSubjectAssignment.lab_classroom_id.in_(room_ids),
                    TeacherSubjectAssignment.classroom_id.in_(room_ids),
                ),
                Classroom.grade_level.isnot(None),
            )
        )
        for lab_id, taught_room_id, subj, periods, gl, fn, ln, code in res.all():
            for target in (lab_id, taught_room_id):
                if target is None or str(target) not in [str(x) for x in room_ids]:
                    continue
                key = (str(target), int(gl), subj or "", f"{fn or ''} {ln or ''}".strip(), code or "")
                row = usages.setdefault(str(target), {})
                d = row.setdefault(key, {"grade_level": int(gl), "subject_name": subj or "",
                                         "teacher_name": f"{fn or ''} {ln or ''}".strip() or None,
                                         "teacher_code": code or None, "periods_per_week": 0})
                d["periods_per_week"] += int(periods or 0)
                used.setdefault(str(target), set()).add(int(gl))
    for it in items:
        grades = used.get(it["id"])
        it["used_grades"] = sorted(grades) if grades else []
        it["usages"] = sorted(usages.get(it["id"], {}).values(),
                              key=lambda d: (d["grade_level"] or 0, d["subject_name"] or "", d["teacher_name"] or ""))
    return {"items": items, "total": len(items)}


async def save_room(
    db: AsyncSession, school_id, academic_year: str, semester: str, room,
) -> dict:
    """Create/update one classroom registry row (teacher_code → teacher_id)."""
    teacher_id = None
    if room.teacher_code:
        t = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school_id,
                    Teacher.teacher_code == room.teacher_code,
                )
            )
        ).scalar_one_or_none()
        if not t:
            raise ValueError(f"ไม่พบรหัสครู {room.teacher_code}")
        teacher_id = t.id
    elif room.teacher_name and room.teacher_name.strip():
        name = re.sub(r"\s+", " ", room.teacher_name.strip())
        t = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school_id,
                    Teacher.is_active == True,  # noqa: E712
                    func.lower(func.concat(Teacher.first_name, " ", Teacher.last_name)) == name.lower(),
                )
            )
        ).scalar_one_or_none()
        if not t:
            raise ValueError(f"ไม่พบครูชื่อ '{name}' ในโรงเรียนนี้")
        teacher_id = t.id

    if room.id:
        c = (
            await db.execute(
                select(Classroom).where(
                    Classroom.id == uuid.UUID(str(room.id)),
                    Classroom.school_id == school_id,
                )
            )
        ).scalar_one_or_none()
        if not c:
            raise ValueError("ไม่พบห้องเรียน")
        for f in ("name", "room_type", "grade_level", "building", "floor",
                  "tags", "class_size", "is_active"):
            v = getattr(room, f, None)
            if v is not None or f in ("room_type", "building", "floor", "tags"):
                setattr(c, f, v)
        if teacher_id:
            c.teacher_id = teacher_id
    else:
        if not teacher_id:
            raise ValueError("กรุณาระบุครูประจำห้อง (teacher_code)")
        c = Classroom(
            school_id=school_id,
            teacher_id=teacher_id,
            name=room.name,
            grade_level=room.grade_level or _grade_from_classroom_name(room.name),
            semester=semester,
            academic_year=academic_year,
            room_type=room.room_type,
            building=room.building,
            floor=room.floor,
            tags=room.tags,
            class_size=room.class_size,
        )
        db.add(c)
    await db.commit()
    return {"ok": True, "id": str(c.id)}


async def delete_room(db: AsyncSession, school_id, room_id: str) -> dict:
    """Soft-delete — classroom rows are referenced by timetable/students."""
    c = (
        await db.execute(
            select(Classroom).where(
                Classroom.id == uuid.UUID(room_id),
                Classroom.school_id == school_id,
            )
        )
    ).scalar_one_or_none()
    if not c:
        raise ValueError("ไม่พบห้องเรียน")
    c.is_active = False
    await db.commit()
    return {"ok": True}


# ── กิจกรรมพิเศษ & คาบล็อก (school_activities) ─────────────────────────────────
async def list_activities(
    db: AsyncSession, school_id, academic_year: Optional[str] = None,
    term: Optional[str] = None,
) -> dict:
    q = (
        select(SchoolActivity)
        .options(selectinload(SchoolActivity.teacher))
        .where(
            SchoolActivity.school_id == school_id,
            SchoolActivity.is_active.is_(True),
        )
    )
    if academic_year:
        q = q.where(SchoolActivity.academic_year == academic_year)
    if term:
        q = q.where(SchoolActivity.term == term)
    rows = (await db.execute(
        q.order_by(SchoolActivity.band.is_(None), SchoolActivity.band, SchoolActivity.day, SchoolActivity.name, SchoolActivity.created_at)
    )).scalars().all()

    # ครูทั้งโรงเรียนครั้งเดียว — resolve teacher_names ทุกคนเป็น teacher_codes
    # (เฉพาะที่หาเจอแบบไม่กำกวม; หาไม่เจอ/ซ้ำ = null — ไม่ raise ตอนอ่าน)
    school_teachers = (
        await db.execute(
            select(Teacher).where(
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()

    def _resolve_code(name: str) -> Optional[str]:
        n = re.sub(r"\s+", " ", name.strip())
        if not n:
            return None
        exact = [t for t in school_teachers if f"{t.first_name} {t.last_name}".lower() == n.lower()]
        if len(exact) == 1:
            return exact[0].teacher_code
        if len(exact) > 1:
            return None  # ambiguous — ไม่เดา
        matches = [t for t in school_teachers if names_agree(n, t.first_name, t.last_name)]
        return matches[0].teacher_code if len(matches) == 1 else None

    items = [
        {
            "id": str(a.id), "name": a.name, "band": a.band, "day": a.day,
            "periods": a.periods, "tags": a.tags,
            "teacher_id": str(a.teacher_id) if a.teacher_id else None,
            "teacher_name": a.teacher.full_name if a.teacher else None,
            "teacher_code": a.teacher.teacher_code if a.teacher else None,
            "teacher_names": a.teacher_names,
            "teacher_codes": [_resolve_code(n) for n in (a.teacher_names or [])] if a.teacher_names else None,
            "academic_year": a.academic_year, "term": a.term,
            "is_active": a.is_active,
        }
        for a in rows
    ]
    return {"items": items, "total": len(items)}


async def _resolve_activity_teacher_by_name(
    db: AsyncSession, school_id, name: str
) -> Optional[uuid.UUID]:
    """Resolve ครูจากชื่อเดียว — exact → names_agree fallback."""
    name = re.sub(r"\s+", " ", name.strip())
    if not name:
        return None
    exact = (
        await db.execute(
            select(Teacher).where(
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
                func.lower(Teacher.first_name + " " + Teacher.last_name) == name.lower(),
            )
        )
    ).scalars().all()
    if len(exact) == 1:
        return exact[0].id
    if len(exact) > 1:
        raise ValueError(f"พบครูชื่อ '{name}' หลายคนในทะเบียน — ตรวจสอบ/รวมรายการซ้ำก่อน")
    cands = (
        await db.execute(
            select(Teacher).where(
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    matches = [c for c in cands if names_agree(name, c.first_name, c.last_name)]
    if len(matches) == 1:
        return matches[0].id
    if len(matches) > 1:
        raise ValueError(f"พบครูชื่อ '{name}' หลายคนในทะเบียน — ตรวจสอบ/รวมรายการซ้ำก่อน")
    raise ValueError(f"ไม่พบครูชื่อ '{name}' ในโรงเรียนนี้")


def _activity_teacher_candidates(act) -> list[str]:
    """รายชื่อครูทั้งหมด — teacher_names list + split teacher_name ด้วย , ; 、 / และ"""
    raw = list(getattr(act, "teacher_names", None) or [])
    single = (getattr(act, "teacher_name", None) or "").strip()
    if single:
        raw.extend(re.split(r"[,،;、/]| และ ", single))
    seen: dict[str, None] = {}
    for n in raw:
        n = n.strip()
        if n:
            seen[n] = None
    return list(seen)


async def _resolve_activity_teacher(
    db: AsyncSession, school_id, act
) -> tuple[Optional[uuid.UUID], list[str], list[str]]:
    """ครูผู้สอน resolve: teacher_id → teacher_code → resolve ทีละชื่อ (หลายคนได้).
    Returns (teacher_id, all_names, unresolved_names)."""
    tid = getattr(act, "teacher_id", None)
    if tid and str(tid).strip():
        t = (
            await db.execute(
                select(Teacher).where(
                    Teacher.id == uuid.UUID(str(tid)),
                    Teacher.school_id == school_id,
                    Teacher.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
        if t:
            return t.id, [], []
        raise ValueError("ไม่พบครูที่เลือกในโรงเรียนนี้")
    code = (getattr(act, "teacher_code", None) or "").strip()
    if code:
        t = await find_teacher_by_code(db, school_id, code)
        if t:
            return t.id, [], []
        raise ValueError(f"ไม่พบครูรหัส '{code}' ในโรงเรียนนี้")
    names = _activity_teacher_candidates(act)
    teacher_id: Optional[uuid.UUID] = None
    unresolved: list[str] = []
    for name in names:
        try:
            rid = await _resolve_activity_teacher_by_name(db, school_id, name)
        except ValueError as exc:
            if "หลายคน" in str(exc):
                raise  # ambiguous — ไม่เดา ตาม PDPA
            unresolved.append(name)
            continue
        if teacher_id is None:
            teacher_id = rid
    return teacher_id, names, unresolved


async def save_activity(
    db: AsyncSession, school_id, academic_year: str, term: str, act,
) -> dict:
    teacher_unresolved: list[str] = []
    try:
        teacher_id, all_names, teacher_unresolved = await _resolve_activity_teacher(
            db, school_id, act
        )
    except ValueError:
        raise  # ambiguous/เลือกผิด — ไม่เดา ตาม PDPA
    teacher_names = all_names or None
    if act.id:
        a = (
            await db.execute(
                select(SchoolActivity).where(
                    SchoolActivity.id == uuid.UUID(str(act.id)),
                    SchoolActivity.school_id == school_id,
                )
            )
        ).scalar_one_or_none()
        if not a:
            raise ValueError("ไม่พบกิจกรรม")
        for f in ("name", "band", "day", "periods", "tags", "is_active"):
            setattr(a, f, getattr(act, f, None))
        a.teacher_id = teacher_id
        if teacher_names is not None:
            a.teacher_names = teacher_names
    else:
        # dedup — re-uploading the same file must not create identical rows.
        # Match on identity WITHOUT teacher first so a re-import can fill the
        # teacher onto an existing empty row instead of inserting a new one.
        # NOTE: `periods` is a JSON column — Postgres has no `json = json`
        # operator, so it is filtered in Python below, not in the WHERE clause.
        existing = (
            await db.execute(
                select(SchoolActivity).where(
                    SchoolActivity.school_id == school_id,
                    SchoolActivity.name == act.name,
                    SchoolActivity.band == act.band,
                    SchoolActivity.day == act.day,
                    SchoolActivity.academic_year == academic_year,
                    SchoolActivity.term == term,
                    SchoolActivity.is_active.is_(True),
                )
            )
        ).scalars().all()
        existing = [e for e in existing if e.periods == act.periods]
        if existing:
            # exact same teacher (or both none) → pure duplicate
            for e in existing:
                if e.teacher_id == teacher_id:
                    return {"ok": True, "id": str(e.id), "duplicate": True, "teacher_unresolved": teacher_unresolved}
            # existing row has no teacher and the import carries one → fill it
            for e in existing:
                if e.teacher_id is None and teacher_id is not None:
                    e.teacher_id = teacher_id
                    if teacher_names is not None:
                        e.teacher_names = teacher_names
                    await db.commit()
                    return {"ok": True, "id": str(e.id), "duplicate": True, "filled_teacher": True, "teacher_unresolved": teacher_unresolved}
            # same slot but import carries teacher_names info → อัปเดตชื่อครูบนแถวแรก
            if teacher_names is not None:
                first = existing[0]
                if not getattr(first, "teacher_names", None):
                    first.teacher_names = teacher_names
                    await db.commit()
                    return {"ok": True, "id": str(first.id), "duplicate": True, "filled_teacher": True, "teacher_unresolved": teacher_unresolved}
            # otherwise a genuinely distinct teacher on the same slot → new row
        a = SchoolActivity(
            school_id=school_id,
            name=act.name,
            band=act.band,
            day=act.day,
            periods=act.periods,
            tags=act.tags,
            teacher_id=teacher_id,
            teacher_names=teacher_names,
            academic_year=academic_year,
            term=term,
        )
        db.add(a)
    await db.commit()
    return {"ok": True, "id": str(a.id), "teacher_unresolved": teacher_unresolved}


async def delete_activity(db: AsyncSession, school_id, activity_id: str) -> dict:
    """Soft-delete — audit trail per PDPA."""
    a = (
        await db.execute(
            select(SchoolActivity).where(
                SchoolActivity.id == uuid.UUID(activity_id),
                SchoolActivity.school_id == school_id,
            )
        )
    ).scalar_one_or_none()
    if not a:
        raise ValueError("ไม่พบกิจกรรม")
    a.is_active = False
    await db.commit()
    return {"ok": True}


async def dedupe_activities(db: AsyncSession, school_id, academic_year: str, term: str) -> dict:
    """ล้างแถวซ้ำที่เกิดจากการอัปโหลดไฟล์ซ้ำก่อนมี dedup — soft-delete เท่านั้น.

    Group key: (name, band, day, periods) — 1 สล็อตต่อช่วงชั้น/วัน/คาบ.
    เก็บ 1 แถวต่อกลุ่ม (優先แถวที่มี teacher_id แล้วค่อย earliest created_at).
    """
    rows = (
        await db.execute(
            select(SchoolActivity).where(
                SchoolActivity.school_id == school_id,
                SchoolActivity.academic_year == academic_year,
                SchoolActivity.term == term,
                SchoolActivity.is_active.is_(True),
            ).order_by(SchoolActivity.created_at)
        )
    ).scalars().all()
    groups: dict[tuple, list[SchoolActivity]] = {}
    for a in rows:
        key = (a.name, a.band, a.day, tuple(a.periods or []))
        groups.setdefault(key, []).append(a)
    removed = 0
    for key, members in groups.items():
        if len(members) <= 1:
            continue
        keep = next((m for m in members if m.teacher_id is not None), members[0])
        for m in members:
            if m is not keep:
                m.is_active = False
                removed += 1
    if removed:
        await db.commit()
    return {"removed": removed, "groups": sum(1 for m in groups.values() if len(m) > 1)}


# ── เคลียร์ข้อมูลทั้งเทอม (soft-delete, ใช้อัปโหลดใหม่) ────────────────────────
async def clear_activities(db: AsyncSession, school_id, academic_year: str, term: str) -> dict:
    """Soft-delete กิจกรรมพิเศษ/คาบล็อกทั้งหมดของ (school, year, term)."""
    rows = (
        await db.execute(
            select(SchoolActivity).where(
                SchoolActivity.school_id == school_id,
                SchoolActivity.academic_year == academic_year,
                SchoolActivity.term == term,
                SchoolActivity.is_active.is_(True),
            )
        )
    ).scalars().all()
    for r in rows:
        r.is_active = False
    if rows:
        await db.commit()
    return {"removed": len(rows)}


async def clear_duties(db: AsyncSession, school_id, academic_year: str, term: str) -> dict:
    """Soft-delete เวร/หน้าที่ทั้งหมดของ (school, year, term)."""
    rows = (
        await db.execute(
            select(TeacherDuty).where(
                TeacherDuty.school_id == school_id,
                TeacherDuty.academic_year == academic_year,
                TeacherDuty.term == term,
                TeacherDuty.is_active.is_(True),
            )
        )
    ).scalars().all()
    for r in rows:
        r.is_active = False
    if rows:
        await db.commit()
    return {"removed": len(rows)}


async def clear_rooms(db: AsyncSession, school_id, academic_year: str, semester: str) -> dict:
    """Soft-delete ทะเบียนห้องเรียน (Classroom) ของ (school, year, semester)."""
    rows = (
        await db.execute(
            select(Classroom).where(
                Classroom.school_id == school_id,
                Classroom.academic_year == academic_year,
                Classroom.semester == semester,
                Classroom.is_active.is_(True),
            )
        )
    ).scalars().all()
    for r in rows:
        r.is_active = False
    if rows:
        await db.commit()
    return {"removed": len(rows)}


async def clear_assignments(db: AsyncSession, school_id, academic_year: str, term: str) -> dict:
    """Soft-delete ภาระงาน/บทบาททั้งหมดของ (school, year, term) — ไม่สร้าง snapshot ใหม่."""
    tas = (
        await db.execute(
            select(TeacherTermAssignment).where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.academic_year == academic_year,
                TeacherTermAssignment.term == term,
                TeacherTermAssignment.is_active.is_(True),
            )
        )
    ).scalars().all()
    for ta in tas:
        ta.is_active = False
    if tas:
        await db.commit()
    return {"removed": len(tas)}


async def clear_teachers(db: AsyncSession, school_id) -> dict:
    """Soft-delete ครูทุกคนของโรงเรียน (master data — ไม่ผูกเทอม, อันตราย: เทอม/ตารางอ้างถึงจะไม่เจอครู)."""
    from plugins.kru.models import Teacher as _T
    rows = (
        await db.execute(
            select(_T).where(
                _T.school_id == school_id,
                _T.is_active.is_(True),
            )
        )
    ).scalars().all()
    for r in rows:
        r.is_active = False
    if rows:
        await db.commit()
    return {"removed": len(rows)}
