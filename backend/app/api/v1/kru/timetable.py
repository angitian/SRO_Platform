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
    require_role,
    require_write_access,
)
from app.models.user import User
from plugins.kru.models import (
    SubstituteLog,
    Teacher,
    TimetableLessonBlock,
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
    SlotAssignmentOut,
    SubstituteRequest,
    ValidateMoveRequest,
    ValidateMoveResponse,
)
from plugins.kru.timetable.service import (
    blocks_to_specs,
    classroom_busy_at,
    entries_view,
    find_substitute_candidates,
    load_blocks,
    persist_entries,
    teacher_busy_at,
)
from plugins.kru.timetable.solver import TimetableSolver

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
    """School context for the current user (teacher profile required)."""
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user.id))
    ).scalar_one_or_none()
    if not teacher:
        raise HTTPException(
            status_code=403,
            detail="No teacher profile linked — school context required.",
        )
    return teacher.school_id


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
        "is_homeroom": bool(b.is_homeroom),
        "grade_group": b.grade_group,
        "is_active": bool(b.is_active),
        "created_at": b.created_at,
        "updated_at": b.updated_at,
    }


# ── lesson blocks ────────────────────────────────────────────────────────────

@router.post("/timetable/blocks", status_code=status.HTTP_201_CREATED,
             response_model=LessonBlockRead)
async def create_lesson_block(
    payload: LessonBlockCreate,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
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
        is_homeroom=payload.is_homeroom,
        grade_group=payload.grade_group,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return _block_to_dict(block)


@router.get("/timetable/blocks", response_model=list[LessonBlockRead])
async def list_lesson_blocks(
    classroom_id: Optional[str] = Query(None),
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
    rows = (await db.execute(query)).scalars().all()
    return [_block_to_dict(b) for b in rows]


@router.delete("/timetable/blocks/{block_id}", status_code=status.HTTP_200_OK)
async def delete_lesson_block(
    block_id: str,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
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
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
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
        return ImportBlocksResponse(parsed=0, errors=parsed.errors)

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
            is_homeroom=p.is_homeroom,
            grade_group=p.grade_group,
        )
        db.add(block)
        created.append(block)
    await db.commit()
    for b in created:
        await db.refresh(b)
    return ImportBlocksResponse(parsed=len(created), blocks=[_block_to_dict(b) for b in created])


# ── solver flows ─────────────────────────────────────────────────────────────

@router.post("/timetable/generate", response_model=GenerateResponse)
async def generate_timetable(
    payload: GenerateRequest,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Preflight → CP-SAT solve. Returns assignments WITHOUT persisting
    (preview/confirm pattern — publish is a separate explicit step)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    blocks = await load_blocks(db, school_id, payload.academic_year, payload.semester, payload.block_ids)
    if not blocks:
        return GenerateResponse(status="INFEASIBLE", conflicts=["No lesson blocks for this term."])

    specs = blocks_to_specs(blocks)
    preflight = run_preflight(specs)
    preflight_out = PreflightOut(
        ok=preflight.ok, errors=preflight.errors, warnings=preflight.warnings
    )
    if not preflight.ok:
        return GenerateResponse(status="INFEASIBLE", conflicts=preflight.errors,
                                preflight=preflight_out)

    result = TimetableSolver(specs, time_limit_seconds=payload.time_limit_seconds).solve()
    return GenerateResponse(
        status=result.status,
        objective=result.objective,
        assignments=[SlotAssignmentOut(block_id=a.block_id, day=a.day, period=a.period)
                     for a in result.assignments],
        conflicts=result.conflicts,
        preflight=preflight_out,
    )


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
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Persist solver entries (replacing the term baseline), run auto-assign,
    and write a publish log with the constraints snapshot (audit)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    blocks = await load_blocks(db, school_id, payload.academic_year, payload.semester)
    block_map = {str(b.id): b for b in blocks}
    missing = [a.block_id for a in payload.assignments if a.block_id not in block_map]
    if missing:
        raise HTTPException(400, f"Assignments reference unknown blocks: {missing[:5]}")

    log = await persist_entries(
        db, school_id, payload.academic_year, payload.semester,
        payload.assignments, blocks, current_user.id, payload.result_status,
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
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    return await entries_view(db, school_id, academic_year, semester, classroom_id, teacher_id)


# ── substitutes & ledger ─────────────────────────────────────────────────────

@router.get("/timetable/substitutes")
async def find_substitutes(
    date: date_cls = Query(...),
    period: int = Query(..., ge=1, le=8),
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
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    return await _decide_substitute(log_id, "approve", current_user, db)


@router.post("/timetable/substitutes/{log_id}/reject")
async def reject_substitute(
    log_id: str,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    return await _decide_substitute(log_id, "reject", current_user, db)
