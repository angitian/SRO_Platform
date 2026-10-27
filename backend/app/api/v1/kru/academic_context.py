# -*- coding: utf-8 -*-
"""Academic Context and Teacher Profile endpoints for KRU Plugin."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from app.models.project import Project
from app.models.document import Document, ProcessingStatus
from plugins.kru.models import AcademicContext, LLMUsageLog, LessonPlan, StudentPerformance, Teacher, School
from plugins.kru.schemas import AcademicContextCreate, AcademicContextUpdate, LLMUsageSummaryResponse
from app.api.dependencies.rbac import _inject_user_context, require_role

from ._shared import _get_or_create_school_teacher, _enum_val

router = APIRouter()
logger = logging.getLogger(__name__)

# ── LLM Usage Summary (Admin) ──────────────────────────────────────────────────

@router.get("/llm-usage-summary")
async def get_llm_usage_summary(
    days: int = Query(30, description="Number of days to look back"),
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_database_session),
) -> LLMUsageSummaryResponse:
    """
    Admin endpoint: Get LLM usage telemetry summary for billing monitoring.
    Aggregates by task_type and provider, with recent request details.

    Access restricted to admin and school_admin roles. school_admin sees only
    their own school's usage via RLS (`_inject_user_context`); platform admin
    sees system-wide totals.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    from datetime import timedelta
    cutoff = cutoff - timedelta(days=days)

    # Total aggregates
    total_res = await db.execute(
        select(
            func.count(LLMUsageLog.id).label("total_requests"),
            func.coalesce(func.sum(LLMUsageLog.prompt_tokens), 0).label("total_prompt_tokens"),
            func.coalesce(func.sum(LLMUsageLog.output_tokens), 0).label("total_output_tokens"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_usd), 0).label("total_cost_usd"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("total_cost_thb"),
        ).where(LLMUsageLog.created_at >= cutoff)
    )
    totals = total_res.one()

    # By task_type
    task_res = await db.execute(
        select(
            LLMUsageLog.task_type,
            func.count(LLMUsageLog.id).label("requests"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_usd), 0).label("cost_usd"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
        ).where(LLMUsageLog.created_at >= cutoff)
        .group_by(LLMUsageLog.task_type)
    )
    by_task_type = {}
    for row in task_res:
        by_task_type[row.task_type] = {
            "requests": row.requests,
            "tokens": row.tokens,
            "cost_usd": float(row.cost_usd),
            "cost_thb": float(row.cost_thb),
        }

    # By provider
    provider_res = await db.execute(
        select(
            LLMUsageLog.provider,
            func.count(LLMUsageLog.id).label("requests"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_usd), 0).label("cost_usd"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
        ).where(LLMUsageLog.created_at >= cutoff)
        .group_by(LLMUsageLog.provider)
    )
    by_provider = {}
    for row in provider_res:
        by_provider[row.provider] = {
            "requests": row.requests,
            "tokens": row.tokens,
            "cost_usd": float(row.cost_usd),
            "cost_thb": float(row.cost_thb),
        }

    # Recent requests (retention cap: LIMIT 20)
    recent_res = await db.execute(
        select(LLMUsageLog)
        .where(LLMUsageLog.created_at >= cutoff)
        .order_by(LLMUsageLog.created_at.desc())
        .limit(20)
    )
    recent = []
    for log in recent_res.scalars():
        recent.append({
            "id": str(log.id),
            "provider": log.provider,
            "model": log.model,
            "task_type": log.task_type,
            "prompt_tokens": log.prompt_tokens,
            "output_tokens": log.output_tokens,
            "total_tokens": log.total_tokens,
            "estimated_cost_usd": float(log.estimated_cost_usd) if log.estimated_cost_usd else 0,
            "estimated_cost_thb": float(log.estimated_cost_thb) if log.estimated_cost_thb else 0,
            "success": log.success,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

    # ── Extended platform metrics (Phase 1.5) ────────────────────────────────
    from app.models.user import User as UserModel
    from datetime import timedelta as _timedelta
    now = datetime.now(timezone.utc)
    cutoff_7d = now - _timedelta(days=7)
    cutoff_30d = now - _timedelta(days=30)

    # Active users: count distinct users with last_login within the window.
    # total_users counts all non-deleted users.
    # Use three separate count queries instead of PostgreSQL-only FILTER(WHERE...)
    # so the summary works on both SQLite (dev/test) and PostgreSQL (prod).
    total_users = (await db.execute(
        select(func.count(UserModel.id)).where(UserModel.is_deleted == False)
    )).scalar() or 0

    active_users_7d = (await db.execute(
        select(func.count(func.distinct(UserModel.id)))
        .where(UserModel.is_deleted == False, UserModel.last_login >= cutoff_7d)
    )).scalar() or 0

    active_users_30d = (await db.execute(
        select(func.count(func.distinct(UserModel.id)))
        .where(UserModel.is_deleted == False, UserModel.last_login >= cutoff_30d)
    )).scalar() or 0

    # Avg tokens per exam extraction
    avg_exam_res = await db.execute(
        select(
            func.coalesce(func.avg(LLMUsageLog.total_tokens), 0).label("avg_tokens")
        ).where(
            LLMUsageLog.created_at >= cutoff,
            LLMUsageLog.task_type == "exam_structure_extraction",
        )
    )
    avg_tokens_per_exam = float(avg_exam_res.one().avg_tokens or 0)

    # Total uploads (documents), assessment items, exam batches, score records
    from app.models.document import Document as DocModel
    uploads_res = await db.execute(
        select(func.count(DocModel.id)).where(DocModel.created_at >= cutoff)
    )
    total_uploads = uploads_res.scalar() or 0

    from plugins.kru.models import ExamBatch as ExamBatchModel
    exam_batches_res = await db.execute(
        select(func.count(ExamBatchModel.id)).where(ExamBatchModel.created_at >= cutoff)
    )
    total_exam_batches = exam_batches_res.scalar() or 0

    from plugins.kru.models import AssessmentItem as AIModel
    assess_items_res = await db.execute(
        select(func.count(AIModel.id))
    )
    total_assessment_items = assess_items_res.scalar() or 0

    from plugins.kru.models import StudentPerformance as SPModel
    score_records_res = await db.execute(
        select(func.count(SPModel.id))
    )
    total_score_records = score_records_res.scalar() or 0

    return LLMUsageSummaryResponse(
        total_requests=totals.total_requests or 0,
        total_prompt_tokens=totals.total_prompt_tokens or 0,
        total_output_tokens=totals.total_output_tokens or 0,
        total_tokens=totals.total_tokens or 0,
        total_cost_usd=float(totals.total_cost_usd or 0),
        total_cost_thb=float(totals.total_cost_thb or 0),
        by_task_type=by_task_type,
        by_provider=by_provider,
        recent_requests=recent,
        avg_tokens_per_exam_extraction=round(avg_tokens_per_exam, 2),
        total_users=total_users,
        active_users_7d=active_users_7d,
        active_users_30d=active_users_30d,
        total_uploads=total_uploads,
        total_assessment_items=total_assessment_items,
        total_exam_batches=total_exam_batches,
        total_score_records=total_score_records,
    )


# ── Academic Context endpoints (V2.8) ───────────────────────────────────────────

@router.post("/academic-contexts", status_code=status.HTTP_201_CREATED)
async def create_academic_context(
    payload: AcademicContextCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create a new academic context (class/course)."""
    await _inject_user_context(db, current_user.id)
    school, _ = await _get_or_create_school_teacher(db, current_user)

    ctx = AcademicContext(
        school_id=school.id,
        owner_id=current_user.id,
        name=payload.name,
        academic_level=payload.academic_level,
        subject_area=payload.subject_area,
        grade_level=payload.grade_level,
        semester=payload.semester,
        academic_year=payload.academic_year,
        class_size=payload.class_size,
        curriculum_standards=payload.curriculum_standards,
        language_of_instruction=payload.language_of_instruction or "Thai",
    )
    # Subject catalog link (advisory): the card's วิชา name resolves against
    # ทะเบียนวิชาเรียน — exact match links, an unknown name auto-creates a
    # catalog row (badged auto_created for review).
    try:
        from plugins.kru._lesson_plan_metadata import (
            normalize_subject_area_to_canonical,
        )
        from plugins.kru.subjects.service import (
            get_or_create_subject,
            normalize_catalog_grade,
        )
        subject, _ = await get_or_create_subject(
            db, school.id, payload.name,
            subject_area=normalize_subject_area_to_canonical(
                str(payload.subject_area or "")
            ),
            grade_level=normalize_catalog_grade(
                payload.grade_level,
                getattr(payload.academic_level, "value", payload.academic_level),
            ),
        )
        if subject is not None:
            ctx.subject_id = subject.id
    except Exception:
        logging.exception("subject catalog link failed for context %s", payload.name)
    db.add(ctx)
    await db.commit()
    await db.refresh(ctx)

    project = Project(
        name=f"KRU - {payload.name}",
        description=f"Project for course {payload.name}",
        owner_id=current_user.id,
        plugin_type="kru",
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    ctx.project_id = project.id
    await db.commit()
    await db.refresh(ctx)

    logging.info(
        "[ID-VALIDATION] create_academic_context: ctx_id=%s project_id=%s stored_in=academic_contexts,projects",
        ctx.id,
        project.id,
    )

    return {
        "id": str(ctx.id),
        "name": ctx.name,
        "academic_level": ctx.academic_level,
        "subject_area": ctx.subject_area,
        "grade_level": ctx.grade_level,
        "semester": ctx.semester,
        "academic_year": ctx.academic_year,
        "subject_id": str(ctx.subject_id) if ctx.subject_id else None,
        "project_id": str(ctx.project_id) if ctx.project_id else None,
        "created_at": ctx.created_at.isoformat() if ctx.created_at else None,
    }


@router.get("/academic-contexts")
async def get_academic_contexts(
    academic_level: Optional[str] = Query(None),
    subject_area: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    List academic contexts for cascading dropdowns.
    Returns distinct academic_years, semesters, grade_levels, subject_areas, contexts.
    """
    await _inject_user_context(db, current_user.id)
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    # Sanitize string query parameters
    academic_level = academic_level if isinstance(academic_level, str) else None
    subject_area = subject_area if isinstance(subject_area, str) else None
    academic_year = academic_year if isinstance(academic_year, str) else None
    semester = semester if isinstance(semester, str) else None

    q = select(AcademicContext).where(
        and_(
            AcademicContext.is_active == True,
            or_(
                AcademicContext.owner_id == current_user.id,
                and_(
                    AcademicContext.owner_id.is_(None),
                    AcademicContext.school_id == school.id,
                ),
            ),
        )
    )

    if academic_level:
        q = q.where(AcademicContext.academic_level == academic_level)
    if subject_area:
        q = q.where(AcademicContext.subject_area == subject_area)
    if academic_year:
        q = q.where(AcademicContext.academic_year == academic_year)
    if semester:
        q = q.where(AcademicContext.semester == semester)

    res = await db.execute(q.order_by(AcademicContext.created_at.desc()))
    contexts = res.scalars().all()

    for c in contexts:
        if not c.project_id:
            project = Project(
                name=f"KRU - {c.name}",
                description=f"Project for course {c.name}",
                owner_id=current_user.id,
                plugin_type="kru",
            )
            db.add(project)
            await db.commit()
            await db.refresh(project)
            c.project_id = project.id
            await db.commit()
            await db.refresh(c)

    items = []
    for c in contexts:
        lp_count_res = await db.execute(
            select(func.count(LessonPlan.id))
            .where(and_(
                LessonPlan.academic_context_id == c.id,
                LessonPlan.is_active == True
            ))
        )
        lp_count = lp_count_res.scalar() or 0

        verified_lp_count_res = await db.execute(
            select(func.count(LessonPlan.id))
            .where(and_(
                LessonPlan.academic_context_id == c.id,
                LessonPlan.processing_status == "verified",
                LessonPlan.is_active == True
            ))
        )
        verified_lp_count = verified_lp_count_res.scalar() or 0

        total_exam_docs = 0
        saved_exam_docs = 0
        if c.project_id:
            total_res = await db.execute(
                select(func.count(Document.id))
                .where(and_(
                    Document.project_id == c.project_id,
                    Document.is_deleted == False,
                    # V2.x: PostgreSQL JSON accessor (->>) returns text; the
                    # pipeline stores is_exam as a JSON boolean true, which
                    # ->> renders as the string 'true'.
                    Document.doc_metadata.op('->>')('is_exam') == 'true'
                ))
            )
            total_exam_docs = total_res.scalar() or 0

            saved_res = await db.execute(
                select(func.count(Document.id))
                .where(and_(
                    Document.project_id == c.project_id,
                    Document.is_deleted == False,
                    Document.doc_metadata.op('->>')('is_exam') == 'true',
                    # documents.processing_status is a native PG enum with values
                    # UPLOADED/PROCESSING/COMPLETED/FAILED/PENDING — there is no
                    # "verified" state for documents (only lesson_plans, which is
                    # a String column, uses "verified"). Compare with the enum
                    # member so SQLAlchemy binds the correct stored label.
                    Document.processing_status.in_([ProcessingStatus.COMPLETED])
                ))
            )
            saved_exam_docs = saved_res.scalar() or 0

        performances_count_res = await db.execute(
            select(func.count(StudentPerformance.id))
            .join(LessonPlan, StudentPerformance.lesson_plan_id == LessonPlan.id)
            .where(and_(
                LessonPlan.academic_context_id == c.id,
                LessonPlan.is_active == True,
                StudentPerformance.is_active == True
            ))
        )
        performances_count = performances_count_res.scalar() or 0

        # Also count performances uploaded directly to this AcademicContext via ScoreAnalysisReport
        from plugins.kru.models import ScoreAnalysisReport
        report_count_res = await db.execute(
            select(func.sum(ScoreAnalysisReport.saved_count))
            .where(ScoreAnalysisReport.academic_context_id == c.id)
        )
        report_sum = report_count_res.scalar() or 0
        performances_count += report_sum

        items.append({
            "id": str(c.id),
            "name": c.name,
            "academic_level": _enum_val(c.academic_level),
            "subject_area": _enum_val(c.subject_area),
            "grade_level": c.grade_level,
            "semester": c.semester,
            "academic_year": c.academic_year,
            "class_size": c.class_size,
            "language_of_instruction": c.language_of_instruction,
            "subject_id": str(c.subject_id) if c.subject_id else None,
            "project_id": str(c.project_id) if c.project_id else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "lesson_plans_count": lp_count,
            "verified_lesson_plans_count": verified_lp_count,
            "assessments_count": total_exam_docs,
            "saved_assessments_count": saved_exam_docs,
            "student_performances_count": performances_count,
        })

    academic_years = sorted({c["academic_year"] for c in items if c["academic_year"]}, reverse=True)
    semesters = sorted({c["semester"] for c in items if c["semester"]})
    grade_levels = sorted({c["grade_level"] for c in items if c["grade_level"]})
    subject_areas = sorted({c["subject_area"] for c in items if c["subject_area"]})
    academic_levels = sorted({c["academic_level"] for c in items if c["academic_level"]})

    return {
        "items": items,
        "total": len(items),
        "options": {
            "academic_years": academic_years,
            "semesters": semesters,
            "grade_levels": grade_levels,
            "subject_areas": subject_areas,
            "academic_levels": academic_levels,
        },
    }


@router.patch("/academic-contexts/{context_id}")
async def update_academic_context(
    context_id: str,
    payload: AcademicContextUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update an existing academic context (class/course)."""
    await _inject_user_context(db, current_user.id)
    try:
        ctx_uuid = uuid.UUID(context_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid context_id")

    res = await db.execute(
        select(AcademicContext).where(
            and_(
                AcademicContext.id == ctx_uuid,
                AcademicContext.is_active == True,
                or_(
                    AcademicContext.owner_id == current_user.id,
                    AcademicContext.owner_id.is_(None),
                ),
            )
        )
    )
    ctx = res.scalar_one_or_none()
    if not ctx:
        raise HTTPException(status_code=404, detail="Academic context not found")

    update_fields = payload.model_dump(exclude_none=True)
    for field, value in update_fields.items():
        if hasattr(ctx, field):
            setattr(ctx, field, value)

    ctx.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(ctx)

    return {
        "id": str(ctx.id),
        "name": ctx.name,
        "academic_level": ctx.academic_level,
        "subject_area": ctx.subject_area,
        "grade_level": ctx.grade_level,
        "semester": ctx.semester,
        "academic_year": ctx.academic_year,
        "class_size": ctx.class_size,
        "updated_at": ctx.updated_at.isoformat() if ctx.updated_at else None,
    }


@router.delete("/academic-contexts/{context_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_academic_context(
    context_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete an academic context (class/course) by setting is_active = False."""
    await _inject_user_context(db, current_user.id)
    try:
        ctx_uuid = uuid.UUID(context_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid context_id")

    res = await db.execute(
        select(AcademicContext).where(
            and_(
                AcademicContext.id == ctx_uuid,
                AcademicContext.is_active == True,
                or_(
                    AcademicContext.owner_id == current_user.id,
                    AcademicContext.owner_id.is_(None),
                ),
            )
        )
    )
    ctx = res.scalar_one_or_none()
    if not ctx:
        raise HTTPException(status_code=404, detail="Academic context not found")

    ctx.is_active = False
    ctx.updated_at = datetime.now(timezone.utc)
    await db.commit()


# ── Teacher Profile endpoints (V2.8) ────────────────────────────────────────────────

@router.post("/teacher-profile")
async def create_kru_teacher_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create or get KRU teacher profile (Teacher model for KRU plugin)."""
    await _inject_user_context(db, current_user.id)
    school, teacher = await _get_or_create_school_teacher(db, current_user)
    return {
        "id": str(teacher.id),
        "school_id": str(school.id),
        "school_name": school.name,
        "first_name": teacher.first_name,
        "last_name": teacher.last_name,
        "email": teacher.email,
        "employee_id": teacher.employee_id,
        "message": "KRU Teacher profile created successfully. You can now generate a teacher key."
    }
