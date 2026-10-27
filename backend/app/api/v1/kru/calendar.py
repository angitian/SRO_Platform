# -*- coding: utf-8 -*-
"""
Academic Mission Control API (M10 core — PLAN_V2_MVP_BUILD.md).

Endpoints (prefix `/kru`):
  POST   /calendar/events            create event (school_admin)
  GET    /calendar/events            list events (teacher+)
  DELETE /calendar/events/{id}       soft-delete event (school_admin)
  POST   /calendar/horizon/generate  manual rolling-horizon trigger (school_admin)
  GET    /calendar/daily             materialized daily schedule (teacher+)
  GET    /calendar/tasks             task checklist (teacher: own; school_admin: all)
  POST   /calendar/tasks/{id}/complete       tick a task done (teacher: own)
  GET    /calendar/pacing            pacing matrix + risk radar (school_admin/academic_head)
  POST   /calendar/makeup/suggest    Common Free Windows suggestions (school_admin)
  POST   /calendar/makeup/confirm    confirm a make-up (school_admin)

RBAC v2: pacing/risk restricted to school_admin + academic_head; director is
read-only by construction (require_write_access on every write).
"""
import logging
import uuid
from datetime import date as date_cls
from datetime import datetime, time, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import (
    _inject_user_context,
    require_feature,
    require_role,
    require_school_scope,
    require_write_access,
)
from app.models.user import User
from plugins.kru.models import (
    AcademicCalendarEvent,
    Classroom,
    DailyScheduleInstance,
    Teacher,
    TeacherActionTask,
)
from plugins.kru.mission_control.deficit_ledger import list_unmade_up
from plugins.kru.mission_control.makeup import confirm_makeup, suggest_makeup
from plugins.kru.mission_control.pacing import refresh_pacing, risk_radar
from plugins.kru.mission_control.rolling_horizon import (
    apply_event_overlay,
    materialize_horizon,
)
from plugins.kru.mission_control.smartdoc_connector import sync_document_events_and_tasks

router = APIRouter()
logger = logging.getLogger(__name__)

_VIEW_ROLES = ["teacher", "school_admin", "academic_head", "mep_head", "director", "admin"]
_MANAGE_ROLES = ["school_admin", "admin"]


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _resolve_school_id(db: AsyncSession, user: User) -> uuid.UUID:
    """Shared-scope resolver — ``admin`` may pass an explicit ``?school_id=``
    and never needs a Teacher profile; school-scoped roles keep their bound
    school."""
    return await require_school_scope(
        current_user=user,
        db=db,
        school_id=None,
    )


async def _self_teacher(db: AsyncSession, user: User) -> Teacher:
    """The current user's Teacher row — used only by roles that self-scope
    their own rows (``teacher`` / ``mep_head``). They are always bound via a
    Teacher profile, so a missing one is a data error, never an admin path."""
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user.id))
    ).scalar_one_or_none()
    if not teacher:
        raise HTTPException(403, "No teacher profile linked — self-scope required.")
    return teacher


class EventCreate(BaseModel):
    title: str = Field(..., max_length=255)
    event_type: str = Field(..., pattern="^(HOLIDAY|CEREMONY|EXAM_PERIOD|ACTIVITY)$")
    academic_year: str
    term: str
    start_date: str  # ISO date
    end_date: str
    start_period_num: Optional[int] = Field(None, ge=1, le=8)
    end_period_num: Optional[int] = Field(None, ge=1, le=8)
    affects_teaching: bool = True
    affected_grade_levels: Optional[list[str]] = None
    metadata: Optional[dict] = None


class MakeupSuggestResponse(BaseModel):
    suggestions: list = []


class MakeupConfirmRequest(BaseModel):
    lost_period_id: str
    make_up_date: str  # ISO date
    make_up_slot_index: int = Field(..., ge=1, le=8)


# ── events (Layer 2) ─────────────────────────────────────────────────────────

