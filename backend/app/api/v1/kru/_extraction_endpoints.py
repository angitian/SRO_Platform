# -*- coding: utf-8 -*-
"""Scan and analysis endpoints for KRU extraction."""

import logging
import uuid
import tempfile
import os
import asyncio
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from plugins.kru.models import (
    AssessmentItem, ExamBatch, LLMUsageLog, TaxonomyCache,
)
from app.services.llm.usage import (
    record_llm_usage, LLMCallTimer, estimate_cost_usd, estimate_cost_thb, _extract_tokens,
)
from plugins.kru._lesson_plan_metadata import MetadataExtractor
from app.services.spatial_graph import (
    process_pdf_to_payload, build_exam_structure_user_prompt, EXAM_STRUCTURE_SYSTEM_PROMPT,
)
from plugins.kru.document_processor import (
    extract_text_from_path, KRUDocumentProcessor,
)
from plugins.kru.docx_payload import docx_to_payload as _docx_to_payload, DOCX_PARSER_VERSION
from plugins.kru.image_assets import (
    build_optimized_image_handler,
    probe_docx_media,
    save_document_assets,
)
from plugins.kru.llm_verifier import verify_exam_with_gate, verify_lesson_plan_with_gate
from plugins.kru.prompts import build_lesson_details_prompt
from plugins.kru.schemas import (
    ScannedObjective,
    ScannedAssessment,
    ScanMetadataResponse,
    AssessmentScanResponse,
    AttachImageRequest,
    AnalyzeTaxonomyRequest,
    AnalyzeTaxonomyResponse,
    TaxonomyResultItem,
)

