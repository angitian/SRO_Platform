# -*- coding: utf-8 -*-
"""
Timetable variant-day API — per-date master overrides (Timetable Studio).

Endpoints (prefix `/kru`):
  POST   /timetable/variants                create a variant day (draft)
  GET    /timetable/variants                list variant days of a term
  GET    /timetable/variants/{id}           detail: merged (classroom × period) view
  POST   /timetable/variants/{id}/pin       lock a block to a period (PINNED)
  POST   /timetable/variants/{id}/cut       remove a block from that day (CUT)
  POST   /timetable/variants/{id}/revert    drop the variant entry → back to master
  POST   /timetable/variants/{id}/solve     re-solve that day (day solver)
  POST   /timetable/variants/{id}/activate  publish the variant (master unchanged)
  POST   /timetable/variants/{id}/deactivate  back to draft
  DELETE /timetable/variants/{id}           soft-delete the variant day

Design (plan: Timetable Studio): the master weekly timetable
(timetable_entries) is frozen. A variant day is a per-date exception where
each master block is PINNED (ตรึง), CUT (ตัดออก) or re-SOLVED by the day
solver. The master is never mutated.
"""
import logging
from datetime import date as date_cls, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import (
    _inject_user_context,
    require_feature,
    require_role,
    require_school_scope,
)
from app.models.user import User
from plugins.kru.models import (
    Teacher,
    TimetableLessonBlock,
    TimetableSchedule,
    TimetableVariantDay,
    TimetableVariantEntry,
)
from plugins.kru.timetable.schemas import (
    SlotAssignmentOut,
    VariantBlockRequest,
    VariantDayCreate,
    VariantDayDetail,
    VariantDayRead,
    VariantPinRequest,
    VariantSolveRequest,
    VariantSolveResponse,
)
from plugins.kru.timetable.service import (
    replace_solved_entries,
    upsert_variant_entry,
    variant_blocks_for_day,
    variant_day_detail,
)
from plugins.kru.timetable.solver import SolverConfig, solve_day_timetable

router = APIRouter()
logger = logging.getLogger(__name__)

_VIEW_ROLES = ["teacher", "school_admin", "academic_head", "mep_head", "director", "admin"]


def _u(value) -> Optional[object]:
    import uuid

    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _resolve_school_id(db: AsyncSession, user: User):
    """Shared-scope resolver (ADR-0020/0021) — ``admin`` may pass an explicit
    ``?school_id=`` and never needs a Teacher profile; school-scoped roles
    keep their bound school."""
    return await require_school_scope(
        current_user=user,
        db=db,
        school_id=None,
    )


