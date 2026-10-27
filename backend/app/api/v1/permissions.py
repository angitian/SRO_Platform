"""
Feature Permission Registry API (ADR-0021 — หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ).

Endpoints (prefix `/permissions`):
  GET /permissions/matrix?school_id=   — full matrix (admin: any school;
                                          school_admin: forced to own school)
  PUT /permissions/global              — global rules (admin only)
  PUT /permissions/school              — per-school overrides (admin or the
                                          school's own school_admin — ADR-0009)
  GET /permissions/effective           — current user's allowed features
                                          (drives the FE app gate)
"""
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.rbac import _inject_user_context, require_role
from app.config.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services import permission_service
from app.services.school_context import resolve_school_scope

router = APIRouter()


class PermissionRule(BaseModel):
    role: str
    allowed: Optional[bool] = None  # None = reset to inherit (school) / default (global)


class GlobalPermissionsUpdate(BaseModel):
    feature_key: str
    rules: List[PermissionRule]


class SchoolPermissionsUpdate(BaseModel):
    school_id: str
    feature_key: str
    rules: List[PermissionRule]


async def _user_school_scope(db: AsyncSession, current_user: User) -> Optional[uuid.UUID]:
    """School scope via the SHARED resolver — must match require_feature
    (teacher profile → fallback to the unique school-mode school)."""
    role = getattr(current_user, "role", "teacher")
    school_id, _error = await resolve_school_scope(db, current_user.id, role)
    return school_id


async def _require_school_admin_own_school(db: AsyncSession, current_user: User, school_id: uuid.UUID) -> None:
    """school_admin may only edit their own school (ADR-0009 defense-in-depth)."""
    if getattr(current_user, "role", "teacher") != "school_admin":
        return
    own = await _user_school_scope(db, current_user)
    if own is None or str(own) != str(school_id):
        raise HTTPException(403, "school_admin แก้ไขได้เฉพาะโรงเรียนของตัวเอง")


@router.get("/matrix")
async def get_permission_matrix(
    school_id: Optional[str] = Query(None, description="UUID (admin เท่านั้น) — ถ้าไม่ระบุ = global view"),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    resolved_school: Optional[uuid.UUID] = None
    if role == "school_admin":
        resolved_school = await _user_school_scope(db, current_user)
        if resolved_school is None:
            raise HTTPException(403, "บัญชี school_admin นี้ยังไม่มี Teacher profile ผูกกับโรงเรียน")
    elif school_id:
        try:
            resolved_school = uuid.UUID(school_id)
        except ValueError:
            raise HTTPException(400, "school_id ไม่ถูกต้อง")
    return await permission_service.get_matrix(db, resolved_school)


@router.put("/global")
async def put_global_permissions(
    payload: GlobalPermissionsUpdate,
    current_user: User = Depends(require_role(["admin"])),
    db: AsyncSession = Depends(get_db),
):
    await _inject_user_context(db, current_user.id)
    try:
        return await permission_service.set_global(
            db, payload.feature_key,
            [r.model_dump() for r in payload.rules],
            updated_by=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.put("/school")
async def put_school_permissions(
    payload: SchoolPermissionsUpdate,
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    await _inject_user_context(db, current_user.id)
    try:
        school_id = uuid.UUID(payload.school_id)
    except ValueError:
        raise HTTPException(400, "school_id ไม่ถูกต้อง")
    await _require_school_admin_own_school(db, current_user, school_id)
    try:
        return await permission_service.set_school(
            db, school_id, payload.feature_key,
            [r.model_dump() for r in payload.rules],
            updated_by=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/effective")
async def get_effective_permissions(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Current user's allowed feature set — the FE app gate reads this."""
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")
    school_id = await _user_school_scope(db, current_user)
    return await permission_service.get_effective(db, role, school_id)
