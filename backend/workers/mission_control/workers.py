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
    """Andon Hours Alert — flag trackers below the 82% threshold + notify
    teachers whose tasks are due within the reminder window (Phase 3 hook)."""
    from datetime import date, timedelta

    from plugins.kru.mission_control.pacing import risk_radar

    alerts = []
    due_notified = 0
    async with AsyncSessionLocal() as db:
        schools = (await db.execute(select(School).where(School.is_active == True))).scalars().all()  # noqa: E712
        for school in schools:
            try:
                alerts.extend(await risk_radar(db, school.id, academic_year, term))
                # Task-due reminders (Layer 3): due within reminder window, not completed.
                from datetime import datetime, timezone
                from plugins.kru.models import TeacherActionTask
                from app.services import notification_service
                window = date.today() + timedelta(days=3)
                tasks = (
                    await db.execute(
                        select(TeacherActionTask).where(
                            TeacherActionTask.school_id == school.id,
                            TeacherActionTask.is_active == True,  # noqa: E712
                            TeacherActionTask.is_completed == False,  # noqa: E712
                            TeacherActionTask.due_datetime <= datetime.combine(window, datetime.min.time(), tzinfo=timezone.utc),
                        )
                    )
                ).scalars().all()
                # One notification per task per teacher (dedupe by task id + user).
                # NOTE: task.teacher_id → teachers.id; notifications ref users.id,
                # so resolve the linked user first.
                from sqlalchemy import select as _sel
                from app.models.notification import Notification
                from plugins.kru.models import Teacher
                task_teacher_ids = {t.teacher_id for t in tasks}
                teacher_rows = (
                    await db.execute(
                        _sel(Teacher).where(Teacher.id.in_(list(task_teacher_ids)))
                    )
                ).scalars().all()
                teacher_to_user = {str(t.id): t.user_id for t in teacher_rows if t.user_id}
                for task in tasks:
                    uid = teacher_to_user.get(str(task.teacher_id))
                    if not uid:
                        continue
                    already = (
                        await db.execute(
                            _sel(Notification.id).where(
                                Notification.user_id == uid,
                                Notification.ref_type == "teacher_action_task",
                                Notification.ref_id == task.id,
                            )
                        )
                    ).scalar_one_or_none()
                    if already:
                        continue
                    await notification_service.notify_task_due(
                        db, school.id, [uid], task.title
                    )
                    due_notified += 1
                await db.commit()
            except Exception as exc:
                await db.rollback()
                logger.error("burn-down check failed for school %s: %s", school.id, exc)
    logger.info("hours burn-down: %d risk trackers flagged, %d task reminders", len(alerts), due_notified)
    return alerts
