# -*- coding: utf-8 -*-
"""Extraction-related endpoints for KRU Plugin."""

import logging
import uuid
from typing import Dict, Any
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, delete

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from app.models.document import Document
from app.models.extraction_run import ExtractionRun, ExtractionStatus, PluginType
from plugins.kru.models import (
    LessonPlan, AssessmentItem, AcademicContext, KRUSRORelationship,
    LearningObjective,
)
from plugins.kru.schemas import ExtractRequest

from ._shared import (
    _get_or_create_school_teacher,
    _resolve_extraction_run_config,
    _resolve_classroom_or_context,
)
from ._extraction_pipeline import _run_kru_background
from ._extraction_endpoints import router as _scan_router

router = APIRouter()
logger = logging.getLogger(__name__)

# Include scan/analysis endpoints
router.include_router(_scan_router)


@router.post("/lesson-plans/{lesson_plan_id}/re-extract", status_code=status.HTTP_202_ACCEPTED)
async def re_extract_lesson_plan(
    lesson_plan_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Re-run KRU extraction on an existing lesson plan.
    Deletes old objectives, assessments, and relationships, then queues a fresh background extraction.
    """
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    res = await db.execute(
        select(LessonPlan).where(
            and_(LessonPlan.id == lp_uuid, LessonPlan.is_active == True)
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    # Find the most recent extraction run for this lesson plan.
    # V2.x: use PostgreSQL JSON accessor (->>), not MySQL's json_extract.
    run_res = await db.execute(
        select(ExtractionRun)
        .where(ExtractionRun.settings.op('->>')('lesson_plan_id') == str(lp.id))
        .order_by(ExtractionRun.created_at.desc())
    )
    latest_run = run_res.scalars().first()
    if not latest_run:
        raise HTTPException(status_code=404, detail="No previous extraction found for this lesson plan")

    provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
        db, current_user.id
    )

    # Clear old extracted data
    await db.execute(delete(LearningObjective).where(LearningObjective.lesson_plan_id == lp.id))
    await db.execute(
        delete(AssessmentItem)
        .where(and_(
            AssessmentItem.lesson_plan_id == lp.id,
            AssessmentItem.source_type == "lesson_plan"
        ))
    )
    await db.execute(
        delete(KRUSRORelationship).where(
            and_(
                KRUSRORelationship.source_entity_id == lp.id,
                KRUSRORelationship.source_entity_type == "lesson_plan",
            )
        )
    )

    # Reset lesson plan
    lp.processing_status = "pending"
    lp.sro_extracted_at = None
    lp.extraction_confidence = None
    # P12d B2: clear pipeline-owned text so stale objectives don't leak
    # into the popup between re-extract trigger and Phase 3 persist.
    lp.learning_objectives_text = None

    # Create new extraction run
    new_run = ExtractionRun(
        document_id=latest_run.document_id,
        plugin_type=PluginType.KRU,
        provider=provider,
        model=model,
        status=ExtractionStatus.PENDING,
        settings={
            "lesson_plan_id": str(lp.id),
            "api_key_encrypted": api_key_encrypted,
            "base_url": base_url,
        },
    )
    db.add(new_run)
    await db.commit()
    await db.refresh(new_run)

    # Queue background task
    background_tasks.add_task(
        _run_kru_background,
        str(new_run.id),
        str(lp.id),
        str(latest_run.document_id),
    )

    return {
        "status": "queued",
        "run_id": str(new_run.id),
        "lesson_plan_id": str(lp.id),
        "message": "Re-extraction queued. Data will refresh automatically.",
    }


@router.get("/lesson-plans/{lesson_plan_id}/extracted-text")
async def get_lesson_plan_extracted_text(
    lesson_plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return the full extracted text stored on the Document linked to this lesson plan."""
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    # V2.x: use PostgreSQL JSON accessor (->>), not MySQL's json_extract.
    run_res = await db.execute(
        select(ExtractionRun)
        .where(ExtractionRun.settings.op('->>')('lesson_plan_id') == str(lp_uuid))
        .order_by(ExtractionRun.created_at.desc())
    )
    latest_run = run_res.scalars().first()
    if not latest_run or not latest_run.document_id:
        return {"extracted_text": None, "filename": None, "wave_used": None, "token_in": None, "token_out": None, "cost_thb": None}

    doc_res = await db.execute(
        select(Document).where(Document.id == latest_run.document_id)
    )
    document = doc_res.scalar_one_or_none()
    if not document:
        return {"extracted_text": None, "filename": None, "wave_used": None, "token_in": None, "token_out": None, "cost_thb": None}

    return {
        "extracted_text": document.extracted_text,
        "filename": document.filename,
        "wave_used": 2,
        "token_in": document.token_in,
        "token_out": document.token_out,
        "cost_thb": document.cost_thb,
    }


@router.post("/extract", status_code=status.HTTP_202_ACCEPTED)
async def extract_kru(
    request: ExtractRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Trigger KRU extraction pipeline on an uploaded document."""
    try:
        doc_uuid = uuid.UUID(request.document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document_id format")

    doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
    document = doc_res.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # V2.x: `academic_context_id` may actually be a classroom id (when the
    # course card is classroom-backed). Resolve to a real AcademicContext,
    # auto-provisioning one if needed. Explicit `classroom_id` wins.
    ctx = await _resolve_classroom_or_context(
        db, current_user, request.academic_context_id, request.classroom_id
    )

    try:
        school, teacher = await _get_or_create_school_teacher(db, current_user)
        logger.info("Resolved school=%s teacher=%s for user=%s", school.id, teacher.id, current_user.id)

        lesson_plan = LessonPlan(
            school_id=school.id,
            teacher_id=teacher.id,
            academic_context_id=ctx.id,
            title=request.lesson_title or document.filename or "Extracted Lesson Plan",
            subject_area=request.subject_area or "mathematics",
            academic_level=request.academic_level or "primary",
            duration_minutes=request.duration_minutes or 50,
            processing_status="pending",
            obec_strand_name=request.obec_strand_name,
            obec_standard_codes=request.obec_standard_codes,
            obec_indicator_ids=request.obec_indicator_ids,
            obec_curriculum_year=request.obec_curriculum_year or 2560,
            unit_title=request.unit_title,
            unit_number=request.unit_number,
            lesson_number=request.lesson_number,
            document_id=document.id,  # P9: link back to raw source document
        )
        # Tag the source document as a lesson_plan (idempotent — don't overwrite exam)
        if not document.source_type:
            document.source_type = "lesson_plan"
        # ── Store pre-scanned Wave 1 data on LessonPlan immediately ──
        # This allows the HITAL popup to show objectives, teaching methods,
        # activities, and resources right away without waiting for Wave 2.
        pre_objs = request.pre_scanned_objectives or []
        pre_methods = request.pre_scanned_teaching_methods or []
        pre_activities = request.pre_scanned_activities or []
        pre_resources = request.pre_scanned_resources_needed or []
        pre_duration = request.pre_scanned_duration_minutes

        if pre_objs:
            lesson_plan.learning_objectives_text = "\n".join(
                f"{i+1}. {o.get('objective_text', '')}" for i, o in enumerate(pre_objs) if o.get("objective_text")
            )
        if pre_methods:
            lesson_plan.teaching_methods = pre_methods
        if pre_activities:
            lesson_plan.teaching_materials = pre_activities
        if pre_resources:
            lesson_plan.resources_needed = pre_resources
        if pre_duration:
            lesson_plan.duration_minutes = pre_duration

        # Mark as "processing" so frontend knows data is being extracted
        if pre_objs or pre_methods or pre_activities or pre_resources:
            lesson_plan.processing_status = "processing"

        db.add(lesson_plan)
        await db.flush()
        await db.refresh(lesson_plan)
        logger.info("Created LessonPlan id=%s (pre-scanned: objs=%d methods=%d activities=%d resources=%d)",
                     lesson_plan.id, len(pre_objs), len(pre_methods), len(pre_activities), len(pre_resources))

        # Create LearningObjective records immediately from pre-scanned data
        # so the HITAL popup can display structured objectives right away.
        # Wave 2 will delete and recreate them if it produces different data.
        if pre_objs:
            from plugins.kru.models import LearningOutcomeLevel
            from ._helpers import _safe_enum
            for idx, obj in enumerate(pre_objs):
                try:
                    obj_text = obj.get("objective_text", "")
                    if not obj_text:
                        continue
                    lo = LearningObjective(
                        lesson_plan_id=lesson_plan.id,
                        title=obj_text[:500],
                        description=obj_text,
                        bloom_taxonomy_level=_safe_enum(LearningOutcomeLevel, obj.get("bloom_level"), "understand"),
                        cognitive_domain="cognitive",
                        extraction_confidence=float(obj.get("confidence_score", 0.8)),
                        position_in_lesson=idx + 1,
                    )
                    db.add(lo)
                except Exception as e:
                    logger.warning("KRU: skipping pre-scanned objective %d: %s", idx, e)
            await db.flush()
            logger.info("Created %d LearningObjective records from pre-scanned data", len(pre_objs))

        provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
            db, current_user.id
        )
        logger.info("Resolved extraction config: provider=%s model=%s has_key=%s", provider, model, bool(api_key_encrypted))

        run = ExtractionRun(
            document_id=document.id,
            plugin_type=PluginType.KRU,
            provider=provider,
            model=model,
            status=ExtractionStatus.PENDING,
            settings={
                "lesson_plan_id": str(lesson_plan.id),
                "api_key_encrypted": api_key_encrypted,
                "base_url": base_url,
                "pre_scanned_objectives": request.pre_scanned_objectives or [],
                "pre_scanned_assessments": request.pre_scanned_assessments or [],
                "pre_scanned_teaching_methods": request.pre_scanned_teaching_methods or [],
                "pre_scanned_activities": request.pre_scanned_activities or [],
                "pre_scanned_resources_needed": request.pre_scanned_resources_needed or [],
                "pre_scanned_duration_minutes": request.pre_scanned_duration_minutes,
            },
        )
        db.add(run)
        await db.commit()
        await db.refresh(run)
        logger.info("Created ExtractionRun id=%s, queuing background task", run.id)

        background_tasks.add_task(
            _run_kru_background,
            str(run.id),
            str(lesson_plan.id),
            str(document.id),
        )

        return {
            "run_id": str(run.id),
            "lesson_plan_id": str(lesson_plan.id),
            "document_id": str(document.id),
            "status": "pending",
            "message": "KRU extraction pipeline queued",
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unhandled error in extract_kru: %s", exc)
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}")
