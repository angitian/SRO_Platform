# -*- coding: utf-8 -*-
"""
Timetable API (M5/M6 — PLAN_V2_MVP_BUILD.md).

Endpoints (prefix `/kru`):
  POST   /timetable/blocks                create lesson block (school_admin)
  GET    /timetable/blocks                list blocks (school scope)
  DELETE /timetable/blocks/{id}           soft-delete block (school_admin)
  POST   /timetable/blocks/import         Excel/CSV import (school_admin)
  POST   /timetable/generate              preflight + CP-SAT solve (school_admin)
  POST   /timetable/validate-move         candidate-slot conflict check (teacher)
  POST   /timetable/publish               persist entries + auto-assign (school_admin)
  GET    /timetable                       view timetable (filters)
  GET    /timetable/substitutes           find substitute candidates
  POST   /timetable/substitutes           request a substitute (ledger entry)
  GET    /timetable/substitutes/ledger    approved substitute hours per teacher
  POST   /timetable/substitutes/{id}/approve|reject   school_admin

Every endpoint carries an RBAC dep (AGENTS 5); routers use "" aliases next to
"/" so the Next.js proxy never 307-redirects (AGENTS 7).
"""
import asyncio
import logging
import uuid
from datetime import date as date_cls
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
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
    Room,
    SubstituteLog,
    Teacher,
    TimetableLessonBlock,
    TimetableSchedule,
    TimetableShareLink,
)
from plugins.kru.timetable.auto_assign import apply_auto_assign
from plugins.kru.timetable.excel_parser import parse_blocks_file
from plugins.kru.timetable.preflight import run_preflight
from plugins.kru.timetable.schemas import (
    GenerateRequest,
    GenerateResponse,
    ImportBlocksResponse,
    LessonBlockCreate,
    LessonBlockRead,
    PreflightOut,
    PublishRequest,
    PublishResponse,
    RoomCreate,
    RoomRead,
    ShareLinkCreate,
    ShareLinkRead,
    SlotAssignmentOut,
    SubstituteRequest,
    ValidateMoveRequest,
    ValidateMoveResponse,
    WorkloadResponse,
)
from plugins.kru.timetable.service import (
    blocks_to_specs,
    classroom_busy_at,
    compute_teacher_workload,
    entries_view,
    find_substitute_candidates,
    load_blocks,
    persist_entries,
    teacher_busy_at,
    upsert_share_link,
)
from plugins.kru.timetable.solver import SolverConfig, TimetableSolver

router = APIRouter()
logger = logging.getLogger(__name__)

_VIEW_ROLES = ["teacher", "school_admin", "academic_head", "mep_head", "director", "admin"]
# Manage ops (blocks/import/generate/publish/substitutes-approve) are gated by
# the Feature Permission Registry "timetable-admin" (ADR-0021); default =
# school_admin + admin (SCHOOL_ADMIN_ONLY).


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _resolve_school_id(db: AsyncSession, user: User) -> uuid.UUID:
    """School context for the current user.

    Delegates to the shared ``require_school_scope`` (ADR-0020/0021):
    Teacher profile → unique-school fallback for manager roles; ``admin``
    may pass an explicit ``?school_id=`` (captured request-scoped by the
    auth dependency) and is never forced to bind a Teacher profile.
    """
    return await require_school_scope(
        current_user=user,
        db=db,
        school_id=None,
    )


def _block_to_dict(b: TimetableLessonBlock) -> dict:
    """Serialize a block with string UUIDs (pydantic v2 does not coerce UUID→str)."""
    return {
        "id": str(b.id),
        "school_id": str(b.school_id),
        "teacher_id": str(b.teacher_id),
        "secondary_teacher_id": str(b.secondary_teacher_id) if b.secondary_teacher_id else None,
        "class_teachers": b.class_teachers,
        "classroom_id": str(b.classroom_id),
        "subject_area": b.subject_area,
        "periods_per_week": b.periods_per_week,
        "is_double_period": bool(b.is_double_period),
        "fixed_day": b.fixed_day,
        "fixed_period": b.fixed_period,
        "fixed_slots": b.fixed_slots,
        "activity_group": b.activity_group,
        "lab_periods": b.lab_periods,
        "is_homeroom": bool(b.is_homeroom),
        "grade_group": b.grade_group,
        "room_id": str(b.room_id) if b.room_id else None,
        "is_outdoor_pe": bool(b.is_outdoor_pe),
        "is_heavy_subject": bool(b.is_heavy_subject),
        "schedule_id": str(b.schedule_id) if b.schedule_id else None,
        "is_active": bool(b.is_active),
        "created_at": b.created_at,
        "updated_at": b.updated_at,
    }


