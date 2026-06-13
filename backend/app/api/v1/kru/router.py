"""
KRU Plugin API Router for SRO App V2

Connects educational domain extraction directly to KRU Plugin models.
Endpoints:
  POST /kru/extract                      – trigger KRU extraction pipeline
  POST /kru/academic-contexts            – create academic context
  GET  /kru/academic-contexts            – list / cascading-dropdown data
  GET  /kru/lesson-plans                 – lesson plans with status
  GET  /kru/learning-objectives          – objectives + Bloom's level
  GET  /kru/assessment-items             – items + rubric
  GET  /kru/student-performances         – scores + strengths/weaknesses
  GET  /kru/sro-relationships            – knowledge graph relationships
  PUT  /kru/lesson-plans/{id}/verify     – human-in-the-loop verify & patch
"""

import uuid
import json
import logging
import io
import tempfile
import os
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy import and_, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.utils.encryption import decrypt_api_key
from app.api.dependencies.rbac import (
    require_role,
    require_school_access,
    require_classroom_access,
    get_current_teacher,
    _inject_user_context
)
from app.models.document import Document
from app.models.extraction_run import ExtractionRun, ExtractionStatus, PluginType, ProviderType
from app.models.user import User
from app.models.user_plugin_setting import UserPluginSetting

from plugins.kru.models import (
    AcademicContext,
    AcademicLevel,
    AssessmentItem,
    AssessmentType,
    KRUSRORelationship,
    LearningObjective,
    LearningOutcomeLevel,
    LessonPlan,
    PerformanceLevel,
    School,
    Student,
    StudentPerformance,
    SubjectArea,
    Teacher,
)
from plugins.kru.obec_db import get_indicators as get_obec_indicators

router = APIRouter(prefix="/kru", tags=["kru"])
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Request / Response Models
# ---------------------------------------------------------------------------

class ExtractRequest(BaseModel):
    document_id: str
    academic_context_id: str
    lesson_title: Optional[str] = None
    subject_area: Optional[str] = SubjectArea.MATHEMATICS.value
    academic_level: Optional[str] = AcademicLevel.PRIMARY.value
    duration_minutes: Optional[int] = 50
    # OBEC curriculum binding
    obec_strand_name:     Optional[str]       = None
    obec_standard_codes:  Optional[List[str]] = None
    obec_indicator_ids:   Optional[List[str]] = None
    obec_curriculum_year: Optional[int]       = 2560


class AcademicContextCreate(BaseModel):
    name: str
    academic_level: str
    subject_area: str
    grade_level: Optional[int] = None
    semester: Optional[str] = None
    academic_year: Optional[str] = None
    class_size: Optional[int] = None
    curriculum_standards: Optional[List[str]] = None
    language_of_instruction: Optional[str] = "Thai"


class AcademicContextUpdate(BaseModel):
    name: Optional[str] = None
    academic_level: Optional[str] = None
    subject_area: Optional[str] = None
    grade_level: Optional[int] = None
    semester: Optional[str] = None
    academic_year: Optional[str] = None
    class_size: Optional[int] = None
    curriculum_standards: Optional[List[str]] = None
    language_of_instruction: Optional[str] = None


class VerifyLessonPlanRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    learning_objectives_text: Optional[str] = None
    teaching_materials: Optional[List[str]] = None
    teaching_methods: Optional[List[str]] = None
    assessment_methods: Optional[List[str]] = None
    homework_assignment: Optional[str] = None
    vocabulary_terms: Optional[List[str]] = None
    prerequisite_knowledge: Optional[List[str]] = None
    curriculum_standards: Optional[List[str]] = None
    duration_minutes: Optional[int] = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_or_create_school_teacher(
    db: AsyncSession,
    user: User,
    school_id: Optional[str] = None,
) -> tuple:
    """Find or auto-create a School + Teacher record for the current user."""

    # Try to find teacher by user email
    teacher_res = await db.execute(
        select(Teacher).where(Teacher.email == user.email)
    )
    teacher = teacher_res.scalar_one_or_none()

    if teacher:
        school_res = await db.execute(
            select(School).where(School.id == teacher.school_id)
        )
        school = school_res.scalar_one()
        return school, teacher

    # Create default school
    if school_id:
        school_res = await db.execute(
            select(School).where(School.id == uuid.UUID(school_id))
        )
        school = school_res.scalar_one_or_none()
        if not school:
            raise HTTPException(status_code=404, detail="School not found")
    else:
        school = School(
            name=f"{user.full_name or user.username}'s School",
            code=f"SCH-{str(user.id)[:8].upper()}",
        )
        db.add(school)
        await db.flush()

    # Create default teacher from user profile
    name_parts = (user.full_name or user.username).split(" ", 1)
    teacher = Teacher(
        school_id=school.id,
        first_name=name_parts[0],
        last_name=name_parts[1] if len(name_parts) > 1 else "",
        email=user.email,
        employee_id=f"USR-{str(user.id)[:8].upper()}",
    )
    db.add(teacher)
    await db.flush()

    await db.commit()
    return school, teacher


