# -*- coding: utf-8 -*-
"""
Public schedule viewer — no-login timetable share (SRO_Timetable §6.2/6.3).

Endpoints (prefix `/api/v1/public`):
  GET /public/schedules/{token}        full schedule entries (classroom/teacher view)
  GET /public/schedules/{token}/meta   filters + version hash (client caching)

No authentication required — access is gated by the unguessable share token
(secrets.token_urlsafe(32)) + the link's ``is_active`` flag. The payload
exposes ONLY classroom / subject / teacher / period. No student names, no
scores, no personal data (PDPA — ADR-0023).
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session
from plugins.kru.timetable.schemas import PublicScheduleMeta, PublicScheduleResponse
from plugins.kru.timetable.service import (
    find_share_link,
    public_schedule_meta,
    public_schedule_payload,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/schedules/{token}", response_model=PublicScheduleResponse)
async def get_public_schedule(
    token: str,
    db: AsyncSession = Depends(get_database_session),
):
    link = await find_share_link(db, token)
    if not link:
        raise HTTPException(404, "Schedule link not found or revoked")
    return await public_schedule_payload(db, link)


@router.get("/schedules/{token}/meta", response_model=PublicScheduleMeta)
async def get_public_schedule_meta(
    token: str,
    db: AsyncSession = Depends(get_database_session),
):
    link = await find_share_link(db, token)
    if not link:
        raise HTTPException(404, "Schedule link not found or revoked")
    return await public_schedule_meta(db, link)