"""
Notification service (Phase 3 — in-app hub).

Creates/queries/marks notifications and exposes event hooks used by other
features (timetable publish, substitute decisions, task due, event overlay).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Sequence

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers models, circular-import guard)
from app.models.notification import Notification


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def create_notification(
    db: AsyncSession,
    user_id,
    title: str,
    body: Optional[str] = None,
    *,
    school_id=None,
    type: str = "system",
    ref_type: Optional[str] = None,
    ref_id=None,
    commit: bool = False,
) -> Notification:
    """Create one notification for one user."""
    n = Notification(
        user_id=_u(user_id),
        school_id=_u(school_id) if school_id else None,
        type=type,
        title=title,
        body=body,
        ref_type=ref_type,
        ref_id=_u(ref_id) if ref_id else None,
    )
    db.add(n)
    if commit:
        await db.commit()
    else:
        await db.flush()
    return n


async def bulk_notify(
    db: AsyncSession,
    user_ids: Sequence,
    title: str,
    body: Optional[str] = None,
    *,
    school_id=None,
    type: str = "system",
    ref_type: Optional[str] = None,
    ref_id=None,
) -> int:
    """Create one notification per user (batched insert). Returns count."""
    count = 0
    for uid in user_ids:
        await create_notification(
            db, uid, title, body,
            school_id=school_id, type=type, ref_type=ref_type, ref_id=ref_id,
        )
        count += 1
    await db.flush()
    return count


async def list_notifications(
    db: AsyncSession,
    user_id,
    limit: int = 50,
    unread_only: bool = False,
) -> List[Notification]:
    query = (
        select(Notification)
        .where(
            Notification.user_id == _u(user_id),
            Notification.is_active == True,  # noqa: E712
        )
        .order_by(Notification.created_at.desc())
        .limit(limit)
    )
    if unread_only:
        query = query.where(Notification.read_at.is_(None))
    return list((await db.execute(query)).scalars().all())


async def unread_count(db: AsyncSession, user_id) -> int:
    return (
        await db.execute(
            select(func.count(Notification.id)).where(
                Notification.user_id == _u(user_id),
                Notification.is_active == True,  # noqa: E712
                Notification.read_at.is_(None),
            )
        )
    ).scalar_one()


async def mark_read(db: AsyncSession, user_id, notification_id) -> bool:
    result = await db.execute(
        update(Notification)
        .where(
            Notification.id == _u(notification_id),
            Notification.user_id == _u(user_id),
            Notification.is_active == True,  # noqa: E712
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    await db.flush()
    return result.rowcount > 0


async def mark_all_read(db: AsyncSession, user_id) -> int:
    result = await db.execute(
        update(Notification)
        .where(
            Notification.user_id == _u(user_id),
            Notification.is_active == True,  # noqa: E712
            Notification.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    await db.flush()
    return result.rowcount


# ── event hooks (called by feature endpoints / workers) ─────────────────────

async def notify_timetable_published(
    db: AsyncSession, school_id, teacher_ids: Sequence, entries_count: int
) -> int:
    """Hooked after publish: every teacher on the timetable gets a note."""
    return await bulk_notify(
        db, teacher_ids,
        "ตารางสอนใหม่ถูกเผยแพร่",
        f"ตารางสอน {entries_count} คาบ พร้อมใช้งานแล้ว — ตรวจสอบตารางของคุณ",
        school_id=school_id, type="timetable", ref_type="timetable_publish",
    )


async def notify_substitute_status(
    db: AsyncSession, school_id, user_ids: Sequence, status: str, reason: Optional[str] = None,
) -> int:
    """Hooked after approve/reject: both teachers (resolved USER ids) are informed.

    Callers resolve Teacher → linked User ids before calling (notifications
    reference users.id, not teachers.id).
    """
    status_th = {"approved": "อนุมัติ", "rejected": "ไม่อนุมัติ"}.get(status, status)
    title = f"คำขอสอนแทนถูก{status_th}"
    body = f"คำขอสอนแทนถูก{status_th}" + (f" ({reason})" if reason else "")
    return await bulk_notify(
        db, user_ids,
        title, body,
        school_id=school_id, type="substitute", ref_type="substitute_log",
    )


async def notify_task_due(
    db: AsyncSession, school_id, teacher_ids: Sequence, task_title: str
) -> int:
    """Hooked by the nightly burn-down worker when tasks near their deadline."""
    return await bulk_notify(
        db, teacher_ids,
        "งานใกล้ครบกำหนด",
        f"'{task_title}' ใกล้ถึงเส้นตาย — อย่าลืมส่ง",
        school_id=school_id, type="task", ref_type="teacher_action_task",
    )


async def notify_event_overlay(
    db: AsyncSession, school_id, teacher_ids: Sequence, event_title: str, suppressed: int
) -> int:
    """Hooked after an event suppresses slots: affected teachers are told."""
    return await bulk_notify(
        db, teacher_ids,
        f"กิจกรรม '{event_title}'",
        f"งดเรียน {suppressed} คาบ — ระบบกันช่องว่างไว้ให้แล้ว",
        school_id=school_id, type="event", ref_type="academic_calendar_event",
    )
