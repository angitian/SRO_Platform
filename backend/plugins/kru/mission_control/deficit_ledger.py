"""
Deficit Ledger (academic-mission-control.md §5) — every suppressed/cancelled
slot lands here and is linked to its course pacing tracker.
"""
from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (circular-import guard)
from plugins.kru.models import (
    CoursePacingTracker,
    DailyScheduleInstance,
    LostTeachingPeriod,
)


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _find_or_create_tracker(
    db: AsyncSession,
    school_id,
    class_id,
    subject_id: str,
    academic_year: str,
    term: str,
) -> CoursePacingTracker:
    tracker = (
        await db.execute(
            select(CoursePacingTracker).where(
                CoursePacingTracker.school_id == _u(school_id),
                CoursePacingTracker.class_id == _u(class_id),
                CoursePacingTracker.subject_id == subject_id,
                CoursePacingTracker.academic_year == academic_year,
                CoursePacingTracker.term == term,
            )
        )
    ).scalar_one_or_none()
    if tracker is None:
        tracker = CoursePacingTracker(
            school_id=_u(school_id),
            academic_year=academic_year,
            term=term,
            class_id=_u(class_id),
            subject_id=subject_id,
        )
        db.add(tracker)
        await db.flush()
    return tracker


async def record_lost_periods_from_instances(
    db: AsyncSession,
    school_id,
    instances: List[DailyScheduleInstance],
    reason: str = "suppressed_by_event",
) -> int:
    """Write deficit-ledger rows for suppressed instances + bump trackers.

    Dedupe: (tracker, disrupted_date, slot_index) — re-running the overlay
    must not double-count (idempotent, checkpoint #2).
    """
    added = 0
    for inst in instances:
        # Term from the instance date (Thai school year approximation).
        dt = inst.calendar_date
        year = str(dt.year + 543 if dt.month >= 5 else dt.year + 543 - 1)  # พ.ศ.
        term = "1" if 5 <= dt.month <= 10 else "2"
        subject = inst.subject_id or "general"
        tracker = await _find_or_create_tracker(
            db, school_id, inst.class_id, subject, year, term
        )
        existing = (
            await db.execute(
                select(LostTeachingPeriod.id).where(
                    LostTeachingPeriod.tracker_id == tracker.id,
                    LostTeachingPeriod.disrupted_date == inst.calendar_date,
                    LostTeachingPeriod.slot_index == inst.slot_index,
                )
            )
        ).scalar_one_or_none()
        if existing:
            continue
        db.add(LostTeachingPeriod(
            tracker_id=tracker.id,
            disrupted_date=inst.calendar_date,
            slot_index=inst.slot_index,
            reason=reason,
            event_id=inst.event_disruption_id,
        ))
        tracker.total_lost_periods += 1
        added += 1
    await db.flush()
    return added


async def list_unmade_up(db: AsyncSession, school_id, limit: int = 100) -> List[LostTeachingPeriod]:
    rows = (
        await db.execute(
            select(LostTeachingPeriod)
            .join(CoursePacingTracker, LostTeachingPeriod.tracker_id == CoursePacingTracker.id)
            .where(
                CoursePacingTracker.school_id == _u(school_id),
                LostTeachingPeriod.is_made_up == False,  # noqa: E712
                LostTeachingPeriod.is_active == True,  # noqa: E712
            )
            .order_by(LostTeachingPeriod.disrupted_date)
            .limit(limit)
        )
    ).scalars().all()
    return list(rows)