async def _load_variant(db: AsyncSession, school_id, variant_id: str) -> TimetableVariantDay:
    v = (
        await db.execute(
            select(TimetableVariantDay).where(
                TimetableVariantDay.school_id == _u(school_id),
                TimetableVariantDay.id == _u(variant_id),
                TimetableVariantDay.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not v:
        raise HTTPException(404, "Variant day not found")
    return v


async def _load_block(db: AsyncSession, school_id, block_id: str) -> TimetableLessonBlock:
    b = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.school_id == _u(school_id),
                TimetableLessonBlock.id == _u(block_id),
                TimetableLessonBlock.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not b:
        raise HTTPException(404, "Lesson block not found")
    return b


def _variant_read(v: TimetableVariantDay) -> dict:
    return {
        "id": str(v.id),
        "school_id": str(v.school_id),
        "academic_year": v.academic_year,
        "semester": v.semester,
        "variant_date": v.variant_date.date().isoformat(),
        "day_of_week": v.day_of_week,
        "label": v.label,
        "reason": v.reason,
        "status": v.status,
        "created_at": v.created_at,
    }


# ── CRUD ─────────────────────────────────────────────────────────────────────

@router.post("/timetable/variants", status_code=status.HTTP_201_CREATED, response_model=VariantDayRead)
async def create_variant_day(
    payload: VariantDayCreate,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)

    try:
        d = date_cls.fromisoformat(payload.variant_date)
    except ValueError:
        raise HTTPException(400, "variant_date must be ISO YYYY-MM-DD")
    dow = d.isoweekday()
    if dow > 5:
        raise HTTPException(400, "Variant days apply to จันทร์–ศุกร์ only (Mon–Fri).")

    existing = (
        await db.execute(
            select(TimetableVariantDay).where(
                TimetableVariantDay.school_id == school_id,
                TimetableVariantDay.variant_date == datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc),
            )
        )
    ).scalar_one_or_none()
    if existing:
        if existing.is_active:
            raise HTTPException(409, f"Variant day already exists for {payload.variant_date}")
        # Reactivate the soft-deleted row (unique constraint on school+date).
        # Start clean — drop any stale entries from the deleted day.
        from sqlalchemy import delete as sa_delete
        await db.execute(
            sa_delete(TimetableVariantEntry).where(
                TimetableVariantEntry.variant_day_id == existing.id
            )
        )
        existing.is_active = True
        existing.status = "draft"
        existing.label = payload.label
        existing.reason = payload.reason
        existing.created_by = current_user.id
        await db.commit()
        await db.refresh(existing)
        return _variant_read(existing)

    v = TimetableVariantDay(
        school_id=school_id,
        academic_year=payload.academic_year,
        semester=payload.semester,
        variant_date=datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc),
        day_of_week=dow,
        label=payload.label,
        reason=payload.reason,
        status="draft",
        created_by=current_user.id,
    )
    db.add(v)
    await db.commit()
    await db.refresh(v)
    return _variant_read(v)


@router.get("/timetable/variants", response_model=list[VariantDayRead])
async def list_variant_days(
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    query = select(TimetableVariantDay).where(
        TimetableVariantDay.school_id == school_id,
        TimetableVariantDay.is_active == True,  # noqa: E712
    ).order_by(TimetableVariantDay.variant_date.desc())
    if academic_year:
        query = query.where(TimetableVariantDay.academic_year == academic_year)
    if semester:
        query = query.where(TimetableVariantDay.semester == semester)
    rows = (await db.execute(query)).scalars().all()
    return [_variant_read(v) for v in rows]


@router.get("/timetable/variants/{variant_id}", response_model=VariantDayDetail)
async def get_variant_day(
    variant_id: str,
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    return await variant_day_detail(db, school_id, v)


@router.delete("/timetable/variants/{variant_id}", status_code=status.HTTP_200_OK)
async def delete_variant_day(
    variant_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    v.is_active = False
    await db.commit()
    return {"deleted": str(v.id)}


# ── per-block actions ────────────────────────────────────────────────────────

@router.post("/timetable/variants/{variant_id}/pin", response_model=VariantDayDetail)
async def pin_variant_block(
    variant_id: str,
    payload: VariantPinRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    b = await _load_block(db, school_id, payload.block_id)
    if b.is_double_period and payload.period > 7:
        raise HTTPException(400, "Double-period block must be pinned to คาบ 1–7.")
    await upsert_variant_entry(db, v.id, payload.block_id, payload.period, "pinned")
    return await variant_day_detail(db, school_id, v)


@router.post("/timetable/variants/{variant_id}/cut", response_model=VariantDayDetail)
async def cut_variant_block(
    variant_id: str,
    payload: VariantBlockRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    await _load_block(db, school_id, payload.block_id)
    await upsert_variant_entry(db, v.id, payload.block_id, None, "cut")
    return await variant_day_detail(db, school_id, v)


@router.post("/timetable/variants/{variant_id}/revert", response_model=VariantDayDetail)
async def revert_variant_block(
    variant_id: str,
    payload: VariantBlockRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Remove the variant entry for a block → it follows the master again."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    e = (
        await db.execute(
            select(TimetableVariantEntry).where(
                TimetableVariantEntry.variant_day_id == v.id,
                TimetableVariantEntry.block_id == _u(payload.block_id),
            )
        )
    ).scalar_one_or_none()
    if e:
        await db.delete(e)
        await db.commit()
    return await variant_day_detail(db, school_id, v)


# ── day solver ───────────────────────────────────────────────────────────────

@router.post("/timetable/variants/{variant_id}/solve", response_model=VariantSolveResponse)
async def solve_variant_day(
    variant_id: str,
    payload: VariantSolveRequest,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    """Re-solve ONE day: PINNED locked, CUT removed, the rest placed into
    free slots. Returns a preview — persist via /activate (or re-solve)."""
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)

    specs, occurrences = await variant_blocks_for_day(
        db, school_id, v, schedule_id=payload.schedule_id
    )
    entries = list((await db.execute(
        select(TimetableVariantEntry).where(TimetableVariantEntry.variant_day_id == v.id)
    )).scalars().all())
    pinned = {str(e.block_id): e.period for e in entries if e.mode == "pinned" and e.period}
    excluded = [str(e.block_id) for e in entries if e.mode == "cut"]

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

    result = solve_day_timetable(
        day=v.day_of_week,
        blocks=specs,
        pinned=pinned,
        excluded=excluded,
        occurrences=occurrences,
        time_limit_seconds=payload.time_limit_seconds or 10.0,
        config=SolverConfig.from_schedule(schedule),
    )

    if result.status in ("OPTIMAL", "FEASIBLE"):
        # Persist only non-pinned placements; double-period blocks are stored
        # by their START period (one variant entry per block).
        double_ids = {s.id for s in specs if s.is_double_period}
        placements = []
        for a in result.assignments:
            if a.block_id in pinned:
                continue  # keep the user's PINNED entry untouched
            if a.block_id in double_ids and any(
                b.block_id == a.block_id and b.period == a.period - 1
                for b in result.assignments
            ):
                continue  # second half of a double slot
            placements.append(a)
        await replace_solved_entries(db, v.id, placements)

    return VariantSolveResponse(
        status=result.status,
        objective=result.objective,
        assignments=[SlotAssignmentOut(block_id=a.block_id, day=a.day, period=a.period)
                     for a in result.assignments],
        conflicts=result.conflicts,
    )


# ── status ───────────────────────────────────────────────────────────────────

@router.post("/timetable/variants/{variant_id}/activate", response_model=VariantDayRead)
async def activate_variant_day(
    variant_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    v.status = "active"
    await db.commit()
    await db.refresh(v)
    return _variant_read(v)


@router.post("/timetable/variants/{variant_id}/deactivate", response_model=VariantDayRead)
async def deactivate_variant_day(
    variant_id: str,
    current_user: User = Depends(require_feature("timetable-admin")),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    school_id = await _resolve_school_id(db, current_user)
    v = await _load_variant(db, school_id, variant_id)
    v.status = "draft"
    await db.commit()
    await db.refresh(v)
    return _variant_read(v)
