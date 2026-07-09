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

import asyncio
import uuid
import json
import re
import logging
import tempfile
import os
import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status, UploadFile, File, Form
from sqlalchemy import and_, delete, distinct, func, or_, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.config.settings import settings as app_settings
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
from app.models.project import Project
from app.models.user import User
from app.models.user_plugin_setting import UserPluginSetting

from plugins.kru.models import (
    AcademicContext,
    AcademicLevel,
    AssessmentItem,
    AssessmentType,
    Classroom,
    ClassroomSubject,
    ExamBatch,
    KRUSRORelationship,
    LLMUsageLog,
    LearningObjective,
    LearningOutcomeLevel,
    LessonPlan,
    PerformanceLevel,
    School,
    Student,
    StudentPerformance,
    SubjectArea,
    Teacher,
    TaxonomyCache,
)
from plugins.kru.obec_db import get_indicators as get_obec_indicators
from plugins.kru.lesson_plan_parser import MetadataExtractor, MetadataResult
from plugins.kru.prompts import (
    build_objectives_prompt,
    build_assessments_prompt,
    build_lesson_details_prompt,
    build_relationships_prompt,
)
from plugins.kru.document_processor import (
    KRUDocumentProcessor,
    extract_text_from_bytes,
    extract_text_from_path,
)
from app.services.spatial_graph import (
    process_pdf_to_payload,
    build_exam_structure_user_prompt,
    EXAM_STRUCTURE_SYSTEM_PROMPT,
)
from plugins.kru.schemas import (
    ExtractRequest,
    CurriculumAlignmentItem,
    ScannedObjective,
    ScannedAssessment,
    ScanMetadataResponse,
    AssessmentScanResponse,
    ScannedExamItem,
    AcademicContextCreate,
    AcademicContextUpdate,
    ClassroomCreate,
    ClassroomUpdate,
    BulkStudentItem,
    BulkStudentCreate,
    VerifyLessonPlanRequest,
    StudentUpdate,
    AttachImageRequest,
    AnalyzeTaxonomyRequest,
    AnalyzeTaxonomyResponse,
    TaxonomyResultItem,
    LLMUsageSummaryResponse,
    ExamBatchResponse,
)

router = APIRouter(prefix="/kru", tags=["kru"])
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_llm_json(raw: str) -> Any:
    """Strip markdown code fences and parse LLM JSON responses.
    Tries multiple strategies to extract valid JSON even when LLM adds extra text."""
    text = raw.strip()

    # Strip markdown code fences (```json ... ``` or ``` ... ```)
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)
        text = text.strip()

    # Strategy 1: direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 2: regex-extract the first JSON object or array (handles trailing text)
    for pattern in (r'\{.*\}', r'\[.*\]'):
        m = re.search(pattern, text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass

    # Strategy 3: raw_decode from the first { or [ (handles leading text / thinking)
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch in ('{', '['):
            try:
                value, _ = decoder.raw_decode(text[i:])
                return value
            except json.JSONDecodeError:
                continue

    # All strategies failed – propagate a clear error
    raise json.JSONDecodeError(f"Could not extract JSON from LLM response (len={len(raw)})", text, 0)


def _safe_enum(enum_cls, value: str, default: str):
    """Validate enum value with safe fallback to default."""
    try:
        return enum_cls(str(value).lower().strip())
    except (ValueError, KeyError):
        logger.warning(
            "Unknown enum value '%s' for %s, fallback to '%s'",
            value, enum_cls.__name__, default,
        )
        return enum_cls(default)


def _enum_val(value: Any) -> Any:
    """Return enum value if the object is an enum, otherwise return as-is."""
    if value is None:
        return None
    return value.value if hasattr(value, "value") else value


def _extract_duration_regex(text: str) -> Optional[int]:
    """Extract exact total duration in minutes from Thai lesson plan text.
    Uses 3-tier logic: specific header labels → summary totals → fallback to largest value.
    Returns None if no match."""
    try:
        import re as _re
        # 1. Specific header labels that mean "total lesson duration" only
        # Use findall + max to handle multiple occurrences
        header_patterns = [
            # Specific lesson plan patterns (highest priority)
            r"แผนการจัดการเรียนรู้ที่[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*ชั่วโมง",
            r"แผนการจัดการเรียนรู้ที่[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*นาที",
            r"เรื่อง[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*ชั่วโมง",
            r"เรื่อง[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*นาที",
            # General header patterns
            r"ระยะเวลาการสอน[^\d]{0,30}?(\d+)\s*นาที",
            r"ระยะเวลาเรียนรู้[^\d]{0,30}?(\d+)\s*นาที",
            r"เวลาเรียน[^\d]{0,30}?(\d+)\s*นาที",
            r"ใช้เวลา[^\d]{0,30}?(\d+)\s*นาที",
            r"duration[^\d]{0,30}?(\d+)\s*นาที",
            r"จำนวนชั่วโมง[^\d]{0,30}?(\d+)\s*นาที",
            # Hour patterns (convert to minutes) - lower priority
            r"ระยะเวลาการสอน[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"ระยะเวลาเรียนรู้[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"เวลาเรียน[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"ใช้เวลา[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"duration[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"เวลา[^\d]{0,30}?(\d+)\s*ชั่วโมง",
        ]
        for pat in header_patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [int(m.group(1)) for m in matches]
                # Convert hours to minutes if pattern contains "ชั่วโมง"
                if "ชั่วโมง" in pat:
                    values = [v * 60 for v in values]
                # Use min() for "เรื่อง" patterns to pick lesson duration (not unit duration)
                if "เรื่อง" in pat:
                    selected = min(values)
                    logger.info("KRU: regex header (min) pattern=%s values=%s selected=%d", pat, values, selected)
                else:
                    selected = max(values)
                    logger.info("KRU: regex header (max) pattern=%s values=%s selected=%d", pat, values, selected)
                return selected

        # 2. Summary totals (รวม, สรุป)
        summary_patterns = [
            r"รวม[^\d]{0,10}?(\d+)\s*นาที",
            r"สรุป[^\d]{0,10}?(\d+)\s*นาที",
        ]
        for pat in summary_patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [int(m.group(1)) for m in matches]
                logger.info("KRU: regex summary pattern=%s values=%s selected=%d", pat, values, max(values))
                return max(values)

        # 3. Fallback: all standalone '<number> นาที' values
        matches = list(_re.finditer(r"(\d+)\s*นาที", text, _re.IGNORECASE))
        if matches:
            all_values = [int(m.group(1)) for m in matches]
            logger.info("KRU: regex fallback all_values=%s", all_values)
            # Prefer values >= 30 min (total lesson duration)
            candidates = [int(m.group(1)) for m in matches if int(m.group(1)) >= 30]
            if candidates:
                result = max(candidates)
                logger.info("KRU: regex fallback >=30 candidates=%s selected=%d", candidates, result)
                return result
            # Then try values >= 10 min
            candidates = [int(m.group(1)) for m in matches if int(m.group(1)) >= 10]
            if candidates:
                result = candidates[-1]
                logger.info("KRU: regex fallback >=10 candidates=%s selected=%d", candidates, result)
                return result
            result = int(matches[-1].group(1))
            logger.info("KRU: regex fallback last_match selected=%d", result)
            return result
        logger.info("KRU: regex no matches found")
    except Exception as e:
        logger.warning("_extract_duration_regex failed: %s", e)
        logger.warning("KRU: regex exception: %s", e)
    return None


def _extract_teaching_details_regex(text: str) -> Dict[str, Any]:
    """Extract teaching methods, materials, resources using regex as fallback when LLM fails.
    Handles Thai lesson plan section headers followed by multi-line numbered/bulleted items.
    """
    try:
        import re as _re

        def _extract_section_items(text: str, header_pattern: str, max_items: int = 6) -> List[str]:
            """Find a section header then extract bullet/numbered items following it until next header."""
            m = _re.search(header_pattern, text, _re.IGNORECASE)
            if not m:
                return []
            # Extract text from header to next major section (header-like line or end)
            start = m.end()
            next_header = _re.search(
                r"\n[^\n]{1,30}(?:วิธีการสอน|สื่อการสอน|อุปกรณ์|แหล่งเรียนรู้|กิจกรรม|การประเมิน|วัตถุประสงค์|จุดประสงค์)",
                text[start:], _re.IGNORECASE
            )
            block = text[start: start + next_header.start()] if next_header else text[start: start + 2000]
            # Extract lines that look like list items (numbered "1. text" or bulleted "- text" or just non-empty lines)
            items = []
            for line in block.splitlines():
                line = line.strip()
                # Skip empty, very short, or lines that look like sub-headers
                if not line or len(line) < 4:
                    continue
                # Remove leading numbers/bullets: "1.", "-", "•", "–"
                cleaned = _re.sub(r"^[\d]+[.)]\s*|^[-•–]\s*", "", line).strip()
                if cleaned and len(cleaned) > 4 and not _re.match(r"^\d+$", cleaned):
                    items.append(cleaned)
                if len(items) >= max_items:
                    break
            return items

        result = {
            "teaching_methods": _extract_section_items(
                text, r"วิธีการสอน[^\n]*\n"
            ),
            "teaching_materials": _extract_section_items(
                text, r"(?:สื่อการสอน|กิจกรรมการเรียนรู้|สื่อและอุปกรณ์)[^\n]*\n"
            ),
            "resources_needed": _extract_section_items(
                text, r"(?:แหล่งเรียนรู้|อุปกรณ์การสอน|วัสดุอุปกรณ์)[^\n]*\n"
            ),
        }

        # Remove duplicates
        for k in result:
            result[k] = list(dict.fromkeys(result[k]))

        logger.info("KRU: regex teaching details methods=%d materials=%d resources=%d",
            len(result["teaching_methods"]), len(result["teaching_materials"]), len(result["resources_needed"]))
        return result
    except Exception as e:
        logger.warning("_extract_teaching_details_regex failed: %s", e)
        return {"teaching_methods": [], "teaching_materials": [], "resources_needed": []}


def _sync_detect_sections(text: str) -> dict:
    """
    Detect objectives/assessment sections synchronously (runs in thread pool).
    Returns dict with keys: objectives_section, assessment_section.
    Extracts from first occurrence to end of document (no cap).
    """
    try:
        import re as _re
        sections: dict = {"objectives_section": None, "assessment_section": None}
        patterns = {
            "objectives_section": [
                r"(จุดประสงค์การเรียนรู้|วัตถุประสงค์|objectives|learning outcomes|เป้าหมายการเรียนรู้|ผลการเรียนรู้)",
            ],
            "assessment_section": [
                r"(การประเมิน|assessment|evaluation|การวัดผล|การสอบ|แบบทดสอบ)",
            ],
        }
        for key, pats in patterns.items():
            for pat in pats:
                m = _re.search(pat, text, _re.IGNORECASE)
                if m:
                    start = m.start()
                    sections[key] = text[start:]  # No cap - extract to end
                    break
        return sections
    except Exception as e:
        logger.warning("_sync_detect_sections failed: %s", e)
        return {"objectives_section": None, "assessment_section": None}


async def _mark_extraction_failed(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
    error_message: str,
) -> None:
    """Mark the extraction run, lesson plan, and document as failed (idempotent)."""
    from app.config.database import AsyncSessionLocal
    try:
        async with AsyncSessionLocal() as db:
            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()
            if run:
                run.status = ExtractionStatus.FAILED
                run.error_message = error_message

            lp_res = await db.execute(
                select(LessonPlan).where(LessonPlan.id == uuid.UUID(lesson_plan_id))
            )
            lp = lp_res.scalar_one_or_none()
            if lp:
                lp.processing_status = "failed"

            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            doc = doc_res.scalar_one_or_none()
            if doc:
                doc.processing_status = "failed"

            await db.commit()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_curriculum_alignment(result: "MetadataResult", subject_th: str) -> Optional[CurriculumAlignmentItem]:
    """
    Look up OBEC DB using extracted standard code and filter by suggested indicator numbers.
    Returns CurriculumAlignmentItem with strand, standard_code, indicator_ids, indicator_texts.
    """
    if not result.suggested_standard_codes:
        return None
    std_code = result.suggested_standard_codes[0]
    grade = result.grade_label
    if not grade:
        return None
    try:
        inds = get_obec_indicators(subject_area=subject_th, grade_level=grade, standard_code=std_code)
        if not inds:
            return None
        matched = [i for i in inds if i['indicator_number'] in (result.suggested_indicator_numbers or [])]
        if not matched:
            matched = inds  # fallback: all indicators in standard
        return CurriculumAlignmentItem(
            strand=inds[0].get('strand_name'),
            standard_code=std_code,
            standard_title=None,  # not in current DB schema
            indicator_ids=[i['indicator_group_id'] for i in matched],
            indicator_texts=[i.get('indicator_description', '') for i in matched],
        )
    except Exception as e:
        logger.warning("_build_curriculum_alignment failed: %s", e)
        return None


async def _get_or_create_school_teacher(
    db: AsyncSession,
    user: User,
    school_id: Optional[str] = None,
) -> tuple:
    """Find or auto-create a School + Teacher record for the current user."""
    user_id = user.id
    user_email = str(user.email)
    user_full_name = str(user.full_name or user.username or "ครู ผู้สอน")

    # Try user_id lookup first (most reliable)
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user_id))
    ).scalar_one_or_none()

    if not teacher:
        # Fallback to email lookup (stale records from migration/seed)
        teacher = (
            await db.execute(select(Teacher).where(Teacher.email == user_email))
        ).scalar_one_or_none()
        if teacher:
            teacher.user_id = user_id
            await db.flush()

    if teacher:
        school = (
            await db.execute(select(School).where(School.id == teacher.school_id))
        ).scalar_one()
        return school, teacher

    # Create default school
    if school_id:
        school = (
            await db.execute(
                select(School).where(School.id == uuid.UUID(school_id))
            )
        ).scalar_one_or_none()
        if not school:
            raise HTTPException(status_code=404, detail="School not found")
    else:
        school = School(
            name=f"{user_full_name}'s School",
            code=f"SCH-{str(user_id)[:8].upper()}",
        )
        db.add(school)
        await db.flush()

    # Create default teacher from user profile
    name_parts = user_full_name.split(" ", 1)
    teacher = Teacher(
        school_id=school.id,
        user_id=user_id,
        first_name=name_parts[0],
        last_name=name_parts[1] if len(name_parts) > 1 else "ผู้สอน",
        email=user_email,
        employee_id=f"USR-{str(user_id)[:8].upper()}",
    )
    db.add(teacher)
    await db.flush()

    await db.commit()
    return school, teacher


