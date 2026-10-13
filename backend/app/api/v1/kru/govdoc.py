# -*- coding: utf-8 -*-
"""
GovDoc API (M4 basics — PLAN_V2_MVP_BUILD.md).

  POST /kru/govdoc/extract                upload .docx → extract → draft (school_admin)
  GET  /kru/govdoc/documents              list archive (teacher+)
  GET  /kru/govdoc/documents/{id}         detail + extracted_data
  POST /kru/govdoc/documents/{id}/confirm run SmartDoc connector → events/tasks (school_admin)
  POST /kru/govdoc/documents/{id}/sign    attach signed PDF → status signed (school_admin)

Flow: extract → HITL review (draft) → confirm (connector) → sign (archive).
"""
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import _inject_user_context, require_role
from app.models.user import User
from plugins.govdoc.extraction import extract_govdoc
from plugins.govdoc.models import SchoolDocument
from plugins.kru.models import Teacher
from plugins.kru.mission_control.smartdoc_connector import sync_document_events_and_tasks

router = APIRouter()
logger = logging.getLogger(__name__)

_VIEW_ROLES = ["teacher", "school_admin", "academic_head", "mep_head", "admin"]
_MANAGE_ROLES = ["school_admin", "admin"]


def _u(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


async def _resolve_school(db: AsyncSession, user: User):
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user.id))
    ).scalar_one_or_none()
    if not teacher:
        raise HTTPException(403, "No teacher profile linked — school context required.")
    return teacher


def _doc_to_dict(d: SchoolDocument) -> dict:
    return {
        "id": str(d.id),
        "doc_number": d.doc_number,
        "doc_date": d.doc_date.date().isoformat() if d.doc_date else None,
        "title": d.title,
        "signer_name": d.signer_name,
        "signer_position": d.signer_position,
        "status": d.status,
        "signed_file_url": d.signed_file_url,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


@router.post("/govdoc/extract", status_code=status.HTTP_201_CREATED)
async def extract_document(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Upload a .docx → deterministic canonical JSON → draft SchoolDocument."""
    if not (file.filename or "").lower().endswith(".docx"):
        raise HTTPException(400, "Only .docx files are supported in this round")
    await _inject_user_context(db, current_user.id)
    teacher = await _resolve_school(db, current_user)

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 10 MB)")

    import io
    import mammoth
    try:
        text_result = mammoth.extract_raw_text(io.BytesIO(content))
        raw_text = text_result.value
    except Exception as exc:
        raise HTTPException(422, f"Could not read .docx: {exc}")

    extraction = extract_govdoc(raw_text)
    header = extraction.get("header", {})
    doc = SchoolDocument(
        school_id=teacher.school_id,
        doc_number=header.get("doc_number"),
        title=header.get("title") or file.filename,
        status="draft",
        extracted_data=extraction,
        created_by=current_user.id,
    )
    if header.get("doc_date_iso"):
        from datetime import date
        doc.doc_date = date.fromisoformat(header["doc_date_iso"])
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    return {
        "document": _doc_to_dict(doc),
        "extraction": extraction,
        "hint": "ตรวจสอบ JSON แล้วกด confirm เพื่อแปลงเป็นกิจกรรม/งาน",
    }


@router.get("/govdoc/documents")
async def list_documents(
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    teacher = await _resolve_school(db, current_user)
    query = select(SchoolDocument).where(
        SchoolDocument.school_id == teacher.school_id,
        SchoolDocument.is_active == True,  # noqa: E712
    )
    if status_filter:
        query = query.where(SchoolDocument.status == status_filter)
    rows = (await db.execute(query.order_by(SchoolDocument.created_at.desc()))).scalars().all()
    return [_doc_to_dict(d) for d in rows]


@router.get("/govdoc/documents/{doc_id}")
async def get_document(
    doc_id: str,
    current_user: User = Depends(require_role(_VIEW_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    teacher = await _resolve_school(db, current_user)
    doc = (
        await db.execute(
            select(SchoolDocument).where(
                SchoolDocument.school_id == teacher.school_id,
                SchoolDocument.id == _u(doc_id),
                SchoolDocument.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    return {"document": _doc_to_dict(doc), "extracted_data": doc.extracted_data}


class ConfirmRequest(BaseModel):
    extracted_data: Optional[dict] = None  # optional HITL-edited JSON


@router.post("/govdoc/documents/{doc_id}/confirm")
async def confirm_document(
    doc_id: str,
    payload: ConfirmRequest,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    """Accept the extraction (with optional HITL edits) → SmartDoc connector
    → academic_calendar_events + teacher_action_tasks (dedupe by smartdoc_id)."""
    await _inject_user_context(db, current_user.id)
    teacher = await _resolve_school(db, current_user)
    doc = (
        await db.execute(
            select(SchoolDocument).where(
                SchoolDocument.school_id == teacher.school_id,
                SchoolDocument.id == _u(doc_id),
                SchoolDocument.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")

    if payload.extracted_data is not None:
        doc.extracted_data = payload.extracted_data
    data = doc.extracted_data or {}

    result = await sync_document_events_and_tasks(
        db, teacher.school_id, str(doc.id),
        doc.doc_number or "", doc.title, data,
    )
    doc.status = "pending_signature"
    await db.commit()
    return {
        "document_id": str(doc.id),
        "status": doc.status,
        "connector": result,
    }


class SignRequest(BaseModel):
    signed_file_url: str


@router.post("/govdoc/documents/{doc_id}/sign")
async def sign_document(
    doc_id: str,
    payload: SignRequest,
    current_user: User = Depends(require_role(_MANAGE_ROLES)),
    db: AsyncSession = Depends(get_database_session),
):
    await _inject_user_context(db, current_user.id)
    teacher = await _resolve_school(db, current_user)
    doc = (
        await db.execute(
            select(SchoolDocument).where(
                SchoolDocument.school_id == teacher.school_id,
                SchoolDocument.id == _u(doc_id),
                SchoolDocument.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document not found")
    doc.signed_file_url = payload.signed_file_url
    doc.status = "signed"
    await db.commit()
    return {"document_id": str(doc.id), "status": doc.status}
