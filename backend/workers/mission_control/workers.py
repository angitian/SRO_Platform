"""
Mission Control worker jobs (M10 — academic-mission-control.md §9).

Registered in app/scheduler.py (APScheduler, nightly 02:00). Each job is a
plain async function over every active school — unit-testable directly.
"""
from __future__ import annotations

import logging

from sqlalchemy import select

from app.config.database import AsyncSessionLocal
from plugins.kru.models import School

logger = logging.getLogger(__name__)


async def run_rolling_horizon_all_schools(start_date=None, horizon_days: int = 14):
    """Nightly: materialize T₀→T₀+14 for every school with published entries."""
    from datetime import date, timedelta

    from plugins.kru.mission_control.rolling_horizon import materialize_horizon

    start = start_date or date.today()
    end = start + timedelta(days=horizon_days - 1)
    async with AsyncSessionLocal() as db:
        schools = (await db.execute(select(School).where(School.is_active == True))).scalars().all()  # noqa: E712
        for school in schools:
            try:
                await materialize_horizon(db, school.id, start, end)
                await db.commit()
            except Exception as exc:  # keep the loop alive per school
                await db.rollback()
                logger.error("rolling_horizon failed for school %s: %s", school.id, exc)
    logger.info("rolling_horizon: done for %d schools (%s..%s)", len(schools), start, end)


async def run_pacing_telemetry_all_schools(academic_year: str, term: str):
    """Recompute pacing totals/status per school/term."""
    from plugins.kru.mission_control.pacing import refresh_pacing

    async with AsyncSessionLocal() as db:
        schools = (await db.execute(select(School).where(School.is_active == True))).scalars().all()  # noqa: E712
        for school in schools:
            try:
                await refresh_pacing(db, school.id, academic_year, term)
                await db.commit()
            except Exception as exc:
                await db.rollback()
                logger.error("pacing refresh failed for school %s: %s", school.id, exc)
    logger.info("pacing telemetry: done for %d schools", len(schools))


async def run_hours_burn_down_checker(academic_year: str, term: str):
    """Andon Hours Alert — flag trackers below the 82% threshold.

    Notification delivery hooks into the notifications service (Phase 3).
    """
    from plugins.kru.mission_control.pacing import risk_radar

    alerts = []
    async with AsyncSessionLocal() as db:
        schools = (await db.execute(select(School).where(School.is_active == True))).scalars().all()  # noqa: E712
        for school in schools:
            try:
                alerts.extend(await risk_radar(db, school.id, academic_year, term))
            except Exception as exc:
                logger.error("burn-down check failed for school %s: %s", school.id, exc)
    logger.info("hours burn-down: %d risk trackers flagged", len(alerts))
    return alerts
