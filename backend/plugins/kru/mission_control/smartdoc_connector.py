"""
SmartDoc connector (academic-mission-control.md §8) — maps GovDoc canonical
JSON (school_documents.extracted_data) into:
  * schedule_activities / ปิดวัน → academic_calendar_events (dedupe by
    metadata.smartdoc_id + doc_number)
  * deadlines / ภาระงาน ("ส่ง ปพ.5 ภายใน 18 ต.ค.") → teacher_action_tasks

Phase 4 (M4) implements plugins/govdoc/ extraction; this module is the
consumer. Until then the API layer can seed events/tasks manually.
"""
from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (circular-import guard)
from plugins.kru.models import AcademicCalendarEvent, CalendarEventType, TeacherActionTask

logger = logging.getLogger(__name__)


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def sync_document_events_and_tasks(
    db: AsyncSession,
    school_id,
    smartdoc_id: str,
    doc_number: str,
    doc_title: str,
    extracted_data: dict,
) -> dict:
    """Upsert events + tasks from one school_document. Idempotent — keyed by
    smartdoc_id so re-running never duplicates (checkpoint: dedupe anchor)."""
    created_events = 0
    created_tasks = 0

    # ── schedule_activities → academic_calendar_events ──────────────────────
    # Dedupe by smartdoc_id (DB-agnostic: JSON path queries differ on PG/SQLite).
    existing_events = (
        await db.execute(
            select(AcademicCalendarEvent).where(
                AcademicCalendarEvent.school_id == _u(school_id),
                AcademicCalendarEvent.event_metadata.isnot(None),
            )
        )
    ).scalars().all()
    seen_smartdoc_ids = {
        str((e.event_metadata or {}).get("smartdoc_id")) for e in existing_events
    }

    for activity in extracted_data.get("schedule_activities") or []:
        date_iso = activity.get("date_iso")
        if not date_iso:
            continue
        try:
            d = date.fromisoformat(str(date_iso)[:10])
        except ValueError:
            continue
        if str(smartdoc_id) in seen_smartdoc_ids:
            continue
        title = f"{doc_title}: {activity.get('location') or 'กิจกรรม'}"
        db.add(AcademicCalendarEvent(
            school_id=_u(school_id),
            academic_year=str(d.year + 543 if d.month >= 5 else d.year + 542),
            term="1" if 5 <= d.month <= 10 else "2",
            title=title,
            event_type=CalendarEventType.ACTIVITY.value,
            start_date=datetime.combine(d, time.min, tzinfo=timezone.utc),
            end_date=datetime.combine(d, time.max, tzinfo=timezone.utc),
            affects_teaching=True,
            event_metadata={"smartdoc_id": str(smartdoc_id), "doc_number": doc_number},
        ))
        created_events += 1

    # ── deadlines → teacher_action_tasks ────────────────────────────────────
    from plugins.kru.models import Teacher
    teachers = (await db.execute(
        select(Teacher).where(Teacher.school_id == _u(school_id))
    )).scalars().all()

    for deadline in extracted_data.get("deadlines") or []:
        due_iso = deadline.get("due_date_iso") or deadline.get("due_datetime")
        if not due_iso:
            continue
        try:
            due = datetime.fromisoformat(str(due_iso))
        except ValueError:
            continue
        existing = (
            await db.execute(
                select(TeacherActionTask.id).where(
                    TeacherActionTask.school_id == _u(school_id),
                    TeacherActionTask.source_smartdoc_id == _u(smartdoc_id),
                )
            )
        ).scalar_one_or_none()
        if existing:
            continue
        # Assign to all school teachers (school-wide circulars); per-teacher
        # targeting lands with Phase 4 HITL.
        for t in teachers[:50]:  # safety cap
            db.add(TeacherActionTask(
                school_id=_u(school_id),
                teacher_id=t.id,
                title=deadline.get("task") or f"{doc_title}: ภาระงาน",
                task_category=deadline.get("category") or "DUTY",
                due_datetime=due,
                source_smartdoc_id=_u(smartdoc_id),
                source_document_title=doc_title,
            ))
            created_tasks += 1

    await db.flush()
    logger.info("smartdoc_connector: +%d events, +%d tasks (doc=%s)", created_events, created_tasks, doc_number)
    return {"created_events": created_events, "created_tasks": created_tasks}
