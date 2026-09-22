# -*- coding: utf-8 -*-
"""Lesson plan, learning objective, SRO, and exam analyzer endpoints."""

import asyncio
import logging
import uuid
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File, Form
from sqlalchemy import select, and_, func, update, or_, cast, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from app.models.extraction_run import ExtractionRun, ExtractionStatus
from plugins.kru.models import (
    LessonPlan, AssessmentItem, LearningObjective, KRUSRORelationship,
    Student, AcademicContext,
)
from plugins.kru.schemas import VerifyLessonPlanRequest, LessonPlanUpdateRequest, FinalizeReviewRequest
from plugins.kru.obec_db import get_indicators as get_obec_indicators
from plugins.kru.document_processor import extract_text_from_bytes

from ._shared import _get_or_create_school_teacher, _enum_val

logger = logging.getLogger(__name__)
router = APIRouter()


def _ensure_list(val) -> list:
    """Ensure a JSON column value is always returned as a list.
    SQLite may store JSON columns as strings; parse them back to lists."""
    if val is None:
        return []
    if isinstance(val, list):
        return val
    if isinstance(val, str):
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass
    return []


async def _fetch_latest_run_errors(
    db: AsyncSession, document_ids: List[uuid.UUID]
) -> Dict[str, Optional[str]]:
    """Batch-fetch the error_message of the latest ExtractionRun for each
    document_id. Returns a mapping {document_id_str: error_message_or_None}.
    Used by the lesson-plan list endpoint so the popup can show
    "สกัดได้ไม่ครบ: ขาด ..." without an N+1 query per plan.
    """
    if not document_ids:
        return {}
    # Window function would be ideal, but SQLite/Postgres portability — use
    # a correlated subquery for the latest run per document.
    # We fetch all runs for these documents and pick the latest per doc in Python.
    res = await db.execute(
        select(
            ExtractionRun.document_id,
            ExtractionRun.error_message,
            ExtractionRun.created_at,
        )
        .where(ExtractionRun.document_id.in_(document_ids))
        .order_by(ExtractionRun.created_at.desc())
    )
    rows = res.all()
    # Pre-populate with None so documents with no runs are explicitly None
    # (not missing keys) — the frontend can distinguish "no run" from "no error".
    latest_by_doc: Dict[str, Optional[str]] = {
        str(doc_id): None for doc_id in document_ids
    }
    # Rows are ordered by created_at desc, so the FIRST row for each doc_id
    # is the latest run. Take only that row and skip older runs — otherwise
    # an older run with a non-null error_message would overwrite a newer
    # successful run's null error (stale error leak, P12d B1).
    seen: set = set()
    for doc_id, err_msg, created in rows:
        key = str(doc_id)
        if key in seen:
            continue
        seen.add(key)
        latest_by_doc[key] = err_msg
    return latest_by_doc


async def _fetch_objective_and_assessment_counts(
    db: AsyncSession, lesson_plan_ids: List[uuid.UUID]
) -> Dict[str, Dict[str, int]]:
    """Batch-fetch active objective and lesson_plan-source assessment counts per
    lesson_plan_id. Returns {lp_id_str: {"objectives": int, "assessments": int}}.

    Used by the lesson-plan list endpoint so the frontend card can gate the
    "รอยืนยัน" badge on actual data presence, not just status/error (P12c).
    """
    result: Dict[str, Dict[str, int]] = {
        str(lp_id): {"objectives": 0, "assessments": 0} for lp_id in lesson_plan_ids
    }
    if not lesson_plan_ids:
        return result

    # Objectives: count active LearningObjective rows per lesson_plan_id
    obj_res = await db.execute(
        select(
            LearningObjective.lesson_plan_id,
            func.count(LearningObjective.id).label("cnt"),
        )
        .where(
            and_(
                LearningObjective.lesson_plan_id.in_(lesson_plan_ids),
                LearningObjective.is_active == True,
            )
        )
        .group_by(LearningObjective.lesson_plan_id)
    )
    for lp_id, cnt in obj_res.all():
        result[str(lp_id)]["objectives"] = cnt

    # Assessments: count active AssessmentItem rows with source_type='lesson_plan'
    assess_res = await db.execute(
        select(
            AssessmentItem.lesson_plan_id,
            func.count(AssessmentItem.id).label("cnt"),
        )
        .where(
            and_(
                AssessmentItem.lesson_plan_id.in_(lesson_plan_ids),
                AssessmentItem.is_active == True,
                AssessmentItem.source_type == "lesson_plan",
            )
        )
        .group_by(AssessmentItem.lesson_plan_id)
    )
    for lp_id, cnt in assess_res.all():
        result[str(lp_id)]["assessments"] = cnt

    return result


