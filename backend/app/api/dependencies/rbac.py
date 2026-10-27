"""
RBAC-specific dependencies for access control
"""
import uuid

from fastapi import Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from typing import Optional

from app.config.database import get_db
from app.config.settings import settings
from app.api.deps import get_current_active_user
from app.models.user import User
from plugins.kru.models import Teacher, School, TeacherClassroomAssignment


async def _inject_user_context(db: AsyncSession, user_id: str):
    """ตั้งค่า PostgreSQL session variable สำหรับ RLS (no-op on non-PostgreSQL)"""
    try:
        conn = await db.connection()
        if getattr(conn, "dialect", None) and conn.dialect.name != "postgresql":
            return
        elif "postgresql" not in settings.database_url:
            return
    except Exception:
        if "postgresql" not in settings.database_url:
            return
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": str(user_id)}
    )


def require_role(allowed_roles: list[str]):
    """Dependency ตรวจสอบ role"""
    async def role_checker(
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        if not hasattr(current_user, 'role') or current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{getattr(current_user, 'role', 'none')}' not allowed. Required: {allowed_roles}"
            )
        return current_user
    return role_checker


def require_school_access(school_id_param: str = None):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงโรงเรียน"""
    async def school_checker(
        school_id: str,
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        role = getattr(current_user, 'role', 'teacher')

        if role == 'admin':
            return current_user

        if role in ['school_admin', 'academic_head', 'mep_head', 'teacher']:
            result = await db.execute(
                select(Teacher).where(Teacher.user_id == current_user.id)
            )
            teacher = result.scalar_one_or_none()
            if not teacher or str(teacher.school_id) != school_id:
                raise HTTPException(403, "Not authorized for this school")
            # RBAC v2: mep_head is limited to the MEP program scope.
            if role == 'mep_head' and teacher.program_type and teacher.program_type != 'mep':
                raise HTTPException(403, "MEP head is limited to the MEP program scope")
            return current_user

        raise HTTPException(403, "Not authorized")
    return school_checker


def require_classroom_access(classroom_param: str = None):
    """Dependency ตรวจสอบสิทธิ์เข้าถึงห้องเรียน"""
    async def classroom_checker(
        classroom: str,
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db)
    ):
        await _inject_user_context(db, current_user.id)
        role = getattr(current_user, 'role', 'teacher')

        if role in ['admin', 'school_admin']:
            return current_user

        if role == 'teacher':
            result = await db.execute(
                select(Teacher).where(Teacher.user_id == current_user.id)
            )
            teacher = result.scalar_one_or_none()
            if not teacher:
                raise HTTPException(403, "Teacher profile not found")

            school_result = await db.execute(
                select(School).where(School.id == teacher.school_id)
            )
            school = school_result.scalar_one_or_none()
            if school and getattr(school, 'school_mode_enabled', False):
                return current_user

            assign_result = await db.execute(
                select(TeacherClassroomAssignment).where(
                    TeacherClassroomAssignment.teacher_id == teacher.id,
                    TeacherClassroomAssignment.classroom == classroom
                )
            )
            if not assign_result.scalar_one_or_none():
                raise HTTPException(403, f"Not authorized for classroom {classroom}")
            return current_user

        raise HTTPException(403, "Not authorized")
    return classroom_checker


async def get_current_teacher(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Teacher:
    """Dependency ดึง teacher record ของ user ปัจจุบัน"""
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, 'role', 'teacher')
    if role not in ['teacher', 'school_admin', 'mep_head', 'academic_head']:
        raise HTTPException(403, "Not a teacher")

    result = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    return teacher


# ── Phase 4.4: Viewer role enforcement ──────────────────────────────────────

# ── RBAC v2 (M1 — PLAN_V2_MVP_BUILD.md) ─────────────────────────────────────
# 7 roles (String + CHECK constraint ck_users_role in DB):
#   admin          — superuser, everything
#   school_admin   — school-level management (publish timetable, approve substitutes)
#   academic_head  — school-wide academic data (pacing, timetables, reports)
#   mep_head       — MEP program only (Teacher.program_type == 'mep')
#   director       — read-only school KPIs / Pending Approvals
#   teacher        — own data + assigned classrooms
#   viewer         — read-only (existing Phase 4.4 rule)
ALL_ROLES = ["admin", "school_admin", "teacher", "viewer", "mep_head", "academic_head", "director"]

# Roles that are allowed to perform write operations.
# director + viewer are strictly read-only.
_WRITE_ROLES = {"admin", "school_admin", "teacher", "mep_head", "academic_head"}
_READ_ONLY_ROLES = {"viewer", "director"}


async def require_write_access(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Dependency that rejects `viewer` and `director` roles on state-changing endpoints.

    Viewers/directors can read data but cannot create, update, or delete records.
    Superusers bypass this check via `get_current_active_user`.
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    if role not in _WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Write access requires teacher, mep_head, academic_head, school_admin, or admin role. "
                   "The 'viewer' and 'director' roles are read-only.",
        )
    return current_user


def require_role_excluding_viewer(allowed_roles: list[str]):
    """Like `require_role` but always excludes `viewer` even if listed.

    Convenience for endpoints that explicitly list roles but should never
    permit viewer access.
    """
    filtered = [r for r in allowed_roles if r != "viewer"]
    return require_role(filtered)


# ── RBAC v2 helpers (M1 — PLAN_V2_MVP_BUILD.md) ─────────────────────────────

async def _resolve_teacher(db: AsyncSession, user_id) -> Optional[Teacher]:
    """Resolve the Teacher row for a user (None if the user has no profile)."""
    result = await db.execute(
        select(Teacher).where(Teacher.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def require_mep_head_scope(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Optional[Teacher]:
    """RBAC v2: confine `mep_head` to MEP-program data.

    Returns the resolved Teacher (school-scope anchor) for admin/school_admin/
    academic_head callers, and additionally rejects `mep_head` users whose own
    Teacher.program_type is not 'mep' (defense in depth — a head must belong to
    the MEP program to hold the role).
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    if role == "director":
        raise HTTPException(403, "Director role is read-only")
    if role not in ALL_ROLES:
        raise HTTPException(403, f"Unknown role '{role}'")
    teacher = await _resolve_teacher(db, current_user.id)
    if role == "mep_head":
        if teacher is None:
            raise HTTPException(403, "MEP head requires a teacher profile")
        if teacher.program_type and teacher.program_type != "mep":
            raise HTTPException(
                403, "MEP head is limited to the MEP program scope"
            )
    return teacher


