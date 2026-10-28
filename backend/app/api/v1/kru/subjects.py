# -*- coding: utf-8 -*-
"""
Subject Catalog API (ทะเบียนวิชาเรียน — หน้า "จัดการวิชาเรียน").

Endpoints (prefix `/kru`):
  GET    /subjects          catalog list (+ครูประจำวิชา pool + card_count)
  POST   /subjects          create (admin-curated)
  PATCH  /subjects/{id}     update / assign teacher pool
  DELETE /subjects/{id}     soft-delete (is_active=false)

RBAC (AGENTS 5): gated by feature key "staff-directory" — same audience that
manages the staff directory manages the subject catalog. No trailing slashes
(AGENTS 7).
"""
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import require_feature, require_school_scope, require_write_access
from app.models.user import User

from plugins.kru.subjects import service as subject_service
from plugins.kru.subjects.schemas import (
    SubjectCreate,
    SubjectDeleteResponse,
    SubjectDetailResponse,
    SubjectListResponse,
    SubjectUpdate,
)

router = APIRouter()
logger = logging.getLogger(__name__)

_FEATURE_KEY = "staff-directory"


async def _require_school_context(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
    school_id: Optional[str] = Query(None),
) -> uuid.UUID:
    return await require_school_scope(
        current_user=current_user, db=db, school_id=school_id
    )


def _to_read(row: dict) -> dict:
    return row


@router.get("/subjects", response_model=SubjectListResponse)
async def list_subjects(
    include_inactive: bool = Query(False),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    rows = await subject_service.list_subjects(
        db, school_id, include_inactive=include_inactive
    )
    return {"subjects": rows}


@router.post("/subjects", response_model=SubjectDetailResponse,
             status_code=status.HTTP_201_CREATED)
async def create_subject(
    payload: SubjectCreate,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    try:
        subject = await subject_service.create_subject(
            db, school_id,
            name=payload.name,
            subject_code=payload.subject_code,
            subject_area=payload.subject_area,
            grade_levels=payload.grade_levels,
            teacher_ids=payload.teacher_ids,
            tags=payload.tags,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    await db.commit()
    rows = await subject_service.list_subjects(db, school_id, include_inactive=True)
    return {"subject": next(r for r in rows if r["id"] == str(subject.id))}


@router.patch("/subjects/{subject_id}", response_model=SubjectDetailResponse)
async def update_subject(
    subject_id: str,
    payload: SubjectUpdate,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    try:
        subject = await subject_service.update_subject(
            db, school_id, subject_id,
            name=payload.name,
            subject_code=payload.subject_code,
            subject_area=payload.subject_area,
            grade_levels=payload.grade_levels,
            tags=payload.tags,
            is_active=payload.is_active,
            auto_created=payload.auto_created,
            teacher_ids=payload.teacher_ids,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ไม่พบวิชานี้ในโรงเรียน")
    await db.commit()
    rows = await subject_service.list_subjects(db, school_id, include_inactive=True)
    return {"subject": next(r for r in rows if r["id"] == str(subject.id))}


@router.delete("/subjects/{subject_id}", response_model=SubjectDeleteResponse)
async def delete_subject(
    subject_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    subject = await subject_service.update_subject(
        db, school_id, subject_id, is_active=False
    )
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ไม่พบวิชานี้ในโรงเรียน")
    await db.commit()
    return {"deleted": str(subject.id)}


@router.post("/subjects/clear")
async def clear_subjects(
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบวิชาทั้งหมดในคลังของโรงเรียน (soft-delete) — เพื่ออัปโหลดใหม่."""
    return await subject_service.clear_subjects(db, school_id)