async def _get_or_create_teacher(db: AsyncSession, user: User) -> Teacher:
    """Thin wrapper that returns only the Teacher record."""
    _, teacher = await _get_or_create_school_teacher(db, user)
    return teacher


async def _resolve_extraction_run_config(
    db: AsyncSession,
    user_id: str,
) -> Tuple[ProviderType, str, Optional[str], Optional[str]]:
    """
    Resolve provider, model, encrypted API key, and base URL for a user.
    Order of precedence: user plugin setting > Gemini env key > Ollama fallback.
    """
    setting_res = await db.execute(
        select(UserPluginSetting).where(
            and_(
                UserPluginSetting.user_id == user_id,
                UserPluginSetting.plugin_type == PluginType.KRU,
            )
        )
    )
    setting = setting_res.scalar_one_or_none()
    if setting:
        return setting.provider, setting.model, setting.api_key_encrypted, setting.base_url

    if app_settings.gemini_api_key:
        return (
            ProviderType.GEMINI,
            app_settings.gemini_model or "gemini-2.5-flash-lite",
            None,
            None,
        )

    return ProviderType.OLLAMA, "llama3.2:3b", None, None


def _build_provider_config(
    provider_name: str,
    model: str,
    api_key_encrypted: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the config dict passed to get_provider() from stored run settings."""
    from app.config.settings import settings

    api_key = None
    if api_key_encrypted:
        try:
            api_key = decrypt_api_key(api_key_encrypted)
        except Exception as e:
            logger.warning("Failed to decrypt API key from settings: %s", e)

    if not api_key and provider_name != "ollama":
        if provider_name == "gemini":
            api_key = settings.gemini_api_key
        elif provider_name == "openai":
            api_key = settings.openai_api_key
        elif provider_name == "anthropic":
            api_key = settings.anthropic_api_key

    if not base_url:
        if provider_name == "ollama":
            base_url = "http://host.docker.internal:11434"
        elif provider_name == "gemini":
            base_url = "https://generativelanguage.googleapis.com/v1beta"
        elif provider_name == "openai":
            base_url = "https://api.openai.com/v1"

    config: Dict[str, Any] = {"model": model, "base_url": base_url}
    if api_key:
        config["api_key"] = api_key
    else:
        logger.warning("KRU: No API key available for provider %s", provider_name)
    return config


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
    
    Refactored to close DB session during LLM calls to prevent SQLite locks.
    """
    from app.config.database import AsyncSessionLocal
    from app.services.llm.factory import get_provider

    # ── Phase 1: Read all needed data from DB, update status, CLOSE session ──
    phase1: Dict[str, Any] = {}
    try:
        async with AsyncSessionLocal() as db:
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
            if document.file_path and os.path.exists(document.file_path):
                try:
                    full_text = await asyncio.to_thread(extract_text_from_path, document.file_path)
                    if full_text:
                        text = full_text
                        document.content_preview = text[:20000]
                        await db.commit()
                        logger.info("KRU: read %d chars from PDF (saved %d to DB)", len(text), len(document.content_preview))
                except Exception as e:
                    logger.warning("KRU: full text extraction failed: %s", e)
            if not text:
                raise ValueError("No text content available for KRU extraction")

            detected_structure = await asyncio.to_thread(_sync_detect_sections, text)
            logger.info("KRU: detected sections: objectives=%s assessment=%s",
                bool(detected_structure.get("objectives_section")),
                bool(detected_structure.get("assessment_section")),
            )

            document.processing_status = "processing"
            await db.commit()

            lp_res = await db.execute(
                select(LessonPlan).where(LessonPlan.id == uuid.UUID(lesson_plan_id))
            )
            lesson_plan = lp_res.scalar_one_or_none()
            if not lesson_plan:
                raise ValueError(f"LessonPlan {lesson_plan_id} not found")

            lesson_plan.processing_status = "processing"
            await db.commit()

            # Capture everything needed for LLM phase
            provider_name = _enum_val(run.provider)
            run_settings = run.settings or {}
            phase1 = {
                "text": text,
                "detected_structure": detected_structure,
                "provider_name": provider_name,
                "provider_model": run.model or "llama3.2:3b",
                "run_settings": run_settings,
                "lesson_plan_id": lesson_plan_id,
                "document_id": document_id,
                "run_id": run_id,
                "academic_level": lesson_plan.academic_level,
                "subject_area": lesson_plan.subject_area,
                "grade_level": lesson_plan.grade_level,
                "academic_context_id": lesson_plan.academic_context_id,
                "teacher_id": lesson_plan.teacher_id,
                "obec_strand_name": lesson_plan.obec_strand_name,
                "obec_indicator_ids": lesson_plan.obec_indicator_ids,
                "pre_scanned_objectives": run_settings.get("pre_scanned_objectives") or [],
                "pre_scanned_assessments": run_settings.get("pre_scanned_assessments") or [],
                "pre_scanned_teaching_methods": run_settings.get("pre_scanned_teaching_methods") or [],
                "pre_scanned_activities": run_settings.get("pre_scanned_activities") or [],
                "pre_scanned_resources_needed": run_settings.get("pre_scanned_resources_needed") or [],
                "pre_scanned_duration_minutes": run_settings.get("pre_scanned_duration_minutes"),
            }
    except Exception as exc:
        logger.error("KRU background Phase 1 failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))
        return

    # ── Phase 2: Build provider and call LLMs (NO DB session open) ──
    try:
        provider_config = _build_provider_config(
            phase1["provider_name"],
            phase1["provider_model"],
            api_key_encrypted=phase1["run_settings"].get("api_key_encrypted"),
            base_url=phase1["run_settings"].get("base_url"),
        )
        logger.info(
            "KRU: using provider=%s model=%s base_url=%s",
            phase1["provider_name"],
            phase1["provider_model"],
            provider_config.get("base_url"),
        )
        provider = get_provider(phase1["provider_name"], provider_config)

        # OBEC indicators
        try:
            obec_inds: List[Dict] = []
            if phase1["obec_indicator_ids"]:
                from plugins.kru.obec_db import get_indicator_by_group_ids
                obec_inds = get_indicator_by_group_ids(phase1["obec_indicator_ids"])
            if not obec_inds and phase1["obec_strand_name"]:
                obec_inds = get_obec_indicators(
                    subject_area=phase1["subject_area"],
                    grade_level=str(phase1["grade_level"] or phase1["academic_level"]),
                    strand_name=phase1["obec_strand_name"],
                )
            if not obec_inds:
                obec_inds = get_obec_indicators(
                    subject_area=phase1["subject_area"],
                    grade_level=str(phase1["grade_level"] or phase1["academic_level"]),
                )
            ind_summary = "\n".join(
                [f"- {i['indicator_number']}: {i['indicator_description']}" for i in obec_inds[:15]]
            ) if obec_inds else "(ไม่พบตัวชี้วัด OBEC สำหรับบริบทนี้)"
        except Exception:
            ind_summary = "(ไม่สามารถโหลดตัวชี้วัด OBEC)"

        academic_context_str = (
            f"ระดับ: {phase1['academic_level']}, วิชา: {phase1['subject_area']}\n"
            f"ตัวชี้วัด OBEC ที่เกี่ยวข้อง:\n{ind_summary}"
        )

        doc_text = phase1["text"]
        detected_structure = phase1["detected_structure"]
        pre_scanned_objectives = phase1.get("pre_scanned_objectives", []) or []
        pre_scanned_assessments = phase1.get("pre_scanned_assessments", []) or []
        logger.info("KRU: pre_scanned objectives=%d assessments=%d", len(pre_scanned_objectives), len(pre_scanned_assessments))

        # 3. Objectives (reuse scan results if available; otherwise deep LLM)
        obj_context = detected_structure.get("objectives_section") or doc_text
        if pre_scanned_objectives:
            # Normalize scan fields (objective_text, bloom_level, confidence_score)
            # to background fields (title, description, bloom_level, cognitive_domain, difficulty_level, confidence)
            objectives_data = []
            for obj in pre_scanned_objectives:
                obj = dict(obj)
                obj_text = obj.get("objective_text") or obj.get("description") or ""
                objectives_data.append({
                    "title": obj_text[:120],
                    "description": obj_text,
                    "bloom_level": obj.get("bloom_level", "understand"),
                    "cognitive_domain": obj.get("cognitive_domain", "ความรู้"),
                    "difficulty_level": int(obj.get("difficulty_level", 3) or 3),
                    "confidence": float(obj.get("confidence_score", 0.75) or 0.75),
                })
            logger.info("KRU: reusing %d pre-scanned objectives", len(objectives_data))
        else:
            obj_prompt = build_objectives_prompt(academic_context_str, obj_context)
            try:
                obj_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational content analyst. Respond only with valid JSON."},
                    {"role": "user", "content": obj_prompt},
                ])
                objectives_data = _parse_llm_json(obj_raw)
                if not isinstance(objectives_data, list):
                    objectives_data = []
                logger.info("KRU: extracted %d objectives", len(objectives_data))
            except Exception as e:
                logger.warning("KRU: objectives extraction failed: %s", e)
                objectives_data = []

        # 4. Assessments (reuse scan results if available; otherwise deep LLM)
        if pre_scanned_assessments:
            # Normalize scan fields (assessment_name, assessment_type, tool_type, max_score)
            # to background fields (title, assessment_type, question_type, max_points, difficulty_level, confidence)
            assessments_data = []
            for ass in pre_scanned_assessments:
                ass = dict(ass)
                assessments_data.append({
                    "title": ass.get("assessment_name") or ass.get("title") or "",
                    "question_text": ass.get("assessment_name") or ass.get("question_text") or "",
                    "assessment_type": ass.get("assessment_type", "formative"),
                    "question_type": ass.get("tool_type") or ass.get("question_type") or "short_answer",
                    "max_points": float(ass.get("max_score", 1.0) or ass.get("max_points", 1.0) or 1.0),
                    "difficulty_level": int(ass.get("difficulty_level", 3) or 3),
                    "confidence": float(ass.get("confidence_score", 0.75) or 0.75),
                })
            logger.info("KRU: reusing %d pre-scanned assessments", len(assessments_data))
        else:
            assess_context = detected_structure.get("assessment_section") or doc_text
            assess_prompt = build_assessments_prompt(assess_context)
            try:
                assess_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational assessment analyst. Respond only with valid JSON."},
                    {"role": "user", "content": assess_prompt},
                ])
                assessments_data = _parse_llm_json(assess_raw)
                if not isinstance(assessments_data, list):
                    assessments_data = []
                logger.info("KRU: extracted %d assessments", len(assessments_data))
            except Exception as e:
                logger.warning("KRU: assessments extraction failed: %s", e)
                assessments_data = []

        # 5. Lesson Details (teaching methods, materials, resources, homework)
        pre_scanned_teaching_methods = phase1.get("pre_scanned_teaching_methods", []) or []
        pre_scanned_activities = phase1.get("pre_scanned_activities", []) or []
        pre_scanned_resources = phase1.get("pre_scanned_resources_needed", []) or []
        pre_scanned_duration = phase1.get("pre_scanned_duration_minutes")

        lesson_details_data: Dict[str, Any] = {}
        if pre_scanned_teaching_methods or pre_scanned_activities or pre_scanned_resources:
            # Reuse scan results to avoid duplicate LLM calls and context drift
            lesson_details_data = {
                "teaching_methods": pre_scanned_teaching_methods,
                "teaching_materials": pre_scanned_activities,
                "resources_needed": pre_scanned_resources,
                "homework_assignment": None,
            }
            if pre_scanned_duration is not None:
                lesson_details_data["duration_minutes"] = pre_scanned_duration
            logger.info("KRU: reusing pre-scanned lesson details: methods=%d materials=%d resources=%d duration=%s",
                len(pre_scanned_teaching_methods),
                len(pre_scanned_activities),
                len(pre_scanned_resources),
                pre_scanned_duration)
        else:
            lesson_details_context = doc_text[:15000]
            lesson_details_prompt = build_lesson_details_prompt(lesson_details_context)
            try:
                details_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational lesson plan analyst. Respond only with valid JSON."},
                    {"role": "user", "content": lesson_details_prompt},
                ])
                lesson_details_data = _parse_llm_json(details_raw)
                if not isinstance(lesson_details_data, dict):
                    lesson_details_data = {}
                logger.info("KRU: extracted lesson details: methods=%d materials=%d resources=%d",
                    len(lesson_details_data.get("teaching_methods", [])),
                    len(lesson_details_data.get("teaching_materials", [])),
                    len(lesson_details_data.get("resources_needed", [])))
            except Exception as e:
                logger.warning("KRU: lesson details extraction failed: %s", e)
                lesson_details_data = {}

        # 5b. Duration lock: regex first, never let LLM override exact value
        exact_duration = _extract_duration_regex(doc_text)
        if exact_duration is not None:
            lesson_details_data["duration_minutes"] = exact_duration
            logger.info("KRU: locked duration to %d minutes from regex", exact_duration)

        # 6. Relationships
        rel_prompt = build_relationships_prompt(doc_text)
        try:
            rel_raw = await provider.chat([
                {"role": "system", "content": "You are an expert educational relationship analyst. Respond only with valid JSON."},
                {"role": "user", "content": rel_prompt},
            ])
            relationships_data: List[Dict] = _parse_llm_json(rel_raw)
            if not isinstance(relationships_data, list):
                relationships_data = []
        except Exception as e:
            logger.warning("KRU: relationships extraction failed: %s", e)
            relationships_data = []
    except Exception as exc:
        logger.error("KRU background Phase 2 (LLM) failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))
        return

    # ── Phase 3: Write all results to DB (new session) ──
    try:
        async with AsyncSessionLocal() as db:
            lp_res = await db.execute(
                select(LessonPlan).where(LessonPlan.id == uuid.UUID(lesson_plan_id))
            )
            lesson_plan = lp_res.scalar_one_or_none()
            if not lesson_plan:
                raise ValueError(f"LessonPlan {lesson_plan_id} not found during Phase 3")

            created_objectives: List[LearningObjective] = []
            for idx, obj in enumerate(objectives_data[:10]):
                try:
                    bloom_val = obj.get("bloom_level", "understand")
                    logger.info("KRU: objective %d bloom_level='%s'", idx, bloom_val)
                    lo = LearningObjective(
                        lesson_plan_id=lesson_plan.id,
                        academic_context_id=lesson_plan.academic_context_id,
                        title=str(obj.get("title", ""))[:500],
                        description=str(obj.get("description", "Extracted objective")),
                        bloom_taxonomy_level=_safe_enum(
                            LearningOutcomeLevel, bloom_val, "understand"
                        ),
                        cognitive_domain=obj.get("cognitive_domain"),
                        difficulty_level=int(obj.get("difficulty_level", 3)),
                        extraction_confidence=float(obj.get("confidence", 0.75)),
                        source_text=obj_context[:500],
                        position_in_lesson=idx + 1,
                    )
                    db.add(lo)
                    created_objectives.append(lo)
                except Exception as e:
                    logger.warning("KRU: skipping objective %d: %s", idx, e)

            if created_objectives:
                await db.flush()

            # Soft-delete existing active assessment items for this lesson plan to prevent duplicates
            await db.execute(
                update(AssessmentItem)
                .where(and_(
                    AssessmentItem.lesson_plan_id == lesson_plan.id,
                    AssessmentItem.is_active == True
                ))
                .values(is_active=False)
            )
            await db.flush()

            created_assessments: List[AssessmentItem] = []
            for idx, ass in enumerate(assessments_data[:20]):
                try:
                    assess_type_val = ass.get("assessment_type", "formative")
                    ai = AssessmentItem(
                        lesson_plan_id=lesson_plan.id,
                        document_id=phase1.get("document_id"),
                        teacher_id=lesson_plan.teacher_id,
                        learning_objective_id=(
                            created_objectives[0].id
                            if created_objectives and idx == 0
                            else None
                        ),
                        title=str(ass.get("title", ""))[:500],
                        assessment_type=_safe_enum(
                            AssessmentType, assess_type_val, "formative"
                        ),
                        question_text=ass.get("question_text"),
                        question_type=ass.get("question_type", "short_answer"),
                        max_points=float(ass.get("max_points", 1.0)),
                        difficulty_level=int(ass.get("difficulty_level", 3)),
                        extraction_confidence=float(ass.get("confidence", 0.75)),
                        source_text=doc_text[:500],
                        position_in_lesson=idx + 1,
                    )
                    db.add(ai)
                    created_assessments.append(ai)
                except Exception as e:
                    logger.warning("KRU: skipping assessment %d: %s", idx, e)

            if created_assessments:
                await db.flush()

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

            # Save lesson details (teaching methods, materials, resources, homework, duration)
            logger.info("KRU: lesson_details_data keys=%s doc_text_len=%d", list(lesson_details_data.keys()) if isinstance(lesson_details_data, dict) else 'N/A', len(doc_text))
            if lesson_details_data:
                lesson_plan.teaching_methods = lesson_details_data.get("teaching_methods", [])
                lesson_plan.teaching_materials = lesson_details_data.get("teaching_materials", [])
                lesson_plan.resources_needed = lesson_details_data.get("resources_needed", [])
                lesson_plan.homework_assignment = lesson_details_data.get("homework_assignment")
                if lesson_details_data.get("duration_minutes"):
                    lesson_plan.duration_minutes = int(lesson_details_data.get("duration_minutes"))
                logger.info("KRU: saved lesson details to lesson_plan")

            # Finalize
            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            document = doc_res.scalar_one_or_none()
            if document:
                document.processing_status = "completed"

            lesson_plan.processing_status = "completed"
            lesson_plan.sro_extracted_at = datetime.now(timezone.utc)
            lesson_plan.extraction_confidence = 0.80

            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()
            if run:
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
        logger.error("KRU background Phase 3 (persist) failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))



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
        unit_title=request.unit_title,
        unit_number=request.unit_number,
        lesson_number=request.lesson_number,
    )
    db.add(lesson_plan)
    await db.flush()
    await db.refresh(lesson_plan)

    logging.info(
        "[ID-VALIDATION] extract_kru: lesson_plan_id=%s academic_context_id=%s document_id=%s stored_in=lesson_plans",
        lesson_plan.id,
        ctx.id,
        document.id,
    )

    # Resolve provider configuration for the extraction run
    provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
        db, current_user.id
    )

    # Create ExtractionRun with encrypted API key for background task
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


