"""
RBAC-specific dependencies for access control
"""
from fastapi import Depends, HTTPException, status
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

        if role in ['school_admin', 'teacher']:
            result = await db.execute(
                select(Teacher).where(Teacher.user_id == current_user.id)
            )
            teacher = result.scalar_one_or_none()
            if not teacher or str(teacher.school_id) != school_id:
                raise HTTPException(403, "Not authorized for this school")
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
    if role not in ['teacher', 'school_admin']:
        raise HTTPException(403, "Not a teacher")

    result = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    return teacher


# ── Phase 4.4: Viewer role enforcement ──────────────────────────────────────

# Roles that are allowed to perform write operations.
_WRITE_ROLES = {"admin", "school_admin", "teacher"}


async def require_write_access(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Dependency that rejects `viewer` role on state-changing endpoints.

    Viewers can read data but cannot create, update, or delete records.
    Superusers bypass this check via `get_current_active_user`.
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    if role not in _WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Write access requires teacher, school_admin, or admin role. "
                   "The 'viewer' role is read-only.",
        )
    return current_user


def require_role_excluding_viewer(allowed_roles: list[str]):
    """Like `require_role` but always excludes `viewer` even if listed.

    Convenience for endpoints that explicitly list roles but should never
    permit viewer access.
    """
    filtered = [r for r in allowed_roles if r != "viewer"]
    return require_role(filtered)
