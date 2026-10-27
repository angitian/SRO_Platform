"""
Timetable schedules API — multiple named timetables per (school, term).

Each schedule owns its shape (periods_per_day / lunch / PE-hot) and optional
solver constraint modes; blocks/entries link to it via ``schedule_id``.

Endpoints
---------
GET    /timetable/schedules?year&semester           list schedules (cards)
POST   /timetable/schedules                         create (manual / empty)
POST   /timetable/schedules/{id}/clone              clone shape+blocks to new term
PATCH  /timetable/schedules/{id}                    update shape / constraints
DELETE /timetable/schedules/{id}                    soft-delete
POST   /timetable/schedules/{id}/classrooms         add classroom to snapshot
DELETE /timetable/schedules/{id}/classrooms/{row}   remove classroom
POST   /timetable/schedules/{id}/populate-classrooms snapshot term classrooms
GET    /timetable/schedules/{id}/rooms              central rooms for review
POST   /timetable/schedules/{id}/import             Excel multi-sheet import
"""
from __future__ import annotations

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session
from app.api.dependencies.rbac import (
    _inject_user_context,
    require_feature,
    require_role,
    require_school_scope,
)
from app.models.user import User
from plugins.kru.models import Teacher
from plugins.kru.timetable.schemas import (
    CloneScheduleRequest,
    ScheduleClassroomIn,
    ScheduleCreate,
    ScheduleRead,
    ScheduleUpdate,
)
from plugins.kru.timetable.schedule_service import (
    add_schedule_classroom,
    clone_schedule,
    create_schedule,
    delete_schedule,
    get_schedule,
    list_schedules,
    populate_classrooms_from_term,
    populate_rooms_central,
    remove_schedule_classroom,
    schedule_to_dict,
    update_schedule,
)

router = APIRouter()
logger = logging.getLogger(__name__)

_VIEW_ROLES = ["teacher", "school_admin", "academic_head", "mep_head", "director", "admin"]