@router.post("/scan-metadata", response_model=ScanMetadataResponse)
async def scan_metadata(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> ScanMetadataResponse:
    """
    Full lesson plan analysis: metadata + curriculum_alignment + objectives + assessments.
    Wave 1: Regex on first 2 pages (zero LLM cost).
    Wave 2: LLM parallel extraction (objectives + assessments) if available.
    Always enriches with OBEC curriculum alignment.
    """
    logger.info("KRU: scan_metadata called filename=%s", file.filename)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Save uploaded file to temp
    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        processor = KRUDocumentProcessor()
        extractor = MetadataExtractor()

        # ── Wave 1: Extract first 2 pages, run regex ──
        text, meta = await processor.extract_pages(tmp_path, start_page=0, end_page=2)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from file")

        result = extractor.extract(text)

        # ── Extract full text for objectives/assessments and curriculum alignment ──
        full_text = text
        if suffix in (".pdf", ".docx", ".doc"):
            full_text = await asyncio.to_thread(extract_text_from_path, tmp_path)
            if not full_text:
                full_text = text  # fallback to first 2 pages

        # ── Build curriculum alignment from OBEC DB (zero LLM cost) ──
        subject_th = result.subject_area or "ภาษาต่างประเทศ"
        curriculum_alignment = _build_curriculum_alignment(result, subject_th)

        # ── Detect sections for objectives/assessments ──
        detected_sections = await asyncio.to_thread(_sync_detect_sections, full_text)
        objectives_section = detected_sections.get("objectives_section") or full_text[:8000]
        assessment_section = detected_sections.get("assessment_section") or full_text[:12000]

        # ── Initialize empty results ──
        learning_objectives: List[ScannedObjective] = []
        assessments: List[ScannedAssessment] = []
        scan_teaching_methods: List[str] = []
        scan_activities: List[str] = []
        scan_resources: List[str] = []
        scan_duration: Optional[int] = None
        wave_used = 1
        overall_confidence = result.overall_confidence
        message = "สกัดข้อมูลด้วย Regex + OBEC DB (ต้นทุน 0)"

        # ── Wave 2: Parallel LLM extraction (if available) ──
        try:
            from app.services.llm.factory import get_provider

            provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
                db, current_user.id
            )
            provider_name = _enum_val(provider)
            provider_config = _build_provider_config(
                provider_name, model, api_key_encrypted, base_url
            )
            provider = get_provider(provider_name, provider_config)

            # ── Task A: Metadata refinement (only if Wave 1 incomplete) ──
            async def refine_metadata():
                if result.all_critical_found:
                    return None
                llm_prompt = (
                    "วิเคราะห์ข้อความแผนการสอนต่อไปนี้และส่งคืน STRICT JSON object เท่านั้น ไม่มีข้อความอื่น ไม่มี markdown code fence\n\n"
                    "ฟิลด์ที่ต้องส่งคืน (ใส่ null ถ้าหาไม่พบ ไม่ต้องเดา):\n"
                    "- subject_area (str|null): สาระวิชา ใช้ค่าเดียวกับ mathematics|science|language_arts|social_studies|physical_education|arts|music|technology|foreign_language\n"
                    "- grade_label (str|null): ระดับชั้น เช่น ป.4, ม.1\n"
                    "- grade_level (int|null): 1-12\n"
                    "- academic_level (str|null): kindergarten|primary|lower_secondary|upper_secondary\n"
                    "- academic_year (str|null): ปีการศึกษา พ.ศ. เช่น 2567\n"
                    "- semester (str|null): 1 หรือ 2\n"
                    "- unit_number (int|null): หน่วยที่\n"
                    "- lesson_number (int|null): แผนที่/คาบที่\n"
                    "- unit_title (str|null): ชื่อหน่วยการเรียนรู้ (ข้อความ ไม่ใช่ตัวเลข)\n"
                    "- lesson_title (str|null): ชื่อแผนการสอน/ชื่อเรื่อง\n"
                    "- confidence_score (float 0-1): ความมั่นใจโดยรวม\n\n"
                    "คำแนะนำ:\n"
                    "- ค้นหา 'กลุ่มสาระการเรียนรู้' เพื่อหา subject_area\n"
                    "- ค้นหา 'ชั้นประถมศึกษาปีที่' หรือ 'ชั้นมัธยมศึกษาปีที่' เพื่อหา grade\n"
                    "- ค้นหา 'ภาคเรียนที่' เพื่อหา semester\n"
                    "- ค้นหา 'ปีการศึกษา' เพื่อหา academic_year\n"
                    "- ค้นหา 'ชื่อหน่วย' หรือ 'หน่วยที่' เพื่อหา unit_title\n"
                    "- ค้นหา 'ชื่อแผนการสอน' หรือ 'เรื่อง' เพื่อหา lesson_title\n\n"
                    f"ข้อความ:\n{text[:3000]}\n\n"
                    "ตอบเป็น JSON object เท่านั้น ไม่มีข้อความอื่น"
                )
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational document analyzer. Respond only with valid JSON."},
                    {"role": "user", "content": llm_prompt},
                ])
                return json.loads(llm_raw)

            # ── Task B: Extract objectives ──
            async def extract_objectives():
                obj_prompt = (
                    "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของวัตถุประสงค์\n"
                    "แต่ละรายการประกอบด้วย: objective_text (str), bloom_level (remember|understand|apply|analyze|evaluate|create), confidence_score (float 0-1)\n"
                    "ตอบเป็น JSON array เท่านั้น ไม่ละเว้นรายการใด\n\n"
                    f"เนื้อหา:\n{objectives_section[:8000]}\n\n"
                )
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational content analyst. Respond only with valid JSON."},
                    {"role": "user", "content": obj_prompt},
                ])
                data = _parse_llm_json(llm_raw)
                if isinstance(data, list):
                    return [ScannedObjective(**item) for item in data]
                return []

            # ── Task C: Extract assessments ──
            async def extract_assessments():
                assess_prompt = (
                    "วิเคราะห์แผนการสอนต่อไปนี้และส่งคืน JSON array ของรายการประเมินทั้งหมด\n"
                    "แต่ละรายการประกอบด้วย: assessment_name (str), assessment_type (formative|summative|diagnostic), "
                    "tool_type (observation_rubric|assignment|observation|performance|multiple_choice|short_answer|essay|portfolio|project), "
                    "max_score (float)\n"
                    "หมายเหตุ: observation_rubric = แบบสังเกตทักษะ, assignment = ใบงาน/ชิ้นงาน, observation = สังเกตพฤติกรรม\n"
                    "ตอบเป็น JSON array เท่านั้น ไม่ละเว้นรายการใด\n\n"
                    f"เนื้อหา:\n{assessment_section[:12000]}\n\n"
                )
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational assessment analyst. Respond only with valid JSON."},
                    {"role": "user", "content": assess_prompt},
                ])
                data = _parse_llm_json(llm_raw)
                if isinstance(data, list):
                    return [ScannedAssessment(**item) for item in data]
                return []

            # ── Task D: Extract lesson details (methods, activities, resources, duration) ──
            async def extract_lesson_details():
                details_prompt = build_lesson_details_prompt(full_text[:15000])
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational lesson plan analyst. Respond only with valid JSON."},
                    {"role": "user", "content": details_prompt},
                ])
                data = _parse_llm_json(llm_raw)
                if isinstance(data, dict):
                    return data
                return {}

            # ── Run tasks in parallel ──
            llm_meta, llm_objs, llm_assess, llm_details = await asyncio.gather(
                refine_metadata(),
                extract_objectives(),
                extract_assessments(),
                extract_lesson_details(),
                return_exceptions=True,
            )

            # Merge metadata refinement
            if isinstance(llm_meta, dict) and not isinstance(llm_meta, Exception):
                def _pick(wave_val, wave_conf, llm_val):
                    if wave_conf >= 0.75 and wave_val is not None:
                        return wave_val
                    return llm_val
                result.subject_area = _pick(result.subject_area, result.confidence.subject_area, llm_meta.get("subject_area"))
                result.grade_label = _pick(result.grade_label, result.confidence.grade_label, llm_meta.get("grade_label"))
                result.grade_level = _pick(result.grade_level, result.confidence.grade_level, llm_meta.get("grade_level"))
                result.academic_level = _pick(result.academic_level, result.confidence.academic_level, llm_meta.get("academic_level"))
                result.academic_year = _pick(result.academic_year, result.confidence.academic_year, llm_meta.get("academic_year"))
                result.semester = _pick(result.semester, result.confidence.semester, llm_meta.get("semester"))
                result.unit_number = _pick(result.unit_number, result.confidence.unit_number, llm_meta.get("unit_number"))
                result.lesson_number = _pick(result.lesson_number, result.confidence.lesson_number, llm_meta.get("lesson_number"))
                result.unit_title = _pick(result.unit_title, result.confidence.unit_title, llm_meta.get("unit_title"))
                result.lesson_title = _pick(result.lesson_title, result.confidence.lesson_title, llm_meta.get("lesson_title"))
                wave_used = 2
                llm_conf = float(llm_meta.get("confidence_score", 0.75))
                overall_confidence = llm_conf
                for field in ["subject_area", "grade_label", "grade_level", "academic_level",
                              "academic_year", "semester", "unit_number", "lesson_number",
                              "unit_title", "lesson_title"]:
                    val = getattr(result, field)
                    if val is not None:
                        setattr(result.confidence, field, llm_conf)
                message = "สกัดข้อมูลด้วย Regex + OBEC DB + LLM (Wave 2)"

            # Extract objectives and assessments
            if isinstance(llm_objs, list) and not isinstance(llm_objs, Exception):
                learning_objectives = llm_objs
            if isinstance(llm_assess, list) and not isinstance(llm_assess, Exception):
                assessments = llm_assess

            # Extract lesson details
            logger.info("KRU: scan llm_details type=%s keys=%s text_len=%d", type(llm_details).__name__, list(llm_details.keys()) if isinstance(llm_details, dict) else 'N/A', len(full_text))
            if isinstance(llm_details, dict) and not isinstance(llm_details, Exception):
                scan_teaching_methods = llm_details.get("teaching_methods", []) or []
                scan_activities = llm_details.get("teaching_materials", []) or []
                scan_resources = llm_details.get("resources_needed", []) or []
                scan_duration = llm_details.get("duration_minutes")
                logger.info("KRU: scan details methods=%d activities=%d resources=%d duration=%s", len(scan_teaching_methods), len(scan_activities), len(scan_resources), scan_duration)
            else:
                # Fallback to regex when LLM fails
                logger.warning("KRU: LLM lesson details failed, using regex fallback")
                regex_details = _extract_teaching_details_regex(full_text)
                scan_teaching_methods = regex_details.get("teaching_methods", [])
                scan_activities = regex_details.get("teaching_materials", [])
                scan_resources = regex_details.get("resources_needed", [])
                scan_duration = None

            # Regex duration extraction is authoritative for total lesson duration
            regex_duration = _extract_duration_regex(full_text)
            logger.info("KRU: scan regex_duration=%s", regex_duration)
            if regex_duration is not None:
                scan_duration = regex_duration

        except Exception as llm_err:
            logger.warning("Wave-2 LLM extraction failed: %s", llm_err)
            message = "สกัดด้วย Regex + OBEC DB เท่านั้น (LLM ล้มเหลว)"

        # ── Return enriched response ──
        return ScanMetadataResponse(
            subject_area=result.subject_area,
            grade_label=result.grade_label,
            grade_level=result.grade_level,
            academic_level=result.academic_level,
            academic_year=result.academic_year,
            semester=result.semester,
            unit_number=result.unit_number,
            lesson_number=result.lesson_number,
            unit_title=result.unit_title,
            lesson_title=result.lesson_title,
            suggested_standard_codes=result.suggested_standard_codes,
            suggested_indicator_numbers=result.suggested_indicator_numbers,
            wave_used=wave_used,
            confidence=result.confidence.__dict__,
            overall_confidence=overall_confidence,
            missing_fields=result.missing_fields,
            message=message,
            curriculum_alignment=curriculum_alignment,
            learning_objectives=learning_objectives,
            assessments=assessments,
            teaching_methods=scan_teaching_methods,
            activities=scan_activities,
            resources_needed=scan_resources,
            duration_minutes=scan_duration,
        )

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Assessment Scan — Smart Preview (Wave 1: Regex + LLM metadata fallback)
# ---------------------------------------------------------------------------

