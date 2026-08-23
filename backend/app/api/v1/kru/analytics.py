# -*- coding: utf-8 -*-
"""KRU Analytics endpoints.

Currently exposes the unified end-of-term AI summary flow:

- POST /analytics/term-summary       — aggregate + LLM + cache
- GET  /analytics/term-summary       — read cached summary
- GET  /analytics/term-summary/pdf   — download PDF (ReportLab)

These endpoints are additive to the existing per-report-card AI diagnostic
flow under /scores/report-cards/{id}/ai-diagnostic.
"""

import logging
from typing import Any, Dict, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.api.dependencies.rbac import _inject_user_context
from app.models.user import User
from ._shared import _get_or_create_teacher

from app.services.term_summary import (
    generate_term_summary,
    get_cached_term_summary,
    generate_term_summary_pdf,
    generate_term_students_export,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _content_disposition(filename: str) -> str:
    """Build a Content-Disposition value that is safe for non-ASCII filenames.

    HTTP headers must be latin-1 encodable, so a raw Thai course name in the
    filename crashes StreamingResponse. Emit an ASCII-only fallback
    ``filename=`` plus an RFC 5987 ``filename*=UTF-8''`` percent-encoded
    value (pure ASCII) that modern browsers honor for the real name.
    """
    ascii_name = filename.encode("ascii", "ignore").decode("ascii").strip() or "download"
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{quote(filename)}'


class TermSummaryRequest(BaseModel):
    """Request body for POST /analytics/term-summary."""
    course_id: str
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    class_id: Optional[str] = None


@router.post("/analytics/term-summary")
async def post_term_summary(
    payload: TermSummaryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Aggregate the term's assessment data, call the LLM, cache, and return."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        result = await generate_term_summary(
            db=db,
            teacher_id=teacher.id,
            course_id=payload.course_id,
            academic_year=payload.academic_year,
            semester=payload.semester,
            class_id=payload.class_id,
        )
    except ValueError as e:
        msg = str(e)
        if "course_id" in msg or "not found" in msg:
            raise HTTPException(status_code=404, detail=msg)
        if "LLM" in msg or "API key" in msg or "GEMINI" in msg or "OPENAI" in msg:
            raise HTTPException(status_code=503, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    except Exception as e:
        logger.error("Term summary generation failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Term summary failed: {str(e)}")

    return result


@router.get("/analytics/term-summary")
async def get_term_summary(
    course_id: str = Query(...),
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    class_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return the cached term summary if present."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        result = await get_cached_term_summary(
            db=db,
            teacher_id=teacher.id,
            course_id=course_id,
            academic_year=academic_year,
            semester=semester,
            class_id=class_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Term summary lookup failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="ยังไม่มีรายงานสรุปผลรายเทอมที่บันทึกไว้ กรุณากำหนดการวิเคราะห์ใหม่",
        )
    return result


@router.get("/analytics/term-summary/pdf")
async def download_term_summary_pdf(
    course_id: str = Query(...),
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    class_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """Stream a Thai PDF (ReportLab) of the cached term summary."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        payload = await get_cached_term_summary(
            db=db,
            teacher_id=teacher.id,
            course_id=course_id,
            academic_year=academic_year,
            semester=semester,
            class_id=class_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Term summary PDF lookup failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    if payload is None:
        raise HTTPException(
            status_code=404,
            detail="ยังไม่มีรายงานสรุปผลรายเทอมที่บันทึกไว้ กรุณากำหนดการวิเคราะห์ใหม่ก่อนส่งออก PDF",
        )

    try:
        pdf_bytes = generate_term_summary_pdf(payload)
    except Exception as e:
        logger.error("Term summary PDF build failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"PDF build failed: {str(e)}")

    meta = payload.get("meta", {}) or {}
    course_name = (meta.get("course_name") or "course").replace(" ", "_")
    sem = meta.get("semester") or "x"
    year = meta.get("academic_year") or "x"
    filename = f"term_summary_{course_name}_T{sem}_{year}.pdf"

    headers = {
        "Content-Disposition": _content_disposition(filename),
        "X-Cache": "false",
    }
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers=headers,
    )


@router.get("/analytics/term-summary/students/export")
async def download_term_summary_students(
    format: str = Query(..., pattern="^(excel|pdf)$"),
    course_id: str = Query(...),
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    class_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """Stream a per-student term-level diagnosis export (Excel or PDF)."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        payload = await get_cached_term_summary(
            db=db,
            teacher_id=teacher.id,
            course_id=course_id,
            academic_year=academic_year,
            semester=semester,
            class_id=class_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Term summary students export lookup failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    if payload is None:
        raise HTTPException(
            status_code=404,
            detail="ยังไม่มีรายงานสรุปผลรายเทอมที่บันทึกไว้ กรุณากำหนดการวิเคราะห์ใหม่ก่อนส่งออกรายงานรายบุคคล",
        )

    try:
        file_bytes = generate_term_students_export(payload, format)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Term summary students export build failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"Export build failed: {str(e)}")

    meta = payload.get("meta", {}) or {}
    course_name = (meta.get("course_name") or "course").replace(" ", "_")
    sem = meta.get("semester") or "x"
    year = meta.get("academic_year") or "x"
    ext = "xlsx" if format == "excel" else "pdf"
    filename = f"term_students_{course_name}_T{sem}_{year}.{ext}"

    media_type = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if format == "excel" else "application/pdf"
    )
    headers = {
        "Content-Disposition": _content_disposition(filename),
        "X-Cache": "false",
    }
    return StreamingResponse(
        iter([file_bytes]),
        media_type=media_type,
        headers=headers,
    )
