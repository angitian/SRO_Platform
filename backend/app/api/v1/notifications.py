# -*- coding: utf-8 -*-
"""
Notifications API (Phase 3 — in-app hub).

  GET  /notifications               list (own, newest first)
  GET  /notifications/unread-count  badge count
  POST /notifications/{id}/read     mark one read
  POST /notifications/read-all      mark all read

Every user only ever sees their own notifications (user_id scope — AGENTS 4).
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import _inject_user_context
from app.models.user import User
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])
logger = logging.getLogger(__name__)


@router.get("")
@router.get("/")
async def list_notifications(
    limit: int = Query(50, ge=1, le=200),
    unread_only: bool = Query(False),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    rows = await notification_service.list_notifications(
        db, current_user.id, limit=limit, unread_only=unread_only
    )
    return [
        {
            "id": str(n.id),
            "type": n.type,
            "title": n.title,
            "body": n.body,
            "ref_type": n.ref_type,
            "ref_id": str(n.ref_id) if n.ref_id else None,
            "read": n.read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.get("/unread-count")
async def unread_count(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    return {"count": await notification_service.unread_count(db, current_user.id)}


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    ok = await notification_service.mark_read(db, current_user.id, notification_id)
    await db.commit()
    if not ok:
        raise HTTPException(404, "Notification not found")
    return {"id": notification_id, "read": True}


@router.post("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    count = await notification_service.mark_all_read(db, current_user.id)
    await db.commit()
    return {"marked": count}