from ._shared import (
    _resolve_extraction_run_config,
    _build_provider_config,
    _enum_val,
    validate_upload_file,
)
from ._helpers import _parse_llm_json, _sync_detect_sections
from ._extraction_helpers import (
    _count_exam_questions,
    _extract_exam_title,
    _detect_is_exam,
    _build_curriculum_alignment,
    _extract_duration_regex,
    _extract_declared_total_items,
    _extract_total_score,
    _build_exam_items,
    _merge_exam_item_images,
    _reconcile_exam_items_with_structured,
    _parse_indicator_ids,
    _map_indicators_to_items,
    _build_obec_coverage,
)
from ._extraction_pipeline import _save_wave2_exam_items

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/scan-metadata", response_model=ScanMetadataResponse)
async def scan_metadata(
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> ScanMetadataResponse:
    """Full lesson plan analysis: metadata + curriculum_alignment + objectives + assessments.

    When ``project_id`` is provided, the uploaded file is also persisted as a
    ``documents`` row (via ``DocumentService.upload_document``) so the raw
    source is retained for future fine-tuning dataset assembly. Without
    ``project_id`` the legacy tempfile-only behaviour is preserved.
    """
    logger.info("KRU: scan_metadata called filename=%s project_id=%s", file.filename, project_id)
    content = await validate_upload_file(file)

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    # Persist raw document for fine-tuning dataset (opt-in via project_id)
    document_id: Optional[str] = None
    doc_metadata_extra: Dict[str, Any] = {}
    if project_id:
        try:
            from app.services.document_service import DocumentService
            # DocumentService.upload_document expects an UploadFile-like object
            # with .read(), .filename, .content_type, .size; build a minimal stand-in.
            class _Reupload:
                def __init__(self, fname, ctype, data):
                    self.filename = fname
                    self.content_type = ctype
                    self.size = len(data)
                    self._data = data
                    self._read = False
                async def read(self):
                    if self._read:
                        return b""
                    self._read = True
                    return self._data
            doc_service = DocumentService(db)
            doc_record = await doc_service.upload_document(
                file=_Reupload(file.filename, file.content_type, content),
                project_id=project_id,
                user_id=str(current_user.id),
                force_new=True,
            )
            document_id = doc_record.get("id")
            # Tag the document as a lesson_plan source
            from app.models.document import Document
            doc_row = (await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )).scalar_one_or_none()
            if doc_row:
                doc_row.source_type = "lesson_plan"
                # Probe DOCX media size for oversized-upload warning
                if suffix == ".docx":
                    probe = await asyncio.to_thread(probe_docx_media, tmp_path)
                    if doc_row.doc_metadata is None:
                        doc_row.doc_metadata = {}
                    doc_row.doc_metadata["embedded_media_size_bytes"] = probe["embedded_media_size_bytes"]
                    doc_row.doc_metadata["embedded_image_count"] = probe["embedded_image_count"]
                    if probe["oversized_warning"]:
                        doc_metadata_extra["oversized_warning"] = True
                await db.flush()
            logger.info("KRU: scan_metadata persisted document_id=%s", document_id)
        except Exception as e:
            logger.warning("KRU: scan_metadata document persistence failed (non-fatal): %s", e)

    try:
        processor = KRUDocumentProcessor()
        extractor = MetadataExtractor()

        text, meta = await processor.extract_pages(tmp_path, start_page=0, end_page=2)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from file")

        result = extractor.extract(text)

        full_text = text
        layout_type = "SINGLE_LINE"
        spatial_graph_prompt_ready = None

        if suffix == ".pdf":
            try:
                from app.services.spatial_graph import process_pdf_to_payload
                payload_to_llm, _ = await asyncio.to_thread(
                    process_pdf_to_payload, tmp_path, mode="lesson_plan"
                )
                layout_type = payload_to_llm.get("layout_type", "SINGLE_LINE")
                spatial_graph_prompt_ready = payload_to_llm.get("prompt_ready_text")
                if spatial_graph_prompt_ready:
                    full_text = spatial_graph_prompt_ready
            except Exception as e:
                logger.warning("Spatial Graph layout parsing failed, fallback to standard text: %s", e)

        if suffix == ".docx":
            # DOCX lesson-plan path: use the Pillow-optimizing image handler so
            # images are written to uploads/images/ and sections store paths
            # instead of base64 blobs. The payload's `sections` are used for
            # downstream LLM/HITL editing (Decision B1).
            try:
                image_handler = build_optimized_image_handler(
                    asset_dir=os.path.join("uploads", "images"),
                    document_id=document_id,
                )
                lp_payload, _ = await asyncio.to_thread(
                    _docx_to_payload, tmp_path, "lesson_plan", image_handler
                )
                spatial_graph_prompt_ready = lp_payload.get("prompt_ready_text")
                if spatial_graph_prompt_ready:
                    full_text = spatial_graph_prompt_ready
                # Persist extracted image assets (non-fatal)
                if document_id:
                    try:
                        save_document_assets(
                            db_session=db,
                            document_id=document_id,
                            payload=lp_payload,
                            source_type="lesson_plan",
                            uploads_root="uploads",
                        )
                        await db.flush()
                    except Exception as e:
                        logger.warning("KRU: scan_metadata save_document_assets failed (non-fatal): %s", e)
            except Exception as e:
                logger.warning("DOCX lesson_plan payload parsing failed, fallback to standard text: %s", e)

        if not full_text:
            if suffix in (".pdf", ".docx", ".doc"):
                full_text = await asyncio.to_thread(extract_text_from_path, tmp_path)
                if not full_text:
                    full_text = text

        subject_th = result.subject_area or "ภาษาต่างประเทศ"
        curriculum_alignment = await asyncio.to_thread(_build_curriculum_alignment, result, subject_th)

        detected_sections = await asyncio.to_thread(_sync_detect_sections, full_text)
        objectives_section = detected_sections.get("objectives_section") or full_text[:8000]
        assessment_section = detected_sections.get("assessment_section") or full_text[:12000]


        learning_objectives: List[ScannedObjective] = []
        assessments: List[ScannedAssessment] = []
        scan_teaching_methods: List[str] = []
        scan_activities: List[str] = []
        scan_resources: List[str] = []
        scan_duration: Optional[int] = None
        wave_used = 1
        overall_confidence = result.overall_confidence
        message = "สกัดข้อมูลด้วย Regex + OBEC DB (ต้นทุน 0)"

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
                    "- confidence_score (float 0-1)\n\n"
                    f"ข้อความ:\n{text[:3000]}\n\n"
                    "ตอบเป็น JSON object เท่านั้น ไม่มีข้อความอื่น"
                )
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational document analyzer. Respond only with valid JSON."},
                    {"role": "user", "content": llm_prompt},
                ])
                return _parse_llm_json(llm_raw)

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
                    return data
                if isinstance(data, dict):
                    for k in ("objectives", "learning_objectives", "items", "data", "results"):
                        if isinstance(data.get(k), list):
                            return data[k]
                return []

            async def extract_lesson_details():
                details_prompt = build_lesson_details_prompt(full_text[:15000])
                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational lesson plan analyst. Respond only with valid JSON."},
                    {"role": "user", "content": details_prompt},
                ])
                return _parse_llm_json(llm_raw)

            # Wave 1 (smart preview) refines metadata, extracts objectives,
            # and extracts lesson details (teaching methods, activities, resources)
            # in parallel so they are visible immediately. Assessments are left
            # to the Wave 2 background extraction endpoint.
            try:
                llm_meta, llm_objs, llm_details = await asyncio.gather(
                    refine_metadata(),
                    extract_objectives(),
                    extract_lesson_details(),
                    return_exceptions=True,
                )
            except Exception as _meta_err:
                logger.warning("scan_metadata: LLM calls failed: %s", _meta_err)
                llm_meta = None
                llm_objs = None
                llm_details = None

            if isinstance(llm_objs, list) and not isinstance(llm_objs, Exception):
                learning_objectives = [
                    ScannedObjective(
                        objective_text=obj.get("objective_text", ""),
                        bloom_level=obj.get("bloom_level", "understand"),
                        confidence_score=float(obj.get("confidence_score", 0.75)),
                    )
                    for obj in llm_objs
                    if obj.get("objective_text")
                ]
            elif isinstance(llm_objs, Exception):
                logger.warning("scan_metadata: extract_objectives failed: %s", llm_objs)

            if isinstance(llm_details, dict) and not isinstance(llm_details, Exception):
                scan_teaching_methods = llm_details.get("teaching_methods", []) or []
                scan_activities = llm_details.get("teaching_materials", []) or []
                scan_resources = llm_details.get("resources_needed", []) or []
                if llm_details.get("duration_minutes"):
                    scan_duration = int(llm_details.get("duration_minutes"))
            elif isinstance(llm_details, Exception):
                logger.warning("scan_metadata: extract_lesson_details failed: %s", llm_details)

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
                message = "สกัด metadata ด้วย Regex + OBEC DB + LLM (Wave 1)"

            regex_duration = _extract_duration_regex(full_text)
            if regex_duration is not None:
                scan_duration = regex_duration

        except Exception as llm_err:
            logger.warning("Wave-1 metadata refinement failed: %s", llm_err)
            message = "สกัด metadata ด้วย Regex + OBEC DB เท่านั้น (LLM ล้มเหลว)"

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
            document_id=document_id,
            oversized_warning=doc_metadata_extra.get("oversized_warning", False),
        )

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@router.post("/scan-assessment", response_model=AssessmentScanResponse)
async def scan_assessment(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> AssessmentScanResponse:
    """Smart Preview scan for exam/assessment files."""
    logger.info("KRU: scan_assessment called filename=%s", file.filename)
    content = await validate_upload_file(file)

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        processor = KRUDocumentProcessor()
        extractor = MetadataExtractor()

        text, meta = await processor.extract_pages(tmp_path, start_page=0, end_page=2)
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from file")

        result = extractor.extract(text)

        full_text = text
        if suffix in (".pdf", ".docx", ".doc"):
            full_text = await asyncio.to_thread(extract_text_from_path, tmp_path)
            if not full_text:
                full_text = text

        total_items = _count_exam_questions(full_text)
        exam_title = _extract_exam_title(text)

        subject_th = result.subject_area or "ภาษาต่างประเทศ"
        curriculum_alignment = await asyncio.to_thread(_build_curriculum_alignment, result, subject_th)

        wave_used = 1
        llm_metadata_refined = False
        overall_confidence = result.overall_confidence
        message = "สกัด metadata ด้วย Regex (ต้นทุน 0)"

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
                    "Analyze the following exam document text and return a STRICT JSON object only. "
                    "No extra text, no markdown fences.\n\n"
                    "Fields:\n"
                    "- subject_area (str|null): mathematics|science|language_arts|social_studies|physical_education|arts|music|technology|foreign_language\n"
                    "- grade_label (str|null): e.g. ป.4, ม.1\n"
                    "- grade_level (int|null): 1-12\n"
                    "- academic_level (str|null): kindergarten|primary|lower_secondary|upper_secondary\n"
                    "- academic_year (str|null): e.g. 2567\n"
                    "- semester (str|null): 1 or 2\n"
                    "- unit_title (str|null)\n"
                    "- exam_title (str|null)\n"
                    "- total_items (int): MUST be a positive integer\n"
                    "- confidence_score (float 0-1)\n\n"
                    f"Text:\n{text[:3000]}"
                )

                llm_raw = await provider.chat([
                    {"role": "system", "content": "You are an expert Thai educational assessment document analyzer. Respond only with valid JSON."},
                    {"role": "user", "content": llm_prompt},
                ])
                llm_data = json.loads(llm_raw) if isinstance(llm_raw, str) else llm_raw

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

                subject_th = result.subject_area or subject_th
                curriculum_alignment = await asyncio.to_thread(_build_curriculum_alignment, result, subject_th)

            except Exception as llm_err:
                logger.warning("Wave-1 LLM metadata fallback failed: %s", llm_err)
                message = "สกัด metadata ด้วย Regex เท่านั้น (LLM fallback ล้มเหลว)"

        total_items = abs(int(total_items)) if total_items else 0
        is_exam_file = _detect_is_exam(full_text, total_items)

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
    """Wave 2: Spatial Graph extraction pipeline (Schema v1.2)."""
    logger.info("KRU: scan_assessment_wave2 called filename=%s", file.filename)
    content = await validate_upload_file(file)

    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        try:
            if suffix == ".docx":
                # DOCX path: deterministic mammoth-based parser (Decision A1/B1).
                # Returns the same payload contract as process_pdf_to_payload so
                # the downstream LLM / OBEC / save pipeline is unchanged.
                # Use the Pillow-optimizing image handler so images are written
                # to uploads/images/ and the structured_json stores paths
                # instead of multi-MB base64 blobs.
                image_handler = build_optimized_image_handler(
                    asset_dir=os.path.join("uploads", "images"),
                    document_id=document_id,
                )
                payload_to_llm, filtered_telemetry = await asyncio.to_thread(
                    _docx_to_payload, tmp_path, "exam", image_handler
                )
            else:
                payload_to_llm, filtered_telemetry = await asyncio.to_thread(
                    process_pdf_to_payload, tmp_path
                )
        except Exception as e:
            logger.error("KRU: wave2 extraction failed (suffix=%s): %s", suffix, e)
            raise HTTPException(status_code=500, detail=f"Document parsing failed: {e}")

        # Persist extracted image assets (non-fatal on failure)
        if document_id:
            try:
                save_document_assets(
                    db_session=db,
                    document_id=document_id,
                    payload=payload_to_llm,
                    source_type="exam",
                    uploads_root="uploads",
                )
                await db.flush()
            except Exception as e:
                logger.warning("KRU: wave2 save_document_assets failed (non-fatal): %s", e)

        # Diagnostic: Log spatial graph extraction results
        prompt_ready_text = payload_to_llm.get("prompt_ready_text", "")
        logger.info(
            "KRU: wave2 spatial graph: %d nodes, layout=%s, prompt_ready_text len=%d, preview=%s",
            len(payload_to_llm.get("document_stream", [])),
            payload_to_llm.get("layout_type", "MIXED"),
            len(prompt_ready_text),
            prompt_ready_text[:200] if prompt_ready_text else "(empty)"
        )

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

        # Decision A2: record the actual parser version (docx-parser-v1.0.0 for
        # DOCX, spatial-graph-v1.0.0 for PDF) instead of a hardcoded value so
        # future item-bank migrations can tell which parser produced the items.
        parser_version = payload_to_llm.get("parser_version", "spatial-graph-v1.0.0")

        # Decision A1: persist the deterministic structured exam JSON on the
        # dedicated ExamBatch.structured_json column (added in P2 migration).
        structured_json = payload_to_llm.get("structured_json")

        # P14: extract declared metadata from the exam header (จำนวน N ข้อ,
        # คะแนนเต็ม N คะแนน, เวลา N นาที). Stored on structured_json.metadata
        # as a cross-check signal — the displayed count is always the actual
        # extracted item count; declared values flag mismatches for HITL.
        full_text_for_meta = payload_to_llm.get("prompt_ready_text") or ""
        declared_total_items = _extract_declared_total_items(full_text_for_meta)
        total_score = _extract_total_score(full_text_for_meta)
        duration_minutes = _extract_duration_regex(full_text_for_meta)
        # P15: when the exam header has no explicit "จำนวน N ข้อ" line, fall
        # back to counting question-number patterns (1. 2. 3. / ข้อ 1 / Question
        # 1) in the text. This catches cases where the parser misses a question
        # (e.g. an unnumbered first question that the P15 parser fix did not
        # recover) — the regex count will be higher than the actual extracted
        # count, flagging a mismatch for HITL review. ``count_source`` records
        # where the expected count came from so the frontend can show the
        # right message ("ตามที่ระบุในหัวข้อสอบ" vs "ตามจำนวนเลขข้อในเอกสาร").
        count_source = "header" if declared_total_items is not None else None
        if declared_total_items is None:
            regex_expected = _count_exam_questions(full_text_for_meta)
            if regex_expected > 0:
                declared_total_items = regex_expected
                count_source = "regex"
        declared_meta = {
            "declared_total_items": declared_total_items,
            "total_score": total_score,
            "duration_minutes": duration_minutes,
            "count_source": count_source,
        }
        if structured_json and isinstance(structured_json, dict):
            structured_json = dict(structured_json)  # shallow copy before mutating
            structured_json["metadata"] = declared_meta

        batch = ExamBatch(
            source_filename=file.filename,
            document_id=uuid.UUID(document_id) if document_id else None,
            lesson_plan_id=uuid.UUID(lesson_plan_id) if lesson_plan_id else None,
            teacher_id=current_user.id,
            status="processing",
            pipeline_version=parser_version,
            layout_type=payload_to_llm.get("layout_type", "MIXED"),
            filtered_telemetry=filtered_telemetry,
            structured_json=structured_json,
            started_at=datetime.now(timezone.utc),
        )
        db.add(batch)
        await db.flush()
        batch_id = str(batch.id)

        # P14: update doc_metadata with declared exam-header values so the
        # frontend can display them on the card. JSON column — no migration.
        if document_id:
            try:
                doc_uuid = uuid.UUID(document_id)
                doc_row = (await db.execute(
                    select(Document).where(Document.id == doc_uuid)
                )).scalar_one_or_none()
                if doc_row:
                    if doc_row.doc_metadata is None:
                        doc_row.doc_metadata = {}
                    if total_score is not None:
                        doc_row.doc_metadata["total_score"] = total_score
                    if duration_minutes is not None:
                        doc_row.doc_metadata["duration_minutes"] = duration_minutes
                    if declared_total_items is not None:
                        doc_row.doc_metadata["declared_total_items"] = declared_total_items
                    if count_source is not None:
                        doc_row.doc_metadata["count_source"] = count_source
                    # Persist a compact parts summary so the exam table can
                    # show section headings (Part N : instruction) without
                    # joining ExamBatch.structured_json on every list call.
                    parts_summary = [
                        {
                            "part_no": p.get("part_no"),
                            "part_title": p.get("part_title"),
                            "instructions": p.get("instructions"),
                        }
                        for p in (structured_json.get("parts") or [])
                        if p.get("part_title") or p.get("instructions")
                    ]
                    if parts_summary:
                        doc_row.doc_metadata["parts"] = parts_summary
            except Exception as e:
                logger.warning("KRU: wave2 doc_metadata update failed (non-fatal): %s", e)

        user_prompt = build_exam_structure_user_prompt(payload_to_llm)

        # Diagnostic: Log LLM request details
        logger.info(
            "KRU: wave2 LLM request - provider=%s, model=%s, system_prompt_len=%d, user_prompt_len=%d",
            provider_name, model, len(EXAM_STRUCTURE_SYSTEM_PROMPT), len(user_prompt)
        )

        with LLMCallTimer() as timer:
            raw_response = await llm.chat(
                messages=[
                    {"role": "system", "content": EXAM_STRUCTURE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                timeout=120.0,
                max_output_tokens=8000,
                temperature=0.2,
            )

        # Diagnostic: Log LLM response details
        logger.info(
            "KRU: wave2 LLM response - raw_len=%d, raw_preview=%s",
            len(raw_response),
            raw_response[:300] if raw_response else "(empty)"
        )

        usage_meta = getattr(llm, 'last_usage_metadata', {})
        await record_llm_usage(
            db,
            user_id=current_user.id,
            exam_batch_id=batch.id,
            provider=provider_name,
            model=model,
            task_type="exam_structure_extraction",
            usage_meta=usage_meta,
            latency_ms=timer.latency_ms,
            success=True,
        )

        try:
            llm_result = _parse_llm_json(raw_response)
        except Exception as e:
            logger.error("KRU: wave2 LLM JSON parse failed: %s", e)
            batch.status = "failed"
            batch.error_message = f"LLM JSON parse error: {e}"
            batch.completed_at = datetime.now(timezone.utc)
            await db.commit()
            raise HTTPException(status_code=500, detail="LLM returned invalid JSON")

        if "exam_name" not in llm_result:
            llm_result["exam_name"] = file.filename
        if "layout_type" not in llm_result:
            llm_result["layout_type"] = payload_to_llm.get("layout_type", "MIXED")
        if "common_choices" not in llm_result:
            llm_result["common_choices"] = None

        questions = llm_result.get("questions", [])
        common_choices = llm_result.get("common_choices") or {}

        # Diagnostic: Log parsed LLM result
        logger.info(
            "KRU: wave2 parsed LLM result - keys=%s, questions_count=%d, parsed_type=%s",
            list(llm_result.keys()) if isinstance(llm_result, dict) else type(llm_result).__name__,
            len(questions),
            type(questions).__name__
        )

        exam_items = _build_exam_items(questions)

        # P13-followup: merge deterministic parser images into exam_items.
        # The LLM may drop/reorder questions, so we match by index first, then
        # fall back to question_no. Images come from
        # ``payload_to_llm["structured_json"]["questions"]`` (the deterministic
        # DOCX parser output) and are referenced by path (uploads/images/...).
        structured_qs = (payload_to_llm.get("structured_json") or {}).get("questions") or []
        try:
            merged = _merge_exam_item_images(exam_items, structured_qs)
            if merged:
                logger.info(
                    "KRU: wave2 image merge - structured_qs=%d, exam_items=%d, merged=%d",
                    len(structured_qs), len(exam_items), merged,
                )
        except Exception as e:
            logger.warning("KRU: wave2 image merge failed (non-fatal): %s", e)

        # Reconcile exam_items with the deterministic parser output so the
        # final item count matches the real exam (the LLM may drop or
        # duplicate questions). Fallback items are built from
        # ``structured_json.questions`` and carry no ``correct_answer``.
        try:
            before = len(exam_items)
            exam_items = _reconcile_exam_items_with_structured(exam_items, structured_qs)
            after = len(exam_items)
            if after != before:
                logger.info(
                    "KRU: wave2 reconcile - before=%d, after=%d, structured_qs=%d",
                    before, after, len(structured_qs),
                )
        except Exception as e:
            logger.warning("KRU: wave2 reconcile failed (non-fatal): %s", e)

        # P14 Layer 3: LLM verifier — validate the deterministic structure
        # and apply bounded actions (ok/fix/merge/split). The verifier runs
        # on ``structured_qs`` (the deterministic parser output) and produces
        # ``canonical_qs``. We then re-align the LLM items to the canonical
        # list. On any failure (LLM error, invalid JSON, LOW confidence),
        # we keep the reconciled ``exam_items`` from above and mark
        # ``needs_review``. Non-fatal.
        verifier_summary = None
        try:
            from app.api.v1.kru._exam_verifier import (
                _run_exam_verification,
                _align_items_to_canonical,
            )
            canonical_qs, verifier_summary = await _run_exam_verification(
                llm, structured_qs, declared_meta,
            )
            if verifier_summary and verifier_summary.get("confidence") in ("HIGH", "MEDIUM"):
                # Re-align LLM items to the verifier-canonical questions.
                # This replaces the reconciled list with a verifier-aware
                # alignment that preserves correct_answer where the LLM
                # matched, and falls back to None (needs_review) otherwise.
                exam_items = _align_items_to_canonical(exam_items, canonical_qs)
                logger.info(
                    "KRU: wave2 verifier applied - confidence=%s, canonical=%d, final=%d",
                    verifier_summary["confidence"], len(canonical_qs), len(exam_items),
                )
            else:
                logger.info(
                    "KRU: wave2 verifier LOW/fallback - keeping reconciled items (summary=%s)",
                    verifier_summary,
                )
        except Exception as e:
            logger.warning("KRU: wave2 verifier failed (non-fatal): %s", e)
            verifier_summary = {"confidence": "LOW", "needs_review": True, "notes": f"exception: {e}"}

        # P14: cross-check declared vs actual count. A mismatch does NOT
        # change the displayed count (always = len(exam_items)) but is logged
        # and surfaced in the response so the frontend can flag it for HITL.
        count_mismatch = False
        if declared_total_items is not None and len(exam_items) != declared_total_items:
            count_mismatch = True
            logger.warning(
                "KRU: wave2 count mismatch - declared=%d, actual=%d (flagging for HITL review)",
                declared_total_items, len(exam_items),
            )
            # Mark all items as needs_review when there's a count mismatch —
            # the teacher should verify the full set before finalizing.
            for it in exam_items:
                it["_count_mismatch"] = True

        # Diagnostic: Log exam_items build result
        logger.info(
            "KRU: wave2 _build_exam_items result - questions_in=%d, exam_items_out=%d",
            len(questions), len(exam_items)
        )

        # Indicator mapping
        plan_indicator_ids = _parse_indicator_ids(obec_indicator_ids)
        obec_indicators: List[Dict] = []
        if plan_indicator_ids:
            try:
                from plugins.kru.obec_db import get_indicator_by_group_ids
                obec_indicators = get_indicator_by_group_ids(plan_indicator_ids)
            except Exception:
                pass

        await _map_indicators_to_items(llm, exam_items, obec_indicators)

        obec_coverage = _build_obec_coverage(obec_indicators, exam_items)

        batch.status = "completed"
        batch.total_items_extracted = len(exam_items)
        batch.raw_llm_response = raw_response
        batch.completed_at = datetime.now(timezone.utc)
        await db.flush()

        saved_to_db = 0
        if document_id and lesson_plan_id and exam_items:
            try:
                saved_to_db = await _save_wave2_exam_items(
                    db, exam_items, lesson_plan_id, document_id,
                    batch_id=batch_id, common_choices=common_choices,
                    obec_coverage=obec_coverage,
                )
            except Exception as e:
                logger.warning("KRU: wave2 auto-save failed: %s", e)
        elif exam_items and not lesson_plan_id:
            logger.warning(
                "KRU: wave2 skipping DB save — missing lesson_plan_id (document_id=%s, items=%d)",
                document_id, len(exam_items)
            )

        await db.commit()

        # P14: LLM usage summary from the main structure-extraction call.
        # The verifier + indicator-mapping calls also consume tokens but do
        # not expose reliable per-call metadata here; the structure call is
        # the dominant cost.
        usage_p, usage_o, usage_t = _extract_tokens(usage_meta)

        return {
            "exam_items": exam_items,
            "obec_coverage": obec_coverage,
            "total_items_extracted": len(exam_items),
            "saved_to_db": saved_to_db,
            "batch_id": batch_id,
            "document_id": document_id,  # P9: frontend reuses this to avoid duplicate uploads
            # P14: declared metadata from the exam header (cross-check signal)
            "declared_total_items": declared_total_items,
            "count_source": count_source,  # P15: "header" | "regex" | None
            "total_score": total_score,
            "duration_minutes": duration_minutes,
            # P14: review flags — true when declared count ≠ actual, when
            # fallback items (no correct_answer) are present, or when the
            # verifier returned LOW confidence. Frontend shows a HITL banner.
            "count_mismatch": count_mismatch,
            "needs_review": (
                count_mismatch
                or any(it.get("_reconciled_fallback") for it in exam_items)
                or bool(verifier_summary and verifier_summary.get("needs_review"))
            ),
            "verifier_confidence": (verifier_summary or {}).get("confidence"),
            "verifier_notes": (verifier_summary or {}).get("notes"),
            "llm_usage": {
                "prompt_tokens": usage_p,
                "output_tokens": usage_o,
                "total_tokens": usage_t,
                "estimated_cost_usd": round(estimate_cost_usd(usage_p, usage_o), 6),
                "estimated_cost_thb": round(estimate_cost_thb(usage_p, usage_o), 4),
            },
        }

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@router.patch("/assessment-items/{item_id}/attach-image")
async def attach_image_to_assessment_item(
    item_id: str,
    payload: AttachImageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Manually attach an image to an assessment item."""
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


@router.post("/assessment-items/{batch_id}/analyze-taxonomy")
async def analyze_taxonomy(
    batch_id: str,
    payload: AnalyzeTaxonomyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> AnalyzeTaxonomyResponse:
    """Decoupled taxonomy analysis (Bloom + OBEC) for all assessment items in a batch."""
    try:
        batch_uuid = uuid.UUID(batch_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid batch_id format")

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
            item.bloom_level = cached.bloom_level
            item.obec_indicators = cached.obec_indicators
        else:
            cache_misses += 1
            taxonomy_prompt = (
                f"Question: {q_body}\n\n"
                "Analyze this exam question and return JSON:\n"
                '{"bloom_level": "remember|understand|apply|analyze|evaluate|create", "obec_indicators": ["indicator_code1", ...]}'
            )
            try:
                with LLMCallTimer() as tax_timer:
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

                tax_usage = getattr(llm, 'last_usage_metadata', {})
                tax_prompt_tok = tax_usage.get("promptTokenCount", 0)
                tax_output_tok = tax_usage.get("candidatesTokenCount", 0)
                tax_cost = tax_prompt_tok * (0.10 / 1_000_000) + tax_output_tok * (0.40 / 1_000_000)
                total_cost_usd += tax_cost

                # Persist per-call LLM usage telemetry
                await record_llm_usage(
                    db,
                    user_id=current_user.id,
                    exam_batch_id=batch_id,
                    provider=provider_name,
                    model=model,
                    task_type="taxonomy_classification",
                    usage_meta=tax_usage,
                    latency_ms=tax_timer.latency_ms,
                    success=True,
                )

                # Save Cache
                tc = TaxonomyCache(
                    question_body_hash=q_hash,
                    bloom_level=bloom,
                    obec_indicators=obec_inds,
                    source="llm",
                )
                db.add(tc)

                results.append(TaxonomyResultItem(
                    question_no=str(item.question_no) if item.question_no else None,
                    question_body_hash=q_hash,
                    bloom_level=bloom,
                    obec_indicators=obec_inds,
                    source="llm",
                ))

                item.bloom_level = bloom
                item.obec_indicators = obec_inds

            except Exception as e:
                logger.warning(f"Failed to analyze taxonomy for item {item.id}: {e}")
                results.append(TaxonomyResultItem(
                    question_no=str(item.question_no) if item.question_no else None,
                    question_body_hash=q_hash,
                    bloom_level="understand",
                    obec_indicators=[],
                    source="error",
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


# ── Layer-2 LLM verifier (P5) ───────────────────────────────────────────────

@router.post("/verify-extraction")
async def verify_extraction_endpoint(
    file: UploadFile = File(...),
    source_type: str = Form("exam"),
    force_llm: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """HITL Layer-2 verification: deterministic gate, then LLM verifier.

    Returns {verifier, verified, score, issues, checks}. Corrections are
    returned for human review — never auto-applied.
    """
    logger.info("KRU: verify-extraction called filename=%s source_type=%s force_llm=%s",
                file.filename, source_type, force_llm)
    content = await validate_upload_file(file)
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".docx", ".pdf"):
        raise HTTPException(status_code=422, detail="Only .docx and .pdf are supported")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        if suffix == ".docx":
            payload, filtered = await asyncio.to_thread(_docx_to_payload, tmp_path, source_type)
            raw_text = filtered.get("raw_text") or ""
            structured = payload.get("structured_json") or payload.get("sections")
        else:
            # PDF: reuse spatial-graph payload; structured_json not available
            # deterministically → treat prompt_ready_text as the reference and
            # skip to LLM verifier with the raw stream as both.
            payload, filtered = await asyncio.to_thread(process_pdf_to_payload, tmp_path)
            raw_text = payload.get("prompt_ready_text") or ""
            structured = {"source_file": payload.get("source_file"),
                          "layout_type": payload.get("layout_type"),
                          "stream": payload.get("document_stream")}

        try:
            from app.services.llm.factory import get_provider
            provider, model, api_key_encrypted, base_url = await _resolve_extraction_run_config(
                db, current_user.id
            )
            provider_name = _enum_val(provider)
            llm = get_provider(
                provider_name,
                _build_provider_config(provider_name, model, api_key_encrypted, base_url),
            )
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"LLM provider not available: {e}")

        if source_type == "lesson_plan":
            report = await verify_lesson_plan_with_gate(llm, structured, {}, raw_text)
        else:
            report = await verify_exam_with_gate(llm, structured, raw_text)

        return {
            "source_type": source_type,
            "verifier": report.get("verifier"),
            "verified": report.get("verified"),
            "score": report.get("score"),
            "issues": report.get("issues", []),
            "checks": report.get("checks", []),
            "message": "เนื้อหาครบถ้วน ใช้ได้เลย" if report.get("verified")
                       else "พบข้อที่ควรตรวจทาน — รายละเอียดใน issues",
        }
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
