"""Admin School Hierarchy endpoints — schools/teachers/assignments management.

Provides the data backing the redesigned ``/admin/rbac-management`` page:
school overview with teacher counts, per-school teacher drill-down, the
assignment list (previously write-only), and link/unlink user↔teacher
operations.

All endpoints require ``admin`` or ``school_admin``. ``school_admin`` is
scoped to their own school via ``_resolve_school_filter`` (ADR-0009).

Why a separate module: ``admin/__init__.py`` was approaching the 600-line
project LOC cap; hierarchy concerns are cohesive enough to merit their own
router, included via ``include_router`` from ``__init__.py``.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func, and_, or_, cast, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.rbac import require_role
from app.config.database import get_db
from app.models.user import User
from plugins.kru.models import (
    School,
    Teacher,
    TeacherClassroomAssignment,
)

# Reuse the cross-dialect UUID normalizer + school-admin scope helper from
# the control module so every new query stays consistent with existing ones.
from .control import _uuid_key, _resolve_school_filter

router = APIRouter(tags=["admin-hierarchy"])
logger = logging.getLogger(__name__)


# ── Response schemas ─────────────────────────────────────────────────────────


class AdminSchoolItemWithStats(BaseModel):
    """School row with teacher linkage stats for the overview table."""
    id: str
    name: str
    code: str
    school_mode_enabled: bool
    teacher_count: int
    linked_user_count: int
    admin_count: int


class AdminTeacherItem(BaseModel):
    """Teacher row joined with user + school for the drill-down table."""
    id: str
    user_id: Optional[str] = None
    full_name: str
    email: str
    school_id: Optional[str] = None
    school_name: Optional[str] = None
    username: Optional[str] = None
    is_active: bool = True


class AdminAssignmentItem(BaseModel):
    """One teacher→classroom assignment row, enriched with names for display."""
    id: str
    teacher_id: str
    teacher_name: str
    teacher_email: str
    school_id: Optional[str] = None
    school_name: Optional[str] = None
    classroom: str
    grade_level: int
    academic_year: str
    semester: Optional[str] = None
    is_primary: bool


class LinkTeacherRequest(BaseModel):
    """Body for POST /admin/teachers — link a user to a school as a teacher.

    If a Teacher row already exists for ``user_id`` (matched by
    ``Teacher.user_id``), its ``school_id`` is updated. Otherwise a new
    Teacher row is created from the user's identity (first/last name split,
    email). ``Teacher.user_id`` is unique, so a user can only be linked to
    one school at a time.
    """
    user_id: str
    school_id: str


class UpdateTeacherRequest(BaseModel):
    """Body for PUT /admin/teachers/{teacher_id} — move school or unlink user.

    Either field may be omitted (no change) or set. ``user_id: null`` means
    unlink the user from this teacher row (the Teacher row itself stays, so
    classroom assignments and historical data remain intact).
    """
    school_id: Optional[str] = None
    user_id: Optional[str] = None


# ── Endpoints ────────────────────────────────────────────────────────────────


@router.get("/schools", response_model=List[AdminSchoolItemWithStats])
async def list_schools_with_stats(
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    """List all active schools with teacher linkage stats.

    ``school_admin`` sees only their own school. The UNASSIGNED school
    (code="UNASSIGNED") is returned like any other so the frontend can
    render it as a warning row.
    """
    school_filter = await _resolve_school_filter(db, current_user)

    base = select(School).where(School.is_active == True)
    if school_filter is not None:
        base = base.where(School.id == school_filter)
    res = await db.execute(base)
    schools = res.scalars().all()

    # Aggregate teacher counts per school in one query (avoids N+1).
    if schools:
        school_ids = [s.id for s in schools]
        counts_res = await db.execute(
            select(
                Teacher.school_id.label("sid"),
                func.count(Teacher.id).label("teacher_count"),
                func.count(func.distinct(Teacher.user_id)).label("linked_user_count"),
            )
            .where(
                Teacher.is_active == True,
                Teacher.school_id.in_(school_ids),
            )
            .group_by(Teacher.school_id)
        )
        counts: Dict[Any, Dict[str, int]] = {}
        for row in counts_res:
            counts[row.sid] = {
                "teacher_count": int(row.teacher_count or 0),
                "linked_user_count": int(row.linked_user_count or 0),
            }
    else:
        counts = {}

    # Admin count per school (users with role school_admin bound via Teacher).
    admin_counts: Dict[Any, int] = {}
    if schools:
        admin_res = await db.execute(
            select(
                Teacher.school_id.label("sid"),
                func.count(User.id).label("admin_count"),
            )
            .join(User, Teacher.user_id == User.id)
            .where(
                Teacher.school_id.in_([s.id for s in schools]),
                User.role == "school_admin",
                User.is_deleted == False,  # noqa: E712
            )
            .group_by(Teacher.school_id)
        )
        for row in admin_res:
            admin_counts[row.sid] = int(row.admin_count or 0)

    return [
        AdminSchoolItemWithStats(
            id=str(s.id),
            name=s.name,
            code=s.code,
            school_mode_enabled=s.school_mode_enabled,
            teacher_count=counts.get(s.id, {}).get("teacher_count", 0),
            linked_user_count=counts.get(s.id, {}).get("linked_user_count", 0),
            admin_count=admin_counts.get(s.id, 0),
        )
        for s in schools
    ]


@router.get("/teachers", response_model=List[AdminTeacherItem])
async def list_teachers(
    school_id: Optional[str] = Query(
        None, description="Filter teachers by school (UUID). Omit for all."
    ),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    """List teachers joined with their user + school for the drill-down view.

    ``school_admin`` is always scoped to their own school regardless of the
    ``school_id`` query param (defense-in-depth: the param is honored only
    for platform admin).
    """
    scope_filter = await _resolve_school_filter(db, current_user)
    # school_admin: forced to own school. admin: optional ?school_id filter.
    effective_filter = scope_filter
    if effective_filter is None and school_id is not None:
        try:
            effective_filter = UUID(school_id)
        except (ValueError, AttributeError):
            raise HTTPException(400, "Invalid school_id format")

    stmt = (
        select(Teacher, User, School)
        .join(User, Teacher.user_id == User.id, isouter=True)
        .join(School, Teacher.school_id == School.id, isouter=True)
        .where(Teacher.is_active == True)
    )
    if effective_filter is not None:
        stmt = stmt.where(Teacher.school_id == effective_filter)
    res = await db.execute(stmt)
    rows = res.all()

    return [
        AdminTeacherItem(
            id=str(t.id),
            user_id=str(t.user_id) if t.user_id else None,
            full_name=(u.full_name if u else f"{t.first_name} {t.last_name}".strip() or "(unknown)"),
            email=(u.email if u else (t.email or "")),
            school_id=str(t.school_id) if t.school_id else None,
            school_name=(s.name if s else None),
            username=(u.username if u else None),
            is_active=(u.is_active if u else True),
        )
        for (t, u, s) in rows
    ]


@router.get(
    "/teacher-classroom-assignments",
    response_model=List[AdminAssignmentItem],
)
async def list_assignments(
    school_id: Optional[str] = Query(
        None, description="Filter by school (UUID). Omit for all."
    ),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    """List all teacher→classroom assignments enriched with names.

    Replaces the previous write-only behavior (POST/DELETE without a GET),
    which made it impossible to audit existing assignments from the UI.
    ``school_admin`` is scoped to their own school.
    """
    scope_filter = await _resolve_school_filter(db, current_user)
    effective_filter = scope_filter
    if effective_filter is None and school_id is not None:
        try:
            effective_filter = UUID(school_id)
        except (ValueError, AttributeError):
            raise HTTPException(400, "Invalid school_id format")

    stmt = (
        select(
            TeacherClassroomAssignment,
            Teacher,
            User,
            School,
        )
        .join(Teacher, TeacherClassroomAssignment.teacher_id == Teacher.id)
        .join(User, Teacher.user_id == User.id, isouter=True)
        .join(School, Teacher.school_id == School.id, isouter=True)
    )
    if effective_filter is not None:
        stmt = stmt.where(Teacher.school_id == effective_filter)
    res = await db.execute(stmt)
    rows = res.all()

    items: List[AdminAssignmentItem] = []
    for (a, t, u, s) in rows:
        teacher_name = (
            u.full_name if u else f"{t.first_name} {t.last_name}".strip() or "(unknown)"
        )
        teacher_email = u.email if u else (t.email or "")
        items.append(
            AdminAssignmentItem(
                id=str(a.id),
                teacher_id=str(a.teacher_id),
                teacher_name=teacher_name,
                teacher_email=teacher_email,
                school_id=str(t.school_id) if t.school_id else None,
                school_name=(s.name if s else None),
                classroom=a.classroom,
                grade_level=a.grade_level,
                academic_year=a.academic_year,
                semester=a.semester,
                is_primary=bool(a.is_primary),
            )
        )
    return items


async def _create_teacher_for_user(
    db: AsyncSession, user: User, school_id: UUID
) -> Teacher:
    """Build + add a Teacher row binding ``user`` to ``school_id``.

    Add + flush only — the caller commits so the row can be bundled into a
    larger transaction (e.g. creating a school admin creates the User and
    Teacher in one commit).
    """
    name_parts = (user.full_name or user.username or "").strip().split(" ", 1)
    teacher = Teacher(
        school_id=school_id,
        user_id=user.id,
        first_name=name_parts[0] if name_parts else "",
        last_name=name_parts[1] if len(name_parts) > 1 else "",
        email=str(user.email),
    )
    db.add(teacher)
    await db.flush()
    return teacher


@router.post("/teachers")
async def link_user_to_school(
    body: LinkTeacherRequest,
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    """Link a user to a school by creating or relocating their Teacher row.

    Behavior:
    - If a Teacher row already exists for ``user_id`` (matched by
      ``Teacher.user_id``), update its ``school_id`` (relocation).
    - Otherwise create a new Teacher row from the user's identity.

    Validations:
    - ``user_id`` must reference an existing non-deleted user.
    - ``school_id`` must reference an existing school.
    - ``school_admin`` may only link users to their own school.
    - A user cannot link themselves in a way that would lock them out
      (school_admin moving themselves to a different school is blocked).
    """
    # Parse + validate UUIDs (handles both hyphen and non-hyphen input).
    try:
        user_uuid = UUID(body.user_id)
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(400, "Invalid user_id format")
    try:
        school_uuid = UUID(body.school_id)
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(400, "Invalid school_id format")

    # school_admin: target school must be their own.
    scope_filter = await _resolve_school_filter(db, current_user)
    if scope_filter is not None and scope_filter != school_uuid:
        raise HTTPException(403, "school_admin can only link users to their own school")

    # Look up user.
    user_res = await db.execute(
        select(User).where(User.id == user_uuid, User.is_deleted == False)
    )
    user = user_res.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")

    # Look up school.
    school_res = await db.execute(select(School).where(School.id == school_uuid))
    school = school_res.scalar_one_or_none()
    if school is None:
        raise HTTPException(404, "School not found")

    # Find existing Teacher by user_id.
    teacher_res = await db.execute(
        select(Teacher).where(Teacher.user_id == user_uuid)
    )
    teacher = teacher_res.scalar_one_or_none()

    if teacher is not None:
        # Relocate existing teacher row.
        # Block school_admin from moving themselves out (lock-out guard).
        if (
            getattr(current_user, "role", None) == "school_admin"
            and str(user_uuid) == str(current_user.id)
            and teacher.school_id != school_uuid
        ):
            raise HTTPException(400, "Cannot move your own teacher profile to another school")
        teacher.school_id = school_uuid
        teacher.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(teacher)
        return {
            "status": "success",
            "teacher_id": str(teacher.id),
            "action": "relocated",
        }

    # Create new Teacher row from user identity.
    new_teacher = await _create_teacher_for_user(db, user, school_uuid)
    await db.commit()
    await db.refresh(new_teacher)
    return {
        "status": "success",
        "teacher_id": str(new_teacher.id),
        "action": "created",
    }


@router.put("/teachers/{teacher_id}")
async def update_teacher(
    teacher_id: UUID,
    body: UpdateTeacherRequest,
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
):
    """Update a Teacher row — move school or unlink user.

    ``user_id: null`` unlinks the user (the Teacher row stays so classroom
    assignments + historical data remain intact). ``school_id`` moves the
    teacher to another school.

    Validations:
    - Teacher must exist.
    - ``school_admin`` may only edit teachers in their own school, and may
      not move themselves out (lock-out guard).
    - When linking a new ``user_id``, that user must not already be linked
      to another Teacher row (``Teacher.user_id`` is unique).
    """
    teacher_res = await db.execute(select(Teacher).where(Teacher.id == teacher_id))
    teacher = teacher_res.scalar_one_or_none()
    if teacher is None:
        raise HTTPException(404, "Teacher not found")

    scope_filter = await _resolve_school_filter(db, current_user)
    if scope_filter is not None and teacher.school_id != scope_filter:
        raise HTTPException(403, "school_admin can only edit teachers in their own school")

    # ── school_id change (move) ────────────────────────────────────────────
    if body.school_id is not None:
        try:
            new_school_uuid = UUID(body.school_id)
        except (ValueError, AttributeError, TypeError):
            raise HTTPException(400, "Invalid school_id format")
        if scope_filter is not None and scope_filter != new_school_uuid:
            # school_admin cannot move a teacher to a school that isn't theirs.
            raise HTTPException(403, "school_admin can only move teachers to their own school")
        # Lock-out guard: school_admin cannot move their own profile out.
        if (
            getattr(current_user, "role", None) == "school_admin"
            and teacher.user_id is not None
            and str(teacher.user_id) == str(current_user.id)
            and teacher.school_id != new_school_uuid
        ):
            raise HTTPException(400, "Cannot move your own teacher profile to another school")
        # Verify target school exists.
        school_res = await db.execute(select(School).where(School.id == new_school_uuid))
        if school_res.scalar_one_or_none() is None:
            raise HTTPException(404, "School not found")
        teacher.school_id = new_school_uuid

    # ── user_id change (link / unlink) ─────────────────────────────────────
    # Distinguish "field omitted" (no change) from "field explicitly null"
    # (unlink) using Pydantic's model_fields_set. Without this, JSON ``null``
    # and an omitted key both parse to ``None`` and unlink would never fire.
    if "user_id" in body.model_fields_set:
        if body.user_id is None or body.user_id == "" or body.user_id == "null":
            # Unlink: clear user_id. Teacher row stays.
            # Lock-out guard: school_admin cannot unlink themselves.
            if (
                getattr(current_user, "role", None) == "school_admin"
                and teacher.user_id is not None
                and str(teacher.user_id) == str(current_user.id)
            ):
                raise HTTPException(400, "Cannot unlink your own user from your teacher profile")
            teacher.user_id = None
        else:
            try:
                new_user_uuid = UUID(body.user_id)
            except (ValueError, AttributeError, TypeError):
                raise HTTPException(400, "Invalid user_id format")
            # Verify user exists.
            user_res = await db.execute(
                select(User).where(User.id == new_user_uuid, User.is_deleted == False)
            )
            if user_res.scalar_one_or_none() is None:
                raise HTTPException(404, "User not found")
            # Unique check: user must not already be linked to another Teacher.
            existing_res = await db.execute(
                select(Teacher).where(
                    Teacher.user_id == new_user_uuid,
                    Teacher.id != teacher_id,
                )
            )
            if existing_res.scalar_one_or_none() is not None:
                raise HTTPException(400, "User is already linked to another teacher profile")
            teacher.user_id = new_user_uuid

    teacher.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(teacher)
    return {"status": "success", "teacher_id": str(teacher.id)}