async def require_director_readonly(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """RBAC v2: gate for director-only dashboards — read-only by construction.

    Directors may view school-wide KPIs but never mutate data; `viewer` is the
    weaker read-only role and also allowed. Write endpoints must additionally
    depend on `require_write_access`.
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    if role not in ("director", "viewer", "admin", "school_admin"):
        raise HTTPException(
            403, "This dashboard requires director (read-only) access"
        )
    return current_user


def require_feature(feature_key: str):
    """Gate an endpoint on the Feature Permission Registry (ADR-0021).

    Resolution: school override → global row → built-in default matrix.
    School scope uses the SHARED resolver (app/services/school_context.py) so
    manager accounts without a Teacher record get the same school_id the
    endpoint uses (fallback → unique school-mode school) — otherwise
    per-school feature overrides would silently miss them.
    ``admin`` (superuser) always passes (mirrors the FE resolveAppAccess
    bypass). Write endpoints must additionally depend on
    ``require_write_access``.
    """
    from app.services import permission_service
    from app.services.school_context import resolve_school_scope

    async def feature_checker(
        current_user: User = Depends(get_current_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        await _inject_user_context(db, current_user.id)
        role = getattr(current_user, "role", "teacher")
        school_id, _error = await resolve_school_scope(db, current_user.id, role)
        allowed = await permission_service.resolve_feature(db, feature_key, role, school_id)
        if not allowed:
            raise HTTPException(
                403,
                f"ไม่มีสิทธิ์ใช้งานฟีเจอร์นี้สำหรับบทบาท '{role}' (feature: {feature_key})",
            )
        return current_user

    return feature_checker


async def require_school_scope(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    school_id: Optional[str] = Query(None),
) -> uuid.UUID:
    """Shared school-scope dependency (ADR-0020/0021).

    Resolution is delegated to ``resolve_school_scope``. Only ``admin``
    (superuser) may pass an explicit ``?school_id=`` — it is validated
    against the School table and ignored for every other role, so a
    school-scoped account can never point itself at a different school.

    A superuser does not need a Teacher profile: with no selection the
    resolver falls back to its bound school / the unique enabled school;
    with several enabled schools it must select one — surfaced here as a
    400 "please select a school" rather than a profile-binding demand.
    """
    from app.services.school_context import (
        get_request_school_id,
        resolve_school_scope,
    )

    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    # `school_id` arrives as a str/None when FastAPI resolves this as a
    # dependency; when called directly (body-call resolvers) it may be the
    # Query default object — fall back to the request-scoped value captured
    # by get_current_user either way.
    raw = school_id if isinstance(school_id, str) else get_request_school_id()
    explicit = None
    if role == "admin" and raw:
        try:
            explicit = uuid.UUID(raw)
        except ValueError:
            raise HTTPException(400, "school_id ไม่ถูกต้อง (ต้องเป็น UUID)")
    resolved, error = await resolve_school_scope(
        db, current_user.id, role, explicit_school_id=explicit
    )
    if resolved is None:
        if role == "admin":
            raise HTTPException(
                400, error or "กรุณาเลือกโรงเรียน (school_id)"
            )
        raise HTTPException(403, error or "School context required.")
    return resolved