_EXAM_QUESTION_PATTERNS = [
    re.compile(r'^\s*(\d+)\.\s', re.MULTILINE),       # 1. 2. 3.
    re.compile(r'ข้อ\s*(\d+)', re.IGNORECASE),          # ข้อ 1 ข้อ 2
    re.compile(r'Question\s*(\d+)', re.IGNORECASE),     # Question 1
    re.compile(r'\(\s*(\d+)\s*\)'),                     # (1) (2)
]

_EXAM_TITLE_PATTERNS = [
    re.compile(r'(แบบทดสอบ[^;\n]{0,200})'),
    re.compile(r'(ชุดข้อสอบ[^;\n]{0,200})'),
    re.compile(r'(Examination[^;\n]{0,200})', re.IGNORECASE),
    re.compile(r'(Test\s*Paper[^;\n]{0,200})', re.IGNORECASE),
    re.compile(r'(Quiz[^;\n]{0,200})', re.IGNORECASE),
]


def _count_exam_questions(text: str) -> int:
    """Count exam questions using multiple regex patterns. Returns absolute max."""
    max_num = 0
    for pattern in _EXAM_QUESTION_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            nums = [int(m) for m in matches if m.isdigit()]
            if nums:
                max_num = max(max_num, max(nums), len(nums))
    return max_num


def _extract_exam_title(text: str) -> Optional[str]:
    """Extract exam title from text using regex patterns."""
    for pattern in _EXAM_TITLE_PATTERNS:
        m = pattern.search(text)
        if m:
            title = m.group(1).strip()
            if len(title) > 5:
                return title[:300]
    return None


def _detect_is_exam(text: str, total_items: int) -> bool:
    """Heuristic check whether the file is actually an exam/assessment document."""
    text_lower = text.lower()

    # Strong POSITIVE markers — override negative markers
    strong_exam_markers = [
        "แบบทดสอบ", "ข้อสอบ", "คำชี้แจง", "ให้นักเรียนเลือกคำตอบ",
        "ให้นักเรียนเลือก", "คะแนนเต็ม",
        "choose the correct", "multiple choice", "fill in the blank",
        "choose the best", "circle the correct",
    ]
    for marker in strong_exam_markers:
        if marker in text_lower:
            return True

    # Strong NEGATIVE markers — lesson plans / teaching plans
    non_exam_markers = [
        "แผนการจัดการเรียนรู้", "แผนการสอน",
        "บันทึกหลังสอน", "กิจกรรมการเรียนรู้", "สื่อการเรียนรู้",
        "lesson plan", "unit plan", "lesson planning",
    ]
    for marker in non_exam_markers:
        if marker in text_lower:
            return False

    if total_items >= 3:
        return True

    exam_keywords = [
        "เลือกคำตอบ", "ถูก", "ผิด", "เติม",
        "Answer the question", "Write the answer", "Match the",
    ]
    for kw in exam_keywords:
        if kw.lower() in text_lower:
            return True
    question_marks = text.count("?") + text.count("?")
    if question_marks >= 3:
        return True
    return False


@router.post("/scan-assessment", response_model=AssessmentScanResponse)
async def scan_assessment(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> AssessmentScanResponse:
    """
    Smart Preview scan for exam/assessment files.
    Wave 1: Regex extracts metadata (subject, grade, year, total_items) instantly.
    If missing > 2 critical fields, LLM metadata fallback is called (~2-3s).
    Returns metadata only — exam_items is empty (populated in Wave 2 /exam-analyze).
    """
    logger.info("KRU: scan_assessment called filename=%s", file.filename)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        processor = KRUDocumentProcessor()
        extractor = MetadataExtractor()

        # ── Wave 1: Extract first 2 pages, run regex ──
        text, meta = await processor.extract_pages(tmp_path, start_page=0, end_page=2)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from file")

        result = extractor.extract(text)

        # Extract full text for better question counting
        full_text = text
        if suffix in (".pdf", ".docx", ".doc"):
            full_text = await asyncio.to_thread(extract_text_from_path, tmp_path)
            if not full_text:
                full_text = text

        # Count exam questions
        total_items = _count_exam_questions(full_text)

        # Extract exam title
        exam_title = _extract_exam_title(text)

        # Build curriculum alignment from OBEC DB
        subject_th = result.subject_area or "ภาษาต่างประเทศ"
        curriculum_alignment = _build_curriculum_alignment(result, subject_th)

        wave_used = 1
        llm_metadata_refined = False
        overall_confidence = result.overall_confidence
        message = "สกัด metadata ด้วย Regex (ต้นทุน 0)"

        # ── Wave 1 fallback: LLM metadata refinement ──
        # Trigger if any critical field is missing or low confidence
        critical_missing = [f for f in result.missing_fields if f in (
            "subject_area", "grade_label", "academic_year", "semester", "unit_title"
        )]
        needs_llm = len(critical_missing) >= 1 or overall_confidence < 0.5

        if needs_llm:
            try:
                from app.services.llm.factory import get_provider

                provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
                    db, current_user.id
                )
                provider_name = _enum_val(provider)
                provider_config = _build_provider_config(
                    provider_name, model, api_key_encrypted, base_url
                )
                provider = get_provider(provider_name, provider_config)

                llm_prompt = (
                    "วิเคราะห์ข้อความจากไฟล์ข้อสอบต่อไปนี้และส่งคืน STRICT JSON object เท่านั้น "
                    "ไม่มีข้อความอื่น ไม่มี markdown code fence\n\n"
                    "Analyze the following exam document text and return a STRICT JSON object only. "
                    "No extra text, no markdown fences.\n\n"
                    "ฟิลด์ที่ต้องส่งคืน / Required fields (ใส่ null ถ้าหาไม่พบ ไม่ต้องเดา / null if not found):\n"
                    "- subject_area (str|null): สาระวิชา — mathematics|science|language_arts|social_studies|"
                    "physical_education|arts|music|technology|foreign_language\n"
                    "- grade_label (str|null): ระดับชั้น เช่น ป.4, ม.1\n"
                    "- grade_level (int|null): 1-12\n"
                    "- academic_level (str|null): kindergarten|primary|lower_secondary|upper_secondary\n"
                    "- academic_year (str|null): ปีการศึกษา พ.ศ. เช่น 2567\n"
                    "- semester (str|null): 1 หรือ 2\n"
                    "- unit_title (str|null): ชื่อหน่วย/ชุดข้อสอบ\n"
                    "- exam_title (str|null): ชื่อข้อสอบ\n"
                    "- total_items (int): จำนวนข้อสอบทั้งหมด — ต้องเป็นจำนวนเต็มบวกเสมอ / "
                    "MUST be a positive integer (absolute value, never null, never string)\n"
                    "- confidence_score (float 0-1): ความมั่นใจโดยรวม\n\n"
                    "คำแนะนำ / Guidelines:\n"
                    "- ค้นหา 'กลุ่มสาระ' หรือ subject name เพื่อหา subject_area\n"
                    "- ค้นหา 'ชั้นประถมศึกษาปีที่' หรือ 'ชั้นมัธยมศึกษาปีที่' เพื่อหา grade\n"
                    "- ค้นหา 'ปีการศึกษา' หรือ 'พ.ศ.' เพื่อหา academic_year\n"
                    "- นับจำนวนข้อสอบทั้งหมดจากเลขข้อ เช่น 1. 2. 3. หรือ ข้อ 1 ข้อ 2\n"
                    "- total_items ต้องเป็นจำนวนเต็มบวกเสมอ ถ้านับไม่ได้ใส่ 0\n\n"
                    f"ข้อความ / Text:\n{text[:3000]}\n\n"
                    "ตอบเป็น JSON object เท่านั้น / Respond with JSON object only"
                )

                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational assessment document analyzer. Respond only with valid JSON."},
                    {"role": "user", "content": llm_prompt},
                ])
                llm_data = json.loads(llm_raw) if isinstance(llm_raw, str) else llm_raw

                # Merge: use LLM values only for fields that regex missed or low confidence
                def _pick(wave_val, wave_conf, llm_val):
                    if wave_conf >= 0.5 and wave_val is not None:
                        return wave_val
                    return llm_val

                result.subject_area = _pick(result.subject_area, result.confidence.subject_area, llm_data.get("subject_area"))
                result.grade_label = _pick(result.grade_label, result.confidence.grade_label, llm_data.get("grade_label"))
                result.grade_level = _pick(result.grade_level, result.confidence.grade_level, llm_data.get("grade_level"))
                result.academic_level = _pick(result.academic_level, result.confidence.academic_level, llm_data.get("academic_level"))
                result.academic_year = _pick(result.academic_year, result.confidence.academic_year, llm_data.get("academic_year"))
                result.semester = _pick(result.semester, result.confidence.semester, llm_data.get("semester"))
                result.unit_title = _pick(result.unit_title, result.confidence.unit_title, llm_data.get("unit_title"))

                llm_exam_title = llm_data.get("exam_title")
                if not exam_title and llm_exam_title:
                    exam_title = str(llm_exam_title)[:300]

                llm_total = llm_data.get("total_items")
                if isinstance(llm_total, (int, float)) and int(llm_total) > total_items:
                    total_items = int(llm_total)

                llm_conf = float(llm_data.get("confidence_score", 0.75))
                overall_confidence = max(overall_confidence, llm_conf)
                wave_used = 2
                llm_metadata_refined = True
                message = "สกัด metadata ด้วย Regex + LLM fallback"

                # Rebuild curriculum alignment with refined metadata
                subject_th = result.subject_area or subject_th
                curriculum_alignment = _build_curriculum_alignment(result, subject_th)

            except Exception as llm_err:
                logger.warning("Wave-1 LLM metadata fallback failed: %s", llm_err)
                message = "สกัด metadata ด้วย Regex เท่านั้น (LLM fallback ล้มเหลว)"

        # Ensure total_items is absolute positive integer
        total_items = abs(int(total_items)) if total_items else 0

        is_exam_file = _detect_is_exam(full_text, total_items)
        logger.info("KRU: scan_assessment is_exam_file=%s total_items=%d", is_exam_file, total_items)

        return AssessmentScanResponse(
            subject_area=result.subject_area,
            grade_label=result.grade_label,
            grade_level=result.grade_level,
            academic_level=result.academic_level,
            academic_year=result.academic_year,
            semester=result.semester,
            unit_title=result.unit_title,
            exam_title=exam_title,
            total_items=total_items,
            exam_items=[],
            wave_used=wave_used,
            llm_metadata_refined=llm_metadata_refined,
            confidence=result.confidence.__dict__,
            overall_confidence=overall_confidence,
            missing_fields=result.missing_fields,
            message=message,
            curriculum_alignment=curriculum_alignment,
            is_exam_file=is_exam_file,
        )

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


