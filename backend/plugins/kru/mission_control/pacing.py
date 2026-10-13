"""
Curriculum pacing telemetry (academic-mission-control.md §6) — 80% minimum
hours burn-down. Pacing = telemetry, NOT enforcement: the system flags and
notifies; academic staff decide (ADR-0017).

Projected Effective Hours = Actual Taught + Remaining Scheduled − Suppressed
                            + Make-up Hours
pacing_status:
  AT_RISK_HOURS — projected effective < 82% of mandated total
  BEHIND        — lost > 15% of scheduled (early-warning heuristic; the
                  milestone-lag signal needs ปพ.5/GradeMapper — Phase later)
  ON_TRACK      — otherwise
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
    DailyScheduleStatus,
    PacingStatus,
)

AT_RISK_THRESHOLD_PCT = 82
BEHIND_LOST_RATIO = 0.15


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def refresh_pacing(
    db: AsyncSession,
    school_id,
    academic_year: str,
    term: str,
) -> dict:
    """Recompute totals + status for every tracker of the school/term.

    Idempotent — derives everything from instances + ledger, no counters
    drift on re-run.
    """
    trackers = (
        await db.execute(
            select(CoursePacingTracker).where(
                CoursePacingTracker.school_id == _u(school_id),
                CoursePacingTracker.academic_year == academic_year,
                CoursePacingTracker.term == term,
                CoursePacingTracker.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()

    updated = 0
    for tracker in trackers:
        # scheduled = SCHEDULED + SUPPRESSED instances (all non-cancelled slots)
        instances = (
            await db.execute(
                select(DailyScheduleInstance).where(
                    DailyScheduleInstance.class_id == tracker.class_id,
                    DailyScheduleInstance.subject_id == tracker.subject_id,
                    DailyScheduleInstance.operational_status.in_([
                        DailyScheduleStatus.SCHEDULED.value,
                        DailyScheduleStatus.SUPPRESSED_BY_EVENT.value,
                        DailyScheduleStatus.COMPLETED.value,
                        DailyScheduleStatus.SUBSTITUTED.value,
                    ]),
                )
            )
        ).scalars().all()
        taught = sum(
            1 for i in instances
            if i.operational_status in (DailyScheduleStatus.COMPLETED.value, DailyScheduleStatus.SUBSTITUTED.value)
        )
        scheduled = len(instances)

        tracker.total_scheduled_periods = scheduled
        tracker.total_actual_taught_periods = taught

        lost = tracker.total_lost_periods
        projected = taught + tracker.total_made_up_periods + max(0, scheduled - lost - taught)
        ratio = (projected / tracker.mandated_total_periods * 100) if tracker.mandated_total_periods else 100.0

        if ratio < AT_RISK_THRESHOLD_PCT:
            tracker.pacing_status = PacingStatus.AT_RISK_HOURS.value
        elif scheduled > 0 and (lost / scheduled) > BEHIND_LOST_RATIO:
            tracker.pacing_status = PacingStatus.BEHIND.value
        else:
            tracker.pacing_status = PacingStatus.ON_TRACK.value
        updated += 1

    await db.flush()
    return {"updated": updated}


async def risk_radar(db: AsyncSession, school_id, academic_year: str, term: str) -> List[dict]:
    """Trackers below the 82% threshold — the Andon Hours Alert payload."""
    rows = (
        await db.execute(
            select(CoursePacingTracker).where(
                CoursePacingTracker.school_id == _u(school_id),
                CoursePacingTracker.academic_year == academic_year,
                CoursePacingTracker.term == term,
                CoursePacingTracker.pacing_status.in_([
                    PacingStatus.AT_RISK_HOURS.value,
                    PacingStatus.BEHIND.value,
                ]),
            )
        )
    ).scalars().all()
    return [
        {
            "tracker_id": str(t.id),
            "class_id": str(t.class_id),
            "subject_id": t.subject_id,
            "scheduled": t.total_scheduled_periods,
            "lost": t.total_lost_periods,
            "taught": t.total_actual_taught_periods,
            "made_up": t.total_made_up_periods,
            "mandated": t.mandated_total_periods,
            "pacing_status": t.pacing_status,
        }
        for t in rows
    ]