# ── lesson blocks ────────────────────────────────────────────────────────────

@router.post("/timetable/blocks", status_code=status.HTTP_201_CREATED,
             response_model=LessonBlockRead)
async def create_lesson_block(
    payload: LessonBlockCreate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)

    block = TimetableLessonBlock(
        school_id=school_id,
        teacher_id=_u(payload.teacher_id),
        secondary_teacher_id=_u(payload.secondary_teacher_id) if payload.secondary_teacher_id else None,
        class_teachers=payload.class_teachers or None,
        classroom_id=_u(payload.classroom_id),
        subject_area=payload.subject_area,
        periods_per_week=payload.periods_per_week,
        is_double_period=payload.is_double_period,
        fixed_day=payload.fixed_day,
        fixed_period=payload.fixed_period,
        fixed_slots=(
            [{"day": s.day, "period": s.period} for s in payload.fixed_slots]
            if payload.fixed_slots else None
        ),
        activity_group=payload.activity_group,
        lab_periods=payload.lab_periods,
        is_homeroom=payload.is_homeroom,
        grade_group=payload.grade_group,
        room_id=_u(payload.room_id) if payload.room_id else None,
        is_outdoor_pe=payload.is_outdoor_pe,
        is_heavy_subject=payload.is_heavy_subject,
        schedule_id=_u(payload.schedule_id) if payload.schedule_id else None,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return _block_to_dict(block)


@router.get("/timetable/blocks", response_model=list[LessonBlockRead])
async def list_lesson_blocks(
    classroom_id: Optional[str] = Query(None),
    schedule_id: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    query = select(TimetableLessonBlock).where(
        TimetableLessonBlock.school_id == school_id,
        TimetableLessonBlock.is_active == True,  # noqa: E712
    )
    if classroom_id:
        query = query.where(TimetableLessonBlock.classroom_id == _u(classroom_id))
    if schedule_id:
        query = query.where(TimetableLessonBlock.schedule_id == _u(schedule_id))
    rows = (await db.execute(query)).scalars().all()
    return [_block_to_dict(b) for b in rows]



@router.delete("/timetable/blocks/{block_id}", status_code=status.HTTP_200_OK)
async def delete_lesson_block(
    block_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    block = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.school_id == school_id,
                TimetableLessonBlock.id == _u(block_id),
                TimetableLessonBlock.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not block:
        raise HTTPException(404, "Block not found")
    block.is_active = False
    await db.commit()
    return {"deleted": str(block.id)}


@router.post("/timetable/blocks/import", response_model=ImportBlocksResponse)
async def import_lesson_blocks(
    academic_year: str = Query(...),
    semester: str = Query(...),
    file: UploadFile = File(...),
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    content = await file.read()
    parsed = await parse_blocks_file(
        db, school_id, file.filename or "blocks.xlsx", content,
        default_year=academic_year, default_semester=semester,
    )
    if parsed.errors:
        return ImportBlocksResponse(
            parsed=0, errors=parsed.errors, warnings=parsed.warnings,
            total_rows=parsed.total_rows, merged=len(parsed.merged_rows),
            skipped=parsed.total_rows - len(parsed.merged_rows),
        )

    created: list[TimetableLessonBlock] = []
    for p in parsed.blocks:
        block = TimetableLessonBlock(
            school_id=school_id,
            teacher_id=_u(p.teacher_id),
            secondary_teacher_id=_u(p.secondary_teacher_id) if p.secondary_teacher_id else None,
            class_teachers=p.class_teacher_ids or None,
            classroom_id=_u(p.classroom_id),
            subject_area=p.subject_area,
            periods_per_week=p.periods_per_week,
            is_double_period=p.is_double_period,
            fixed_day=p.fixed_day,
            fixed_period=p.fixed_period,
            fixed_slots=p.fixed_slots or None,
            lab_periods=p.lab_periods or None,
            is_homeroom=p.is_homeroom,
            grade_group=p.grade_group,
            room_id=_u(p.room_id) if p.room_id else None,
            is_outdoor_pe=p.is_outdoor_pe,
            is_heavy_subject=p.is_heavy_subject,
        )
        db.add(block)
        created.append(block)
    await db.commit()
    for b in created:
        await db.refresh(b)
    # P1 accounting: every input row is imported, merged, or an error.
    return ImportBlocksResponse(
        parsed=len(created),
        blocks=[_block_to_dict(b) for b in created],
        errors=parsed.errors,
        warnings=parsed.warnings,
        total_rows=parsed.total_rows,
        imported=len(created),
        merged=len(parsed.merged_rows),
        skipped=parsed.total_rows - len(created) - len(parsed.merged_rows)
        - (len(parsed.errors) if parsed.errors else 0),
    )


# ── rooms (facilities) ───────────────────────────────────────────────────────

def _room_to_dict(r: Room) -> dict:
    return {
        "id": str(r.id),
        "school_id": str(r.school_id),
        "name": r.name,
        "capacity": r.capacity,
        "facility_type": r.facility_type,
        "is_active": bool(r.is_active),
        "created_at": r.created_at,
        "updated_at": r.updated_at,
    }


@router.get("/timetable/rooms", response_model=list[RoomRead])
async def list_rooms(
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    rows = (
        await db.execute(
            select(Room).where(
                Room.school_id == school_id,
                Room.is_active == True,  # noqa: E712
            ).order_by(Room.name)
        )
    ).scalars().all()
    return [_room_to_dict(r) for r in rows]


@router.post("/timetable/rooms", status_code=status.HTTP_201_CREATED, response_model=RoomRead)
async def create_room(
    payload: RoomCreate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    room = Room(
        school_id=school_id,
        name=payload.name,
        capacity=payload.capacity,
        facility_type=payload.facility_type,
    )
    db.add(room)
    await db.commit()
    await db.refresh(room)
    return _room_to_dict(room)


@router.delete("/timetable/rooms/{room_id}", status_code=status.HTTP_200_OK)
async def delete_room(
    room_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    room = (
        await db.execute(
            select(Room).where(
                Room.school_id == school_id,
                Room.id == _u(room_id),
                Room.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not room:
        raise HTTPException(404, "Room not found")
    room.is_active = False
    await db.commit()
    return {"deleted": str(room.id)}


# ── solver flows ─────────────────────────────────────────────────────────────

@router.post("/timetable/generate", response_model=GenerateResponse)
async def generate_timetable(
    payload: GenerateRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Preflight → CP-SAT solve. Returns assignments WITHOUT persisting
    (preview/confirm pattern — publish is a separate explicit step).

    When ``schedule_id`` is supplied the solver uses that timetable's shape
    (periods_per_day / PE-hot window) and its optional constraint modes
    (max_consecutive, heavy_morning — off|soft|hard)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)

    schedule = None
    if payload.schedule_id:
        schedule = (
            await db.execute(
                select(TimetableSchedule).where(
                    TimetableSchedule.school_id == school_id,
                    TimetableSchedule.id == _u(payload.schedule_id),
                    TimetableSchedule.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
        if not schedule:
            raise HTTPException(404, "Schedule not found")
    config = SolverConfig.from_schedule(schedule)

    blocks = await load_blocks(
        db, school_id, payload.academic_year, payload.semester,
        payload.block_ids, schedule_id=payload.schedule_id,
    )
    if not blocks:
        return GenerateResponse(status="INFEASIBLE", conflicts=["No lesson blocks for this term."])

    specs = blocks_to_specs(blocks)
    preflight = run_preflight(specs, config=config)
    preflight_out = PreflightOut(
        ok=preflight.ok, errors=preflight.errors, warnings=preflight.warnings
    )
    if not preflight.ok:
        return GenerateResponse(status="INFEASIBLE", conflicts=preflight.errors,
                                preflight=preflight_out)

    logger.info("generate: loaded %d blocks, starting solver", len(specs))
    # CP-SAT is CPU-bound — run it in a worker thread so a long solve does
    # not freeze the whole event loop (health checks, other requests).
    result = await asyncio.to_thread(
        TimetableSolver(
            specs, time_limit_seconds=payload.time_limit_seconds, config=config
        ).solve
    )
    logger.info("generate: solver returned status=%s", result.status)

    # P3 — enrich missing blocks with Thai-readable names for the report.
    missing_out = []
    if result.missing:
        block_map = {str(b.id): b for b in blocks}
        t_ids = {block_map[m.block_id].teacher_id for m in result.missing
                 if m.block_id in block_map}
        c_ids = {block_map[m.block_id].classroom_id for m in result.missing
                 if m.block_id in block_map}
        from plugins.kru.models import Classroom as _Classroom
        t_names = {
            str(t.id): t.full_name for t in (await db.execute(
                select(Teacher).where(Teacher.id.in_([_u(t) for t in t_ids]))
            )).scalars().all()
        } if t_ids else {}
        c_names = {
            str(c.id): c.name for c in (await db.execute(
                select(_Classroom).where(_Classroom.id.in_([_u(c) for c in c_ids]))
            )).scalars().all()
        } if c_ids else {}
        for m in result.missing:
            b = block_map.get(m.block_id)
            missing_out.append({
                "block_id": m.block_id,
                "subject_area": m.subject_area,
                "teacher_id": str(b.teacher_id) if b else None,
                "teacher_name": t_names.get(str(b.teacher_id)) if b else None,
                "classroom_id": str(b.classroom_id) if b else None,
                "classroom_name": c_names.get(str(b.classroom_id)) if b else None,
                "periods_missing": m.periods_missing,
            })

    return GenerateResponse(
        status=result.status,
        objective=result.objective,
        assignments=[SlotAssignmentOut(block_id=a.block_id, day=a.day, period=a.period)
                     for a in result.assignments],
        conflicts=result.conflicts,
        preflight=preflight_out,
        missing_blocks=missing_out,
        note=result.note,
    )


@router.post("/timetable/preflight", response_model=PreflightOut)
async def preflight_timetable(
    payload: GenerateRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """POC preflight — run the deterministic feasibility checks WITHOUT
    solving, so the UI can show blocking issues up front."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    schedule = None
    if payload.schedule_id:
        schedule = (
            await db.execute(
                select(TimetableSchedule).where(
                    TimetableSchedule.school_id == school_id,
                    TimetableSchedule.id == _u(payload.schedule_id),
                    TimetableSchedule.is_active == True,  # noqa: E712
                )
            )
        ).scalar_one_or_none()
    config = SolverConfig.from_schedule(schedule)
    blocks = await load_blocks(
        db, school_id, payload.academic_year, payload.semester,
        payload.block_ids, schedule_id=payload.schedule_id,
    )
    report = run_preflight(blocks_to_specs(blocks), config=config)
    return PreflightOut(ok=report.ok, errors=report.errors, warnings=report.warnings)


@router.post("/timetable/validate-move", response_model=ValidateMoveResponse)
async def validate_move(
    payload: ValidateMoveRequest,
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Candidate highlighting + conflict explanation for the drag-drop grid."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    block = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.school_id == school_id,
                TimetableLessonBlock.id == _u(payload.block_id),
                TimetableLessonBlock.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not block:
        raise HTTPException(404, "Block not found")

    conflicts: list[str] = []
    teacher_ids = [str(block.teacher_id)]
    if block.secondary_teacher_id:
        teacher_ids.append(str(block.secondary_teacher_id))
    teacher_ids += [str(t) for t in (block.class_teachers or [])]

    # Fixed blocks at the candidate slot.
    fixed_hits = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.school_id == school_id,
                TimetableLessonBlock.is_active == True,  # noqa: E712
                TimetableLessonBlock.fixed_day == payload.day,
                TimetableLessonBlock.fixed_period == payload.period,
            )
        )
    ).scalars().all()
    for fb in fixed_hits:
        if str(fb.id) == str(block.id):
            continue
        conflicts.append(
            f"Fixed slot: block {fb.subject_area} is pinned to คาบ {payload.period} "
            f"วัน {payload.day}."
        )

    busy_blocks = await teacher_busy_at(db, school_id, teacher_ids, payload.day, payload.period)
    if busy_blocks:
        conflicts.append("Teacher already teaches this slot in published timetable.")

    if await classroom_busy_at(db, school_id, block.classroom_id, payload.day, payload.period):
        conflicts.append("Classroom already has a lesson in this slot.")

    return ValidateMoveResponse(allowed=not conflicts, conflicts=conflicts)


@router.post("/timetable/publish", response_model=PublishResponse)
async def publish_timetable(
    payload: PublishRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Persist solver entries (replacing the term baseline), run auto-assign,
    and write a publish log with the constraints snapshot (audit)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    blocks = await load_blocks(
        db, school_id, payload.academic_year, payload.semester,
        schedule_id=payload.schedule_id,
    )
    block_map = {str(b.id): b for b in blocks}
    missing = [a.block_id for a in payload.assignments if a.block_id not in block_map]
    if missing:
        raise HTTPException(400, f"Assignments reference unknown blocks: {missing[:5]}")

    log = await persist_entries(
        db, school_id, payload.academic_year, payload.semester,
        payload.assignments, blocks, current_user.id, payload.result_status,
        schedule_id=payload.schedule_id,
    )
    auto = await apply_auto_assign(
        db, school_id, payload.academic_year, payload.semester, blocks
    )
    # Phase 3 hook: notify every teacher on the timetable (via linked USER ids —
    # notifications.user_id references users.id, not teachers.id).
    from app.services import notification_service
    from plugins.kru.models import Teacher as _Teacher
    teacher_ids = {b.teacher_id for b in blocks}
    if b_secondary := {b.secondary_teacher_id for b in blocks if b.secondary_teacher_id}:
        teacher_ids |= b_secondary
    if teacher_ids:
        teacher_rows = (
            await db.execute(
                select(_Teacher).where(_Teacher.id.in_([_u(t) for t in teacher_ids]))
            )
        ).scalars().all()
        user_ids = [t.user_id for t in teacher_rows if t.user_id]
        if user_ids:
            await notification_service.notify_timetable_published(
                db, school_id, user_ids, log.entries_count
            )
    await db.commit()
    return PublishResponse(
        published=True,
        entries_count=log.entries_count,
        auto_assign=auto,
        publish_log_id=str(log.id),
    )


@router.get("/timetable")
@router.get("/timetable/")
async def view_timetable(
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    classroom_id: Optional[str] = Query(None),
    teacher_id: Optional[str] = Query(None),
    schedule_id: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    return await entries_view(
        db, school_id, academic_year, semester, classroom_id, teacher_id,
        schedule_id=schedule_id,
    )


# ── substitutes & ledger ─────────────────────────────────────────────────────

@router.get("/timetable/substitutes")
async def find_substitutes(
    date: date_cls = Query(...),
    period: int = Query(..., ge=1, le=12),
    subject_area: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    candidates = await find_substitute_candidates(
        db, school_id, date, period, subject_area
    )
    return {"date": date.isoformat(), "period": period, "candidates": candidates}


@router.post("/timetable/substitutes", status_code=status.HTTP_201_CREATED)
async def request_substitute(
    payload: SubstituteRequest,
    current_user: User = Depends(require_write_access),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)

    from plugins.kru.models import TimetableEntry
    entry = (
        await db.execute(
            select(TimetableEntry).where(
                TimetableEntry.school_id == school_id,
                TimetableEntry.id == _u(payload.timetable_entry_id),
            )
        )
    ).scalar_one_or_none()
    if not entry:
        raise HTTPException(404, "Timetable entry not found")

    log = SubstituteLog(
        school_id=school_id,
        original_teacher_id=entry.teacher_id,
        substitute_teacher_id=_u(payload.substitute_teacher_id),
        timetable_entry_id=_u(payload.timetable_entry_id),
        date=date_cls.fromisoformat(payload.date),
        period=payload.period,
        reason=payload.reason,
        status="pending",
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return {"id": str(log.id), "status": log.status}


@router.get("/timetable/substitutes/ledger")
async def substitute_ledger(
    teacher_id: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    from plugins.kru.timetable.service import approved_hours
    # Teacher/mep_head auto-scope: ledger of their own approved hours.
    effective_teacher_id = teacher_id
    role = getattr(current_user, "role", "teacher")
    if role in ("teacher", "mep_head"):
        me = (
            await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
        ).scalar_one_or_none()
        effective_teacher_id = str(me.id) if me else teacher_id
    hours = await approved_hours(db, school_id, teacher_id=effective_teacher_id,
                                 year=academic_year, semester=semester)
    names = {}
    if hours:
        rows = (
            await db.execute(select(Teacher).where(Teacher.id.in_([_u(t) for t in hours])))
        ).scalars().all()
        names = {str(t.id): t.full_name for t in rows}
    return [
        {"teacher_id": tid, "teacher_name": names.get(tid, ""), "approved_hours": h}
        for tid, h in sorted(hours.items(), key=lambda kv: -kv[1])
    ]


async def _decide_substitute(
    log_id: str,
    decision: str,  # "approve" | "reject"
    current_user: User,
    db: AsyncSession,
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    log = (
        await db.execute(
            select(SubstituteLog).where(
                SubstituteLog.school_id == school_id,
                SubstituteLog.id == _u(log_id),
            )
        )
    ).scalar_one_or_none()
    if not log:
        raise HTTPException(404, "Substitute log not found")
    log.status = "approved" if decision == "approve" else "rejected"
    log.approved_by = current_user.id
    import datetime as _dt
    log.approved_at = _dt.datetime.now(_dt.timezone.utc)
    # Phase 3 hook: inform both teachers (resolve teacher → linked user ids).
    from app.services import notification_service
    from plugins.kru.models import Teacher as _Teacher
    teacher_rows = (
        await db.execute(
            select(_Teacher).where(
                _Teacher.id.in_([log.original_teacher_id, log.substitute_teacher_id])
            )
        )
    ).scalars().all()
    user_ids = [t.user_id for t in teacher_rows if t.user_id]
    if user_ids:
        await notification_service.notify_substitute_status(
            db, school_id, user_ids, log.status, log.reason,
        )
    await db.commit()
    return {"id": str(log.id), "status": log.status}


@router.post("/timetable/substitutes/{log_id}/approve")
async def approve_substitute(
    log_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    return await _decide_substitute(log_id, "approve", current_user, db)


@router.post("/timetable/substitutes/{log_id}/reject")
async def reject_substitute(
    log_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    return await _decide_substitute(log_id, "reject", current_user, db)


# ── teacher workload (ภาระงานครู — logic.md §3.2) ───────────────────────────

@router.get("/timetable/workload", response_model=WorkloadResponse)
async def teacher_workload(
    academic_year: str = Query(...),
    semester: str = Query(...),
    schedule_id: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Per-teacher workload summary from the published timetable for a term.

    When ``schedule_id`` is given the report is limited to that timetable and
    the daily heatmap uses its ``periods_per_day``."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    periods_per_day = 8
    if schedule_id:
        sched = (
            await db.execute(
                select(TimetableSchedule).where(
                    TimetableSchedule.school_id == school_id,
                    TimetableSchedule.id == _u(schedule_id),
                )
            )
        ).scalar_one_or_none()
        if sched:
            periods_per_day = sched.periods_per_day
    return await compute_teacher_workload(
        db, school_id, academic_year, semester,
        periods_per_day=periods_per_day, schedule_id=schedule_id,
    )


# ── public share links (time_table.md §6.2/6.3) ─────────────────────────────

def _share_to_dict(s: TimetableShareLink) -> dict:
    return {
        "id": str(s.id),
        "school_id": str(s.school_id),
        "token": s.token,
        "academic_year": s.academic_year,
        "semester": s.semester,
        "label": s.label,
        "is_active": bool(s.is_active),
        "created_at": s.created_at,
    }


@router.post("/timetable/share", status_code=status.HTTP_201_CREATED, response_model=ShareLinkRead)
async def create_share_link(
    payload: ShareLinkCreate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Find-or-create the public share link for a term (one per school/term)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    link = await upsert_share_link(
        db, school_id, payload.academic_year, payload.semester,
        current_user.id, payload.label,
    )
    return _share_to_dict(link)


@router.get("/timetable/share", response_model=list[ShareLinkRead])
async def list_share_links(
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    rows = (
        await db.execute(
            select(TimetableShareLink).where(TimetableShareLink.school_id == _u(school_id))
        )
    ).scalars().all()
    return [_share_to_dict(s) for s in rows]


@router.delete("/timetable/share/{link_id}", status_code=status.HTTP_200_OK)
async def delete_share_link(
    link_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Revoke a share link (soft-delete — public viewer returns 404 after)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    link = (
        await db.execute(
            select(TimetableShareLink).where(
                TimetableShareLink.school_id == _u(school_id),
                TimetableShareLink.id == _u(link_id),
                TimetableShareLink.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not link:
        raise HTTPException(404, "Share link not found")
    link.is_active = False
    await db.commit()
    return {"deleted": str(link.id)}

@router.post("/timetable/blocks/clear")
async def clear_timetable_blocks(
    academic_year: str = Query(...),
    semester: str = Query(...),
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    from plugins.kru.timetable.schedule_service import clear_schedule_blocks
    return await clear_schedule_blocks(db, school_id, academic_year, semester)
