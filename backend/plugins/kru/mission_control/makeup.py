"""
Make-up matching (academic-mission-control.md §5) — deterministic Common Free
Windows: a lost period can be recovered when BOTH the assigned teacher and the
classroom are free in the same (day, period) of the materialized horizon.
No LLM guessing (ADR-0002); LLM may only ADD suggestions via services/llm/.
"""
from __future__ import annotations

import uuid
from datetime import date as date_cls
from datetime import datetime, time, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (circular-import guard)
from plugins.kru.models import (
    CoursePacingTracker,
    DailyScheduleInstance,
    DailyScheduleStatus,
    LostTeachingPeriod,
)


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def _day_start(d: date_cls) -> datetime:
    return datetime.combine(d, time.min, tzinfo=timezone.utc)


async def suggest_makeup(
    db: AsyncSession,
    school_id,
    horizon_days: int = 14,
    limit: int = 20,
) -> List[dict]:
    """For each un-made-up lost period, find candidate free windows
    (teacher free AND classroom free) in the upcoming horizon."""
    lost = (
        await db.execute(
            select(LostTeachingPeriod)
            .join(CoursePacingTracker, LostTeachingPeriod.tracker_id == CoursePacingTracker.id)
            .where(
                CoursePacingTracker.school_id == _u(school_id),
                LostTeachingPeriod.is_made_up == False,  # noqa: E712
                LostTeachingPeriod.is_active == True,  # noqa: E712
            )
            .order_by(LostTeachingPeriod.disrupted_date)
            .limit(100)
        )
    ).scalars().all()
    if not lost:
        return []

    start = date_cls.today()
    end = start + timedelta(days=horizon_days)
    instances = (
        await db.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == _u(school_id),
                DailyScheduleInstance.calendar_date >= _day_start(start),
                DailyScheduleInstance.calendar_date <= _day_start(end) + timedelta(days=1),
            )
        )
    ).scalars().all()

    # Occupancy maps: teacher busy / classroom busy per (date, slot).
    teacher_busy: dict = {}
    classroom_busy: dict = {}
    for inst in instances:
        key = (inst.calendar_date.date().isoformat(), inst.slot_index)
        teacher_busy.setdefault(key, set()).add(str(inst.assigned_teacher_id))
        if inst.actual_teacher_id:
            teacher_busy[key].add(str(inst.actual_teacher_id))
        classroom_busy.setdefault(key, set()).add(str(inst.class_id))

    suggestions: List[dict] = []
    for lost_row in lost:
        tracker = (
            await db.execute(
                select(CoursePacingTracker).where(CoursePacingTracker.id == lost_row.tracker_id)
            )
        ).scalar_one_or_none()
        if tracker is None:
            continue
        candidates = []
        day = start
        while day <= end:
            if day.isoweekday() <= 5:
                for slot in range(1, 9):
                    key = (day.isoformat(), slot)
                    if key == (lost_row.disrupted_date.date().isoformat(), lost_row.slot_index):
                        continue
                    t_busy = teacher_busy.get(key, set())
                    c_busy = classroom_busy.get(key, set())
                    class_free = str(tracker.class_id) not in c_busy
                    # The assigned teacher for this subject: find from instances of the same class+subject
                    teacher_ids = {
                        str(i.assigned_teacher_id)
                        for i in instances
                        if str(i.class_id) == str(tracker.class_id)
                        and i.subject_id == tracker.subject_id
                        and i.operational_status != DailyScheduleStatus.CANCELLED.value
                    }
                    teacher_ok = not (teacher_ids & t_busy) if teacher_ids else True
                    if class_free and teacher_ok:
                        candidates.append({
                            "date": day.isoformat(),
                            "period": slot,
                            "teacher_free": teacher_ok,
                            "classroom_free": class_free,
                        })
            day += timedelta(days=1)
        if candidates:
            suggestions.append({
                "lost_period_id": str(lost_row.id),
                "disrupted_date": lost_row.disrupted_date.date().isoformat(),
                "slot_index": lost_row.slot_index,
                "subject_id": tracker.subject_id,
                "class_id": str(tracker.class_id),
                "reason": lost_row.reason,
                "candidates": candidates[:5],
            })
        if len(suggestions) >= limit:
            break
    return suggestions


async def confirm_makeup(
    db: AsyncSession,
    school_id,
    lost_period_id: str,
    make_up_date: date_cls,
    make_up_slot_index: int,
) -> dict:
    """Confirm a make-up: mark ledger row + increment tracker + update the
    materialized instance (the target slot becomes a real taught class)."""
    lost_row = (
        await db.execute(
            select(LostTeachingPeriod)
            .join(CoursePacingTracker, LostTeachingPeriod.tracker_id == CoursePacingTracker.id)
            .where(
                CoursePacingTracker.school_id == _u(school_id),
                LostTeachingPeriod.id == _u(lost_period_id),
            )
        )
    ).scalar_one_or_none()
    if not lost_row:
        raise ValueError("Lost period not found")
    if lost_row.is_made_up:
        raise ValueError("Already made up")

    tracker = (
        await db.execute(
            select(CoursePacingTracker).where(CoursePacingTracker.id == lost_row.tracker_id)
        )
    ).scalar_one()

    # Reuse the original slot's instance as the make-up class (same subject).
    target = (
        await db.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == _u(school_id),
                DailyScheduleInstance.calendar_date == _day_start(make_up_date),
                DailyScheduleInstance.slot_index == make_up_slot_index,
                DailyScheduleInstance.class_id == tracker.class_id,
            )
        )
    ).scalar_one_or_none()
    if target is None:
        # No instance at the target slot — create one (mark as make-up lesson).
        target = DailyScheduleInstance(
            school_id=_u(school_id),
            calendar_date=_day_start(make_up_date),
            slot_index=make_up_slot_index,
            class_id=tracker.class_id,
            subject_id=tracker.subject_id,
            assigned_teacher_id=_assigned_teacher_of_tracker(db, tracker),
            operational_status=DailyScheduleStatus.COMPLETED.value,
        )
        db.add(target)
    else:
        if target.operational_status == DailyScheduleStatus.CANCELLED.value:
            raise ValueError("Target slot is cancelled — pick another window")
        target.operational_status = DailyScheduleStatus.COMPLETED.value
        target.subject_id = tracker.subject_id

    lost_row.is_made_up = True
    lost_row.make_up_date = _day_start(make_up_date)
    lost_row.make_up_slot_index = make_up_slot_index
    tracker.total_made_up_periods += 1
    await db.flush()
    return {
        "lost_period_id": str(lost_row.id),
        "made_up": True,
        "make_up_date": make_up_date.isoformat(),
        "make_up_slot_index": make_up_slot_index,
    }


async def _assigned_teacher_of_tracker(db, tracker) -> Optional[uuid.UUID]:
    inst = (
        await db.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.class_id == tracker.class_id,
                DailyScheduleInstance.subject_id == tracker.subject_id,
                DailyScheduleInstance.assigned_teacher_id.isnot(None),
            ).limit(1)
        )
    ).scalar_one_or_none()
    return inst.assigned_teacher_id if inst else None