# ── Lesson Plan endpoints (V2.8) ──────────────────────────────────────────────

@router.get("/lesson-plans")
async def get_lesson_plans(
    academic_context_id: Optional[str] = Query(None),
    classroom_id: Optional[str] = Query(None),
    processing_status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    school, teacher = await _get_or_create_school_teacher(db, current_user)
    q = select(LessonPlan).where(
        and_(
            LessonPlan.teacher_id == teacher.id,
            LessonPlan.is_active == True
        )
    )

    # V2.x: `academic_context_id` may actually be a classroom id (when the
    # course card is classroom-backed). Resolve to a real AcademicContext,
    # auto-provisioning one if needed. Explicit `classroom_id` wins.
    resolved_ctx_id: Optional[str] = None
    if academic_context_id or classroom_id:
        from ._shared import _resolve_classroom_or_context
        try:
            ctx = await _resolve_classroom_or_context(
                db, current_user, academic_context_id, classroom_id
            )
            resolved_ctx_id = str(ctx.id)
        except HTTPException:
            # If resolution fails, fall back to direct UUID match (legacy).
            resolved_ctx_id = academic_context_id

    if resolved_ctx_id:
        try:
            q = q.where(LessonPlan.academic_context_id == uuid.UUID(resolved_ctx_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid academic_context_id")

    if processing_status:
        q = q.where(LessonPlan.processing_status == processing_status)

    total_res = await db.execute(
        select(func.count()).select_from(q.subquery())
    )
    total = total_res.scalar() or 0

    q = q.order_by(LessonPlan.created_at.desc()).offset((page - 1) * size).limit(size)
    res = await db.execute(q)
    plans = res.scalars().all()

    # Batch-fetch latest extraction run error_message for all plans' documents
    # so the popup can show "สกัดได้ไม่ครบ: ขาด ..." without N+1 queries.
    doc_ids = [p.document_id for p in plans if p.document_id is not None]
    run_errors = await _fetch_latest_run_errors(db, doc_ids)

    # P12c: batch-fetch objective and assessment counts so the frontend card
    # can gate "รอยืนยัน" on actual data presence, not just status/error.
    plan_ids = [p.id for p in plans]
    counts_by_lp = await _fetch_objective_and_assessment_counts(db, plan_ids)

    items = []
    for p in plans:
        counts = counts_by_lp.get(str(p.id), {"objectives": 0, "assessments": 0})
        items.append({
            "id": str(p.id),
            "title": p.title,
            "description": p.description,
            "subject_area": _enum_val(p.subject_area),
            "academic_level": _enum_val(p.academic_level),
            "grade_level": p.grade_level,
            "duration_minutes": p.duration_minutes,
            "processing_status": p.processing_status,
            "extraction_confidence": p.extraction_confidence,
            "sro_extracted_at": p.sro_extracted_at.isoformat() if p.sro_extracted_at else None,
            "academic_context_id": str(p.academic_context_id) if p.academic_context_id else None,
            "unit_number": p.unit_number,
            "unit_title": p.unit_title,
            "lesson_number": p.lesson_number,
            "teaching_materials": p.teaching_materials,
            "teaching_methods": p.teaching_methods,
            "assessment_methods": p.assessment_methods,
            "curriculum_standards": p.curriculum_standards,
            "vocabulary_terms": p.vocabulary_terms,
            "prerequisite_knowledge": p.prerequisite_knowledge,
            "resources_needed": p.resources_needed,
            "homework_assignment": p.homework_assignment,
            "learning_objectives_text": p.learning_objectives_text,
            "obec_strand_name": p.obec_strand_name,
            "obec_standard_codes": _ensure_list(p.obec_standard_codes),
            "obec_indicator_ids": _ensure_list(p.obec_indicator_ids),
            "obec_curriculum_year": p.obec_curriculum_year,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            # P9: expose document_id so the frontend consent toggle can target
            # the underlying raw source document.
            "document_id": str(p.document_id) if p.document_id else None,
            # P11: latest extraction run error_message (e.g. "สกัดได้ไม่ครบ:
            # ขาด วัตถุประสงค์การเรียนรู้") so the popup can surface it.
            "extraction_error": run_errors.get(str(p.document_id)) if p.document_id else None,
            # P12c: active objective/assessment counts for data-presence gating.
            "objective_count": counts["objectives"],
            "assessment_count": counts["assessments"],
            # P16-audit (data-browser): expose structured `sections` so the
            # read-only lesson-plan modal in analytics can render the extracted
            # teaching/learning content without a separate fetch.
            "sections": p.sections,
        })

    return {"items": items, "total": total, "page": page, "size": size}


@router.put("/lesson-plans/{lesson_plan_id}/verify")
async def verify_lesson_plan(
    lesson_plan_id: str,
    payload: VerifyLessonPlanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Human-in-the-Loop: teacher reviews and patches extracted lesson plan data."""
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(LessonPlan).where(
            and_(
                LessonPlan.id == lp_uuid,
                LessonPlan.is_active == True,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    update_fields = payload.model_dump(exclude_none=True)
    for field, value in update_fields.items():
        if hasattr(lp, field):
            setattr(lp, field, value)

    lp.processing_status = "verified"
    lp.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(lp)

    return {
        "id": str(lp.id),
        "title": lp.title,
        "processing_status": lp.processing_status,
        "updated_at": lp.updated_at.isoformat() if lp.updated_at else None,
        "message": "Lesson plan verified and saved",
    }


@router.put("/lesson-plans/{lesson_plan_id}")
async def update_lesson_plan(
    lesson_plan_id: str,
    payload: LessonPlanUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update lesson plan fields, objectives, and assessments (full-replacement for nested)."""
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(LessonPlan).where(
            and_(
                LessonPlan.id == lp_uuid,
                LessonPlan.is_active == True,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    # 1. Update scalar fields on LessonPlan
    scalar_fields = payload.model_dump(
        exclude_none=True,
        exclude={"objectives", "assessments"},
    )
    for field, value in scalar_fields.items():
        if hasattr(lp, field):
            setattr(lp, field, value)

    lp.updated_at = datetime.now(timezone.utc)

    # 2. Full-replacement for objectives
    if payload.objectives is not None:
        await db.execute(
            update(LearningObjective)
            .where(
                and_(
                    LearningObjective.lesson_plan_id == lp_uuid,
                    LearningObjective.is_active == True,
                )
            )
            .values(is_active=False)
        )
        for idx, obj in enumerate(payload.objectives):
            new_obj = LearningObjective(
                lesson_plan_id=lp_uuid,
                academic_context_id=lp.academic_context_id,
                title=obj.title,
                description=obj.description or obj.title,
                bloom_taxonomy_level=obj.bloom_taxonomy_level,
                difficulty_level=obj.difficulty_level,
                position_in_lesson=idx + 1,
                is_active=True,
            )
            db.add(new_obj)

    # 3. Full-replacement for assessments (only lesson_plan source_type)
    if payload.assessments is not None:
        await db.execute(
            update(AssessmentItem)
            .where(
                and_(
                    AssessmentItem.lesson_plan_id == lp_uuid,
                    AssessmentItem.source_type == "lesson_plan",
                    AssessmentItem.is_active == True,
                )
            )
            .values(is_active=False)
        )
        for idx, ass in enumerate(payload.assessments):
            new_ass = AssessmentItem(
                lesson_plan_id=lp_uuid,
                teacher_id=lp.teacher_id,
                title=ass.title,
                assessment_type=ass.assessment_type,
                question_type=ass.question_type,
                max_points=ass.max_points,
                source_type="lesson_plan",
                position_in_lesson=idx + 1,
                is_active=True,
            )
            db.add(new_ass)

    await db.commit()
    await db.refresh(lp)

    return {
        "id": str(lp.id),
        "title": lp.title,
        "processing_status": lp.processing_status,
        "updated_at": lp.updated_at.isoformat() if lp.updated_at else None,
        "message": "Lesson plan updated successfully",
    }


@router.post("/lesson-plans/{lesson_plan_id}/finalize-review")
async def finalize_lesson_plan_review(
    lesson_plan_id: str,
    payload: FinalizeReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """HITL: transition a lesson plan's review_status (Decision C1).

    Mirrors AssessmentItem.finalize-review; "verified" records verified_at and
    reviewed_by for the audit trail.
    """
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    if payload.status not in ("verified", "needs_review", "pending_review"):
        raise HTTPException(status_code=422, detail="status must be verified|needs_review|pending_review")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(LessonPlan).where(
            and_(
                LessonPlan.id == lp_uuid,
                LessonPlan.is_active == True,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    lp.review_status = payload.status
    lp.updated_at = datetime.now(timezone.utc)
    if payload.status == "verified":
        lp.verified_at = datetime.now(timezone.utc)
        lp.reviewed_by = current_user.id
    await db.commit()
    await db.refresh(lp)

    return {
        "id": str(lp.id),
        "review_status": lp.review_status,
        "verified_at": lp.verified_at.isoformat() if lp.verified_at else None,
        "reviewed_by": str(lp.reviewed_by) if lp.reviewed_by else None,
    }


@router.delete("/lesson-plans/{lesson_plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lesson_plan(
    lesson_plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete a lesson plan by setting is_active = False."""
    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(LessonPlan).where(
            and_(
                LessonPlan.id == lp_uuid,
                LessonPlan.is_active == True,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    lp.is_active = False
    lp.updated_at = datetime.now(timezone.utc)
    await db.commit()


# ── Learning Objective endpoints ──────────────────────────────────────────────

@router.get("/learning-objectives")
async def get_learning_objectives(
    lesson_plan_id: Optional[str] = Query(None),
    bloom_level: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return learning objectives with Bloom's level and cognitive domain."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)
    q = (
        select(LearningObjective)
        .join(
            LessonPlan,
            or_(
                LearningObjective.lesson_plan_id == LessonPlan.id,
                cast(LearningObjective.lesson_plan_id, String) == cast(LessonPlan.id, String),
                cast(LearningObjective.lesson_plan_id, String) == func.replace(cast(LessonPlan.id, String), "-", ""),
            )
        )
        .where(
            and_(
                LearningObjective.is_active == True,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )

    if lesson_plan_id:
        try:
            lp_uuid = uuid.UUID(lesson_plan_id)
            q = q.where(
                or_(
                    LearningObjective.lesson_plan_id == lp_uuid,
                    cast(LearningObjective.lesson_plan_id, String).in_([str(lp_uuid), lp_uuid.hex]),
                )
            )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    if bloom_level:
        try:
            q = q.where(LearningObjective.bloom_taxonomy_level == LearningOutcomeLevel(bloom_level))
        except ValueError:
            pass

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar() or 0

    q = q.order_by(LearningObjective.position_in_lesson).offset((page - 1) * size).limit(size)
    res = await db.execute(q)
    objectives = res.scalars().all()

    items = [
        {
            "id": str(o.id),
            "lesson_plan_id": str(o.lesson_plan_id),
            "title": o.title,
            "description": o.description,
            "bloom_taxonomy_level": _enum_val(o.bloom_taxonomy_level),
            "bloom_level": _enum_val(o.bloom_taxonomy_level),
            "objective_type": o.objective_type,
            "cognitive_domain": o.cognitive_domain,
            "psychomotor_domain": o.psychomotor_domain,
            "affective_domain": o.affective_domain,
            "is_measurable": o.is_measurable,
            "measurement_criteria": o.measurement_criteria,
            "success_indicators": o.success_indicators,
            "difficulty_level": o.difficulty_level,
            "estimated_time_minutes": o.estimated_time_minutes,
            "curriculum_standards": o.curriculum_standards,
            "extraction_confidence": o.extraction_confidence,
            "position_in_lesson": o.position_in_lesson,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in objectives
    ]

    return {"items": items, "total": total, "page": page, "size": size}


# ── SRO Relationship endpoints ────────────────────────────────────────────────

@router.get("/sro-relationships")
async def get_sro_relationships(
    academic_context_id: Optional[str] = Query(None),
    relationship_type: Optional[str] = Query(None),
    source_entity_type: Optional[str] = Query(None),
    min_confidence: float = Query(0.0, ge=0.0, le=1.0),
    page: int = Query(1, ge=1),
    size: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return KRU SRO relationships for knowledge-graph rendering."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    teacher_ctx_ids = select(AcademicContext.id).where(
        or_(
            AcademicContext.owner_id == current_user.id,
            and_(
                AcademicContext.owner_id.is_(None),
                AcademicContext.school_id == school.id,
            ),
        )
    )

    q = select(KRUSRORelationship).where(
        KRUSRORelationship.academic_context_id.in_(teacher_ctx_ids)
    )

    if academic_context_id:
        try:
            q = q.where(KRUSRORelationship.academic_context_id == uuid.UUID(academic_context_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid academic_context_id")

    if relationship_type:
        q = q.where(KRUSRORelationship.relationship_type == relationship_type)

    if source_entity_type:
        q = q.where(KRUSRORelationship.source_entity_type == source_entity_type)

    if min_confidence > 0:
        q = q.where(KRUSRORelationship.confidence_score >= min_confidence)

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar() or 0

    q = q.order_by(KRUSRORelationship.confidence_score.desc()).offset((page - 1) * size).limit(size)
    res = await db.execute(q)
    rels = res.scalars().all()

    type_counts: Dict[str, int] = {}
    type_confidence: Dict[str, list] = {}
    for r in rels:
        rtype = r.relationship_type
        type_counts[rtype] = type_counts.get(rtype, 0) + 1
        type_confidence.setdefault(rtype, []).append(r.confidence_score or r.relationship_strength or 0.0)

    alignment_scores = {
        rtype: round(sum(scores) / len(scores), 3)
        for rtype, scores in type_confidence.items()
        if scores
    }

    entity_names = {}
    ids_by_type = {}
    for r in rels:
        if r.source_entity_type and r.source_entity_id:
            ids_by_type.setdefault(r.source_entity_type, set()).add(r.source_entity_id)
        if r.target_entity_type and r.target_entity_id:
            ids_by_type.setdefault(r.target_entity_type, set()).add(r.target_entity_id)

    for etype, eids in ids_by_type.items():
        if not eids:
            continue
        list_ids = list(eids)
        try:
            if etype == "lesson_plan":
                res_lp = await db.execute(select(LessonPlan.id, LessonPlan.title).where(LessonPlan.id.in_(list_ids)))
                for lp_id, lp_title in res_lp.all():
                    entity_names[(etype, lp_id)] = lp_title
            elif etype in ("learning_objective", "objective"):
                res_lo = await db.execute(select(LearningObjective.id, LearningObjective.title).where(LearningObjective.id.in_(list_ids)))
                for lo_id, lo_title in res_lo.all():
                    entity_names[(etype, lo_id)] = lo_title
            elif etype in ("assessment_item", "assessment"):
                res_ai = await db.execute(select(AssessmentItem.id, AssessmentItem.title).where(AssessmentItem.id.in_(list_ids)))
                for ai_id, ai_title in res_ai.all():
                    entity_names[(etype, ai_id)] = ai_title
            elif etype == "student":
                res_st = await db.execute(select(Student.id, Student.anonymized_id).where(Student.id.in_(list_ids)))
                for st_id, anonymized_id in res_st.all():
                    entity_names[(etype, st_id)] = anonymized_id or f"Student {str(st_id)[:8]}"
        except Exception as e:
            logger.warning("Error resolving entity names for type %s: %s", etype, str(e))

    items = []
    sros = []
    for r in rels:
        source_name = entity_names.get((r.source_entity_type, r.source_entity_id)) or f"{r.source_entity_type} ({str(r.source_entity_id)[:8]})"
        target_name = entity_names.get((r.target_entity_type, r.target_entity_id)) or f"{r.target_entity_type} ({str(r.target_entity_id)[:8]})"
        confidence_val = r.confidence_score if r.confidence_score is not None else (r.relationship_strength if r.relationship_strength is not None else 1.0)

        items.append({
            "id": str(r.id),
            "source_entity_type": r.source_entity_type,
            "source_entity_id": str(r.source_entity_id),
            "target_entity_type": r.target_entity_type,
            "target_entity_id": str(r.target_entity_id),
            "relationship_type": r.relationship_type,
            "relationship_strength": r.relationship_strength,
            "confidence_score": r.confidence_score,
            "source_evidence": r.source_evidence,
            "academic_context_id": str(r.academic_context_id) if r.academic_context_id else None,
            "subject_area": r.subject_area.value if r.subject_area and hasattr(r.subject_area, "value") else r.subject_area,
            "extraction_method": r.extraction_method,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

        sros.append({
            "id": str(r.id),
            "subject": source_name,
            "relationship_type": r.relationship_type,
            "object": target_name,
            "confidence": confidence_val,
            "subject_type": r.source_entity_type,
            "object_type": r.target_entity_type,
        })

    return {
        "items": items, "sros": sros, "total": total, "page": page, "size": size,
        "alignment_scores": alignment_scores, "relationship_summary": type_counts,
    }


# ── Exam Analyzer Endpoint ───────────────────────────────────────────────────

def _build_exam_analyze_prompt(exam_text: str, indicators: List[Dict]) -> str:
    """Build the Gemini prompt for exam coverage analysis."""
    ind_lines = []
    for ind in indicators:
        ind_lines.append(
            f"- {ind['indicator_number']} ({ind['standard_code']}): {ind['indicator_description']}"
        )

    prompt = (
        "คุณเป็นผู้เชี่ยวชาญด้านการวิเคราะห์ข้อสอบตามหลักสูตร OBEC\n"
        "งานของคุณคือเปรียบเทียบข้อสอบกับตัวชี้วัด OBEC แต่ละรายการ\n"
        "แล้วบอกว่าข้อสอบ 'ครอบคลุม' (covered), 'บางส่วน' (partial), หรือ 'ไม่พบ' (missing)\n\n"
        "=== ข้อสอบ ===\n"
        f"{exam_text[:5000]}\n\n"
        "=== ตัวชี้วัด OBEC ===\n"
        + "\n".join(ind_lines) + "\n\n"
        "ตอบกลับเป็น JSON array เท่านั้น โดยแต่ละรายการประกอบด้วย:\n"
        "  indicator_number (str)\n"
        "  status (covered | partial | missing)\n"
        "  confidence (0.0-1.0)\n"
        "  matched_question (str|null) — ระบุเลขข้อที่วัดได้ ถ้าไม่พบให้เป็น null\n\n"
        "หลัง JSON array ให้เพิ่มฟิลด์ ai_suggestion (str) ที่เป็นข้อเสนอแนะสั้นๆ\n"
        "ในรูปแบบ: { \"indicators\": [...], \"ai_suggestion\": \"...\" }"
    )
    return prompt


@router.post("/exam-analyze")
async def analyze_exam(
    file: UploadFile = File(...),
    subject: str = Form(...),
    grade: str = Form(...),
    curriculum_year: int = Form(2560),
    current_user: User = Depends(get_current_user),
):
    """Upload an exam file; AI analyzes coverage against OBEC indicators."""
    from app.services.llm.factory import get_provider
    from app.config.settings import settings
    from app.api.v1.kru._shared import validate_upload_file

    file_bytes = await validate_upload_file(file)

    try:
        exam_text = extract_text_from_bytes(file_bytes, file.filename or "")
    except Exception as e:
        logger.error("Failed to extract exam text: %s", e)
        raise HTTPException(status_code=400, detail=f"Cannot read file: {e}")

    if not exam_text.strip():
        raise HTTPException(status_code=400, detail="No readable text found in uploaded file")

    try:
        indicators = await asyncio.to_thread(
            get_obec_indicators,
            subject_area=subject,
            grade_level=grade,
            curriculum_year=curriculum_year,
        )
    except Exception as e:
        logger.error("OBEC query failed: %s", e)
        raise HTTPException(status_code=503, detail="OBEC curriculum data unavailable")

    if not indicators:
        raise HTTPException(
            status_code=404,
            detail=f"No OBEC indicators found for {subject} {grade} year {curriculum_year}"
        )

    prompt = _build_exam_analyze_prompt(exam_text, indicators)

    api_key = settings.gemini_api_key
    if not api_key:
        raise HTTPException(status_code=503, detail="Gemini API key not configured")

    try:
        provider = get_provider("gemini", {
            "model": "gemini-2.0-flash-latest",
            "api_key": api_key,
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
        })
        ai_raw = await provider.chat([
            {"role": "system", "content": "You are an expert Thai educational assessment analyst. Respond only with valid JSON."},
            {"role": "user", "content": prompt},
        ])
    except Exception as e:
        logger.error("Gemini call failed: %s", e)
        raise HTTPException(status_code=502, detail=f"AI analysis failed: {e}")

    try:
        data = json.loads(ai_raw)
        if not isinstance(data, dict):
            data = json.loads(ai_raw[ai_raw.find("{"):ai_raw.rfind("}")+1])
    except Exception as e:
        logger.warning("Failed to parse Gemini JSON: %s", e)
        raise HTTPException(status_code=502, detail="AI response format error")

    ai_indicators = data.get("indicators", [])
    ai_suggestion = data.get("ai_suggestion", "")

    result_indicators = []
    for ind in indicators:
        ai_match = next(
            (a for a in ai_indicators if a.get("indicator_number") == ind["indicator_number"]),
            None
        )
        status = ai_match.get("status", "missing") if ai_match else "missing"
        confidence = ai_match.get("confidence", 0.0) if ai_match else 0.0
        matched = ai_match.get("matched_question") if ai_match else None

        result_indicators.append({
            "indicator_number": ind["indicator_number"],
            "indicator_description": ind["indicator_description"],
            "standard_code": ind["standard_code"],
            "status": status,
            "confidence": float(confidence),
            "matched_question": matched,
        })

    total = len(result_indicators)
    covered = sum(1 for r in result_indicators if r["status"] == "covered")
    partial = sum(1 for r in result_indicators if r["status"] == "partial")
    missing = total - covered - partial

    return {
        "subject": subject,
        "grade": grade,
        "curriculum_year": curriculum_year,
        "total_indicators": total,
        "covered": covered,
        "partial": partial,
        "missing": missing,
        "indicators": result_indicators,
        "ai_suggestion": ai_suggestion,
    }
