"""
Admin API Router for RBAC Management
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.core.security import hash_password, generate_temp_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from plugins.kru.models import School, Teacher, TeacherClassroomAssignment
from plugins.kru.schemas import TeacherClassroomAssignmentCreate

from .control import router as control_router, _resolve_school_filter
from .hierarchy import router as hierarchy_router, _create_teacher_for_user
from .school_directory import router as school_directory_router
from .usage_detail import router as usage_detail_router

router = APIRouter(tags=["admin"])
router.include_router(control_router)
router.include_router(hierarchy_router)
router.include_router(school_directory_router)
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


class SchoolCreateRequest(BaseModel):
    """Body for POST /admin/schools — super-admin school onboarding.

    Field names mirror the School model so a future ministry-dataset lookup
    (แบบ b: autofill จากข้อมูลสถานศึกษา) can prefill the same payload — no
    schema change needed when that lands.
    """
    name: str
    code: Optional[str] = None  # absent → auto-generate STU#### (10 หลักจากเว็บกระทรวงก็ได้)
    school_mode_enabled: bool = False
    address: Optional[str] = None
    district: Optional[str] = None
    province: Optional[str] = None
    school_type: Optional[str] = None  # สังกัด/ประเภท e.g. สพฐ. สช. เทศบาล เอกชน
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    website: Optional[str] = None


class SchoolUpdateRequest(BaseModel):
    """Body for PUT /admin/schools/{school_id} — edit school details.

    All fields optional; omitted = no change. ``school_mode_enabled`` may be
    toggled here as well (the dedicated /schools/{id}/mode endpoint stays for
    compatibility).
    """
    name: Optional[str] = None
    code: Optional[str] = None
    school_mode_enabled: Optional[bool] = None
    address: Optional[str] = None
    district: Optional[str] = None
    province: Optional[str] = None
    school_type: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    website: Optional[str] = None


class SchoolAdminItem(BaseModel):
    """One school_admin user bound to a school — for the admin-management modal."""
    id: str
    full_name: str
    email: str
    username: str
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: Optional[datetime] = None


class SchoolAdminCreateRequest(BaseModel):
    """Body for POST /admin/school-admins — one-step school-admin provisioning."""
    school_id: str
    full_name: str
    email: EmailStr
    username: Optional[str] = None  # absent → auto from email local-part


async def _purge_conflicting_deleted_users(
    db: AsyncSession, email: str, username: str
) -> None:
    """Hard-delete soft-deleted users that collide on email/username.

    Mirrors the cleanup in ``create_user`` — soft-deleted rows keep their
    UNIQUE constraint claims on SQLite/Postgres, so they must be removed
    before inserting a new user with the same identifiers.
    """
    conflicting_deleted = await db.execute(
        select(User).where(
            ((User.email == email) | (User.username == username)) &
            (User.is_deleted == True)
        )
    )
    for user in conflicting_deleted.scalars().all():
        await db.delete(user)


async def _next_school_code(db: AsyncSession) -> str:
    """Sequential auto code: STU0001, STU0002, … (skips non-numeric STU*)."""
    res = await db.execute(select(School.code).where(School.code.like("STU%")))
    nums = []
    for c in res.scalars().all():
        try:
            nums.append(int(c[3:]))
        except (ValueError, IndexError):
            continue
    return f"STU{max(nums, default=0) + 1:04d}"


async def _unique_username(db: AsyncSession, email: str) -> str:
    """Auto-derive a unique username from an email's local part (alnum/-/_)."""
    import re
    base = re.sub(r"[^a-z0-9_-]", "", email.split("@", 1)[0].lower())[:40] or "user"
    candidate = base
    suffix = 1
    while True:
        taken = await db.execute(
            select(User).where(User.username == candidate, User.is_deleted == False)
        )
        if taken.scalar_one_or_none() is None:
            return candidate
        candidate = f"{base[:44]}{suffix}"
        suffix += 1