async def _save_wave2_exam_items(
    db: AsyncSession,
    exam_items: List[Dict[str, Any]],
    lesson_plan_id: str,
    document_id: str,
    batch_id: Optional[str] = None,
    common_choices: Optional[Dict[str, Any]] = None,
    obec_coverage: Optional[Dict[str, Any]] = None,
) -> int:
    """Persist wave2 extracted exam items into AssessmentItem table (Schema v1.2)."""
    lp_uuid = uuid.UUID(lesson_plan_id)
    doc_uuid = uuid.UUID(document_id)
    batch_uuid = uuid.UUID(batch_id) if batch_id else None

    lp_res = await db.execute(select(LessonPlan).where(LessonPlan.id == lp_uuid))
    lesson_plan = lp_res.scalar_one_or_none()
    if not lesson_plan:
        return 0

    await db.execute(
        update(AssessmentItem)
        .where(and_(
            AssessmentItem.lesson_plan_id == lp_uuid,
            AssessmentItem.is_active == True
        ))
        .values(is_active=False)
    )

    created = 0
    for idx, item in enumerate(exam_items):
        try:
            assess_type = AssessmentType("summative")

            choices_val = item.get("choices")
            if choices_val is None:
                choices_val = item.get("options")
            # Convert list choices to dict (A, B, C, D...) since LLM may return array
            if isinstance(choices_val, list):
                choice_keys = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
                choices_val = {choice_keys[i]: v for i, v in enumerate(choices_val) if i < len(choice_keys)} if choices_val else {}
            if not isinstance(choices_val, dict):
                choices_val = {}

            q_body = item.get("question_body") or item.get("question_text") or ""
            q_body_hash = hashlib.sha256(q_body.strip().encode("utf-8")).hexdigest() if q_body else None

            choices_ref = item.get("choices_reference")
            resolved_choices = choices_val
            if choices_ref and common_choices and choices_ref in common_choices:
                resolved_choices = common_choices[choices_ref]
                # Also convert resolved_choices from list to dict if needed
                if isinstance(resolved_choices, list):
                    choice_keys = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
                    resolved_choices = {choice_keys[i]: v for i, v in enumerate(resolved_choices) if i < len(choice_keys)} if resolved_choices else {}
                if not isinstance(resolved_choices, dict):
                    resolved_choices = {}

            associated_objs = item.get("associated_objects", [])
            if not isinstance(associated_objs, list):
                associated_objs = []

            q_no = item.get("question_no")
            try:
                q_no_int = int(q_no) if q_no is not None else (idx + 1)
            except (ValueError, TypeError):
                q_no_int = idx + 1

            confidence_str = item.get("confidence", "MEDIUM")
            confidence_map = {"LOW": 0.3, "MEDIUM": 0.6, "HIGH": 0.9}
            ai_confidence = confidence_map.get(str(confidence_str).upper(), 0.6)

            ai = AssessmentItem(
                lesson_plan_id=lp_uuid,
                document_id=document_id,
                teacher_id=lesson_plan.teacher_id,
                title=f"ข้อที่ {q_no_int}",
                description=q_body,
                assessment_type=assess_type,
                question_text=q_body,
                question_type=item.get("question_type", "").lower() if item.get("question_type") else None,
                options=resolved_choices if isinstance(resolved_choices, dict) else {},
                correct_answer=item.get("correct_answer"),
                max_points=float(item.get("max_score", 1.0)),
                position_in_lesson=q_no_int,
                is_active=True,
                # Schema v1.2 fields
                question_no=q_no_int,
                question_body=q_body,
                question_type_v2=item.get("question_type"),
                choices=resolved_choices,
                choices_reference=choices_ref,
                associated_objects=associated_objs,
                question_body_hash=q_body_hash,
                # Save mapped indicators from Wave 2 mapping pass
                curriculum_standards=item.get("suggested_indicators", []),
                obec_indicators=item.get("suggested_indicators", []),
                obec_indicator_code=item.get("suggested_indicators", [None])[0] if item.get("suggested_indicators") else None,
                # Pipeline audit fields
                parser_pipeline_version="spatial-graph-v1.0.0",
                extraction_batch_id=batch_uuid,
                ai_confidence_score=ai_confidence,
                raw_extracted_json=item,
                review_status="pending_review",
                bloom_level=item.get("bloom_level"),
                cognitive_demand=item.get("bloom_level"),
                difficulty_label=item.get("difficulty_level"),
            )
            db.add(ai)
            created += 1
        except Exception as e:
            logging.warning(f"Failed to create wave2 assessment item {idx}: {e}")
            continue

    await db.flush()

    logger.info(
        "[ID-VALIDATION] _save_wave2_exam_items: created=%d lesson_plan_id=%s document_id=%s batch_id=%s",
        created, lesson_plan_id, document_id, batch_id,
    )

    # Update document status
    try:
        doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
        doc = doc_res.scalar_one_or_none()
        if doc:
            doc.processing_status = "completed"
            
            # Create a copy first to prevent mutating doc_metadata in-place (SQLAlchemy change tracking issue)
            current_meta = dict(doc.doc_metadata or {})
            current_meta.update({
                "is_exam": True,
                "total_items": len(exam_items),
                "linked_plan_id": str(lesson_plan_id),  # Also ensure plan linkage is persisted in doc metadata
            })
            if obec_coverage:
                current_meta["obec_coverage"] = obec_coverage
            if "exam_name" not in current_meta:
                current_meta["exam_name"] = doc.filename.rsplit(".", 1)[0] if doc.filename else doc.filename
            doc.doc_metadata = current_meta
            
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(doc, "doc_metadata")
            
            # Diagnostic: Log what's being saved to doc_metadata
            logger.info(
                "KRU: wave2 _save_wave2_exam_items - created=%d, obec_coverage_saved=%s, doc_metadata_keys=%s",
                created,
                bool(obec_coverage),
                list(current_meta.keys())
            )
    except Exception as e:
        logging.warning(f"Failed to update document status after wave2: {e}")

    await db.commit()
    return created


# ---------------------------------------------------------------------------
# Assessment Scan Wave 2 — Spatial Graph extraction (Schema v1.2)
# ---------------------------------------------------------------------------