@router.post("/calendar/events", status_code=status.HTTP_201_CREATED)
async def create_calendar_event(
    payload: EventCreate,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    start = datetime.combine(date_cls.fromisoformat(payload.start_date), time.min, tzinfo=timezone.utc)
    end = datetime.combine(date_cls.fromisoformat(payload.end_date), time.max, tzinfo=timezone.utc)
    event = AcademicCalendarEvent(
        school_id=school_id,
        academic_year=payload.academic_year,
        term=payload.term,
        title=payload.title,
        event_type=payload.event_type,
        start_date=start,
        end_date=end,
        start_period_num=payload.start_period_num,
        end_period_num=payload.end_period_num,
        affects_teaching=payload.affects_teaching,
        affected_grade_levels=payload.affected_grade_levels,
        event_metadata=payload.metadata,
    )
    db.add(event)
    await db.flush()
    # Overlay immediately (affects materialized instances).
    suppressed = await apply_event_overlay(db, school_id, event)
    # Phase 3 hook: notify teachers whose slots were suppressed (resolve
    # assigned_teacher_id → linked USER ids — notifications ref users.id).
    if suppressed:
        from sqlalchemy import select as _select
        from plugins.kru.models import DailyScheduleInstance, Teacher as _Teacher
        affected_teacher_ids = (
            await db.execute(
                _select(DailyScheduleInstance.assigned_teacher_id).where(
                    DailyScheduleInstance.event_disruption_id == event.id,
                    DailyScheduleInstance.assigned_teacher_id.isnot(None),
                ).distinct()
            )
        ).scalars().all()
        affected_users = (
            await db.execute(
                _select(_Teacher.user_id).where(
                    _Teacher.id.in_([_u(t) for t in affected_teacher_ids]),
                    _Teacher.user_id.isnot(None),
                )
            )
        ).scalars().all()
        from app.services import notification_service
        await notification_service.notify_event_overlay(
            db, school_id, list(affected_users), event.title, suppressed
        )
    await db.commit()
    return {
        "id": str(event.id),
        "title": event.title,
        "event_type": event.event_type,
        "suppressed_slots": suppressed,
    }


@router.get("/calendar/events")
async def list_calendar_events(
    from_date: Optional[date_cls] = Query(None),
    to_date: Optional[date_cls] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    query = select(AcademicCalendarEvent).where(
        AcademicCalendarEvent.school_id == school_id,
        AcademicCalendarEvent.is_active == True,  # noqa: E712
    )
    if from_date:
        query = query.where(AcademicCalendarEvent.start_date >= datetime.combine(from_date, time.min, tzinfo=timezone.utc))
    if to_date:
        query = query.where(AcademicCalendarEvent.end_date <= datetime.combine(to_date, time.max, tzinfo=timezone.utc))
    rows = (await db.execute(query.order_by(AcademicCalendarEvent.start_date))).scalars().all()
    return [
        {
            "id": str(e.id),
            "title": e.title,
            "event_type": e.event_type,
            "start_date": e.start_date.date().isoformat(),
            "end_date": e.end_date.date().isoformat(),
            "start_period_num": e.start_period_num,
            "end_period_num": e.end_period_num,
            "affects_teaching": bool(e.affects_teaching),
            "affected_grade_levels": e.affected_grade_levels,
        }
        for e in rows
    ]


@router.delete("/calendar/events/{event_id}")
async def delete_calendar_event(
    event_id: str,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    event = (
        await db.execute(
            select(AcademicCalendarEvent).where(
                AcademicCalendarEvent.school_id == school_id,
                AcademicCalendarEvent.id == _u(event_id),
                AcademicCalendarEvent.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not event:
        raise HTTPException(404, "Event not found")
    event.is_active = False
    await db.commit()
    return {"deleted": str(event.id)}


# ── rolling horizon (manual trigger for ops/testing) ─────────────────────────

@router.post("/calendar/horizon/generate")
async def generate_horizon(
    days: int = Query(14, ge=1, le=30),
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    from datetime import timedelta
    start = date_cls.today()
    end = start + timedelta(days=days - 1)
    result = await materialize_horizon(db, school_id, start, end)
    await db.commit()
    return result


# ── daily schedule view (Layer 1 materialized) ───────────────────────────────

@router.get("/calendar/daily")
async def daily_schedule(
    date: date_cls = Query(...),
    class_id: Optional[str] = Query(None),
    teacher_id: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    day_start = datetime.combine(date, time.min, tzinfo=timezone.utc)
    day_end = datetime.combine(date, time.max, tzinfo=timezone.utc)
    query = select(DailyScheduleInstance).where(
        DailyScheduleInstance.school_id == school_id,
        DailyScheduleInstance.calendar_date >= day_start,
        DailyScheduleInstance.calendar_date <= day_end,
    )
    # Teacher/mep_head auto-scope: only their own slots (Personal Portal).
    role = getattr(current_user, "role", "teacher")
    if role in ("teacher", "mep_head"):
        me = await _self_teacher(db, current_user)
        query = query.where(
            (DailyScheduleInstance.assigned_teacher_id == me.id)
            | (DailyScheduleInstance.actual_teacher_id == me.id)
        )
    elif teacher_id:
        query = query.where(
            (DailyScheduleInstance.assigned_teacher_id == _u(teacher_id))
            | (DailyScheduleInstance.actual_teacher_id == _u(teacher_id))
        )
    if class_id:
        query = query.where(DailyScheduleInstance.class_id == _u(class_id))
    rows = (await db.execute(query.order_by(DailyScheduleInstance.slot_index))).scalars().all()

    # Enrich with classroom + teacher display names (mirrors timetable
    # entries_view join — the cockpit timeline renders these directly).
    class_ids = {r.class_id for r in rows}
    teacher_ids = {r.assigned_teacher_id for r in rows}
    teacher_ids |= {r.actual_teacher_id for r in rows if r.actual_teacher_id}
    classrooms: dict = {}
    teachers: dict = {}
    if class_ids:
        class_rows = (
            await db.execute(select(Classroom).where(Classroom.id.in_(class_ids)))
        ).scalars().all()
        classrooms = {c.id: c.name for c in class_rows}
    if teacher_ids:
        teacher_rows = (
            await db.execute(select(Teacher).where(Teacher.id.in_(teacher_ids)))
        ).scalars().all()
        teachers = {t.id: t.full_name for t in teacher_rows}

    return [
        {
            "id": str(i.id),
            "date": i.calendar_date.date().isoformat(),
            "period": i.slot_index,
            "class_id": str(i.class_id),
            "classroom_name": classrooms.get(i.class_id, ""),
            "subject_id": i.subject_id,
            "room_id": i.room_id,
            "assigned_teacher_id": str(i.assigned_teacher_id),
            "assigned_teacher_name": teachers.get(i.assigned_teacher_id, ""),
            "actual_teacher_id": str(i.actual_teacher_id) if i.actual_teacher_id else None,
            "actual_teacher_name": teachers.get(i.actual_teacher_id, "") if i.actual_teacher_id else None,
            "operational_status": i.operational_status,
            "attendance_checked": bool(i.attendance_checked),
        }
        for i in rows
    ]


# ── tasks (Layer 3) ──────────────────────────────────────────────────────────

@router.get("/calendar/tasks")
async def list_tasks(
    include_completed: bool = Query(False),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    role = getattr(current_user, "role", "teacher")
    query = select(TeacherActionTask).where(
        TeacherActionTask.school_id == school_id,
        TeacherActionTask.is_active == True,  # noqa: E712
    )
    if role in ("teacher", "mep_head"):
        me = await _self_teacher(db, current_user)
        query = query.where(TeacherActionTask.teacher_id == me.id)
    if not include_completed:
        query = query.where(TeacherActionTask.is_completed == False)  # noqa: E712
    rows = (await db.execute(query.order_by(TeacherActionTask.due_datetime))).scalars().all()
    return [
        {
            "id": str(t.id),
            "title": t.title,
            "task_category": t.task_category,
            "due_datetime": t.due_datetime.isoformat(),
            "source_document_title": t.source_document_title,
            "is_completed": bool(t.is_completed),
            "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        }
        for t in rows
    ]


@router.post("/calendar/tasks/{task_id}/complete")
async def complete_task(
    task_id: str,
    current_user: User = Depends(require_write_access),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    task = (
        await db.execute(
            select(TeacherActionTask).where(
                TeacherActionTask.school_id == school_id,
                TeacherActionTask.id == _u(task_id),
                TeacherActionTask.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")
    if getattr(current_user, "role", "teacher") in ("teacher", "mep_head"):
        me = await _self_teacher(db, current_user)
        if str(task.teacher_id) != str(me.id):
            raise HTTPException(403, "Not your task")
    task.is_completed = True
    task.completed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"id": str(task.id), "is_completed": True}


# ── pacing telemetry (RBAC v2: academic_head + school_admin; gated by the
#    Feature Permission Registry "pacing" — ADR-0021) ─────────────────────────

@router.get("/calendar/pacing")
async def pacing_telemetry(
    academic_year: str = Query(...),
    term: str = Query(...),
    current_user: User = Depends(require_feature("pacing")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    await refresh_pacing(db, school_id, academic_year, term)
    await db.commit()
    radar = await risk_radar(db, school_id, academic_year, term)
    return {"academic_year": academic_year, "term": term, "risk_radar": radar}


# ── make-up (deterministic Common Free Windows) ──────────────────────────────

@router.post("/calendar/makeup/suggest", response_model=MakeupSuggestResponse)
async def makeup_suggest(
    horizon_days: int = Query(14, ge=1, le=30),
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    suggestions = await suggest_makeup(db, school_id, horizon_days=horizon_days)
    return MakeupSuggestResponse(suggestions=suggestions)


@router.post("/calendar/makeup/confirm")
async def makeup_confirm(
    payload: MakeupConfirmRequest,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    try:
        result = await confirm_makeup(
            db, school_id, payload.lost_period_id,
            date_cls.fromisoformat(payload.make_up_date), payload.make_up_slot_index,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    await db.commit()
    return result


# ── SmartDoc connector endpoint (feeds events/tasks from extracted JSON) ─────

class SmartDocSyncRequest(BaseModel):
    smartdoc_id: str
    doc_number: str
    doc_title: str
    extracted_data: dict


@router.post("/calendar/smartdoc-sync")
async def smartdoc_sync(
    payload: SmartDocSyncRequest,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    result = await sync_document_events_and_tasks(
        db, school_id, payload.smartdoc_id,
        payload.doc_number, payload.doc_title, payload.extracted_data,
    )
    await db.commit()
    return result
