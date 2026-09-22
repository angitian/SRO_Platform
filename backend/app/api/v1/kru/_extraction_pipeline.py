# -*- coding: utf-8 -*-
"""Background extraction pipeline functions for KRU."""

import uuid
import asyncio
import hashlib
import logging
import os
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from sqlalchemy import select, and_, update, or_, cast, String, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.extraction_run import ExtractionRun, ExtractionStatus
from app.models.project import Project
from plugins.kru.models import (
    LessonPlan, AssessmentItem, LearningObjective,
    AssessmentType, LearningOutcomeLevel,
)
from app.services.llm.usage import record_llm_usage, estimate_cost_thb
from plugins.kru.document_processor import (
    extract_text_from_path, extract_text_from_bytes, format_extracted_document_text,
)
from plugins.kru.prompts import build_lesson_details_prompt
from app.services.spatial_graph import process_pdf_to_payload

from ._shared import (
    _resolve_extraction_run_config,
    _build_provider_config,
    _mark_extraction_failed,
    _enum_val,
)
from fastapi.concurrency import run_in_threadpool
from ._helpers import _parse_llm_json, _safe_enum, _sync_detect_sections
from ._extraction_helpers import _extract_duration_regex, _build_curriculum_alignment
from plugins.kru._lesson_plan_metadata import MetadataExtractor
from plugins.kru.obec_db import _normalize_grade

logger = logging.getLogger(__name__)