def _u(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _resolve_school_id(db: AsyncSession, user: User):
    """Shared-scope resolver (ADR-0020/0021) — same semantics as timetable.py:
    manager accounts bound to UNASSIGNED or without a Teacher profile fall
    back to the unique enabled school; ``admin`` may pass an explicit
    ``?school_id=`` (request-scoped) and never needs a Teacher profile."""
    return await require_school_scope(
        current_user=user,
        db=db,
        school_id=None,
    )


async def _load(db: AsyncSession, school_id, schedule_id):
    s = await get_schedule(db, school_id, schedule_id)
    if not s:
        raise HTTPException(404, "Schedule not found")
    return s


# ── CRUD ─────────────────────────────────────────────────────────────────────

@router.get("/timetable/schedules", response_model=list[ScheduleRead])
async def list_timetable_schedules(
    academic_year: str = Query(...),
    semester: str = Query(...),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """All active schedules of a term — drives the timetable card grid."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    rows = await list_schedules(db, school_id, academic_year, semester)
    return [schedule_to_dict(s) for s in rows]


@router.post("/timetable/schedules", status_code=status.HTTP_201_CREATED,
             response_model=ScheduleRead)
async def create_timetable_schedule(
    payload: ScheduleCreate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Create a named timetable for a term (start empty / from config)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await create_schedule(db, school_id, payload, created_by=current_user.id)
    return schedule_to_dict(s)


@router.post("/timetable/schedules/{schedule_id}/clone",
             response_model=ScheduleRead)
async def clone_timetable_schedule(
    schedule_id: str,
    payload: CloneScheduleRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Clone an existing schedule — copies shape, periods, classroom snapshot
    and all lesson blocks into the new term (staff clone_term pattern)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    source = await _load(db, school_id, schedule_id)
    new = await clone_schedule(db, school_id, source, payload, created_by=current_user.id)
    return schedule_to_dict(new)


@router.patch("/timetable/schedules/{schedule_id}", response_model=ScheduleRead)
async def update_timetable_schedule(
    schedule_id: str,
    payload: ScheduleUpdate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Update shape (periods_per_day / lunch / PE-hot) + optional solver
    constraint modes. ``periods`` replaces the whole period table."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    s = await update_schedule(db, s, payload)
    return schedule_to_dict(s)


@router.delete("/timetable/schedules/{schedule_id}", status_code=status.HTTP_200_OK)
async def delete_timetable_schedule(
    schedule_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    await delete_schedule(db, s)
    return {"deleted": str(s.id)}


# ── classroom snapshot ───────────────────────────────────────────────────────

@router.post("/timetable/schedules/{schedule_id}/classrooms",
             status_code=status.HTTP_201_CREATED)
async def add_classroom_to_schedule(
    schedule_id: str,
    payload: ScheduleClassroomIn,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    row = await add_schedule_classroom(db, s, payload)
    return {
        "id": str(row.id),
        "classroom_id": str(row.classroom_id) if row.classroom_id else None,
        "name": row.name,
        "grade_level": row.grade_level,
        "is_extra": bool(row.is_extra),
    }


@router.delete("/timetable/schedules/{schedule_id}/classrooms/{row_id}")
async def remove_classroom_from_schedule(
    schedule_id: str,
    row_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    ok = await remove_schedule_classroom(db, s, row_id)
    if not ok:
        raise HTTPException(404, "Schedule classroom not found")
    return {"deleted": row_id}


@router.post("/timetable/schedules/{schedule_id}/populate-classrooms")
async def populate_classrooms(
    schedule_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Snapshot every active classroom of the schedule's term (idempotent)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    added = await populate_classrooms_from_term(db, s)
    return {"added": added}


@router.get("/timetable/schedules/{schedule_id}/rooms")
async def list_central_rooms(
    schedule_id: str,
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Central special rooms — school-scoped, shared across schedules."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    await _load(db, school_id, schedule_id)
    rooms = await populate_rooms_central(db, school_id)
    return [
        {
            "id": str(r.id),
            "name": r.name,
            "room_type": r.room_type,
            "capacity": r.capacity,
        }
        for r in rooms
    ]


# ── Excel import (multi-sheet: Course_Mapping / Classrooms / Rooms / Fixed_Slots) ──
@router.post("/timetable/schedules/{schedule_id}/import")
async def import_schedule_excel(
    schedule_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Multi-sheet Excel import — fills the schedule's classroom snapshot and
    creates lesson blocks bound to this schedule (schedule_id set on all).

    Supported sheets (all optional):
      * Course_Mapping — teacher / classroom / subject / periods → blocks
      * Classrooms — name / grade_level → schedule_classrooms snapshot
      * Rooms — central room definitions (school-scoped, upsert by name)
      * Fixed_Slots — special fixed activities → blocks with fixed_day/period

    A single-sheet legacy blocks file also works (parsed as Course_Mapping)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, "File too large (max 5MB)")

    from plugins.kru.timetable.schedule_import import import_schedule_workbook
    result = await import_schedule_workbook(db, school_id, s, content, file.filename or "")
    return result


# ── Teacher constraints (POC Teacher_Constraints — per-schedule JSON) ─────────
@router.get("/timetable/schedules/{schedule_id}/constraints")
async def get_teacher_constraints(
    schedule_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """POC Teacher_Constraints — per-teacher scheduling rules keyed by
    teacher id (unavailable_slots, admin_role, load bounds, …)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    return s.teacher_constraints or {}


@router.put("/timetable/schedules/{schedule_id}/constraints")
async def put_teacher_constraints(
    schedule_id: str,
    constraints: dict = Body(...),
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Replace the schedule's teacher_constraints map (full replace — the UI
    edits rows then saves the whole map)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    s = await _load(db, school_id, schedule_id)
    s.teacher_constraints = constraints or {}
    await db.commit()
    return {"ok": True, "count": len(s.teacher_constraints)}