@router.post("/scan-assessment-wave2")
async def scan_assessment_wave2(
    file: UploadFile = File(...),
    subject: str = Form(""),
    grade: str = Form(""),
    curriculum_year: int = Form(2560),
    obec_indicator_ids: str = Form(""),
    plan_subject: str = Form(""),
    plan_grade: str = Form(""),
    document_id: Optional[str] = Form(None),
    lesson_plan_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Wave 2: Spatial Graph extraction pipeline (Schema v1.2).
    Uses PyMuPDF-based layout parsing + regex line splitting → LLM structuring.
    If document_id and lesson_plan_id are provided, items are persisted to DB
    with an ExamBatch record for tracking.
    """
    logger.info("KRU: scan_assessment_wave2 called filename=%s subject=%s grade=%s", file.filename, subject, grade)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 1. Spatial Graph extraction: PDF → raw blocks → graph → filtered payloads
        try:
            payload_to_llm, filtered_telemetry = await asyncio.to_thread(
                process_pdf_to_payload, tmp_path
            )
        except ImportError as e:
            raise HTTPException(status_code=503, detail=f"Spatial Graph dependency missing: {e}")
        except Exception as e:
            logger.error("KRU: wave2 spatial graph extraction failed: %s", e)
            raise HTTPException(status_code=500, detail=f"PDF parsing failed: {e}")

        logger.info(
            "KRU: wave2 spatial graph: %d nodes, layout=%s",
            len(payload_to_llm.get("document_stream", [])),
            payload_to_llm.get("layout_type", "MIXED"),
        )

        # Diagnostic: Log prompt text length and preview
        prompt_ready_text = payload_to_llm.get("prompt_ready_text", "")
        logger.info(
            "KRU: wave2 prompt_ready_text length=%d, preview=%s",
            len(prompt_ready_text),
            prompt_ready_text[:200] if prompt_ready_text else "(empty)"
        )

        # 2. Resolve LLM provider
        try:
            from app.services.llm.factory import get_provider
            provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
                db, current_user.id
            )
            provider_name = _enum_val(provider)
            provider_config = _build_provider_config(
                provider_name, model, api_key_encrypted, base_url
            )
            llm = get_provider(provider_name, provider_config)
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"LLM provider not available: {e}")

        # 3. Create ExamBatch record
        batch = ExamBatch(
            source_filename=file.filename,
            document_id=uuid.UUID(document_id) if document_id else None,
            lesson_plan_id=uuid.UUID(lesson_plan_id) if lesson_plan_id else None,
            teacher_id=current_user.id,
            status="processing",
            pipeline_version="spatial-graph-v1.0.0",
            layout_type=payload_to_llm.get("layout_type", "MIXED"),
            filtered_telemetry=filtered_telemetry,
            started_at=datetime.now(timezone.utc),
        )
        db.add(batch)
        await db.flush()
        batch_id = str(batch.id)
        logger.info("KRU: wave2 created ExamBatch id=%s", batch_id)

        # 4. Build LLM prompt from spatial graph payload and call LLM
        user_prompt = build_exam_structure_user_prompt(payload_to_llm)
        
        # Diagnostic: Log LLM request details
        logger.info(
            "KRU: wave2 LLM request - system_prompt_len=%d, user_prompt_len=%d, exam_name=%s, layout_type=%s, common_choices_keys=%s",
            len(EXAM_STRUCTURE_SYSTEM_PROMPT),
            len(user_prompt),
            payload_to_llm.get("exam_name", "N/A"),
            payload_to_llm.get("layout_type", "N/A"),
            list(payload_to_llm.get("common_choices", {}).keys()) if "common_choices" in payload_to_llm else "N/A"
        )
        
        raw_response = await llm.chat(
            messages=[
                {"role": "system", "content": EXAM_STRUCTURE_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            timeout=120.0,
            max_output_tokens=8000,
            temperature=0.2,
        )

        # 5. Extract usage metadata for telemetry
        usage_meta = getattr(llm, 'last_usage_metadata', {})
        prompt_tokens = usage_meta.get("promptTokenCount", 0)
        output_tokens = usage_meta.get("candidatesTokenCount", 0)
        total_tokens = usage_meta.get("totalTokenCount", 0)
        total_cost_usd = prompt_tokens * (0.10 / 1_000_000) + output_tokens * (0.40 / 1_000_000)
        total_cost_thb = total_cost_usd * 36.5

        usage_log = LLMUsageLog(
            user_id=current_user.id,
            exam_batch_id=batch.id,
            provider=provider_name,
            model=model,
            task_type="exam_structure_extraction",
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=round(total_cost_usd, 6),
            estimated_cost_thb=round(total_cost_thb, 4),
            success=True,
        )
        db.add(usage_log)

        # 6. Parse LLM response
        try:
            llm_result = _parse_llm_json(raw_response)
        except Exception as e:
            logger.error("KRU: wave2 LLM JSON parse failed: %s", e)
            batch.status = "failed"
            batch.error_message = f"LLM JSON parse error: {e}"
            batch.completed_at = datetime.now(timezone.utc)
            await db.commit()
            raise HTTPException(status_code=500, detail="LLM returned invalid JSON")

        # Diagnostic: Log LLM response details
        logger.info(
            "KRU: wave2 LLM response - raw_len=%d, raw_preview=%s, parsed_keys=%s",
            len(raw_response),
            raw_response[:300] if raw_response else "(empty)",
            list(llm_result.keys()) if isinstance(llm_result, dict) else "not_dict"
        )

        if "exam_name" not in llm_result:
            llm_result["exam_name"] = file.filename
        if "layout_type" not in llm_result:
            llm_result["layout_type"] = payload_to_llm.get("layout_type", "MIXED")
        if "common_choices" not in llm_result:
            llm_result["common_choices"] = None

        questions = llm_result.get("questions", [])
        common_choices = llm_result.get("common_choices") or {}
        logger.info("KRU: wave2 LLM extracted %d questions", len(questions))

        # 7. Build response exam_items (Schema v1.2)
        exam_items = []
        for q in questions:
            try:
                q_body = str(q.get("question_body", ""))
                q_hash = hashlib.sha256(q_body.strip().encode("utf-8")).hexdigest() if q_body else None
                choices_val = q.get("choices")
                # Convert list choices to dict (A, B, C, D...) since LLM may return array
                if isinstance(choices_val, list):
                    choice_keys = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
                    choices_val = {choice_keys[i]: v for i, v in enumerate(choices_val) if i < len(choice_keys)} if choices_val else {}
                if not isinstance(choices_val, dict):
                    choices_val = {}
                exam_items.append({
                    "question_number": int(q.get("question_no", 0)) if q.get("question_no") else 0,
                    "question_text": q_body,
                    "question_body": q_body,
                    "question_body_hash": q_hash,
                    "choices": choices_val,
                    "choices_reference": q.get("choices_reference"),
                    "correct_answer": q.get("correct_answer"),
                    "question_type": str(q.get("question_type", "multiple_choice")),
                    "max_score": 1.0,
                    "bloom_level": q.get("bloom_level"),
                    "difficulty_level": q.get("difficulty_level"),
                    "suggested_indicators": [],
                    "associated_objects": q.get("associated_objects", []),
                    "confidence": q.get("confidence", "MEDIUM"),
                })
            except Exception:
                pass

        # Diagnostic: Log exam_items construction details
        logger.info(
            "KRU: wave2 exam_items constructed - count=%d, sample_first=%s",
            len(exam_items),
            exam_items[0] if exam_items else "(empty)"
        )

        # 8. OBEC indicator mapping (optional, separate pass)
        obec_indicators: List[Dict] = []
        plan_indicator_ids: List[str] = []
        logger.info("KRU: wave2 obec_indicator_ids raw=%s", obec_indicator_ids)
        if obec_indicator_ids:
            try:
                parsed = json.loads(obec_indicator_ids)
                if isinstance(parsed, list):
                    plan_indicator_ids = [str(x) for x in parsed]
            except Exception:
                plan_indicator_ids = []
        logger.info("KRU: wave2 plan_indicator_ids=%s", plan_indicator_ids)

        if plan_indicator_ids:
            try:
                from plugins.kru.obec_db import get_indicator_by_group_ids
                obec_indicators = get_indicator_by_group_ids(plan_indicator_ids)
                logger.info("KRU: wave2 get_indicator_by_group_ids returned %d indicators", len(obec_indicators))
            except Exception as e:
                logger.warning("KRU: wave2 get_indicator_by_group_ids failed: %s", e)
            if not obec_indicators:
                try:
                    from plugins.kru.obec_db import get_indicator_by_codes
                    obec_indicators = get_indicator_by_codes(plan_indicator_ids)
                    logger.info("KRU: wave2 get_indicator_by_codes returned %d indicators", len(obec_indicators))
                except Exception as e:
                    logger.warning("KRU: wave2 get_indicator_by_codes failed: %s", e)

        if not obec_indicators:
            fb_subject = subject or plan_subject
            fb_grade = grade or plan_grade
            logger.info("KRU: wave2 fallback search subject=%s grade=%s", fb_subject, fb_grade)
            try:
                obec_indicators = get_obec_indicators(
                    subject_area=fb_subject, grade_level=fb_grade, curriculum_year=curriculum_year,
                )
                logger.info("KRU: wave2 fallback1 returned %d indicators", len(obec_indicators))
            except Exception as e:
                logger.warning("KRU: wave2 fallback1 failed: %s", e)
            if not obec_indicators and fb_subject:
                try:
                    obec_indicators = get_obec_indicators(
                        subject_area=fb_subject, grade_level=fb_grade, curriculum_year=None,
                    )
                    logger.info("KRU: wave2 fallback2 returned %d indicators", len(obec_indicators))
                except Exception as e:
                    logger.warning("KRU: wave2 fallback2 failed: %s", e)
            if not obec_indicators and fb_grade:
                try:
                    obec_indicators = get_obec_indicators(
                        subject_area=None, grade_level=fb_grade, curriculum_year=None,
                    )
                    logger.info("KRU: wave2 fallback3 (grade-only) returned %d indicators", len(obec_indicators))
                except Exception as e:
                    logger.warning("KRU: wave2 fallback3 failed: %s", e)
        logger.info("KRU: wave2 total obec_indicators resolved=%d", len(obec_indicators))

        if exam_items and obec_indicators:
            try:
                indicator_list_short = "\n".join(
                    f"- {ind['indicator_number']}: {ind['indicator_description'][:80]}"
                    for ind in obec_indicators[:20]
                )
                items_summary = "\n".join(
                    f"ข้อ {it['question_number']}: {it['question_text'][:100]}"
                    for it in exam_items[:30]
                )
                mapping_prompt = (
                    "คุณเป็นผู้เชี่ยวชาญด้านหลักสูตร OBEC\n"
                    "จงจับคู่ข้อสอบแต่ละข้อกับตัวชี้วัดที่สอดคล้องที่สุด\n\n"
                    f"=== ตัวชี้วัด OBEC ===\n{indicator_list_short}\n\n"
                    f"=== ข้อสอบ ===\n{items_summary}\n\n"
                    "ตอบกลับเป็น JSON object เท่านั้น:\n"
                    '{ "mappings": [ { "question_number": 1, "indicators": ["i1", "i2"] } ] }'
                )
                raw_map = await llm.chat([
                    {"role": "system", "content": "You are an expert Thai educational curriculum analyst. Respond only with valid JSON."},
                    {"role": "user", "content": mapping_prompt},
                ])
                map_data = _parse_llm_json(raw_map)
                if isinstance(map_data, dict) and "mappings" in map_data:
                    for m in map_data["mappings"]:
                        qn = m.get("question_number")
                        inds = m.get("indicators", [])
                        if isinstance(inds, list):
                            for ei in exam_items:
                                if ei["question_number"] == qn:
                                    ei["suggested_indicators"] = [str(x) for x in inds]
                                    break
                    logger.info("KRU: wave2 indicator mapping applied to %d items", len(map_data["mappings"]))
            except Exception as e:
                logger.warning("KRU: wave2 indicator mapping pass failed: %s", e)

        # Build obec_coverage from resolved indicators
        if obec_indicators:
            obec_coverage = {
                "indicators": [
                    {
                        "id": ind.get("indicator_group_id") or ind.get("id"),
                        "indicator_group_id": ind.get("indicator_group_id"),
                        "indicator_number": ind.get("indicator_number"),
                        "indicator_description": ind.get("indicator_description"),
                        "standard_code": ind.get("standard_code"),
                        "subject": ind.get("subject_area") or ind.get("subject"),
                        "grade": ind.get("grade_level") or ind.get("grade"),
                    }
                    for ind in obec_indicators
                ],
                "total_indicators": len(obec_indicators),
                "mapped_items": len([it for it in exam_items if it.get("suggested_indicators")]),
            }
            logger.info("KRU: wave2 obec_coverage built with %d indicators, %d mapped items", len(obec_indicators), obec_coverage["mapped_items"])
        else:
            logger.warning("KRU: wave2 no obec_indicators to build coverage")

        # 9. Update ExamBatch with results
        batch.status = "completed"
        batch.total_items_extracted = len(exam_items)
        batch.raw_llm_response = llm_result
        batch.completed_at = datetime.now(timezone.utc)
        await db.flush()

        # 10. Persist extracted items to DB if document_id and lesson_plan_id provided
        saved_to_db = 0
        if document_id and lesson_plan_id and exam_items:
            try:
                saved_to_db = await _save_wave2_exam_items(
                    db, exam_items, lesson_plan_id, document_id,
                    batch_id=batch_id, common_choices=common_choices,
                    obec_coverage=obec_coverage,
                )
                logger.info(
                    "KRU: wave2 auto-saved %d items for document_id=%s lesson_plan_id=%s batch_id=%s",
                    saved_to_db, document_id, lesson_plan_id, batch_id
                )
            except Exception as e:
                logger.warning("KRU: wave2 auto-save failed: %s", e)

        await db.commit()

        return {
            "exam_items": exam_items,
            "obec_coverage": obec_coverage,
            "total_items_extracted": len(exam_items),
            "saved_to_db": saved_to_db,
            "batch_id": batch_id,
            "llm_usage": {
                "prompt_tokens": prompt_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "estimated_cost_usd": round(total_cost_usd, 6),
                "estimated_cost_thb": round(total_cost_thb, 4),
            },
        }

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Schema v1.2 — Manual Image Attachment
# ---------------------------------------------------------------------------

@router.patch("/assessment-items/{item_id}/attach-image")
async def attach_image_to_assessment_item(
    item_id: str,
    payload: AttachImageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Manually attach an image to an assessment item.
    Replaces automatic image detection — the user uploads/links an image
    that should be associated with the question.
    """
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid item_id format")

    res = await db.execute(select(AssessmentItem).where(AssessmentItem.id == item_uuid))
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    if payload.parent_image_b64:
        item.parent_image_b64 = payload.parent_image_b64
    if payload.parent_image_url:
        item.parent_image_url = payload.parent_image_url
    if payload.parent_context_type:
        item.parent_context_type = payload.parent_context_type
    item.has_parent_context = True

    await db.commit()

    return {
        "id": str(item.id),
        "has_parent_context": item.has_parent_context,
        "parent_context_type": item.parent_context_type,
        "parent_image_url": item.parent_image_url,
        "message": "Image attached successfully",
    }


# ---------------------------------------------------------------------------
# Schema v1.2 — Decoupled Taxonomy Analysis with Caching
# ---------------------------------------------------------------------------

@router.post("/assessment-items/{batch_id}/analyze-taxonomy")
async def analyze_taxonomy(
    batch_id: str,
    payload: AnalyzeTaxonomyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> AnalyzeTaxonomyResponse:
    """
    Decoupled taxonomy analysis (Bloom + OBEC) for all assessment items
    in a given exam batch. Uses SHA256 question_body_hash for caching.
    Cache hits cost 0 THB; cache misses call the LLM.
    """
    try:
        batch_uuid = uuid.UUID(batch_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid batch_id format")

    # Fetch all assessment items for this batch
    res = await db.execute(
        select(AssessmentItem)
        .where(and_(
            AssessmentItem.extraction_batch_id == batch_uuid,
            AssessmentItem.is_active == True,
        ))
        .order_by(AssessmentItem.question_no)
    )
    items = res.scalars().all()

    if not items:
        raise HTTPException(status_code=404, detail="No assessment items found for this batch")

    # Resolve LLM provider
    try:
        from app.services.llm.factory import get_provider
        provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
            db, current_user.id
        )
        provider_name = _enum_val(provider)
        provider_config = _build_provider_config(
            provider_name, model, api_key_encrypted, base_url
        )
        llm = get_provider(provider_name, provider_config)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"LLM provider not available: {e}")

    cache_hits = 0
    cache_misses = 0
    total_cost_usd = 0.0
    results: List[TaxonomyResultItem] = []

    for item in items:
        q_body = (item.question_body or "").strip()
        if not q_body:
            continue

        q_hash = hashlib.sha256(q_body.encode("utf-8")).hexdigest()

        # Check cache (unless force_refresh)
        cached = None
        if not payload.force_refresh:
            cache_res = await db.execute(
                select(TaxonomyCache).where(TaxonomyCache.question_body_hash == q_hash)
            )
            cached = cache_res.scalar_one_or_none()

        if cached:
            cache_hits += 1
            results.append(TaxonomyResultItem(
                question_no=str(item.question_no) if item.question_no else None,
                question_body_hash=q_hash,
                bloom_level=cached.bloom_level or "understand",
                obec_indicators=cached.obec_indicators or [],
                source=cached.source,
            ))
            # Update item with cached taxonomy
            item.bloom_level = cached.bloom_level
            item.obec_indicators = cached.obec_indicators
        else:
            cache_misses += 1
            # LLM call for taxonomy analysis
            taxonomy_prompt = (
                f"Question: {q_body}\n\n"
                "Analyze this exam question and return JSON:\n"
                '{"bloom_level": "remember|understand|apply|analyze|evaluate|create", "obec_indicators": ["indicator_code1", ...]}'
            )
            try:
                raw_tax = await llm.chat(
                    messages=[
                        {"role": "system", "content": "You are an expert educational taxonomy analyst. Respond only with valid JSON."},
                        {"role": "user", "content": taxonomy_prompt},
                    ],
                    timeout=30.0,
                    max_output_tokens=200,
                    temperature=0.1,
                )
                tax_data = _parse_llm_json(raw_tax)
                bloom = tax_data.get("bloom_level", "understand")
                obec_inds = tax_data.get("obec_indicators", [])
                if not isinstance(obec_inds, list):
                    obec_inds = []

                # Log usage
                tax_usage = getattr(llm, 'last_usage_metadata', {})
                tax_prompt_tok = tax_usage.get("promptTokenCount", 0)
                tax_output_tok = tax_usage.get("candidatesTokenCount", 0)
                tax_cost = tax_prompt_tok * (0.10 / 1_000_000) + tax_output_tok * (0.40 / 1_000_000)
                total_cost_usd += tax_cost

                # Log LLM usage
                tax_log = LLMUsageLog(
                    user_id=current_user.id,
                    exam_batch_id=batch_uuid,
                    provider=provider_name,
                    model=model,
                    task_type="taxonomy_analysis",
                    prompt_tokens=tax_prompt_tok,
                    output_tokens=tax_output_tok,
                    total_tokens=tax_usage.get("totalTokenCount", 0),
                    estimated_cost_usd=round(tax_cost, 6),
                    estimated_cost_thb=round(tax_cost * 36.5, 4),
                    success=True,
                )
                db.add(tax_log)

                # Save to cache
                cache_entry = TaxonomyCache(
                    question_body_hash=q_hash,
                    bloom_level=bloom,
                    obec_indicators=obec_inds,
                    source="LLM_ANALYSIS",
                    llm_model=model,
                )
                db.add(cache_entry)

                # Update item
                item.bloom_level = bloom
                item.obec_indicators = obec_inds

                results.append(TaxonomyResultItem(
                    question_no=str(item.question_no) if item.question_no else None,
                    question_body_hash=q_hash,
                    bloom_level=bloom,
                    obec_indicators=obec_inds,
                    source="LLM_ANALYSIS",
                ))
            except Exception as e:
                logger.warning("KRU: taxonomy analysis failed for item %s: %s", item.id, e)
                results.append(TaxonomyResultItem(
                    question_no=str(item.question_no) if item.question_no else None,
                    question_body_hash=q_hash,
                    bloom_level="understand",
                    obec_indicators=[],
                    source="FALLBACK",
                ))

    await db.commit()

    total_cost_thb = total_cost_usd * 36.5

    return AnalyzeTaxonomyResponse(
        batch_id=batch_id,
        total_questions=len(items),
        cache_hits=cache_hits,
        cache_misses=cache_misses,
        results=results,
        estimated_cost_usd=round(total_cost_usd, 6),
        estimated_cost_thb=round(total_cost_thb, 4),
    )


# ---------------------------------------------------------------------------
# Schema v1.2 — LLM Usage Summary (Admin)
# ---------------------------------------------------------------------------

@router.get("/llm-usage-summary")
async def get_llm_usage_summary(
    days: int = Query(30, description="Number of days to look back"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> LLMUsageSummaryResponse:
    """
    Admin endpoint: Get LLM usage telemetry summary for billing monitoring.
    Aggregates by task_type and provider, with recent request details.
    """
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
        ).where(LLMUsageLog.created_at >= cutoff)
        .group_by(LLMUsageLog.task_type)
    )
    by_task_type = {}
    for row in task_res:
        by_task_type[row.task_type] = {
            "requests": row.requests,
            "tokens": row.tokens,
            "cost_usd": float(row.cost_usd),
        }

    # By provider
    provider_res = await db.execute(
        select(
            LLMUsageLog.provider,
            func.count(LLMUsageLog.id).label("requests"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_usd), 0).label("cost_usd"),
        ).where(LLMUsageLog.created_at >= cutoff)
        .group_by(LLMUsageLog.provider)
    )
    by_provider = {}
    for row in provider_res:
        by_provider[row.provider] = {
            "requests": row.requests,
            "tokens": row.tokens,
            "cost_usd": float(row.cost_usd),
        }

    # Recent requests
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
            "success": log.success,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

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
    )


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

    # Create a dedicated project for this course so uploaded documents are scoped per course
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

    # Ensure every academic context has a dedicated project for document scoping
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
        # Count lesson plans for this context (only active)
        lp_count_res = await db.execute(
            select(func.count(LessonPlan.id))
            .where(and_(
                LessonPlan.academic_context_id == c.id,
                LessonPlan.is_active == True
            ))
        )
        lp_count = lp_count_res.scalar() or 0

        # Count verified lesson plans (only active)
        verified_lp_count_res = await db.execute(
            select(func.count(LessonPlan.id))
            .where(and_(
                LessonPlan.academic_context_id == c.id,
                LessonPlan.processing_status == "verified",
                LessonPlan.is_active == True
            ))
        )
        verified_lp_count = verified_lp_count_res.scalar() or 0

        # Count exam documents for this context (through project_id)
        total_exam_docs = 0
        saved_exam_docs = 0
        if c.project_id:
            total_res = await db.execute(
                select(func.count(Document.id))
                .where(and_(
                    Document.project_id == c.project_id,
                    Document.is_deleted == False,
                    or_(
                        func.json_extract(Document.doc_metadata, '$.is_exam') == True,
                        func.json_extract(Document.doc_metadata, '$.is_exam') == 1,
                        func.json_extract(Document.doc_metadata, '$.is_exam') == 'true'
                    )
                ))
            )
            total_exam_docs = total_res.scalar() or 0

            saved_res = await db.execute(
                select(func.count(Document.id))
                .where(and_(
                    Document.project_id == c.project_id,
                    Document.is_deleted == False,
                    or_(
                        func.json_extract(Document.doc_metadata, '$.is_exam') == True,
                        func.json_extract(Document.doc_metadata, '$.is_exam') == 1,
                        func.json_extract(Document.doc_metadata, '$.is_exam') == 'true'
                    ),
                    Document.processing_status.in_(["completed", "verified"])
                ))
            )
            saved_exam_docs = saved_res.scalar() or 0

        # Count student performances for this context (through lesson plans, only active)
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
            "project_id": str(c.project_id) if c.project_id else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "lesson_plans_count": lp_count,
            "verified_lesson_plans_count": verified_lp_count,
            "assessments_count": total_exam_docs,
            "saved_assessments_count": saved_exam_docs,
            "student_performances_count": performances_count,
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