async def _extract_objectives_llm(
    provider,
    text: str,
    phase2_usages: List[Dict],
    is_retry: bool = False,
) -> List[Dict[str, Any]]:
    """Call LLM to extract learning objectives from text. Returns a list (possibly empty).

    When is_retry=True, appends an explicit instruction to not return an empty
    array if objectives exist in the text — used for the bounded auto-retry.
    """
    retry_note = ""
    if is_retry:
        retry_note = (
            "\n\nIMPORTANT: The previous extraction returned an empty list. "
            "If the document contains learning objectives (จุดประสงค์การเรียนรู้), "
            "you MUST extract them. Do NOT return an empty array [] if objectives exist."
        )
    obj_prompt = (
        "Analyze this lesson plan and return JSON array of learning objectives:\n"
        "Each item: objective_text (str), bloom_level (remember|understand|apply|analyze|evaluate|create), confidence_score (float 0-1)\n\n"
        f"Text:\n{text[:8000]}"
        f"{retry_note}"
    )
    raw = await asyncio.wait_for(provider.chat([
        {"role": "system", "content": "You are an expert Thai educational content analyst. Respond only with valid JSON."},
        {"role": "user", "content": obj_prompt},
    ]), timeout=45.0)
    phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
    data = _parse_llm_json(raw)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("objectives", "learning_objectives", "items", "data", "results"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


async def _extract_assessments_llm(
    provider,
    text: str,
    phase2_usages: List[Dict],
    is_retry: bool = False,
) -> List[Dict[str, Any]]:
    """Call LLM to extract assessment items from text. Returns a list (possibly empty).

    When is_retry=True, appends an explicit instruction to not return an empty
    array if assessments exist in the text — used for the bounded auto-retry.
    """
    retry_note = ""
    if is_retry:
        retry_note = (
            "\n\nIMPORTANT: The previous extraction returned an empty list. "
            "If the document contains assessment items (การวัดและประเมินผล), "
            "you MUST extract them. Do NOT return an empty array [] if assessments exist."
        )
    assess_prompt = (
        "Analyze this lesson plan and return JSON array of assessment items:\n"
        "Each item: assessment_name (str), assessment_type (formative|summative|diagnostic), "
        "tool_type (observation_rubric|assignment|observation|performance|multiple_choice|short_answer|essay|portfolio|project), max_score (float)\n\n"
        f"Text:\n{text[:12000]}"
        f"{retry_note}"
    )
    raw = await asyncio.wait_for(provider.chat([
        {"role": "system", "content": "You are an expert Thai educational assessment analyst. Respond only with valid JSON."},
        {"role": "user", "content": assess_prompt},
    ]), timeout=45.0)
    phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
    data = _parse_llm_json(raw)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("assessments", "assessment_items", "items", "data", "results"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


async def _retry_empty_extraction(
    provider,
    doc_text: str,
    phase2_usages: List[Dict],
    result: Any,
    extract_fn,
    label: str,
) -> List[Dict[str, Any]]:
    """Bounded auto-retry: if result is not a non-empty list, retry once with full doc_text.

    Returns the original result if it's already a non-empty list, otherwise
    the retry result (or original if retry fails).
    """
    if isinstance(result, list) and len(result) > 0:
        return result
    logger.warning(
        "KRU Phase 2: %s returned empty/invalid (type=%s), retrying once with full doc_text",
        label, type(result).__name__,
    )
    try:
        retry_result = await asyncio.wait_for(
            extract_fn(provider, doc_text, phase2_usages, is_retry=True),
            timeout=45.0,
        )
        if isinstance(retry_result, list) and len(retry_result) > 0:
            logger.info("KRU Phase 2: %s retry succeeded with %d items", label, len(retry_result))
            return retry_result
        logger.warning("KRU Phase 2: %s retry also returned empty", label)
        return retry_result if isinstance(retry_result, list) else []
    except Exception as e:
        logger.warning("KRU Phase 2: %s retry failed: %s", label, e)
        return []


def _build_obec_alignment(doc_text: str, lesson_plan: "LessonPlan") -> Optional[Dict[str, Any]]:
    """Deterministic OBEC alignment via regex MetadataExtractor + OBEC DB lookup.

    Zero LLM cost. Returns dict with strand_name, standard_codes, indicator_ids,
    curriculum_year — or None when no standard code / grade can be resolved.
    Used to restore wave-1 OBEC auto-alignment that was removed in P12.
    """
    try:
        result = MetadataExtractor().extract(doc_text)
        # Grade fallback: prefer regex grade_label, else normalize lesson_plan.grade_level
        if not result.grade_label and lesson_plan.grade_level is not None:
            result.grade_label = _normalize_grade(str(lesson_plan.grade_level))
        if not result.suggested_standard_codes or not result.grade_label:
            return None
        subject_th = result.subject_area or "ภาษาต่างประเทศ"
        align = _build_curriculum_alignment(result, subject_th)
        if not align:
            return None
        return {
            "strand_name": align.strand,
            "standard_codes": [align.standard_code] if align.standard_code else [],
            "indicator_ids": align.indicator_ids or [],
            "curriculum_year": align.curriculum_year,
        }
    except Exception as e:
        logger.warning("_build_obec_alignment failed: %s", e)
        return None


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

    # ── Safety Gate: Require batch_uuid before running soft-delete ──────────
    # If batch_uuid is None, skip deactivation to prevent accidental wide deletes
    if not batch_uuid:
        logger.warning(
            "_save_wave2_exam_items: batch_uuid is None for lesson_plan_id=%s "
            "— skipping soft-delete to prevent cross-batch data loss",
            lesson_plan_id,
        )
    else:
        # Soft-delete only exam-source items belonging to the same batch AND same document
        # to prevent cross-document deactivation on the same lesson_plan_id
        # Use both UUID formats (with/without hyphens) for SQLite compatibility
        doc_uuid = uuid.UUID(document_id)
        await db.execute(
            update(AssessmentItem)
            .where(and_(
                AssessmentItem.lesson_plan_id == lp_uuid,
                AssessmentItem.document_id.in_([str(doc_uuid), doc_uuid.hex]),
                AssessmentItem.source_type == "exam",
                AssessmentItem.extraction_batch_id == batch_uuid,
                AssessmentItem.is_active == True,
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
                if isinstance(resolved_choices, list):
                    choice_keys = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
                    resolved_choices = {choice_keys[i]: v for i, v in enumerate(resolved_choices) if i < len(choice_keys)} if resolved_choices else {}
                if not isinstance(resolved_choices, dict):
                    resolved_choices = {}

            associated_objs = item.get("associated_objects", [])
            if not isinstance(associated_objs, list):
                associated_objs = []

            q_no = item.get("question_no") or item.get("question_number")
            try:
                q_no_int = int(q_no) if q_no is not None else (idx + 1)
            except (ValueError, TypeError):
                q_no_int = idx + 1

            confidence_str = item.get("confidence", "MEDIUM")
            confidence_map = {"LOW": 0.3, "MEDIUM": 0.6, "HIGH": 0.9}
            ai_confidence = confidence_map.get(str(confidence_str).upper(), 0.6)

            # P13-followup: image provenance. If the item carries images (merged
            # from the deterministic parser in scan_assessment_wave2), promote
            # the first one to parent_image_url and mark has_parent_context so
            # the frontend can render it. All images remain available in
            # raw_extracted_json for the backfill path.
            item_images = item.get("images") or []
            if not isinstance(item_images, list):
                item_images = []
            parent_image_url = item_images[0] if item_images else None
            has_parent_context = bool(parent_image_url)
            parent_context_type = "image" if parent_image_url else None

            # Dedup guard: when batch_uuid is None, skip creating items that already exist by hash
            if not batch_uuid and q_body_hash:
                dup_res = await db.execute(
                    select(AssessmentItem.id).where(
                        and_(
                            AssessmentItem.lesson_plan_id == lp_uuid,
                            AssessmentItem.question_body_hash == q_body_hash,
                            AssessmentItem.is_active == True,
                        )
                    ).limit(1)
                )
                if dup_res.scalar_one_or_none():
                    logger.info("Skipping duplicate exam item (hash=%s)", q_body_hash[:12])
                    continue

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
                question_no=q_no_int,
                question_body=q_body,
                question_type_v2=item.get("question_type"),
                choices=resolved_choices,
                choices_reference=choices_ref,
                associated_objects=associated_objs,
                question_body_hash=q_body_hash,
                curriculum_standards=item.get("suggested_indicators", []),
                obec_indicators=item.get("suggested_indicators", []),
                obec_indicator_code=item.get("suggested_indicators", [None])[0] if item.get("suggested_indicators") else None,
                parser_pipeline_version="spatial-graph-v1.0.0",
                extraction_batch_id=batch_uuid,
                source_type="exam",
                ai_confidence_score=ai_confidence,
                raw_extracted_json=item,
                # P14: fallback items (reconciled from structured_json because
                # the LLM dropped them) have no correct_answer → flag for HITL.
                # Count-mismatch items also need teacher verification.
                review_status="needs_review" if (item.get("_reconciled_fallback") or item.get("_count_mismatch")) else "pending_review",
                bloom_level=item.get("bloom_level"),
                cognitive_demand=item.get("bloom_level"),
                difficulty_label=item.get("difficulty_level"),
                has_parent_context=has_parent_context,
                parent_context_type=parent_context_type,
                parent_image_url=parent_image_url,
            )
            db.add(ai)
            created += 1
        except Exception as e:
            logging.warning(f"Failed to create wave2 assessment item {idx}: {e}")
            continue

    await db.flush()

    try:
        doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
        doc = doc_res.scalar_one_or_none()
        if doc:
            doc.processing_status = "completed"
            current_meta = dict(doc.doc_metadata or {})
            current_meta.update({
                "is_exam": True,
                "total_items": len(exam_items),
                "linked_plan_id": str(lesson_plan_id),
            })
            if obec_coverage:
                current_meta["obec_coverage"] = obec_coverage
            if "exam_name" not in current_meta:
                current_meta["exam_name"] = doc.filename.rsplit(".", 1)[0] if doc.filename else doc.filename
            doc.doc_metadata = current_meta
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(doc, "doc_metadata")
    except Exception as e:
        logging.warning(f"Failed to update document status after wave2: {e}")

    await db.commit()
    return created

async def _kru_phase1_read_setup(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
) -> Optional[Dict[str, Any]]:
    """Phase 1: Load entities, extract text, resolve provider config."""
    from app.config.database import AsyncSessionLocal

    try:
        async with AsyncSessionLocal() as db:
            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()
            if not run:
                raise ValueError(f"ExtractionRun {run_id} not found")
            run.status = ExtractionStatus.RUNNING
            await db.commit()

            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            document = doc_res.scalar_one_or_none()
            if not document:
                raise ValueError(f"Document {document_id} not found")

            lp_uuid = uuid.UUID(lesson_plan_id)
            lp_res = await db.execute(
                select(LessonPlan).where(
                    or_(
                        LessonPlan.id == lp_uuid,
                        cast(LessonPlan.id, String).in_([str(lp_uuid), lp_uuid.hex]),
                    )
                )
            )
            lesson_plan = lp_res.scalar_one_or_none()
            if not lesson_plan:
                raise ValueError(f"LessonPlan {lesson_plan_id} not found")

            document.processing_status = "processing"
            lesson_plan.processing_status = "processing"
            await db.commit()

            provider_name, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
                db, lesson_plan.teacher_id
            )
            provider_config = _build_provider_config(
                _enum_val(provider_name), model, api_key_encrypted, base_url
            )

            doc_text = ""
            docx_sections = None  # Decision B1 (temporary, until P2 column exists)
            if document.file_path and os.path.exists(document.file_path):
                suffix = Path(document.file_path).suffix.lower()
                if suffix == ".pdf":
                    try:
                        from app.services.spatial_graph import process_pdf_to_payload
                        payload_to_llm, _ = await asyncio.to_thread(
                            process_pdf_to_payload, document.file_path, mode="lesson_plan"
                        )
                        spatial_graph_prompt_ready = payload_to_llm.get("prompt_ready_text")
                        if spatial_graph_prompt_ready:
                            doc_text = spatial_graph_prompt_ready
                    except Exception as e:
                        logger.warning("Spatial Graph background parsing failed, fallback to standard: %s", e)
                elif suffix == ".docx":
                    # DOCX: deterministic mammoth parser → keeps tables/images and
                    # produces structured sections (Decision B1).
                    # Use the Pillow-optimizing image handler so images are
                    # written to uploads/images/ and sections store paths
                    # instead of multi-MB base64 blobs (P9: this was the root
                    # cause of lesson_plans.sections bloat — P8 only fixed
                    # scan-metadata/wave2 but missed this background pipeline).
                    try:
                        from plugins.kru.docx_payload import docx_to_payload
                        from plugins.kru.image_assets import (
                            build_optimized_image_handler,
                            save_document_assets,
                        )
                        image_handler = build_optimized_image_handler(
                            asset_dir=os.path.join("uploads", "images"),
                            document_id=str(document.id),
                        )
                        payload_to_llm, _ = await asyncio.to_thread(
                            docx_to_payload, document.file_path, "lesson_plan", image_handler
                        )
                        docx_prompt_ready = payload_to_llm.get("prompt_ready_text")
                        if docx_prompt_ready:
                            doc_text = docx_prompt_ready
                        docx_sections = payload_to_llm.get("sections")
                    except Exception as e:
                        logger.warning("DOCX structured parsing failed, fallback to standard: %s", e)
                if not doc_text:
                    doc_text = await asyncio.to_thread(extract_text_from_path, document.file_path)
            if not doc_text and document.file_content:
                doc_text = await asyncio.to_thread(extract_text_from_bytes, document.file_content, document.filename)

            if not doc_text:
                raise ValueError("Could not extract text from document")

            # Decision B1: persist structured sections on lesson_plans.sections
            # (column added in P2 migration) for section-level HITL editing.
            if docx_sections:
                try:
                    lesson_plan.sections = docx_sections
                    await db.commit()
                except Exception as e:
                    logger.warning("Failed to persist docx sections on lesson_plan: %s", e)

            # P9: persist extracted image assets (non-fatal). Without this,
            # the optimized image files on disk have no DocumentAsset rows and
            # the training-dataset export cannot reference them.
            if docx_sections and document.id:
                try:
                    save_document_assets(
                        db_session=db,
                        document_id=str(document.id),
                        payload=payload_to_llm,
                        source_type="lesson_plan",
                        uploads_root="uploads",
                    )
                    await db.commit()
                except Exception as e:
                    logger.warning("Failed to persist document assets for lesson_plan: %s", e)

            run_settings = run.settings or {}
            return {
                "doc_text": doc_text,
                "provider_name": _enum_val(provider_name),
                "provider_config": provider_config,
                "model": run.model or "unknown",
                "lesson_plan": lesson_plan,
                "docx_sections": docx_sections,
                "pre_scanned_objectives": run_settings.get("pre_scanned_objectives") or [],
                "pre_scanned_assessments": run_settings.get("pre_scanned_assessments") or [],
                "pre_scanned_teaching_methods": run_settings.get("pre_scanned_teaching_methods") or [],
                "pre_scanned_activities": run_settings.get("pre_scanned_activities") or [],
                "pre_scanned_resources_needed": run_settings.get("pre_scanned_resources_needed") or [],
                "pre_scanned_duration_minutes": run_settings.get("pre_scanned_duration_minutes"),
            }
    except Exception as exc:
        logger.error("KRU background Phase 1 (read/setup) failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))
        return None


async def _kru_phase2_llm_call(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
    phase1: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Phase 2: Call LLM API or reuse pre-scanned data."""
    from app.services.llm.factory import get_provider

    doc_text = phase1["doc_text"]
    provider_name = phase1["provider_name"]
    provider_config = phase1["provider_config"]
    lesson_plan = phase1["lesson_plan"]

    llm_meta = None
    llm_objs = None
    llm_assess = None
    llm_details = None
    provider = None
    phase2_usages: List[Dict] = []

    try:
        has_pre_scanned_objs = bool(phase1["pre_scanned_objectives"])
        has_pre_scanned_assess = bool(phase1["pre_scanned_assessments"])
        has_pre_scanned_methods = bool(phase1["pre_scanned_teaching_methods"])
        has_pre_scanned_activities = bool(phase1["pre_scanned_activities"])
        has_pre_scanned_resources = bool(phase1["pre_scanned_resources_needed"])
        has_pre_scanned_details = (
            has_pre_scanned_methods or has_pre_scanned_activities or has_pre_scanned_resources
        )
        # Single-wave fill-only: any pre-scanned value makes us reuse wave1 as the
        # authoritative result and only call the LLM to fill genuinely missing parts.
        has_pre_scanned = (
            has_pre_scanned_objs
            or has_pre_scanned_assess
            or has_pre_scanned_details
        )

        if has_pre_scanned:
            logger.info(
                "KRU: reusing pre-scanned data (objs=%s assess=%s details=%s) — fill-only LLM for missing parts",
                has_pre_scanned_objs, has_pre_scanned_assess, has_pre_scanned_details,
            )
            llm_meta = {
                "subject_area": lesson_plan.subject_area,
                # grade_label is a Thai grade like "ป.4"; obec_strand_name is a strand
                # name and must NOT be reused as grade_label (was a bug).
                "grade_label": None,
                "academic_level": lesson_plan.academic_level,
                "lesson_title": lesson_plan.title,
                "unit_title": lesson_plan.unit_title,
                "unit_number": lesson_plan.unit_number,
                "lesson_number": lesson_plan.lesson_number,
                "confidence_score": 0.95
            }
            if has_pre_scanned_objs:
                llm_objs = [
                    {
                        "objective_text": dict(obj).get("objective_text") or dict(obj).get("description") or "",
                        "bloom_level": dict(obj).get("bloom_level") or "understand",
                        "confidence_score": dict(obj).get("confidence_score") or 0.90
                    }
                    for obj in phase1["pre_scanned_objectives"]
                ]
            if has_pre_scanned_assess:
                llm_assess = [
                    {
                        "assessment_name": dict(ass).get("assessment_name") or dict(ass).get("title") or "",
                        "assessment_type": dict(ass).get("assessment_type") or "formative",
                        "tool_type": dict(ass).get("tool_type") or "assignment",
                        "max_score": dict(ass).get("max_score") or 10.0
                    }
                    for ass in phase1["pre_scanned_assessments"]
                ]
            if has_pre_scanned_details:
                llm_details = {
                    "teaching_methods": phase1["pre_scanned_teaching_methods"],
                    "teaching_materials": phase1["pre_scanned_activities"],
                    "resources_needed": phase1["pre_scanned_resources_needed"],
                    "duration_minutes": phase1["pre_scanned_duration_minutes"] or 60
                }

            # Fill-only: call LLM only for parts that have NO pre-scanned value.
            # Wave1 values are authoritative and must never be overwritten by an
            # empty/fresh LLM result (see Phase 3 fill-only persistence).
            need_llm_for_objs = not has_pre_scanned_objs
            need_llm_for_assess = not has_pre_scanned_assess
            need_llm_for_details = not has_pre_scanned_details

            if need_llm_for_objs or need_llm_for_assess or need_llm_for_details:
                provider = get_provider(provider_name, provider_config)
                detected = await run_in_threadpool(_sync_detect_sections, doc_text)
                objectives_section = detected.get("objectives_section") or doc_text[:8000]
                assessment_section = detected.get("assessment_section") or doc_text[-12000:]

                async def refine_metadata():
                    llm_prompt = (
                        "Analyze the following lesson plan document text and return a STRICT JSON object only. "
                        "No extra text, no markdown fences.\n\n"
                        "Fields:\n"
                        "- subject_area (str|null): mathematics|science|language_arts|social_studies|physical_education|arts|music|technology|foreign_language\n"
                        "- grade_label (str|null): e.g. ป.4, ม.1\n"
                        "- grade_level (int|null): 1-12\n"
                        "- academic_level (str|null): kindergarten|primary|lower_secondary|upper_secondary\n"
                        "- academic_year (str|null): e.g. 2567\n"
                        "- semester (str|null): 1 or 2\n"
                        "- unit_number (int|null)\n"
                        "- lesson_number (int|null)\n"
                        "- unit_title (str|null)\n"
                        "- lesson_title (str|null)\n"
                        "- confidence_score (float 0-1)\n\n"
                        f"Text:\n{doc_text[:3000]}"
                    )
                    raw = await asyncio.wait_for(provider.chat([
                        {"role": "system", "content": "You are an expert Thai educational document analyzer. Respond only with valid JSON."},
                        {"role": "user", "content": llm_prompt},
                    ]), timeout=45.0)
                    phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
                    return _parse_llm_json(raw)

                async def extract_objectives():
                    return await _extract_objectives_llm(provider, objectives_section, phase2_usages)

                async def extract_assessments():
                    return await _extract_assessments_llm(provider, assessment_section, phase2_usages)

                async def extract_lesson_details():
                    details_prompt = build_lesson_details_prompt(doc_text[:15000])
                    raw = await asyncio.wait_for(provider.chat([
                        {"role": "system", "content": "You are an expert Thai educational lesson plan analyst. Respond only with valid JSON."},
                        {"role": "user", "content": details_prompt},
                    ]), timeout=45.0)
                    phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
                    return _parse_llm_json(raw)

                # Build gather list dynamically based on what's missing
                gather_tasks = []
                gather_names = []
                if need_llm_for_objs:
                    gather_tasks.append(extract_objectives())
                    gather_names.append("extract_objectives")
                if need_llm_for_assess:
                    gather_tasks.append(extract_assessments())
                    gather_names.append("extract_assessments")
                if need_llm_for_details:
                    gather_tasks.append(extract_lesson_details())
                    gather_names.append("extract_lesson_details")

                try:
                    gather_results = await asyncio.wait_for(
                        asyncio.gather(*gather_tasks, return_exceptions=True),
                        timeout=55.0
                    )
                    for _name, _result in zip(gather_names, gather_results):
                        if isinstance(_result, Exception):
                            logger.warning("KRU Phase 2: %s failed: %s", _name, _result)
                    # Assign results back
                    _idx = 0
                    if need_llm_for_objs:
                        r = gather_results[_idx]
                        if isinstance(r, list) and not isinstance(r, Exception):
                            llm_objs = r
                        _idx += 1
                    if need_llm_for_assess:
                        r = gather_results[_idx]
                        if isinstance(r, list) and not isinstance(r, Exception):
                            llm_assess = r
                        _idx += 1
                    if need_llm_for_details:
                        r = gather_results[_idx]
                        if isinstance(r, dict) and not isinstance(r, Exception):
                            llm_details = r
                        _idx += 1
                except asyncio.TimeoutError:
                    logger.error("KRU background Phase 2 partial LLM calls timed out after 55 seconds")
                    raise TimeoutError("LLM extraction timed out. Please check backend LLM service or connection.")

                # Bounded auto-retry: if LLM returned empty/None for objectives
                # or assessments, retry once with full doc_text + explicit
                # instruction not to return [] if content exists (P12c).
                if need_llm_for_objs:
                    llm_objs = await _retry_empty_extraction(
                        provider, doc_text, phase2_usages, llm_objs,
                        _extract_objectives_llm, "extract_objectives",
                    )
                if need_llm_for_assess:
                    llm_assess = await _retry_empty_extraction(
                        provider, doc_text, phase2_usages, llm_assess,
                        _extract_assessments_llm, "extract_assessments",
                    )
        else:
            provider = get_provider(provider_name, provider_config)

            detected = await run_in_threadpool(_sync_detect_sections, doc_text)
            objectives_section = detected.get("objectives_section") or doc_text[:8000]
            assessment_section = detected.get("assessment_section") or doc_text[-12000:]

            async def refine_metadata():
                llm_prompt = (
                    "Analyze the following lesson plan document text and return a STRICT JSON object only. "
                    "No extra text, no markdown fences.\n\n"
                    "Fields:\n"
                    "- subject_area (str|null): mathematics|science|language_arts|social_studies|physical_education|arts|music|technology|foreign_language\n"
                    "- grade_label (str|null): e.g. ป.4, ม.1\n"
                    "- grade_level (int|null): 1-12\n"
                    "- academic_level (str|null): kindergarten|primary|lower_secondary|upper_secondary\n"
                    "- academic_year (str|null): e.g. 2567\n"
                    "- semester (str|null): 1 or 2\n"
                    "- unit_number (int|null)\n"
                    "- lesson_number (int|null)\n"
                    "- unit_title (str|null)\n"
                    "- lesson_title (str|null)\n"
                    "- confidence_score (float 0-1)\n\n"
                    f"Text:\n{doc_text[:3000]}"
                )
                raw = await asyncio.wait_for(provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational document analyzer. Respond only with valid JSON."},
                    {"role": "user", "content": llm_prompt},
                ]), timeout=45.0)
                phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
                return _parse_llm_json(raw)

            async def extract_objectives():
                return await _extract_objectives_llm(provider, objectives_section, phase2_usages)

            async def extract_assessments():
                return await _extract_assessments_llm(provider, assessment_section, phase2_usages)

            async def extract_lesson_details():
                details_prompt = build_lesson_details_prompt(doc_text[:15000])
                raw = await asyncio.wait_for(provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational lesson plan analyst. Respond only with valid JSON."},
                    {"role": "user", "content": details_prompt},
                ]), timeout=45.0)
                phase2_usages.append(getattr(provider, 'last_usage_metadata', {}))
                return _parse_llm_json(raw)

            try:
                llm_meta, llm_objs, llm_assess, llm_details = await asyncio.wait_for(
                    asyncio.gather(
                        refine_metadata(),
                        extract_objectives(),
                        extract_assessments(),
                        extract_lesson_details(),
                        return_exceptions=True,
                    ),
                    timeout=55.0
                )
            except asyncio.TimeoutError:
                logger.error("KRU background Phase 2 parallel LLM calls timed out after 55 seconds")
                raise TimeoutError("LLM extraction timed out. Please check backend LLM service or connection.")

            # Log individual LLM call failures (return_exceptions=True swallows them)
            _call_names = ["refine_metadata", "extract_objectives", "extract_assessments", "extract_lesson_details"]
            for _name, _result in zip(_call_names, [llm_meta, llm_objs, llm_assess, llm_details]):
                if isinstance(_result, Exception):
                    logger.warning("KRU Phase 2: %s failed: %s", _name, _result)

            # Bounded auto-retry: if LLM returned empty/None for objectives
            # or assessments, retry once with full doc_text + explicit
            # instruction not to return [] if content exists (P12c).
            llm_objs = await _retry_empty_extraction(
                provider, doc_text, phase2_usages, llm_objs,
                _extract_objectives_llm, "extract_objectives",
            )
            llm_assess = await _retry_empty_extraction(
                provider, doc_text, phase2_usages, llm_assess,
                _extract_assessments_llm, "extract_assessments",
            )

    except Exception as exc:
        logger.error("KRU background Phase 2 (LLM call) failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))
        return None

    total_prompt_tokens = 0
    total_completion_tokens = 0
    for u in phase2_usages:
        total_prompt_tokens += u.get("promptTokenCount", 0) or 0
        total_completion_tokens += u.get("candidatesTokenCount", 0) or 0

    # Deterministic OBEC auto-align (regex + OBEC DB, zero LLM cost).
    # Restores wave-1 OBEC binding that was removed in P12.
    obec_alignment = await asyncio.to_thread(_build_obec_alignment, doc_text, lesson_plan)

    return {
        "llm_meta": llm_meta,
        "llm_objs": llm_objs,
        "llm_assess": llm_assess,
        "llm_details": llm_details,
        "provider": provider,
        "total_prompt_tokens": total_prompt_tokens,
        "total_completion_tokens": total_completion_tokens,
        "obec_alignment": obec_alignment,
    }


async def _kru_phase2_5_markdown(
    provider,
    provider_name: str,
    provider_config: Dict[str, Any],
    doc_text: str,
):
    """Phase 2.5: LLM markdown formatting. Returns (markdown_text, prompt_tokens, completion_tokens)."""
    from app.services.llm.factory import get_provider

    try:
        if not provider:
            provider = get_provider(provider_name, provider_config)

        markdown_prompt = (
            "คุณคือผู้ช่วยจัดรูปแบบเอกสารทางการศึกษาไทย หน้าที่ของคุณคือนำข้อความดิบทั้งหมดที่สกัดจากแผนการสอนมาจัดระเบียบโครงสร้างใหม่\n"
            "โดยใช้มาร์กดาวน์ (Markdown) ดังนี้:\n"
            "1. ใช้ ## สำหรับหัวข้อหลัก เช่น ## จุดประสงค์การเรียนรู้, ## สาระการเรียนรู้, ## กิจกรรมการเรียนรู้, ## สื่อการเรียนรู้, "
            "## การวัดและประเมินผลการเรียนรู้, ## บันทึกผลการจัดการเรียนรู้, ## ปัญหาอุปสรรค, ## แนวทางแก้ไข\n"
            "2. หากพบข้อมูลที่เป็นตาราง (เช่น แบบสังเกตทักษะการพูด, แบบบันทึกการประเมินคุณภาพชิ้นงาน, เกณฑ์การให้คะแนน, รูบริค) "
            "ห้ามพ่นเป็นข้อความแบนราบ แต่ให้จัดเป็น Markdown Table โดยใช้เครื่องหมาย | คั่นคอลัมน์ พร้อมแถวหัวตารางและแถวคั่น (---)\n"
            "3. ลบเลขหน้า PDF ที่เป็นตัวเลขเดี่ยวๆ ออก\n"
            "4. คงรักษาเนื้อหาทั้งหมด ไม่ตัดทอนข้อมูล เพียงจัดรูปแบบใหม่ให้อ่านง่าย\n"
            "5. สำคัญมาก: ตอบกลับเป็นมาร์กดาวน์เท่านั้น ห้ามตอบเป็น JSON ห้ามห่อด้วย code block ห้ามมี ```markdown ที่จุดเริ่มต้น\n"
            "6. ห้ามสร้างโครงสร้าง JSON object หรือ JSON array แต่ให้พ่นเนื้อหามาร์กดาวน์ออกมาโดยตรง\n\n"
            f"ข้อความดิบ:\n{doc_text}"
        )

        raw_md = await asyncio.wait_for(provider.chat([
            {"role": "system", "content": "You are a document formatter. You MUST output raw Markdown text directly. NEVER output JSON. NEVER wrap in code fences. Start with ## immediately."},
            {"role": "user", "content": markdown_prompt},
        ]), timeout=60.0)

        markdown_text = None
        if raw_md:
            md = raw_md.strip()
            if md.startswith("```"):
                md = re.sub(r'^```(?:markdown)?\s*\n?', '', md)
                md = re.sub(r'\n?```\s*$', '', md)
            if md.startswith("{") or md.startswith("["):
                logger.warning("KRU Phase 2.5: LLM returned JSON instead of Markdown, falling back to regex cleaner")
                markdown_text = None
            else:
                markdown_text = md.strip()

        usage = getattr(provider, 'last_usage_metadata', {})
        prompt_tokens = usage.get("promptTokenCount", 0) or 0
        completion_tokens = usage.get("candidatesTokenCount", 0) or 0

        logger.info("KRU Phase 2.5 markdown formatting done – prompt_tok=%d completion_tok=%d", prompt_tokens, completion_tokens)
        return markdown_text, prompt_tokens, completion_tokens
    except Exception as exc:
        logger.warning("KRU Phase 2.5 markdown formatting failed, falling back to regex cleaner: %s", exc)
        return None, 0, 0


async def _kru_phase3_persist(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
    llm_meta,
    llm_objs,
    llm_assess,
    llm_details,
    markdown_text: Optional[str],
    doc_text: str,
    total_prompt_tokens: int,
    total_completion_tokens: int,
    cost_thb: float,
    obec_alignment: Optional[Dict[str, Any]] = None,
    provider_name: Optional[str] = None,
    model: Optional[str] = None,
) -> None:
    """Phase 3: Persist LLM results to database."""
    from app.config.database import AsyncSessionLocal

    try:
        async with AsyncSessionLocal() as db:
            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()

            lp_uuid = uuid.UUID(lesson_plan_id)
            lp_res = await db.execute(
                select(LessonPlan).where(
                    or_(
                        LessonPlan.id == lp_uuid,
                        cast(LessonPlan.id, String).in_([str(lp_uuid), lp_uuid.hex]),
                    )
                )
            )
            lesson_plan = lp_res.scalar_one_or_none()
            if not lesson_plan:
                raise ValueError("LessonPlan not found in Phase 3")

            # Fetch the source document early so we can guard the lesson title
            # against fallbacks (filename / placeholder) below.
            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            document = doc_res.scalar_one_or_none()
            document_filename = document.filename if document else None

            # Persist a consolidated LLM usage log row for the full lesson-plan
            # extraction (objectives + assessments + details + markdown phases).
            # The per-phase usage metadata is accumulated by the caller; here we
            # record one summary row tagged as `lesson_plan_extraction` so the
            # admin dashboard sees all LLM work, not just exam-structure calls.
            try:
                owner_id = None
                if document is not None:
                    proj_res = await db.execute(
                        select(Project).where(Project.id == document.project_id)
                    )
                    proj = proj_res.scalar_one_or_none()
                    if proj is not None:
                        owner_id = proj.owner_id
                await record_llm_usage(
                    db,
                    user_id=owner_id,
                    task_type="lesson_plan_extraction",
                    provider=provider_name or "unknown",
                    model=model or "unknown",
                    prompt_tokens=total_prompt_tokens,
                    output_tokens=total_completion_tokens,
                    total_tokens=total_prompt_tokens + total_completion_tokens,
                    success=True,
                )
            except Exception as exc:
                logger.warning("KRU Phase 3: consolidated usage log failed (non-fatal): %s", exc)

            if isinstance(llm_meta, dict) and not isinstance(llm_meta, Exception):
                lesson_plan.subject_area = llm_meta.get("subject_area") or lesson_plan.subject_area
                lesson_plan.academic_level = llm_meta.get("academic_level") or lesson_plan.academic_level
                lesson_plan.unit_title = llm_meta.get("unit_title") or lesson_plan.unit_title
                lesson_plan.unit_number = llm_meta.get("unit_number") or lesson_plan.unit_number
                lesson_plan.lesson_number = llm_meta.get("lesson_number") or lesson_plan.lesson_number
                # Title guard: only let the LLM overwrite the title when the
                # current title is still a fallback (the original filename or a
                # known generated placeholder). A teacher-supplied title always
                # wins — this preserves wave1/user input (single-wave design).
                current_title = (lesson_plan.title or "").strip()
                inferred_title = (llm_meta.get("lesson_title") or "").strip()
                fallback_placeholders = {"extracted lesson plan", "untitled lesson plan"}
                is_fallback_title = (
                    not current_title
                    or (document_filename and current_title == document_filename.strip())
                    or current_title.lower() in fallback_placeholders
                )
                if inferred_title and is_fallback_title:
                    lesson_plan.title = inferred_title

            # OBEC auto-align (fill-only): persist deterministic alignment from
            # regex MetadataExtractor + OBEC DB lookup. Never overwrite values
            # the teacher has already set (single-wave fill-only design, P12b).
            # Independent of llm_meta — runs even when LLM metadata call failed.
            if obec_alignment:
                if not lesson_plan.obec_strand_name and obec_alignment.get("strand_name"):
                    lesson_plan.obec_strand_name = obec_alignment["strand_name"]
                if not lesson_plan.obec_standard_codes and obec_alignment.get("standard_codes"):
                    lesson_plan.obec_standard_codes = obec_alignment["standard_codes"]
                if not lesson_plan.obec_indicator_ids and obec_alignment.get("indicator_ids"):
                    lesson_plan.obec_indicator_ids = obec_alignment["indicator_ids"]
                if not lesson_plan.obec_curriculum_year and obec_alignment.get("curriculum_year"):
                    lesson_plan.obec_curriculum_year = obec_alignment["curriculum_year"]

            created_objectives = []
            if isinstance(llm_objs, list) and not isinstance(llm_objs, Exception) and len(llm_objs) > 0:
                # Delete pre-scanned objectives only when we have new ones to replace them
                await db.execute(
                    delete(LearningObjective).where(
                        LearningObjective.lesson_plan_id == lesson_plan.id
                    )
                )
                for idx, obj in enumerate(llm_objs):
                    try:
                        obj_text = obj.get("objective_text", "")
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
                        created_objectives.append(lo)
                    except Exception as e:
                        logger.warning("KRU: skipping objective %d: %s", idx, e)

            if created_objectives:
                lesson_plan.learning_objectives_text = "\n".join(
                    [f"{i+1}. {o.description or o.title}" for i, o in enumerate(created_objectives)]
                )

            created_assessments = []
            if isinstance(llm_assess, list) and not isinstance(llm_assess, Exception):
                for idx, ass in enumerate(llm_assess):
                    try:
                        ai = AssessmentItem(
                            lesson_plan_id=lesson_plan.id,
                            teacher_id=lesson_plan.teacher_id,
                            title=ass.get("assessment_name", f"การประเมินที่ {idx+1}"),
                            description=ass.get("assessment_name"),
                            assessment_type=_safe_enum(AssessmentType, ass.get("assessment_type"), "formative"),
                            question_text=ass.get("assessment_name"),
                            correct_answer=None,
                            max_points=float(ass.get("max_score", 10.0)),
                            position_in_lesson=idx + 1,
                            source_type="lesson_plan",
                        )
                        db.add(ai)
                        created_assessments.append(ai)
                    except Exception as e:
                        logger.warning("KRU: skipping assessment %d: %s", idx, e)

            if created_objectives:
                await db.flush()
            if created_assessments:
                await db.flush()

            if isinstance(llm_details, dict) and not isinstance(llm_details, Exception):
                teaching_methods = llm_details.get("teaching_methods") or []
                teaching_materials = llm_details.get("teaching_materials") or []
                resources_needed = llm_details.get("resources_needed") or []

                # Fill-only: never overwrite wave1 values with empty arrays.
                # Only assign when the LLM/fill pass produced a non-empty
                # replacement; otherwise keep the existing (wave1) value.
                if teaching_methods:
                    lesson_plan.teaching_methods = teaching_methods
                if teaching_materials:
                    lesson_plan.teaching_materials = teaching_materials
                if resources_needed:
                    lesson_plan.resources_needed = resources_needed
                if llm_details.get("homework_assignment"):
                    lesson_plan.homework_assignment = llm_details.get("homework_assignment")
                if llm_details.get("duration_minutes"):
                    lesson_plan.duration_minutes = int(llm_details.get("duration_minutes"))

                logger.info("KRU Phase 3: Saving lesson details - teaching_methods=%d items, teaching_materials=%d items, resources_needed=%d items",
                           len(teaching_methods), len(teaching_materials), len(resources_needed))

            regex_duration = _extract_duration_regex(doc_text)
            if regex_duration is not None:
                lesson_plan.duration_minutes = regex_duration

            # `document` was fetched earlier (for the title guard). Update its
            # processing status / extracted text / token usage here.
            if document:
                document.processing_status = "completed"
                if markdown_text and markdown_text.strip():
                    document.extracted_text = markdown_text.strip()
                else:
                    document.extracted_text = format_extracted_document_text(doc_text)
                document.token_in = total_prompt_tokens
                document.token_out = total_completion_tokens
                document.cost_thb = round(cost_thb, 4)

            # Single-wave: wave1 details (methods/materials/resources) count as
            # extracted content too. A plan with details but no objs/assess is
            # partial (not failed) — the teacher can fill the rest in HITL.
            has_wave1_details = bool(
                lesson_plan.teaching_methods
                or lesson_plan.teaching_materials
                or lesson_plan.resources_needed
            )

            if len(created_objectives) > 0 and len(created_assessments) > 0:
                lesson_plan.processing_status = "completed"
                lesson_plan.sro_extracted_at = datetime.now(timezone.utc)
                lesson_plan.extraction_confidence = 0.80
                if run:
                    run.status = ExtractionStatus.COMPLETED
                    run.completed_at = datetime.now(timezone.utc)
                    run.sros_extracted = len(created_objectives) + len(created_assessments)
            elif len(created_objectives) == 0 and len(created_assessments) == 0 and not has_wave1_details:
                lesson_plan.processing_status = "failed"
                if run:
                    run.status = ExtractionStatus.FAILED
                    run.error_message = "ไม่พบวัตถุประสงค์การเรียนรู้หรือรายการประเมินในการสกัด"
            else:
                # Partial success — some parts missing but we have at least
                # objectives, assessments, or wave1 details.
                missing = []
                if len(created_objectives) == 0:
                    missing.append("วัตถุประสงค์การเรียนรู้")
                if len(created_assessments) == 0:
                    missing.append("รายการประเมิน")
                lesson_plan.processing_status = "completed"
                lesson_plan.sro_extracted_at = datetime.now(timezone.utc)
                lesson_plan.extraction_confidence = 0.60
                if run:
                    run.status = ExtractionStatus.COMPLETED
                    run.completed_at = datetime.now(timezone.utc)
                    run.sros_extracted = len(created_objectives) + len(created_assessments)
                    run.error_message = f"สกัดได้ไม่ครบ: ขาด {', '.join(missing)}"
                logger.warning("KRU Phase 3: partial extraction – objs=%d assessments=%d missing=%s",
                               len(created_objectives), len(created_assessments), missing)

            await db.commit()
            logger.info("KRU extraction completed – lesson_plan=%s objs=%d assessments=%d", lesson_plan_id, len(created_objectives), len(created_assessments))
    except Exception as exc:
        logger.error("KRU background Phase 3 (persist) failed: %s", exc, exc_info=True)
        await _mark_extraction_failed(run_id, lesson_plan_id, document_id, str(exc))


async def _run_kru_background(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
) -> None:
    """Background task – executes the full KRU extraction pipeline."""
    phase1 = await _kru_phase1_read_setup(run_id, lesson_plan_id, document_id)
    if not phase1:
        return

    phase2 = await _kru_phase2_llm_call(run_id, lesson_plan_id, document_id, phase1)
    if not phase2:
        return

    markdown_text, md_prompt_tok, md_completion_tok = await _kru_phase2_5_markdown(
        phase2.get("provider"), phase1["provider_name"], phase1["provider_config"], phase1["doc_text"]
    )

    total_prompt_tokens = phase2["total_prompt_tokens"] + md_prompt_tok
    total_completion_tokens = phase2["total_completion_tokens"] + md_completion_tok
    cost_thb = estimate_cost_thb(total_prompt_tokens, total_completion_tokens)

    await _kru_phase3_persist(
        run_id, lesson_plan_id, document_id,
        phase2["llm_meta"], phase2["llm_objs"], phase2["llm_assess"], phase2["llm_details"],
        markdown_text, phase1["doc_text"],
        total_prompt_tokens, total_completion_tokens, cost_thb,
        obec_alignment=phase2.get("obec_alignment"),
        provider_name=phase1["provider_name"],
        model=phase1.get("model"),
    )