async def _run_kru_background(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
) -> None:
    """
    Background task – executes the full KRU extraction pipeline:
    1. Load document text
    2. LLM → learning objectives
    3. LLM → assessment items
    4. LLM → SRO relationships
    5. Persist results; update run + lesson plan status
    """
    from app.config.database import AsyncSessionLocal
    from app.services.llm.factory import get_provider

    async with AsyncSessionLocal() as db:
        try:
            # ------------------------------------------------------------------
            # 1. Fetch run & document
            # ------------------------------------------------------------------
            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()
            if not run:
                logger.error("KRU background: run %s not found", run_id)
                return

            run.status = ExtractionStatus.RUNNING
            run.started_at = datetime.now(timezone.utc)
            await db.commit()

            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            document = doc_res.scalar_one_or_none()
            if not document:
                raise ValueError(f"Document {document_id} not found")

            text = document.content_preview or ""
            if not text:
                raise ValueError("No text content available for KRU extraction")

            lp_res = await db.execute(
                select(LessonPlan).where(LessonPlan.id == uuid.UUID(lesson_plan_id))
            )
            lesson_plan = lp_res.scalar_one_or_none()
            if not lesson_plan:
                raise ValueError(f"LessonPlan {lesson_plan_id} not found")

            lesson_plan.processing_status = "processing"
            await db.commit()

            # ------------------------------------------------------------------
            # 2. Build LLM provider
            # ------------------------------------------------------------------
            provider_name = run.provider.value if hasattr(run.provider, "value") else str(run.provider)
            
            # Get API key from encrypted settings or fallback to env var
            run_settings = run.settings or {}
            api_key_encrypted = run_settings.get("api_key_encrypted")
            api_key = None
            
            if api_key_encrypted:
                try:
                    api_key = decrypt_api_key(api_key_encrypted)
                except Exception as e:
                    logger.warning("Failed to decrypt API key from settings: %s", e)
            
            # Fallback to environment variable if no user-specific key
            if not api_key:
                from app.config.settings import settings
                if provider_name == "gemini":
                    api_key = settings.gemini_api_key
                elif provider_name == "openai":
                    api_key = settings.openai_api_key
                elif provider_name == "anthropic":
                    api_key = settings.anthropic_api_key
            
            # Get base_url from settings or use default based on provider
            base_url = run_settings.get("base_url")
            if not base_url:
                if provider_name == "ollama":
                    base_url = "http://host.docker.internal:11434"
                elif provider_name == "gemini":
                    base_url = "https://generativelanguage.googleapis.com/v1beta"
                elif provider_name == "openai":
                    base_url = "https://api.openai.com/v1"
            
            provider_config = {
                "model": run.model or "llama3.2:3b",
                "base_url": base_url,
            }
            
            # Only add api_key if we have one (Ollama doesn't need it)
            if api_key:
                provider_config["api_key"] = api_key
            
            provider = get_provider(provider_name, provider_config)

            # ------------------------------------------------------------------
            # 2b. Inject OBEC indicators into context
            # ------------------------------------------------------------------
            try:
                obec_inds: List[Dict] = []
                if lesson_plan.obec_indicator_ids:
                    # Fetch specific indicators by group IDs
                    from plugins.kru.obec_db import get_indicator_by_group_ids
                    obec_inds = get_indicator_by_group_ids(lesson_plan.obec_indicator_ids)
                if not obec_inds and lesson_plan.obec_strand_name:
                    # Fallback: fetch by strand + subject + grade
                    obec_inds = get_obec_indicators(
                        subject_area=lesson_plan.subject_area,
                        grade_level=str(lesson_plan.grade_level or lesson_plan.academic_level),
                        strand_name=lesson_plan.obec_strand_name,
                    )
                if not obec_inds:
                    # Final fallback: all indicators for subject + grade
                    obec_inds = get_obec_indicators(
                        subject_area=lesson_plan.subject_area,
                        grade_level=str(lesson_plan.grade_level or lesson_plan.academic_level),
                    )
                ind_summary = "\n".join(
                    [f"- {i['indicator_number']}: {i['indicator_description']}" for i in obec_inds[:15]]
                ) if obec_inds else "(ไม่พบตัวชี้วัด OBEC สำหรับบริบทนี้)"
            except Exception:
                ind_summary = "(ไม่สามารถโหลดตัวชี้วัด OBEC)"

            academic_context_str = (
                f"ระดับ: {lesson_plan.academic_level}, วิชา: {lesson_plan.subject_area}\n"
                f"ตัวชี้วัด OBEC ที่เกี่ยวข้อง:\n{ind_summary}"
            )

            # ------------------------------------------------------------------
            # 3. Extract learning objectives via LLM
            # ------------------------------------------------------------------
            obj_prompt = (
                "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของวัตถุประสงค์การเรียนรู้\n"
                "แต่ละรายการประกอบด้วย: title (str), description (str), "
                "bloom_level (remember|understand|apply|analyze|evaluate|create), "
                "cognitive_domain (str), difficulty_level (1-5), confidence (0-1)\n\n"
                f"บริบท: {academic_context_str}\n\nเนื้อหา:\n{text[:3000]}\n\n"
                "ตอบเป็น JSON array เท่านั้น ไม่มีข้อความอื่น"
            )

            try:
                obj_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational content analyst. Respond only with valid JSON."},
                    {"role": "user", "content": obj_prompt},
                ])
                objectives_data: List[Dict] = json.loads(obj_raw)
                if not isinstance(objectives_data, list):
                    objectives_data = []
            except Exception as e:
                logger.warning("KRU: objectives extraction failed: %s", e)
                objectives_data = []

            created_objectives: List[LearningObjective] = []
            for idx, obj in enumerate(objectives_data[:10]):
                try:
                    lo = LearningObjective(
                        lesson_plan_id=lesson_plan.id,
                        academic_context_id=lesson_plan.academic_context_id,
                        title=str(obj.get("title", ""))[:500],
                        description=str(obj.get("description", "Extracted objective")),
                        bloom_taxonomy_level=LearningOutcomeLevel(
                            obj.get("bloom_level", "understand")
                        ),
                        cognitive_domain=obj.get("cognitive_domain"),
                        difficulty_level=int(obj.get("difficulty_level", 3)),
                        extraction_confidence=float(obj.get("confidence", 0.75)),
                        source_text=text[:500],
                        position_in_lesson=idx + 1,
                    )
                    db.add(lo)
                    created_objectives.append(lo)
                except Exception as e:
                    logger.warning("KRU: skipping objective %d: %s", idx, e)

            if created_objectives:
                await db.flush()

            # ------------------------------------------------------------------
            # 4. Extract assessment items via LLM
            # ------------------------------------------------------------------
            assess_prompt = (
                "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของรายการประเมิน\n"
                "แต่ละรายการประกอบด้วย: title (str), question_text (str), "
                "assessment_type (formative|summative|diagnostic), "
                "question_type (multiple_choice|short_answer|essay), "
                "difficulty_level (1-5), max_points (float), confidence (0-1)\n\n"
                f"เนื้อหา:\n{text[:3000]}\n\nตอบเป็น JSON array เท่านั้น"
            )

            try:
                assess_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational assessment analyst. Respond only with valid JSON."},
                    {"role": "user", "content": assess_prompt},
                ])
                assessments_data: List[Dict] = json.loads(assess_raw)
                if not isinstance(assessments_data, list):
                    assessments_data = []
            except Exception as e:
                logger.warning("KRU: assessments extraction failed: %s", e)
                assessments_data = []

            created_assessments: List[AssessmentItem] = []
            for idx, ass in enumerate(assessments_data[:20]):
                try:
                    ai = AssessmentItem(
                        lesson_plan_id=lesson_plan.id,
                        teacher_id=lesson_plan.teacher_id,
                        learning_objective_id=(
                            created_objectives[0].id
                            if created_objectives and idx == 0
                            else None
                        ),
                        title=str(ass.get("title", ""))[:500],
                        assessment_type=AssessmentType(
                            ass.get("assessment_type", "formative")
                        ),
                        question_text=ass.get("question_text"),
                        question_type=ass.get("question_type", "short_answer"),
                        max_points=float(ass.get("max_points", 1.0)),
                        difficulty_level=int(ass.get("difficulty_level", 3)),
                        extraction_confidence=float(ass.get("confidence", 0.75)),
                        source_text=text[:500],
                        position_in_lesson=idx + 1,
                    )
                    db.add(ai)
                    created_assessments.append(ai)
                except Exception as e:
                    logger.warning("KRU: skipping assessment %d: %s", idx, e)

            if created_assessments:
                await db.flush()

            # ------------------------------------------------------------------
            # 5. Extract SRO relationships via LLM
            # ------------------------------------------------------------------
            rel_prompt = (
                "วิเคราะห์ความสัมพันธ์ระหว่างองค์ประกอบในแผนการสอนต่อไปนี้\n"
                "ส่งคืน JSON array ของความสัมพันธ์ แต่ละรายการประกอบด้วย: "
                "source_type (lesson_plan|objective|assessment), "
                "target_type (objective|assessment|student), "
                "relationship_type (teaches|assesses|requires|builds_on|supports), "
                "evidence (str), confidence (0-1)\n\n"
                f"เนื้อหา:\n{text[:2000]}\n\nตอบเป็น JSON array เท่านั้น"
            )

            try:
                rel_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert educational relationship analyst. Respond only with valid JSON."},
                    {"role": "user", "content": rel_prompt},
                ])
                relationships_data: List[Dict] = json.loads(rel_raw)
                if not isinstance(relationships_data, list):
                    relationships_data = []
            except Exception as e:
                logger.warning("KRU: relationships extraction failed: %s", e)
                relationships_data = []

            lo_id = created_objectives[0].id if created_objectives else lesson_plan.id
            ai_id = created_assessments[0].id if created_assessments else lesson_plan.id

            for rel in relationships_data[:30]:
                try:
                    src_type = rel.get("source_type", "lesson_plan")
                    tgt_type = rel.get("target_type", "objective")
                    src_id = lesson_plan.id if src_type == "lesson_plan" else lo_id
                    tgt_id = lo_id if tgt_type == "objective" else ai_id

                    kr = KRUSRORelationship(
                        source_entity_type=src_type,
                        source_entity_id=src_id,
                        target_entity_type=tgt_type,
                        target_entity_id=tgt_id,
                        relationship_type=str(rel.get("relationship_type", "teaches")),
                        relationship_strength=float(rel.get("confidence", 0.75)),
                        academic_context_id=lesson_plan.academic_context_id,
                        subject_area=lesson_plan.subject_area,
                        academic_level=lesson_plan.academic_level,
                        extraction_method="llm",
                        confidence_score=float(rel.get("confidence", 0.75)),
                        source_evidence=str(rel.get("evidence", ""))[:500],
                    )
                    db.add(kr)
                except Exception as e:
                    logger.warning("KRU: skipping relationship: %s", e)

            # ------------------------------------------------------------------
            # 6. Finalise
            # ------------------------------------------------------------------
            lesson_plan.processing_status = "completed"
            lesson_plan.sro_extracted_at = datetime.now(timezone.utc)
            lesson_plan.extraction_confidence = 0.80

            run.status = ExtractionStatus.COMPLETED
            run.completed_at = datetime.now(timezone.utc)
            run.sros_extracted = len(created_objectives) + len(created_assessments) + len(relationships_data)

            await db.commit()
            logger.info(
                "KRU extraction completed – lesson_plan=%s objs=%d assessments=%d",
                lesson_plan_id,
                len(created_objectives),
                len(created_assessments),
            )

        except Exception as exc:
            logger.error("KRU background task failed: %s", exc, exc_info=True)
            try:
                run_res2 = await db.execute(
                    select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
                )
                run2 = run_res2.scalar_one_or_none()
                if run2:
                    run2.status = ExtractionStatus.FAILED
                    run2.error_message = str(exc)
                lp_res2 = await db.execute(
                    select(LessonPlan).where(LessonPlan.id == uuid.UUID(lesson_plan_id))
                )
                lp2 = lp_res2.scalar_one_or_none()
                if lp2:
                    lp2.processing_status = "failed"
                await db.commit()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/extract", status_code=status.HTTP_202_ACCEPTED)
