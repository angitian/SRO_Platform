"""
Rolling Horizon Generator (M10 core — academic-mission-control.md §4).

Materializes daily timetable instances (T₀ → T₀+14) from the frozen master
(`timetable_entries`) and overlays academic calendar events.

IDEMPOTENCY (engineering checkpoint #2):
* Only dates/slots that do NOT exist yet are created (missing-only upsert).
* Re-runs NEVER overwrite rows whose operational_status is NOT 'SCHEDULED'
  (SUBSTITUTED / CANCELLED / COMPLETED) or whose `attendance_checked` is true.
* Only plain 'SCHEDULED' rows may have their pattern fields refreshed.
"""
from __future__ import annotations

import logging
import uuid
from datetime import date as date_cls
from datetime import datetime, time, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

import app.models  # noqa: F401  (circular-import guard)
from plugins.kru.models import (
    AcademicCalendarEvent,
    Classroom,
    DailyScheduleInstance,
    DailyScheduleStatus,
    TimetableEntry,
)

logger = logging.getLogger(__name__)

HORIZON_DAYS = 14


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


def _day_start(d: date_cls) -> datetime:
    return datetime.combine(d, time.min, tzinfo=timezone.utc)


def _day_end(d: date_cls) -> datetime:
    return datetime.combine(d, time.max, tzinfo=timezone.utc)


def horizon_window(start_date: Optional[date_cls] = None) -> tuple[date_cls, date_cls]:
    """Default window: today → today+13 (14 days), Monday-friendly."""
    start = start_date or date_cls.today()
    return start, start + timedelta(days=HORIZON_DAYS - 1)


async def materialize_horizon(
    db: AsyncSession,
    school_id,
    start_date: date_cls,
    end_date: date_cls,
) -> dict:
    """Materialize daily instances for [start_date, end_date] from published
    entries. Idempotent — see module docstring."""
    created = 0
    updated = 0
    skipped_overrides = 0

    entries = (
        await db.execute(
            select(TimetableEntry)
            .options(joinedload(TimetableEntry.lesson_block))
            .where(
                TimetableEntry.school_id == _u(school_id),
                TimetableEntry.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    if not entries:
        return {"created": 0, "updated": 0, "skipped_overrides": 0}

    classrooms = {
        str(c.id): c
        for c in (await db.execute(
            select(Classroom).where(Classroom.school_id == _u(school_id))
        )).scalars().all()
    }

    # Weekly patterns keyed by (day_of_week, period, classroom).
    by_key: dict = {}
    for e in entries:
        by_key.setdefault((e.day_of_week, e.period_number, str(e.classroom_id)), []).append(e)

    # Fetch existing instances in the window once (avoid per-row queries).
    existing_rows = (
        await db.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == _u(school_id),
                DailyScheduleInstance.calendar_date >= _day_start(start_date),
                DailyScheduleInstance.calendar_date <= _day_end(end_date),
            )
        )
    ).scalars().all()
    existing = {
        (str(r.calendar_date.date()), r.slot_index, str(r.class_id)): r
        for r in existing_rows
    }

    day = start_date
    while day <= end_date:
        dow = day.isoweekday()
        if dow <= 5:  # จ–ศ only
            for (e_dow, period, class_id), entries_for_slot in by_key.items():
                if e_dow != dow:
                    continue
                for e in entries_for_slot:
                    key = (day.isoformat(), period, class_id)
                    row = existing.get(key)
                    classroom = classrooms.get(class_id)
                    if row is None:
                        db.add(DailyScheduleInstance(
                            school_id=_u(school_id),
                            calendar_date=_day_start(day),
                            slot_index=period,
                            class_id=_u(class_id),
                            subject_id=e.lesson_block.subject_area if e.lesson_block else None,
                            assigned_teacher_id=e.teacher_id,
                            actual_teacher_id=None,
                            room_id=classroom.name if classroom else None,
                            operational_status=DailyScheduleStatus.SCHEDULED.value,
                        ))
                        created += 1
                    else:
                        # Checkpoint #2: never touch manual overrides.
                        if row.operational_status != DailyScheduleStatus.SCHEDULED.value \
                                or row.attendance_checked:
                            skipped_overrides += 1
                            continue
                        row.subject_id = e.lesson_block.subject_area if e.lesson_block else row.subject_id
                        row.assigned_teacher_id = e.teacher_id
                        row.room_id = classroom.name if classroom else row.room_id
                        updated += 1
        day += timedelta(days=1)

    await db.flush()
    logger.info(
        "rolling_horizon: +%d created, %d refreshed, %d overrides skipped "
        "(school=%s %s..%s)",
        created, updated, skipped_overrides, school_id, start_date, end_date,
    )
    return {"created": created, "updated": updated, "skipped_overrides": skipped_overrides}


async def apply_event_overlay(
    db: AsyncSession,
    school_id,
    event: AcademicCalendarEvent,
) -> int:
    """Suppress instances covered by an event → deficit ledger (Layer 2).

    Returns the number of instances suppressed. The event is the authority:
    whole-day events (start/end_period_num NULL) suppress every slot;
    otherwise only the period range.
    """
    start = _day_start(event.start_date.date())
    end = _day_end(event.end_date.date())
    instances = (
        await db.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == _u(school_id),
                DailyScheduleInstance.calendar_date >= start,
                DailyScheduleInstance.calendar_date <= end,
                DailyScheduleInstance.operational_status == DailyScheduleStatus.SCHEDULED.value,
            )
        )
    ).scalars().all()

    # Grade-band map for affected_grade_levels filtering (ป.ต้น/ป.ปลาย/ม.ต้น/ม.ปลาย).
    band_by_class: dict = {}
    if event.affected_grade_levels:
        classrooms = (
            await db.execute(
                select(Classroom).where(Classroom.school_id == _u(school_id))
            )
        ).scalars().all()
        for c in classrooms:
            band_by_class[str(c.id)] = grade_band(c.grade_level)

    suppressed = []
    for inst in instances:
        if event.start_period_num is not None and inst.slot_index < event.start_period_num:
            continue
        if event.end_period_num is not None and inst.slot_index > event.end_period_num:
            continue
        if band_by_class:
            band = band_by_class.get(str(inst.class_id))
            if band and band not in event.affected_grade_levels:
                continue
        inst.operational_status = DailyScheduleStatus.SUPPRESSED_BY_EVENT.value
        inst.event_disruption_id = event.id
        suppressed.append(inst)

    if suppressed:
        from .deficit_ledger import record_lost_periods_from_instances
        await record_lost_periods_from_instances(db, school_id, suppressed)
    await db.flush()
    return len(suppressed)


def grade_band(grade_level: int) -> str:
    """Map classroom grade_level (1–12) to a band key used by affected_grade_levels."""
    if grade_level is None:
        return "unknown"
    if grade_level <= 3:
        return "primary_low"      # ป.ต้น
    if grade_level <= 6:
        return "primary_high"     # ป.ปลาย
    if grade_level <= 9:
        return "lower_secondary"  # ม.ต้น
    return "upper_secondary"      # ม.ปลาย