@router.post("/schools", status_code=201)
async def create_school(
    body: SchoolCreateRequest,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Super-admin onboarding step 1 — create a school.

    ``code`` auto-generates as ``STU####`` when omitted. ``name`` must be
    unique among active schools; ``code`` is globally unique.
    """
    name = body.name.strip()
    if len(name) < 2:
        raise HTTPException(400, "ชื่อโรงเรียนสั้นเกินไป (อย่างน้อย 2 ตัวอักษร)")

    dup = await db.execute(
        select(School).where(School.name == name, School.is_active == True)  # noqa: E712
    )
    if dup.scalar_one_or_none() is not None:
        raise HTTPException(400, "มีโรงเรียนชื่อนี้อยู่แล้ว")

    code = (body.code or "").strip() or await _next_school_code(db)
    dup_code = await db.execute(select(School).where(School.code == code))
    if dup_code.scalar_one_or_none() is not None:
        raise HTTPException(400, f"รหัสโรงเรียน '{code}' ถูกใช้แล้ว")

    school = School(
        name=name,
        code=code,
        school_mode_enabled=body.school_mode_enabled,
        is_active=True,
        address=(body.address or "").strip() or None,
        district=(body.district or "").strip() or None,
        province=(body.province or "").strip() or None,
        school_type=(body.school_type or "").strip() or None,
        contact_email=(body.contact_email or "").strip() or None,
        contact_phone=(body.contact_phone or "").strip() or None,
        website=(body.website or "").strip() or None,
    )
    db.add(school)
    await db.commit()
    await db.refresh(school)
    return {
        "status": "success",
        "school": {
            "id": str(school.id),
            "name": school.name,
            "code": school.code,
            "school_mode_enabled": school.school_mode_enabled,
        },
    }


@router.get("/schools/{school_id}")
async def get_school_detail(
    school_id: UUID,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Super-admin — full school detail for the edit form (all base fields).

    The overview list endpoint returns only id/name/code/mode/counts, so the
    edit modal fetches this to prefill ที่ตั้ง/สังกัด/ติดต่อ.
    """
    res = await db.execute(
        select(School).where(
            School.id == school_id,
            School.is_active == True,  # noqa: E712
        )
    )
    school = res.scalar_one_or_none()
    if school is None:
        raise HTTPException(404, "School not found")
    return {
        "status": "success",
        "school": {
            "id": str(school.id),
            "name": school.name,
            "code": school.code,
            "school_mode_enabled": school.school_mode_enabled,
            "address": school.address,
            "district": school.district,
            "province": school.province,
            "school_type": school.school_type,
            "contact_email": school.contact_email,
            "contact_phone": school.contact_phone,
            "website": school.website,
        },
    }


@router.put("/schools/{school_id}")
async def update_school(
    school_id: UUID,
    body: SchoolUpdateRequest,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Super-admin — edit school details (name/code/ที่ตั้ง/สังกัด/ติดต่อ/โหมด).

    Mirrors create_school validation: ``name`` (when given) must be ≥2 chars
    and unique among active schools; ``code`` (when given) must be globally
    unique. Omitted fields are left unchanged.
    """
    res = await db.execute(
        select(School).where(
            School.id == school_id,
            School.is_active == True,  # noqa: E712
        )
    )
    school = res.scalar_one_or_none()
    if school is None:
        raise HTTPException(404, "School not found")

    if body.name is not None:
        name = body.name.strip()
        if len(name) < 2:
            raise HTTPException(400, "ชื่อโรงเรียนสั้นเกินไป (อย่างน้อย 2 ตัวอักษร)")
        dup = await db.execute(
            select(School).where(
                School.name == name,
                School.is_active == True,  # noqa: E712
                School.id != school_id,
            )
        )
        if dup.scalar_one_or_none() is not None:
            raise HTTPException(400, "มีโรงเรียนชื่อนี้อยู่แล้ว")
        school.name = name

    if body.code is not None:
        code = body.code.strip()
        if not code:
            raise HTTPException(400, "รหัสโรงเรียนห้ามว่าง")
        dup_code = await db.execute(
            select(School).where(School.code == code, School.id != school_id)
        )
        if dup_code.scalar_one_or_none() is not None:
            raise HTTPException(400, f"รหัสโรงเรียน '{code}' ถูกใช้แล้ว")
        school.code = code

    if body.school_mode_enabled is not None:
        school.school_mode_enabled = body.school_mode_enabled

    for field in (
        "address", "district", "province", "school_type",
        "contact_email", "contact_phone", "website",
    ):
        value = getattr(body, field)
        if value is not None:
            setattr(school, field, value.strip() or None)

    school.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(school)
    return {
        "status": "success",
        "school": {
            "id": str(school.id),
            "name": school.name,
            "code": school.code,
            "school_mode_enabled": school.school_mode_enabled,
        },
    }


@router.post("/school-admins", status_code=201)
async def create_school_admin(
    body: SchoolAdminCreateRequest,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Super-admin onboarding step 2 — provision a school admin in one call.

    Atomic: creates the User (role ``school_admin``), an auto-generated
    12-char temporary password, and the Teacher binding to ``school_id``
    (that binding is what ``resolve_school_scope`` uses to scope the admin).

    If a Teacher row with the same email already exists unlinked (e.g. the
    email is in the school's imported roster), it is claimed instead of
    creating a duplicate.

    The temporary password is returned ONCE in the response — never logged,
    never stored in plaintext. The school admin must change it on first use.
    """
    try:
        school_uuid = UUID(body.school_id)
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(400, "Invalid school_id format")

    school = (
        await db.execute(select(School).where(
            School.id == school_uuid, School.is_active == True  # noqa: E712
        ))
    ).scalar_one_or_none()
    if school is None:
        raise HTTPException(404, "School not found")

    email = body.email.strip().lower()
    username = (body.username or "").strip().lower() or await _unique_username(db, email)

    existing = (
        await db.execute(
            select(User).where(
                ((User.email == email) | (User.username == username)) &
                (User.is_deleted == False)  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Username or email already exists")

    await _purge_conflicting_deleted_users(db, email, username)

    # Teacher binding target — claim an unlinked row with the same email
    # (e.g. the email is already in the school's imported staff roster).
    teacher = (
        await db.execute(select(Teacher).where(Teacher.email == email))
    ).scalar_one_or_none()
    if teacher is not None and teacher.user_id is not None:
        raise HTTPException(
            409, "อีเมลนี้ถูกผูกกับบัญชีครูอื่นแล้ว (Teacher profile ซ้ำ)"
        )

    temp_password = generate_temp_password(12)
    new_user = User(
        email=email,
        username=username,
        password_hash=hash_password(temp_password),
        full_name=body.full_name.strip(),
        role="school_admin",
        is_active=True,
        is_superuser=False,
        onboarding_completed=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(new_user)
    await db.flush()

    if teacher is not None:
        teacher.user_id = new_user.id
        teacher.school_id = school_uuid
    else:
        teacher = await _create_teacher_for_user(db, new_user, school_uuid)

    await db.commit()
    return {
        "status": "success",
        "user_id": str(new_user.id),
        "email": new_user.email,
        "username": new_user.username,
        "role": new_user.role,
        "school_id": str(school.id),
        "school_name": school.name,
        "temp_password": temp_password,
    }


@router.get("/schools/{school_id}/admins", response_model=List[SchoolAdminItem])
async def list_school_admins(
    school_id: UUID,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """List ``school_admin`` users bound to a school — backs the per-school
    "จัดการ admin" modal in the school hierarchy overview.

    Membership is resolved via Teacher.user_id → Teacher.school_id (the same
    binding ``resolve_school_scope`` uses), filtered to role ``school_admin``.
    Admin-only: school admins do not see other admins' account details.
    """
    res = await db.execute(
        select(User)
        .join(Teacher, Teacher.user_id == User.id)
        .where(
            Teacher.school_id == school_id,
            User.role == "school_admin",
            User.is_deleted == False,  # noqa: E712
        )
        .order_by(User.created_at.asc())
    )
    users = res.scalars().all()
    return [
        SchoolAdminItem(
            id=str(u.id),
            full_name=u.full_name,
            email=u.email,
            username=u.username,
            is_active=u.is_active,
            last_login=u.last_login,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.delete("/school-admins/{user_id}")
async def remove_school_admin(
    user_id: UUID,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Remove a school admin by demoting them to ``viewer``.

    The user stays bound to the school (Teacher row untouched) — they lose
    admin powers but keep viewer access, and the account/history are
    preserved. Safer than the generic ``PUT /users/{id}/role`` because it
    validates the target actually is a school_admin with a Teacher binding,
    and refuses to demote a super-admin or the caller's own account.
    """
    res = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == False)  # noqa: E712
    )
    user = res.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")
    if str(user.id) == str(current_user.id):
        raise HTTPException(400, "Cannot remove your own admin role")
    if user.role == "admin":
        raise HTTPException(400, "Cannot demote a super admin here")
    if user.role != "school_admin":
        raise HTTPException(400, "User is not a school admin")

    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user_id))
    ).scalar_one_or_none()
    if teacher is None:
        raise HTTPException(400, "User has no teacher/school binding")

    user.role = "viewer"
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "success", "user_id": str(user.id), "role": user.role}


@router.post("/school-admins/{user_id}/reset-password")
async def reset_school_admin_password(
    user_id: UUID,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Regenerate a school admin's temporary password.

    Same contract as ``create_school_admin``: the new temporary password is
    returned ONCE in the response — never logged, never stored in plaintext.
    The admin must change it on next login.
    """
    res = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == False)  # noqa: E712
    )
    user = res.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")
    if user.role != "school_admin":
        raise HTTPException(400, "User is not a school admin")

    temp_password = generate_temp_password(12)
    user.password_hash = hash_password(temp_password)
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {
        "status": "success",
        "user_id": str(user.id),
        "email": user.email,
        "username": user.username,
        "temp_password": temp_password,
    }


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