async def extract_kru(
    request: ExtractRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Trigger KRU extraction pipeline on an uploaded document.
    Creates LessonPlan + ExtractionRun, then processes in background.
    """
    # Resolve document
    try:
        doc_uuid = uuid.UUID(request.document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document_id format")

    doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
    document = doc_res.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Resolve academic context
    try:
        ctx_uuid = uuid.UUID(request.academic_context_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid academic_context_id format")

    ctx_res = await db.execute(
        select(AcademicContext).where(AcademicContext.id == ctx_uuid)
    )
    ctx = ctx_res.scalar_one_or_none()
    if not ctx:
        raise HTTPException(status_code=404, detail="Academic context not found")

    # Ensure school + teacher exist for this user
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    # Accept string values directly (no Enum validation)
    # Create LessonPlan stub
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
    )
    db.add(lesson_plan)
    await db.flush()
    await db.refresh(lesson_plan)

    # Get user LLM settings
    setting_res = await db.execute(
        select(UserPluginSetting).where(
            and_(
                UserPluginSetting.user_id == current_user.id,
                UserPluginSetting.plugin_type == PluginType.KRU,
            )
        )
    )
    setting = setting_res.scalar_one_or_none()
    provider = setting.provider if setting else ProviderType.OLLAMA
    model = setting.model if setting else "llama3.2:3b"

    # Create ExtractionRun with encrypted API key for background task
    run = ExtractionRun(
        document_id=document.id,
        plugin_type=PluginType.KRU,
        provider=provider,
        model=model,
        status=ExtractionStatus.PENDING,
        settings={
            "lesson_plan_id": str(lesson_plan.id),
            "api_key_encrypted": setting.api_key_encrypted if setting else None,
            "base_url": setting.base_url if setting else None,
        },
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Queue background task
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


@router.post("/academic-contexts", status_code=status.HTTP_201_CREATED)
async def create_academic_context(
    payload: AcademicContextCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create a new academic context (class/course)."""
    school, _ = await _get_or_create_school_teacher(db, current_user)

    # Accept string values directly (no Enum validation)
    ctx = AcademicContext(
        school_id=school.id,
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
    db.add(ctx)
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
    q = select(AcademicContext).where(AcademicContext.is_active == True)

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

    items = []
    for c in contexts:
        items.append({
            "id": str(c.id),
            "name": c.name,
            "academic_level": c.academic_level.value if hasattr(c.academic_level, "value") else c.academic_level,
            "subject_area": c.subject_area.value if hasattr(c.subject_area, "value") else c.subject_area,
            "grade_level": c.grade_level,
            "semester": c.semester,
            "academic_year": c.academic_year,
            "class_size": c.class_size,
            "language_of_instruction": c.language_of_instruction,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })

    # Derived filter options for cascading dropdowns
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
    try:
        ctx_uuid = uuid.UUID(context_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid context_id")

    res = await db.execute(
        select(AcademicContext).where(
            and_(AcademicContext.id == ctx_uuid, AcademicContext.is_active == True)
        )
    )
    ctx = res.scalar_one_or_none()
    if not ctx:
        raise HTTPException(status_code=404, detail="Academic context not found")

    # Apply updates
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
    try:
        ctx_uuid = uuid.UUID(context_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid context_id")

    res = await db.execute(
        select(AcademicContext).where(
            and_(AcademicContext.id == ctx_uuid, AcademicContext.is_active == True)
        )
    )
    ctx = res.scalar_one_or_none()
    if not ctx:
        raise HTTPException(status_code=404, detail="Academic context not found")

    ctx.is_active = False
    ctx.updated_at = datetime.now(timezone.utc)
    await db.commit()


@router.get("/lesson-plans")
async def get_lesson_plans(
    academic_context_id: Optional[str] = Query(None),
    processing_status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List lesson plans, optionally filtered by academic context."""
    await _inject_user_context(db, current_user.id)
    q = select(LessonPlan).where(LessonPlan.is_active == True)

    if academic_context_id:
        try:
            q = q.where(LessonPlan.academic_context_id == uuid.UUID(academic_context_id))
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

    items = []
    for p in plans:
        items.append({
            "id": str(p.id),
            "title": p.title,
            "description": p.description,
            "subject_area": p.subject_area.value if hasattr(p.subject_area, "value") else p.subject_area,
            "academic_level": p.academic_level.value if hasattr(p.academic_level, "value") else p.academic_level,
            "grade_level": p.grade_level,
            "duration_minutes": p.duration_minutes,
            "processing_status": p.processing_status,
            "extraction_confidence": p.extraction_confidence,
            "sro_extracted_at": p.sro_extracted_at.isoformat() if p.sro_extracted_at else None,
            "academic_context_id": str(p.academic_context_id),
            "unit_number": p.unit_number,
            "unit_title": p.unit_title,
            "lesson_number": p.lesson_number,
            "teaching_materials": p.teaching_materials,
            "teaching_methods": p.teaching_methods,
            "assessment_methods": p.assessment_methods,
            "curriculum_standards": p.curriculum_standards,
            "vocabulary_terms": p.vocabulary_terms,
            "prerequisite_knowledge": p.prerequisite_knowledge,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        })

    return {"items": items, "total": total, "page": page, "size": size}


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
    q = select(LearningObjective).where(LearningObjective.is_active == True)

    if lesson_plan_id:
        try:
            q = q.where(LearningObjective.lesson_plan_id == uuid.UUID(lesson_plan_id))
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
            "bloom_taxonomy_level": o.bloom_taxonomy_level.value if hasattr(o.bloom_taxonomy_level, "value") else o.bloom_taxonomy_level,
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


@router.get("/assessment-items")
async def get_assessment_items(
    lesson_plan_id: Optional[str] = Query(None),
    assessment_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return assessment items with rubric and answer key."""
    await _inject_user_context(db, current_user.id)
    q = select(AssessmentItem).where(AssessmentItem.is_active == True)

    if lesson_plan_id:
        try:
            q = q.where(AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    if assessment_type:
        try:
            q = q.where(AssessmentItem.assessment_type == AssessmentType(assessment_type))
        except ValueError:
            pass

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar() or 0

    q = q.order_by(AssessmentItem.position_in_lesson).offset((page - 1) * size).limit(size)
    res = await db.execute(q)
    items_db = res.scalars().all()

    items = [
        {
            "id": str(a.id),
            "lesson_plan_id": str(a.lesson_plan_id) if a.lesson_plan_id else None,
            "learning_objective_id": str(a.learning_objective_id) if a.learning_objective_id else None,
            "title": a.title,
            "description": a.description,
            "assessment_type": a.assessment_type.value if hasattr(a.assessment_type, "value") else a.assessment_type,
            "question_text": a.question_text,
            "question_type": a.question_type,
            "options": a.options,
            "correct_answer": a.correct_answer,
            "scoring_rubric": a.scoring_rubric,
            "max_points": a.max_points,
            "difficulty_level": a.difficulty_level,
            "estimated_time_minutes": a.estimated_time_minutes,
            "cognitive_demand": a.cognitive_demand,
            "curriculum_standards": a.curriculum_standards,
            "assessed_skills": a.assessed_skills,
            "extraction_confidence": a.extraction_confidence,
            "position_in_lesson": a.position_in_lesson,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in items_db
    ]

    return {"items": items, "total": total, "page": page, "size": size}


@router.get("/student-performances")
async def get_student_performances(
    lesson_plan_id: Optional[str] = Query(None),
    assessment_item_id: Optional[str] = Query(None),
    anonymized: bool = Query(True, description="Return anonymized student IDs"),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Return student performance records with strengths/weaknesses analysis.
    Set anonymized=true (default) to mask real student IDs.
    """
    try:
        await _inject_user_context(db, current_user.id)
        q = select(StudentPerformance).where(StudentPerformance.is_active == True)

        if lesson_plan_id:
            try:
                q = q.where(StudentPerformance.lesson_plan_id == uuid.UUID(lesson_plan_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

        if assessment_item_id:
            try:
                q = q.where(StudentPerformance.assessment_item_id == uuid.UUID(assessment_item_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid assessment_item_id")

        total_res = await db.execute(select(func.count()).select_from(q.subquery()))
        total = total_res.scalar() or 0

        q = q.order_by(StudentPerformance.assessment_date.desc()).offset((page - 1) * size).limit(size)
        res = await db.execute(q)
        perfs = res.scalars().all()

        # Aggregate stats
        scores = [p.score for p in perfs if p.score is not None]
        avg_score = round(sum(scores) / len(scores), 2) if scores else None
        max_score = max(scores) if scores else None
        min_score = min(scores) if scores else None

        items = []
        for p in perfs:
            anon_id = f"STD-{str(p.student_id)[:8].upper()}" if anonymized else str(p.student_id)
            items.append({
                "id": str(p.id),
                "student_id": anon_id,
                "lesson_plan_id": str(p.lesson_plan_id) if p.lesson_plan_id else None,
                "assessment_item_id": str(p.assessment_item_id) if p.assessment_item_id else None,
                "score": p.score,
                "max_score": p.max_score,
                "percentage": p.percentage,
                "performance_level": p.performance_level.value if p.performance_level and hasattr(p.performance_level, "value") else p.performance_level,
                "assessment_date": p.assessment_date.isoformat() if p.assessment_date else None,
                "strengths": p.strengths,
                "weaknesses": p.weaknesses,
                "improvement_suggestions": p.improvement_suggestions,
                "next_steps": p.next_steps,
                "feedback": p.feedback,
                "teacher_comments": p.teacher_comments,
                "auto_graded": p.auto_graded,
                "manual_review_required": p.manual_review_required,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "stats": {
                "avg_score": avg_score,
                "max_score": max_score,
                "min_score": min_score,
                "count": len(scores),
            },
        }
    except Exception as e:
        # Handle table doesn't exist or other database errors gracefully
        logger.warning("KRU: student-performances query failed: %s", e)
        return {
            "items": [],
            "total": 0,
            "page": page,
            "size": size,
            "stats": {
                "avg_score": None,
                "max_score": None,
                "min_score": None,
                "count": 0,
            },
        }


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
    """
    Return KRU SRO relationships for knowledge-graph rendering.
    Includes teaches, assesses, requires, builds_on, supports.
    """
    q = select(KRUSRORelationship)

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

    # Aggregate by relationship type for alignment score
    type_counts: Dict[str, int] = {}
    type_confidence: Dict[str, list] = {}
    for r in rels:
        rtype = r.relationship_type
        type_counts[rtype] = type_counts.get(rtype, 0) + 1
        type_confidence.setdefault(rtype, []).append(r.confidence_score or 0)

    alignment_scores = {
        rtype: round(sum(scores) / len(scores), 3)
        for rtype, scores in type_confidence.items()
    }

    items = [
        {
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
        }
        for r in rels
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
        "alignment_scores": alignment_scores,
        "relationship_summary": type_counts,
    }


@router.put("/lesson-plans/{lesson_plan_id}/verify")
async def verify_lesson_plan(
    lesson_plan_id: str,
    payload: VerifyLessonPlanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Human-in-the-Loop: teacher reviews and patches extracted lesson plan data.
    Sets processing_status = 'verified'.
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

    # Apply patches from teacher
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


@router.get("/classrooms")
async def get_classrooms(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> List[str]:
    """Return distinct classroom names from students visible to the current teacher."""
    try:
        school, teacher = await _get_or_create_school_teacher(db, current_user)

        result = await db.execute(
            select(distinct(Student.classroom))
            .where(
                and_(
                    Student.school_id == school.id,
                    Student.is_active == True,
                )
            )
            .order_by(Student.classroom)
        )
        classrooms = [row[0] for row in result.all() if row[0] is not None]
        return classrooms
    except Exception as e:
        # Handle table doesn't exist or other database errors gracefully
        logger.warning("KRU: classrooms query failed: %s", e)
        return []


@router.get("/assessments")
async def get_assessments(
    course_id: Optional[str] = Query(None, description="Filter by lesson plan (course) ID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return summative assessment items for the current teacher's courses."""
    try:
        school, teacher = await _get_or_create_school_teacher(db, current_user)

        q = (
            select(AssessmentItem)
            .where(
                and_(
                    AssessmentItem.teacher_id == teacher.id,
                    AssessmentItem.is_active == True,
                    AssessmentItem.assessment_type == AssessmentType("summative"),
                )
            )
            .order_by(AssessmentItem.created_at.desc())
        )

        if course_id:
            try:
                q = q.where(AssessmentItem.lesson_plan_id == uuid.UUID(course_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid course_id")

        res = await db.execute(q)
        items_db = res.scalars().all()

        items = [
            {
                "id": str(a.id),
                "name": a.title,
                "assessment_type": a.assessment_type.value if hasattr(a.assessment_type, "value") else a.assessment_type,
                "question_type": a.question_type,
                "max_points": a.max_points,
                "difficulty_level": a.difficulty_level,
                "lesson_plan_id": str(a.lesson_plan_id) if a.lesson_plan_id else None,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in items_db
        ]

        return {"items": items, "total": len(items)}
    except Exception as e:
        # Handle table doesn't exist or other database errors gracefully
        logger.warning("KRU: assessments query failed: %s", e)
        return {"items": [], "total": 0}


# ---------------------------------------------------------------------------
# Exam Analyzer — AI coverage analysis against OBEC indicators
# ---------------------------------------------------------------------------

def _extract_text_from_file(file: UploadFile) -> str:
    """Extract plain text from PDF / DOCX / TXT."""
    content = file.file.read()
    fname = (file.filename or "").lower()

    if fname.endswith(".pdf"):
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(stream=content, filetype="pdf")
            parts = []
            for page in doc:
                parts.append(page.get_text())
            doc.close()
            return "\n".join(parts)
        except Exception:
            logger.warning("PyMuPDF not available, returning empty text for PDF")
            return ""

    if fname.endswith(".docx"):
        try:
            from docx import Document
            doc = Document(io.BytesIO(content))
            return "\n".join([p.text for p in doc.paragraphs])
        except Exception:
            logger.warning("python-docx not available, returning empty text for DOCX")
            return ""

    # Assume plain text
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("utf-8", errors="ignore")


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
    """
    Upload an exam file; AI analyzes coverage against OBEC indicators.
    """
    from app.services.llm.factory import get_provider
    from app.config.settings import settings

    # 1. Extract text
    try:
        exam_text = _extract_text_from_file(file)
    except Exception as e:
        logger.error("Failed to extract exam text: %s", e)
        raise HTTPException(status_code=400, detail=f"Cannot read file: {e}")

    if not exam_text.strip():
        raise HTTPException(status_code=400, detail="No readable text found in uploaded file")

    # 2. Load OBEC indicators
    try:
        indicators = get_obec_indicators(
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

    # 3. Build prompt and call Gemini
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

    # 4. Parse response
    try:
        data = json.loads(ai_raw)
        if not isinstance(data, dict):
            data = json.loads(ai_raw[ai_raw.find("{"):ai_raw.rfind("}")+1])
    except Exception as e:
        logger.warning("Failed to parse Gemini JSON: %s", e)
        raise HTTPException(status_code=502, detail="AI response format error")

    ai_indicators = data.get("indicators", [])
    ai_suggestion = data.get("ai_suggestion", "")

    # 5. Build result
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
