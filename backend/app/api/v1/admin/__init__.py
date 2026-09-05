"""
Admin API Router for RBAC Management
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from plugins.kru.models import School, Teacher, TeacherClassroomAssignment
from plugins.kru.schemas import TeacherClassroomAssignmentCreate

from .control import router as control_router, _resolve_school_filter
from .hierarchy import router as hierarchy_router
from .usage_detail import router as usage_detail_router

router = APIRouter(tags=["admin"])
router.include_router(control_router)
router.include_router(hierarchy_router)
router.include_router(usage_detail_router)


class AdminUserResponse(BaseModel):
    """Safe admin user view — excludes password_hash and reset/verification tokens.

    Why: the previous /admin/users endpoint returned raw ORM rows including
    ``password_hash`` and single-use tokens (verified live). Pydantic
    ``response_model`` enforces the contract regardless of ORM attributes.

    ``school_id`` / ``school_name`` (Phase: RBAC redesign) join Teacher→School
    so the admin user table can show which school each user belongs to and
    filter by school. Both are null when the user has no Teacher profile.
    """
    id: str
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    is_superuser: bool
    last_login: Optional[datetime] = None
    created_at: Optional[datetime] = None
    school_id: Optional[str] = None
    school_name: Optional[str] = None


class AdminSchoolItem(BaseModel):
    id: str
    name: str
    code: str
    school_mode_enabled: bool


class AdminTeacherItem(BaseModel):
    id: str
    user_id: Optional[str] = None
    full_name: str
    email: str
    school_id: Optional[str] = None
    school_name: Optional[str] = None


@router.get("/users", response_model=List[AdminUserResponse])
async def get_all_users(
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """List non-deleted users — safe fields only (no password_hash/tokens).

    Joins Teacher→School so the admin user table can show each user's
    school affiliation and support school-filtering in the UI. Both
    school fields are null when the user has no Teacher profile.

    ``school_admin`` is scoped to their own school via
    ``_resolve_school_filter``. If a school_admin has no Teacher profile
    (scope is None), an empty list is returned to prevent leaking users
    from other schools. Mutations (create/edit/delete/role) remain
    admin-only.
    """
    stmt = (
        select(User, Teacher, School)
        .join(Teacher, Teacher.user_id == User.id, isouter=True)
        .join(School, Teacher.school_id == School.id, isouter=True)
        .where(User.is_deleted == False)
    )
    if getattr(current_user, "role", None) == "school_admin":
        scope = await _resolve_school_filter(db, current_user)
        if scope is None:
            # No Teacher profile → cannot determine scope → return empty
            # to prevent leaking users from other schools.
            return []
        stmt = stmt.where(Teacher.school_id == scope)
    result = await db.execute(stmt)
    rows = result.all()
    return [
        AdminUserResponse(
            id=str(u.id),
            email=u.email,
            username=u.username,
            full_name=u.full_name,
            role=u.role,
            is_active=u.is_active,
            is_superuser=u.is_superuser,
            last_login=u.last_login,
            created_at=u.created_at,
            school_id=str(t.school_id) if t and t.school_id else None,
            school_name=s.name if s else None,
        )
        for (u, t, s) in rows
    ]


# NOTE: /schools and /teachers used to live here but have been moved to
# ``hierarchy.py`` (which adds teacher_count/linked_user_count stats and a
# ``?school_id`` filter). The old ``AdminSchoolItem`` / ``AdminTeacherItem``
# schemas below are kept for backward compatibility with any external callers
# and tests that import them directly; the active route handlers now live in
# ``hierarchy.py`` and use richer response models defined there.


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    role: str,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    if role not in ['admin', 'school_admin', 'teacher', 'viewer']:
        raise HTTPException(400, "Invalid role")
    if str(user.id) == str(current_user.id):
        raise HTTPException(400, "Cannot change your own role")
    user.role = role
    await db.commit()
    return {"status": "success", "role": role}


@router.post("/users")
async def create_user(
    user_data: UserCreate,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    # Check for duplicate username or email (excluding soft-deleted users)
    result = await db.execute(select(User).where(
        ((User.username == user_data.username) | (User.email == user_data.email)) &
        (User.is_deleted == False)
    ))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Username or email already exists")

    # Permanently delete any soft-deleted users with conflicting email or username
    # to avoid SQLite UNIQUE constraint issues
    await db.execute(select(User).where(
        (User.email == user_data.email) | (User.username == user_data.username)
    ))
    conflicting_deleted = await db.execute(select(User).where(
        ((User.email == user_data.email) | (User.username == user_data.username)) &
        (User.is_deleted == True)
    ))
    for user in conflicting_deleted.scalars().all():
        await db.delete(user)
    await db.commit()

    # Create new user
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name,
        role='teacher',
        is_active=True,
        is_superuser=False,
        onboarding_completed=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return {"status": "success", "user_id": str(new_user.id), "username": new_user.username}


@router.put("/users/{user_id}")
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")

    if user_data.email is not None:
        # Check email uniqueness (excluding soft-deleted users)
        dup_result = await db.execute(
            select(User).where(User.email == user_data.email, User.id != user_id, User.is_deleted == False)
        )
        if dup_result.scalar_one_or_none():
            raise HTTPException(400, "Email already exists")
        user.email = user_data.email

    if user_data.username is not None:
        # Check username uniqueness (excluding soft-deleted users)
        dup_result = await db.execute(
            select(User).where(User.username == user_data.username, User.id != user_id, User.is_deleted == False)
        )
        if dup_result.scalar_one_or_none():
            raise HTTPException(400, "Username already exists")
        user.username = user_data.username

    if user_data.full_name is not None:
        user.full_name = user_data.full_name

    if user_data.is_active is not None:
        if str(user.id) == str(current_user.id) and not user_data.is_active:
            raise HTTPException(400, "Cannot deactivate your own account")
        user.is_active = user_data.is_active

    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)
    return {"status": "success", "user_id": str(user.id)}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    if str(user.id) == str(current_user.id):
        raise HTTPException(400, "Cannot delete your own account")

    user.is_deleted = True
    user.deleted_at = datetime.now(timezone.utc)
    user.is_active = False
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "success", "message": "User deleted"}


@router.post("/teacher-classroom-assignments")
async def create_assignment(
    assignment: TeacherClassroomAssignmentCreate,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    db_assignment = TeacherClassroomAssignment(**assignment.model_dump())
    db.add(db_assignment)
    await db.commit()
    await db.refresh(db_assignment)
    return db_assignment


@router.delete("/teacher-classroom-assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(TeacherClassroomAssignment).where(TeacherClassroomAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(404, "Assignment not found")
    await db.delete(assignment)
    await db.commit()
    return {"status": "success"}


@router.put("/schools/{school_id}/mode")
async def toggle_school_mode(
    school_id: UUID,
    enabled: bool,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")
    school.school_mode_enabled = enabled
    await db.commit()
    return {"status": "success", "school_mode_enabled": enabled}