# ── Teacher Profile endpoints (V2.8) ────────────────────────────────────────────────

@router.post("/teacher-profile")
async def create_kru_teacher_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create or get KRU teacher profile (Teacher model for KRU plugin)."""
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


# ── Classroom endpoints (V2.8) ────────────────────────────────────────────────

@router.post("/classrooms", status_code=status.HTTP_201_CREATED)
async def create_classroom(
    payload: ClassroomCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create a new classroom (subject-agnostic)."""
    import traceback
    try:
        await _inject_user_context(db, current_user.id)

        teacher = await _get_or_create_teacher(db, current_user)

        classroom = Classroom(
            school_id=teacher.school_id,
            teacher_id=teacher.id,
            name=payload.name,
            grade_level=payload.grade_level,
            semester=payload.semester,
            academic_year=payload.academic_year,
            class_size=payload.class_size,
        )
        db.add(classroom)
        await db.commit()

        cid = str(classroom.id)
        cname = classroom.name
        cgrade = classroom.grade_level
        csem = classroom.semester
        cyear = classroom.academic_year
        csize = classroom.class_size
        ccat = classroom.created_at

        return {
            "id": cid,
            "name": cname,
            "grade_level": cgrade,
            "semester": csem,
            "academic_year": cyear,
            "class_size": csize,
            "created_at": ccat.isoformat() if ccat else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"[create_classroom] {type(e).__name__}: {e}\n{tb}")
        raise HTTPException(status_code=500, detail=f"[DEBUG] {type(e).__name__}: {str(e)}")


@router.get("/classrooms")
async def get_classrooms(
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List classrooms for the current teacher."""
    await _inject_user_context(db, current_user.id)

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        return {"items": [], "total": 0}

    q = select(Classroom).where(
        and_(Classroom.teacher_id == teacher.id, Classroom.is_active == True)
    )

    if academic_year:
        q = q.where(Classroom.academic_year == academic_year)
    if semester:
        q = q.where(Classroom.semester == semester)

    result = await db.execute(q.order_by(Classroom.created_at.desc()))
    classrooms = result.scalars().all()

    items = []
    for c in classrooms:
        items.append({
            "id": str(c.id),
            "name": c.name,
            "grade_level": c.grade_level,
            "semester": c.semester,
            "academic_year": c.academic_year,
            "class_size": c.class_size,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        })

    return {
        "items": items,
        "total": len(items),
    }


@router.post("/students/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_create_students(
    payload: BulkStudentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Bulk create encrypted student records from browser-uploaded CSV."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    # Resolve classroom names for every unique classroom_id
    classroom_ids = {item.classroom_id for item in payload.items}
    cls_result = await db.execute(
        select(Classroom).where(Classroom.id.in_(classroom_ids))
    )
    cls_map = {str(c.id): c for c in cls_result.scalars().all()}

    rows = []
    for item in payload.items:
        cls = cls_map.get(str(item.classroom_id))
        rows.append({
            "id": uuid.uuid4(),
            "school_id": school.id,
            "teacher_id": teacher.id,
            "student_id": item.anonymized_id,
            "first_name": "",
            "last_name": "",
            "anonymized_id": item.anonymized_id,
            "encrypted_name": item.encrypted_name,
            "encrypted_student_id": item.encrypted_student_id,
            "encryption_key_version": item.encryption_key_version,
            "classroom": cls.name if cls else "",
            "grade_level": cls.grade_level if cls else 0,
        })

    await db.execute(
        sqlite_insert(Student).values(rows).on_conflict_do_nothing()
    )
    await db.commit()

    return {"created": len(rows)}


@router.get("/students")
async def list_students(
    classroom_id: str = Query(..., description="Classroom UUID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List active students for a given classroom (encrypted data for client-side decryption)."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    # Resolve classroom name
    cls_res = await db.execute(
        select(Classroom).where(
            and_(
                Classroom.id == cid,
                Classroom.teacher_id == teacher.id,
                Classroom.is_active == True,
            )
        )
    )
    classroom = cls_res.scalar_one_or_none()
    if not classroom:
        return {"items": []}

    result = await db.execute(
        select(Student).where(
            and_(
                Student.classroom == classroom.name,
                Student.teacher_id == teacher.id,
                Student.is_active == True,
            )
        ).order_by(Student.created_at.desc())
    )
    students = result.scalars().all()

    return {
        "items": [
            {
                "id": str(s.id),
                "anonymized_id": s.anonymized_id or "",
                "encrypted_name": s.encrypted_name or "",
                "encrypted_student_id": s.encrypted_student_id or "",
                "classroom": s.classroom or "",
                "grade_level": s.grade_level or 0,
                "encryption_key_version": s.encryption_key_version or 1,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in students
        ]
    }


@router.patch("/students/{student_id}")
async def update_student(
    student_id: str,
    payload: StudentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update encrypted fields of a student record."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    try:
        sid = uuid.UUID(student_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid student_id")

    result = await db.execute(
        select(Student).where(
            and_(
                Student.id == sid,
                Student.teacher_id == teacher.id,
                Student.is_active == True,
            )
        )
    )
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if payload.encrypted_name is not None:
        student.encrypted_name = payload.encrypted_name
    if payload.encrypted_student_id is not None:
        student.encrypted_student_id = payload.encrypted_student_id

    student.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(student)

    return {
        "id": str(student.id),
        "anonymized_id": student.anonymized_id or "",
        "encrypted_name": student.encrypted_name or "",
        "encrypted_student_id": student.encrypted_student_id or "",
        "classroom": student.classroom or "",
        "grade_level": student.grade_level or 0,
        "encryption_key_version": student.encryption_key_version or 1,
        "updated_at": student.updated_at.isoformat() if student.updated_at else None,
    }


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete a student by setting is_active = False."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    try:
        sid = uuid.UUID(student_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid student_id")

    result = await db.execute(
        select(Student).where(
            and_(
                Student.id == sid,
                Student.teacher_id == teacher.id,
                Student.is_active == True,
            )
        )
    )
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    student.is_active = False
    student.updated_at = datetime.now(timezone.utc)
    await db.commit()


@router.patch("/classrooms/{classroom_id}")
async def update_classroom(
    classroom_id: str,
    payload: ClassroomUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update an existing classroom."""
    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    res = await db.execute(
        select(Classroom).where(
            and_(
                Classroom.id == cid,
                Classroom.teacher_id == teacher.id,
                Classroom.is_active == True,
            )
        )
    )
    classroom = res.scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found")

    update_fields = payload.model_dump(exclude_none=True)
    for field, value in update_fields.items():
        if hasattr(classroom, field):
            setattr(classroom, field, value)

    classroom.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(classroom)

    return {
        "id": str(classroom.id),
        "name": classroom.name,
        "grade_level": classroom.grade_level,
        "semester": classroom.semester,
        "academic_year": classroom.academic_year,
        "class_size": classroom.class_size,
        "updated_at": classroom.updated_at.isoformat() if classroom.updated_at else None,
    }


@router.delete("/classrooms/{classroom_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_classroom(
    classroom_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete a classroom by setting is_active = False."""
    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    res = await db.execute(
        select(Classroom).where(
            and_(
                Classroom.id == cid,
                Classroom.teacher_id == teacher.id,
                Classroom.is_active == True,
            )
        )
    )
    classroom = res.scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found")

    classroom.is_active = False
    classroom.updated_at = datetime.now(timezone.utc)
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
            "subject_area": _enum_val(p.subject_area),
            "academic_level": _enum_val(p.academic_level),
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
            "resources_needed": p.resources_needed,
            "homework_assignment": p.homework_assignment,
            "learning_objectives_text": p.learning_objectives_text,
            "obec_strand_name": p.obec_strand_name,
            "obec_standard_codes": p.obec_standard_codes,
            "obec_indicator_ids": p.obec_indicator_ids,
            "obec_curriculum_year": p.obec_curriculum_year,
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
            "bloom_taxonomy_level": _enum_val(o.bloom_taxonomy_level),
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


@router.post("/assessment-items/bulk")
async def bulk_create_assessment_items(
    payload: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Bulk upsert assessment items for a lesson plan.
    Replaces existing active items for the lesson_plan_id with the new set.
    Also marks the associated document as 'completed'.
    """
    await _inject_user_context(db, current_user.id)

    lesson_plan_id = payload.get("lesson_plan_id")
    academic_context_id = payload.get("academic_context_id")
    document_id = payload.get("document_id")
    items_data = payload.get("items", [])

    if not lesson_plan_id:
        raise HTTPException(status_code=422, detail="lesson_plan_id is required")
    if not items_data:
        raise HTTPException(status_code=422, detail="items array is required")

    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    # Verify lesson plan exists
    lp_res = await db.execute(select(LessonPlan).where(LessonPlan.id == lp_uuid))
    lesson_plan = lp_res.scalar_one_or_none()
    if not lesson_plan:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    # Soft-delete existing active assessment items for this lesson plan
    await db.execute(
        update(AssessmentItem)
        .where(and_(
            AssessmentItem.lesson_plan_id == lp_uuid,
            AssessmentItem.is_active == True
        ))
        .values(is_active=False)
    )

    # Insert new assessment items
    created = []
    errors = []
    # Map difficulty string to integer (1-5 scale)
    DIFFICULTY_MAP = {
        "easy": 2,
        "medium": 3,
        "hard": 4,
        "1": 1,
        "2": 2,
        "3": 3,
        "4": 4,
        "5": 5,
    }

    for idx, item in enumerate(items_data):
        try:
            assess_type_val = item.get("assessment_type", "formative")
            try:
                assess_type = AssessmentType(assess_type_val)
            except ValueError:
                assess_type = AssessmentType("formative")

            # Convert difficulty_level string to integer
            diff_val = item.get("difficulty_level")
            if isinstance(diff_val, str):
                diff_val = DIFFICULTY_MAP.get(diff_val.lower(), 3)  # Default to medium (3)
            elif diff_val is None:
                diff_val = 3  # Default to medium
            try:
                diff_val = int(diff_val)
            except (ValueError, TypeError):
                diff_val = 3  # Default to medium if conversion fails

            ai = AssessmentItem(
                lesson_plan_id=lp_uuid,
                document_id=document_id if document_id else None,  # SQLite: store as string
                teacher_id=lesson_plan.teacher_id,
                title=item.get("title", f"Question {idx + 1}"),
                description=item.get("description"),
                assessment_type=assess_type,
                question_text=item.get("question_text"),
                question_type=item.get("question_type"),
                options=item.get("options"),
                correct_answer=item.get("correct_answer"),
                scoring_rubric=item.get("scoring_rubric"),
                max_points=float(item.get("max_points", 1.0)),
                difficulty_level=diff_val,
                cognitive_demand=item.get("cognitive_demand"),
                content_area=item.get("content_area"),
                curriculum_standards=item.get("curriculum_standards", []),
                assessed_skills=item.get("assessed_skills", []),
                position_in_lesson=item.get("position_in_lesson", idx + 1),
                is_active=True,
            )
            db.add(ai)
            created.append(ai)
        except Exception as e:
            error_msg = f"Failed to create assessment item {idx}: {str(e)}"
            logging.warning(error_msg)
            errors.append({"index": idx, "message": str(e)})
            continue

    await db.flush()

    # Update document status to completed if document_id provided
    if document_id:
        try:
            doc_uuid = uuid.UUID(document_id)
            doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
            doc = doc_res.scalar_one_or_none()
            if doc:
                doc.processing_status = "completed"
        except (ValueError, Exception) as e:
            logging.warning(f"Failed to update document status: {e}")

    await db.commit()

    return {
        "saved": len(created),
        "total": len(items_data),
        "errors": errors if errors else None,
        "lesson_plan_id": lesson_plan_id,
        "document_id": document_id,
        "message": f"Successfully saved {len(created)} assessment items",
    }


@router.get("/assessment-items")
async def get_assessment_items(
    lesson_plan_id: Optional[str] = Query(None),
    document_id: Optional[str] = Query(None),
    academic_context_id: Optional[str] = Query(None),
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

    # Cross-document contamination guard: if both lesson_plan_id and document_id
    # are provided, verify the document is actually associated with this lesson plan.
    # If not, drop the lesson_plan_id filter and use document_id only.
    if document_id:
        # document_id column is String(36) in the model; compare as string on both SQLite and PostgreSQL
        try:
            validated_doc_uuid = uuid.UUID(document_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid document_id")

        if lesson_plan_id:
            link_check = await db.execute(
                select(func.count(AssessmentItem.id)).where(
                    AssessmentItem.document_id == document_id,
                    AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id),
                    AssessmentItem.is_active == True,
                )
            )
            linked_count = link_check.scalar() or 0
            if linked_count == 0:
                logger.warning(
                    "[getAssessmentItems] cross-document contamination risk: "
                    "document_id=%s has no items linked to lesson_plan_id=%s. "
                    "Dropping lesson_plan_id filter and using document_id only.",
                    document_id,
                    lesson_plan_id,
                )
                lesson_plan_id = None
                q = select(AssessmentItem).where(AssessmentItem.is_active == True)

        q = q.where(AssessmentItem.document_id == document_id)

    if academic_context_id:
        try:
            ctx_uuid = uuid.UUID(academic_context_id)
            q = q.join(LessonPlan, AssessmentItem.lesson_plan_id == LessonPlan.id)
            q = q.where(LessonPlan.academic_context_id == ctx_uuid)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid academic_context_id")

    if assessment_type:
        try:
            q = q.where(AssessmentItem.assessment_type == AssessmentType(assessment_type))
        except ValueError:
            pass

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar() or 0

    logging.info(
        "[getAssessmentItems] document_id=%s total=%d",
        document_id,
        total,
    )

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
            "assessment_type": _enum_val(a.assessment_type),
            "question_text": a.question_text,
            "question_type": a.question_type,
            "options": a.options,
            "choices": getattr(a, 'choices', None) or a.options,
            "correct_answer": a.correct_answer,
            "scoring_rubric": a.scoring_rubric,
            "max_points": a.max_points,
            "difficulty_level": a.difficulty_level,
            "estimated_time_minutes": a.estimated_time_minutes,
            "cognitive_demand": a.cognitive_demand,
            "bloom_level": getattr(a, 'bloom_level', None) or a.cognitive_demand,
            "curriculum_standards": a.curriculum_standards,
            "assessed_skills": a.assessed_skills,
            "extraction_confidence": a.extraction_confidence,
            "position_in_lesson": a.position_in_lesson,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "question_no": getattr(a, 'question_no', None),
            "question_body": getattr(a, 'question_body', None) or a.question_text,
            "choices_reference": getattr(a, 'choices_reference', None),
            "associated_objects": getattr(a, 'associated_objects', None),
            "question_type_v2": getattr(a, 'question_type_v2', None),
        }
        for a in items_db
    ]

    # Include obec_coverage from document metadata if document_id is provided
    obec_coverage = None
    if document_id:
        try:
            doc_uuid = uuid.UUID(document_id)
            doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
            doc = doc_res.scalar_one_or_none()
            if doc and doc.doc_metadata:
                obec_coverage = doc.doc_metadata.get("obec_coverage")
                logger.info("KRU: get_assessment_items - doc found=%s, doc_metadata_keys=%s", doc is not None, list(doc.doc_metadata.keys()) if doc.doc_metadata else None)
            else:
                logger.warning("KRU: get_assessment_items - doc not found or no metadata, doc=%s, has_metadata=%s", doc is not None, doc.doc_metadata is not None if doc else False)
        except Exception as e:
            logging.warning(f"Failed to load obec_coverage from document metadata: {e}")

    # Diagnostic: Log what's being returned
    logger.info(
        "KRU: get_assessment_items - document_id=%s, items_count=%d, obec_coverage_present=%s, sample_item=%s",
        document_id,
        len(items),
        bool(obec_coverage),
        items[0] if items else "(empty)"
    )

    return {"items": items, "total": total, "page": page, "size": size, "obec_coverage": obec_coverage}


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
        type_confidence.setdefault(rtype, []).append(r.confidence_score or r.relationship_strength or 0.0)

    alignment_scores = {
        rtype: round(sum(scores) / len(scores), 3)
        for rtype, scores in type_confidence.items()
        if scores
    }

    # Resolve entity names for subject/object representation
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
                res_st = await db.execute(select(Student.id, Student.first_name, Student.last_name).where(Student.id.in_(list_ids)))
                for st_id, first_name, last_name in res_st.all():
                    entity_names[(etype, st_id)] = f"{first_name} {last_name}"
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
        "items": items,
        "sros": sros,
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

    # Find the most recent extraction run for this lesson plan (SQLite-compatible JSON query)
    run_res = await db.execute(
        select(ExtractionRun)
        .where(func.json_extract(ExtractionRun.settings, "$.lesson_plan_id") == str(lp.id))
        .order_by(ExtractionRun.created_at.desc())
    )
    latest_run = run_res.scalars().first()
    if not latest_run:
        raise HTTPException(status_code=404, detail="No previous extraction found for this lesson plan")

    # Resolve provider fresh (same logic as extract_kru)
    provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
        db, current_user.id
    )

    # Clear old extracted data
    await db.execute(delete(LearningObjective).where(LearningObjective.lesson_plan_id == lp.id))
    await db.execute(delete(AssessmentItem).where(AssessmentItem.lesson_plan_id == lp.id))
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

    # Create new extraction run with resolved provider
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

    res = await db.execute(
        select(LessonPlan).where(
            and_(LessonPlan.id == lp_uuid, LessonPlan.is_active == True)
        )
    )
    lp = res.scalar_one_or_none()
    if not lp:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    lp.is_active = False
    lp.updated_at = datetime.now(timezone.utc)
    await db.commit()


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
                "assessment_type": _enum_val(a.assessment_type),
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
        exam_text = extract_text_from_bytes(file.file.read(), file.filename or "")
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
