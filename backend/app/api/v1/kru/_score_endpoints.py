# -*- coding: utf-8 -*-
"""Score upload, preview, analytics, and report endpoints for KRU Plugin."""

import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.api.dependencies.rbac import _inject_user_context
from app.models.user import User
from app.models.document import Document
from app.models.project import Project
from plugins.kru.models import (
    ExamBatch, AssessmentItem, ScoreAnalysisReport, LessonPlan,
    AcademicContext,
)
from ._shared import _get_or_create_teacher

from app.services.score_extractor import (
    parse_score_file,
    match_students,
    extract_scores_with_overrides,
    decrypt_student_name,
    clean_name,
    _resolve_key_for_student,
)
from app.services.score_analytics import (
    run_full_analytics,
    generate_excel_report,
    generate_pdf_report,
    generate_docx_report,
)

from ._score_helpers import (
    _get_classroom_students,
    _get_exam_batch_items,
    _suggest_mappings,
    _calc_performance_level,
    _upsert_total_score,
    _upsert_item_scores,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/scores/exam-batches")
async def list_exam_batches(
    course_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List completed exam batches with their assessment items for score mapping."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    # ExamBatch.teacher_id stores User.id; teacher.user_id is the same User.id
    q = select(ExamBatch).where(
        and_(
            ExamBatch.teacher_id == teacher.user_id,
            ExamBatch.status == "completed",
        )
    ).order_by(ExamBatch.created_at.desc())

    if course_id:
        try:
            ctx_uuid = UUID(course_id)
            # Look up the AcademicContext's project_id for Document-based matching
            ctx_res = await db.execute(
                select(AcademicContext.project_id).where(AcademicContext.id == ctx_uuid)
            )
            ctx_project_id = ctx_res.scalar()

            # Match batches linked via LessonPlan.academic_context_id
            # OR via Document.project_id (documents uploaded to the course's project)
            # OR unlinked batches (no lesson_plan_id AND no document_id)
            q = q.join(
                LessonPlan, ExamBatch.lesson_plan_id == LessonPlan.id, isouter=True
            ).join(
                Document, ExamBatch.document_id == Document.id, isouter=True
            ).where(
                or_(
                    LessonPlan.academic_context_id == ctx_uuid,
                    and_(
                        Document.project_id.is_not(None),
                        Document.project_id == ctx_project_id,
                    ),
                    and_(
                        ExamBatch.lesson_plan_id.is_(None),
                        ExamBatch.document_id.is_(None),
                    ),
                )
            )
        except (ValueError, TypeError):
            pass

    result = await db.execute(q)
    batches = result.scalars().all()

    # Filter out batches whose linked Document has been soft-deleted
    valid_batches = []
    for b in batches:
        if b.document_id:
            doc_res = await db.execute(
                select(Document.is_deleted).where(Document.id == b.document_id)
            )
            doc_deleted = doc_res.scalar()
            if doc_deleted:
                continue
        valid_batches.append(b)

    def _safe_enum_val(val: Any) -> Optional[str]:
        if val is None:
            return None
        if hasattr(val, "value"):
            return str(val.value)
        return str(val)

    items = []
    for b in valid_batches:
        ai_result = await db.execute(
            select(AssessmentItem).where(
                and_(
                    AssessmentItem.extraction_batch_id == b.id,
                    AssessmentItem.is_active == True,
                )
            ).order_by(AssessmentItem.question_no)
        )
        ai_list = ai_result.scalars().all()

        items.append({
            "id": str(b.id),
            "source_filename": b.source_filename,
            "total_items_extracted": b.total_items_extracted or len(ai_list),
            "created_at": b.created_at.isoformat() if b.created_at else None,
            "items": [
                {
                    "id": str(a.id),
                    "question_no": a.question_no or (idx + 1),
                    "title": a.title or f"Item {a.question_no or idx + 1}",
                    "question_text": a.question_text or a.question_body or a.title or f"ข้อที่ {a.question_no or idx + 1}",
                    "item_type": _safe_enum_val(a.assessment_type) or (str(a.question_type) if a.question_type else None) or (str(a.question_type_v2) if a.question_type_v2 else None) or "-",
                    "question_body": a.question_body,
                    "max_points": float(a.max_points or 1.0),
                    "bloom_level": a.bloom_level,
                    "obec_indicators": a.obec_indicators if a.obec_indicators else [],
                }
                for idx, a in enumerate(ai_list)
            ],
        })

    return {"items": items, "total": len(items)}


def _build_keyring(
    encryption_keys: Optional[str],
    encryption_key: Optional[str],
) -> Dict[int, str]:
    """Build a keyring dict from either encryption_keys JSON or single encryption_key.

    encryption_keys: JSON string mapping version (as string) → base64 key.
    encryption_key: Single base64 key string (legacy, treated as version 1).
    """
    if encryption_keys:
        try:
            raw = json.loads(encryption_keys)
            return {int(k): v for k, v in raw.items()}
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            logger.warning("Failed to parse encryption_keys: %s", e)
    if encryption_key:
        return {1: encryption_key}
    return {}


@router.post("/scores/preview")
async def preview_scores(
    file: UploadFile = File(...),
    classroom_id: str = Form(...),
    encryption_key: Optional[str] = Form(None),
    encryption_keys: Optional[str] = Form(None),
    assessment_id: Optional[str] = Form(None),
    exam_batch_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Preview score file: extract columns, decrypt student names, fuzzy match.

    Returns detected columns, matched students with confidence, unmatched rows.
    If exam_batch_id is provided, also returns assessment items and suggested column mappings.
    """
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)
    students = await _get_classroom_students(db, teacher, classroom_id)

    keyring = _build_keyring(encryption_keys, encryption_key)
    if not keyring:
        raise HTTPException(status_code=400, detail="No encryption key provided")

    file_bytes = await file.read()
    df, columns = await run_in_threadpool(parse_score_file, file_bytes, file.filename or "scores.xlsx")

    if df.empty:
        raise HTTPException(status_code=400, detail="File has no data")

    match_result = await run_in_threadpool(match_students, df, columns, students, keyring)

    # Build db_students list for the frontend override dropdown
    db_students_for_ui = []
    for s in students:
        key_b64 = _resolve_key_for_student(s, keyring)
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), key_b64)
        anon_id = s.get("anonymized_id", "")
        display_name = raw_name if raw_name else f"นักเรียน ({anon_id})" if anon_id else f"นักเรียน ({s['id'][:8]})"
        db_students_for_ui.append({
            "id": s["id"],
            "anonymized_id": anon_id,
            "name": display_name,
        })

    # Fetch exam batch items and suggest column mappings
    assessment_items: List[Dict[str, Any]] = []
    suggested_mappings: Dict[str, str] = {}
    if exam_batch_id:
        assessment_items = await _get_exam_batch_items(db, teacher, exam_batch_id)
        if assessment_items and columns.get("scores"):
            suggested_mappings = _suggest_mappings(columns["scores"], assessment_items)

    return {
        "columns_detected": columns,
        "matches": match_result["matches"],
        "unmatched": match_result["unmatched"],
        "match_rate": match_result["match_rate"],
        "warning": match_result["warning"],
        "db_students": db_students_for_ui,
        "total_rows": len(df),
        "assessment_items": assessment_items,
        "suggested_mappings": suggested_mappings,
        "all_score_columns": columns.get("scores", []),
    }


@router.post("/scores/upload")
async def upload_scores(
    file: UploadFile = File(...),
    classroom_id: str = Form(...),
    encryption_key: Optional[str] = Form(None),
    encryption_keys: Optional[str] = Form(None),
    assessment_id: Optional[str] = Form(None),
    exam_batch_id: Optional[str] = Form(None),
    mapping_overrides: Optional[str] = Form(None),
    item_column_mappings: Optional[str] = Form(None),
    academic_year: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    academic_context_id: Optional[str] = Form(None),
    assessment_type: Optional[str] = Form(None),
    exam_date: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Upload scores with optional manual overrides and item column mappings.

    mapping_overrides: JSON string {"row_index": "student_id", ...}
    item_column_mappings: JSON string {"assessment_item_id": "excel_column_name", ...}
    assessment_type: e.g. เก็บคะแนน, สอบกลางภาค, สอบปลายภาค, Pre-test, Post-test
    exam_date: ISO date string e.g. 2026-07-16
    """
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)
    students = await _get_classroom_students(db, teacher, classroom_id)

    keyring = _build_keyring(encryption_keys, encryption_key)
    if not keyring:
        raise HTTPException(status_code=400, detail="No encryption key provided")

    overrides: Dict[str, str] = {}
    if mapping_overrides:
        try:
            overrides = json.loads(mapping_overrides)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid mapping_overrides JSON")

    icm: Dict[str, str] = {}
    if item_column_mappings:
        try:
            icm = json.loads(item_column_mappings)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid item_column_mappings JSON")

    assessment_items: List[Dict[str, Any]] = []
    if exam_batch_id:
        assessment_items = await _get_exam_batch_items(db, teacher, exam_batch_id)

    file_bytes = await file.read()
    df, columns = await run_in_threadpool(parse_score_file, file_bytes, file.filename or "scores.xlsx")

    if df.empty:
        raise HTTPException(status_code=400, detail="File has no data")

    records = await run_in_threadpool(
        extract_scores_with_overrides,
        df, columns, overrides, students, keyring,
        item_column_mappings=icm if icm else None,
        assessment_items=assessment_items if assessment_items else None,
    )

    if not records:
        raise HTTPException(status_code=400, detail="Could not match any students. Please check the mapping.")

    now = datetime.now(timezone.utc)
    # Use exam_date as assessment_date if provided, so Pre-test/Post-test create separate records
    if exam_date:
        try:
            parsed = datetime.fromisoformat(exam_date)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            now = parsed
        except Exception:
            pass
    saved_count = len(records)
    classroom_token = records[0]["classroom"] if records else ""
    grade_level = records[0].get("grade_level") if records else 0
    academic_year_val = academic_year or ""

    # Resolve academic_context_id to a lesson_plan_id for linking total scores to the course
    resolved_lp_id: Optional[str] = None
    if academic_context_id:
        try:
            ctx_uuid = UUID(academic_context_id)
            lp_res = await db.execute(
                select(LessonPlan.id).where(
                    and_(
                        LessonPlan.academic_context_id == ctx_uuid,
                        LessonPlan.is_active == True,
                    )
                ).limit(1)
            )
            lp_row = lp_res.scalar_one_or_none()
            if lp_row:
                resolved_lp_id = str(lp_row)
        except Exception as e:
            logger.warning(f"Failed to resolve lesson_plan_id from academic_context_id: {e}")

    item_lp_map: Dict[str, Optional[str]] = {}
    item_lo_map: Dict[str, Optional[str]] = {}
    if assessment_items:
        for ai in assessment_items:
            item_lp_map[str(ai["id"])] = ai.get("lesson_plan_id")
            item_lo_map[str(ai["id"])] = ai.get("learning_objective_id")

    for r in records:
        pct = (r["total_score"] / r["max_score"] * 100) if r["max_score"] > 0 else 0
        perf_level = _calc_performance_level(pct)
        raw_anon = r['anonymized_id'] or ""
        # Strip leading 'STD-V2-' or 'STD-' prefix to avoid STD-STD-... or STD-V2-... in composite
        if raw_anon.startswith("STD-V2-"):
            raw_anon = raw_anon[7:]
        elif raw_anon.startswith("STD-"):
            raw_anon = raw_anon[4:]
        composite_token = f"STD-{raw_anon[:8]}-G{grade_level}-C{classroom_token}-Y{academic_year_val}"

        await _upsert_total_score(
            db, r, pct, perf_level, composite_token, classroom_token, grade_level, academic_year_val, now,
            lesson_plan_id=resolved_lp_id,
        )

        await _upsert_item_scores(
            db, r, item_lp_map, composite_token, classroom_token, grade_level, academic_year_val, now,
            item_lo_map=item_lo_map,
        )

    await db.commit()

    has_per_item = any(len(r.get("scores", [])) > 1 for r in records)
    analytics = await run_in_threadpool(run_full_analytics, records, per_item=has_per_item)

    # Enrich item_analysis with OBEC/Bloom metadata at save time
    item_analysis = analytics.get("item_analysis", [])
    if item_analysis and (exam_batch_id or academic_context_id):
        try:
            from ._score_helpers import (
                _fetch_assessment_items_tiered,
                _enrich_item_analysis,
                _fetch_course_indicators,
            )
            # Build a lightweight report-like object for _fetch_assessment_items_tiered
            class _ReportStub:
                pass
            stub = _ReportStub()
            stub.exam_batch_id = UUID(exam_batch_id) if exam_batch_id else None
            stub.academic_context_id = UUID(academic_context_id) if academic_context_id else None
            ai_list = await _fetch_assessment_items_tiered(db, stub)
            course_indicators = []
            if academic_context_id:
                course_indicators = await _fetch_course_indicators(db, UUID(academic_context_id))
            if ai_list:
                _enrich_item_analysis(item_analysis, ai_list, course_indicators)
                logger.info(f"Enriched {len(item_analysis)} items with OBEC/Bloom from {len(ai_list)} AssessmentItems")
        except Exception as e:
            logger.warning(f"Save-time item_analysis enrichment failed: {e}")

    report_title = title or f"Score Report - {classroom_token} - {academic_year_val}"
    enriched_records = [
        {
            "student_name": r["student_name"],
            "anonymized_id": r["anonymized_id"],
            "total_score": r["total_score"],
            "max_score": r["max_score"],
            "scores": r["scores"],
            "classroom": r["classroom"],
            "assessment_type": assessment_type or "",
            "exam_date": exam_date or "",
        }
        for r in records
    ]

    report = ScoreAnalysisReport(
        teacher_id=teacher.id,
        exam_batch_id=UUID(exam_batch_id) if exam_batch_id else None,
        classroom_id=UUID(classroom_id) if classroom_id else None,
        academic_context_id=UUID(academic_context_id) if academic_context_id else None,
        classroom_name=classroom_token,
        academic_year=academic_year_val,
        title=report_title,
        source_filename=file.filename or "scores.xlsx",
        saved_count=saved_count,
        statistics_json=analytics["statistics"],
        grouping_json=analytics["grouping"],
        item_analysis_json=item_analysis,
        records_json=enriched_records,
    )
    db.add(report)
    await db.commit()

    return {
        "saved_count": saved_count,
        "report_card_id": str(report.id),
        "statistics": analytics["statistics"],
        "grouping": analytics["grouping"],
        "item_analysis": item_analysis,
        "records": [
            {
                "student_name": r["student_name"],
                "anonymized_id": r["anonymized_id"],
                "total_score": r["total_score"],
                "max_score": r["max_score"],
                "scores": r["scores"],
                "classroom": r["classroom"],
            }
            for r in records
        ],
    }


@router.get("/scores/report-cards")
async def list_report_cards(
    classroom_id: Optional[str] = Query(None),
    exam_batch_id: Optional[str] = Query(None),
    academic_context_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List active score analysis report cards with optional filters."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    q = select(ScoreAnalysisReport).where(
        and_(
            ScoreAnalysisReport.teacher_id == teacher.id,
            ScoreAnalysisReport.is_active == True,
            # Hide internal term-summary cache rows from the report-card list
            ~ScoreAnalysisReport.title.like("__TERM_SUMMARY__%"),
        )
    ).order_by(ScoreAnalysisReport.created_at.desc())

    if classroom_id:
        try:
            q = q.where(ScoreAnalysisReport.classroom_id == UUID(classroom_id))
        except (ValueError, TypeError):
            pass
    if exam_batch_id:
        try:
            q = q.where(ScoreAnalysisReport.exam_batch_id == UUID(exam_batch_id))
        except (ValueError, TypeError):
            pass
    if academic_context_id:
        try:
            q = q.where(ScoreAnalysisReport.academic_context_id == UUID(academic_context_id))
        except (ValueError, TypeError):
            pass

    result = await db.execute(q)
    reports = result.scalars().all()

    items = []
    for r in reports:
        stats = r.statistics_json or {}
        records = r.records_json or []
        assessment_type = ""
        exam_date = ""
        if records and isinstance(records, list):
            first = records[0] if records else {}
            assessment_type = first.get("assessment_type", "") if isinstance(first, dict) else ""
            exam_date = first.get("exam_date", "") if isinstance(first, dict) else ""

        items.append({
            "id": str(r.id),
            "title": r.title,
            "source_filename": r.source_filename,
            "saved_count": r.saved_count or 0,
            "classroom_name": r.classroom_name,
            "academic_year": r.academic_year,
            "mean": stats.get("mean") if isinstance(stats, dict) else None,
            "pass_rate": stats.get("pass_rate") if isinstance(stats, dict) else None,
            "assessment_type": assessment_type,
            "exam_date": exam_date,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {"items": items, "total": len(items)}


@router.get("/scores/report-cards/{report_id}")
async def get_report_card(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Get a single score analysis report card with full analytics data."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        rid = UUID(report_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid report_id")

    result = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.id == rid,
                ScoreAnalysisReport.teacher_id == teacher.id,
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report card not found")

    records = report.records_json or []
    assessment_type = ""
    exam_date = ""
    if records and isinstance(records, list):
        first = records[0] if records else {}
        assessment_type = first.get("assessment_type", "") if isinstance(first, dict) else ""
        exam_date = first.get("exam_date", "") if isinstance(first, dict) else ""

    item_analysis = report.item_analysis_json or []

    # Enrich item_analysis with OBEC/Bloom metadata if exam_batch_id exists
    if item_analysis and report.exam_batch_id:
        try:
            from ._score_helpers import (
                _fetch_assessment_items_tiered,
                _enrich_item_analysis,
                _fetch_course_indicators,
            )
            ai_list = await _fetch_assessment_items_tiered(db, report)
            course_indicators = []
            if report.academic_context_id:
                course_indicators = await _fetch_course_indicators(db, report.academic_context_id)
            if ai_list:
                _enrich_item_analysis(item_analysis, ai_list, course_indicators)
        except Exception as e:
            logger.warning(f"Failed to enrich item_analysis: {e}")

    return {
        "id": str(report.id),
        "title": report.title,
        "source_filename": report.source_filename,
        "classroom_name": report.classroom_name,
        "academic_year": report.academic_year,
        "saved_count": report.saved_count or 0,
        "statistics": report.statistics_json or {},
        "grouping": report.grouping_json or {},
        "item_analysis": item_analysis,
        "records": records,
        "assessment_type": assessment_type,
        "exam_date": exam_date,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }


@router.get("/scores/report-cards/{report_id}/download")
async def download_report_card(
    report_id: str,
    format: str = Query("excel", pattern="^(excel|pdf|docx)$"),
    sections: Optional[str] = Query(None, description="Comma-separated section keys: stats,ai,raw"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> StreamingResponse:
    """Download a score analysis report card as Excel, PDF, or Word (docx)."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        rid = UUID(report_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid report_id")

    result = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.id == rid,
                ScoreAnalysisReport.teacher_id == teacher.id,
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report card not found")

    records = report.records_json or []
    statistics = report.statistics_json or {}
    grouping = report.grouping_json or {}
    item_analysis = report.item_analysis_json or None
    ai_diagnostic = report.ai_diagnostic_json or None

    # Safety net: enrich item_analysis with OBEC/Bloom if not already present
    if item_analysis and (report.exam_batch_id or report.academic_context_id):
        needs_enrichment = not any(ia.get("bloom_level") or ia.get("obec_indicator_code") for ia in item_analysis)
        if needs_enrichment:
            try:
                from ._score_helpers import (
                    _fetch_assessment_items_tiered,
                    _enrich_item_analysis,
                    _fetch_course_indicators,
                )
                ai_list = await _fetch_assessment_items_tiered(db, report)
                course_indicators = []
                if report.academic_context_id:
                    course_indicators = await _fetch_course_indicators(db, report.academic_context_id)
                if ai_list:
                    _enrich_item_analysis(item_analysis, ai_list, course_indicators)
                    logger.info(f"Download enrichment: {len(item_analysis)} items enriched from {len(ai_list)} AssessmentItems")
            except Exception as e:
                logger.warning(f"Download-time item_analysis enrichment failed: {e}")
    exam_title = report.title or "Score Report"

    safe_id = report_id[:8]

    # Parse sections filter
    section_list = sections.split(",") if sections else None
    include_stats = section_list is None or "stats" in section_list
    include_ai = section_list is None or "ai" in section_list
    include_raw = section_list is None or "raw" in section_list

    if format == "excel":
        file_bytes = await run_in_threadpool(
            generate_excel_report,
            records if include_raw else [],
            statistics if include_stats else {},
            grouping if include_stats else {},
            item_analysis=item_analysis if include_stats else None,
            exam_title=exam_title,
            ai_diagnostic=ai_diagnostic if include_ai else None,
        )
        return StreamingResponse(
            iter([file_bytes]),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=score_report_{safe_id}.xlsx"},
        )
    elif format == "docx":
        file_bytes = await run_in_threadpool(
            generate_docx_report,
            records if include_raw else [],
            statistics if include_stats else {},
            grouping if include_stats else {},
            item_analysis=item_analysis if include_stats else None,
            exam_title=exam_title,
            ai_diagnostic=ai_diagnostic if include_ai else None,
        )
        return StreamingResponse(
            iter([file_bytes]),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename=score_report_{safe_id}.docx"},
        )
    else:
        file_bytes = await run_in_threadpool(
            generate_pdf_report,
            records if include_raw else [],
            statistics if include_stats else {},
            grouping if include_stats else {},
            item_analysis=item_analysis if include_stats else None,
            exam_title=exam_title,
            ai_diagnostic=ai_diagnostic if include_ai else None,
        )
        return StreamingResponse(
            iter([file_bytes]),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=score_report_{safe_id}.pdf"},
        )


@router.post("/scores/report-cards/{report_id}/ai-diagnostic")
async def generate_ai_diagnostic_endpoint(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Generate AI-powered diagnostic insights for a score analysis report using Gemini LLM."""
    from app.services.ai_diagnostic import generate_ai_diagnostic as _generate

    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        rid = UUID(report_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid report_id")

    result = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.id == rid,
                ScoreAnalysisReport.teacher_id == teacher.id,
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report card not found")

    statistics = report.statistics_json or {}
    item_analysis = report.item_analysis_json or []
    records = report.records_json or []
    grouping = report.grouping_json or {}

    if not statistics or not records:
        raise HTTPException(status_code=400, detail="Insufficient data for AI diagnostic")

    try:
        diagnostic = await _generate(
            statistics=statistics,
            item_analysis=item_analysis,
            records=records,
            grouping=grouping,
            exam_title=report.title or "รายงานผลสัมฤทธิ์ทางการเรียน",
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("AI diagnostic generation failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"AI diagnostic failed: {str(e)}")

    # Cache result in DB
    report.ai_diagnostic_json = diagnostic
    await db.commit()

    return diagnostic


@router.get("/scores/report-cards/{report_id}/ai-diagnostic")
async def get_cached_ai_diagnostic(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Get cached AI diagnostic result for a score analysis report."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        rid = UUID(report_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid report_id")

    result = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.id == rid,
                ScoreAnalysisReport.teacher_id == teacher.id,
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report card not found")

    return report.ai_diagnostic_json or {"classroom_overview_insight": "", "student_diagnostics": []}


@router.delete("/scores/report-cards/{report_id}")
async def delete_report_card(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Soft-delete a score analysis report card (sets is_active=False)."""
    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    try:
        rid = UUID(report_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid report_id")

    result = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.id == rid,
                ScoreAnalysisReport.teacher_id == teacher.id,
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report card not found")

    report.is_active = False
    await db.commit()

    return {"deleted": True, "id": str(report.id)}


# ── AI Narrative Generation (per-student) ──────────────────────────────────

class GenerateNarrativeRequest(BaseModel):
    """Request body for AI narrative generation."""
    composite_token: str
    student_id: str
    academic_context_id: Optional[str] = None


@router.post("/generate-ai-narrative")
async def generate_ai_narrative(
    body: GenerateNarrativeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Generate an AI narrative report for a single student using LLM.

    Fetches the student's performance data, builds a prompt, calls the LLM
    provider (Gemini by default), and stores the anonymized narrative via
    the ai_narrative_dataset endpoint.
    """
    from app.services.llm.factory import get_provider
    from app.config.settings import settings
    from plugins.kru.models import StudentPerformance, AINarrativeDataset
    import re as _re

    await _inject_user_context(db, current_user.id)
    teacher = await _get_or_create_teacher(db, current_user)

    # Fetch student performances for this composite_token
    query = select(StudentPerformance).where(
        and_(
            StudentPerformance.composite_token == body.composite_token,
            StudentPerformance.is_active == True,
        )
    )
    if body.academic_context_id:
        query = query.where(StudentPerformance.lesson_plan_id == body.academic_context_id)

    result = await db.execute(query)
    performances = result.scalars().all()

    if not performances:
        raise HTTPException(status_code=404, detail="No performance data found for this student")

    # Build summary from performances
    avg_pct = sum(p.percentage or 0 for p in performances) / len(performances) if performances else 0
    all_strengths = []
    all_weaknesses = []
    all_suggestions = []
    all_next_steps = []
    for p in performances:
        if p.strengths:
            all_strengths.extend(p.strengths if isinstance(p.strengths, list) else [p.strengths])
        if p.weaknesses:
            all_weaknesses.extend(p.weaknesses if isinstance(p.weaknesses, list) else [p.weaknesses])
        if p.improvement_suggestions:
            all_suggestions.extend(p.improvement_suggestions if isinstance(p.improvement_suggestions, list) else [p.improvement_suggestions])
        if p.next_steps:
            all_next_steps.extend(p.next_steps if isinstance(p.next_steps, list) else [p.next_steps])

    # Build prompt
    system_prompt = (
        "คุณเป็นผู้ช่วยครูผู้สอนที่เชี่ยวชาญการเขียนรายงานวิเคราะห์รายบุคคล (Individualized Narrative Report) "
        "สำหรับนักเรียนในระบบการศึกษาไทย หน้าที่ของคุณคือเขียนบทวิเคราะห์ที่เป็นประโยชน์ กระชับ "
        "และปฏิบัติได้จริงสำหรับครูนำไปใช้ในการจัดทำ วPA\n\n"
        "กฎสำคัญ:\n"
        "- ห้ามใส่ตัวเลขคะแนนดิบหรือเปอร์เซ็นต์ในเนื้อหา\n"
        "- ใช้ภาษาไทยที่เป็นทางการและสุภาพ\n"
        "- เน้นการวิเคราะห์เชิงคุณภาพ (Qualitative Analysis) เท่านั้น\n"
        "- ครอบคลุมจุดแข็ง จุดที่ต้องพัฒนา และข้อเสนอแนะเฉพาะบุคคล"
    )

    user_prompt = f"""ข้อมูลนักเรียน (รหัส: {body.student_id}) วิชา: {body.composite_token}

=== สรุปผลการประเมิน ===
จำนวนการประเมิน: {len(performances)} ครั้ง
คะแนนเฉลี่ย: {avg_pct:.0f}%

=== จุดแข็งที่พบ ===
{chr(10).join(f'- {s}' for s in all_strengths[:10]) if all_strengths else '- ไม่มีข้อมูล'}

=== จุดที่ต้องพัฒนา ===
{chr(10).join(f'- {w}' for w in all_weaknesses[:10]) if all_weaknesses else '- ไม่มีข้อมูล'}

=== ข้อเสนอแนะการปรับปรุง ===
{chr(10).join(f'- {s}' for s in all_suggestions[:10]) if all_suggestions else '- ไม่มีข้อมูล'}

=== ก้าวต่อไป ===
{chr(10).join(f'- {n}' for n in all_next_steps[:10]) if all_next_steps else '- ไม่มีข้อมูล'}

กรุณาเขียนรายงานวิเคราะห์รายบุคคลเป็นภาษาไทย 3-4 ย่อหน้า ครอบคลุม:
1. ภาพรวมพฤติกรรมการเรียนรู้และผลสัมฤทธิ์
2. จุดแข็งเชิงวิชาการที่เด่นชัด
3. จุดที่ต้องพัฒนาและปมปัญหาเชิงพฤติกรรมการเรียนรู้
4. ข้อเสนอแนะกิจกรรมซ่อมเสริมรายบุคคลสำหรับ วPA
"""

    # Check for LLM API key
    api_key = settings.gemini_api_key
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured. Set GEMINI_API_KEY in environment."
        )

    provider = get_provider("gemini", {
        "api_key": api_key,
        "model": settings.gemini_model,
    })

    logger.info(
        "Generating AI narrative for student %s (%d performances)",
        body.student_id,
        len(performances),
    )

    try:
        narrative_text = await provider.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            timeout=60.0,
            max_output_tokens=2048,
            temperature=0.4,
        )
    except Exception as e:
        logger.error("AI narrative generation failed: %s", str(e), exc_info=True)
        raise HTTPException(status_code=500, detail=f"AI narrative generation failed: {str(e)}")

    # Anonymize and store via ai_narrative_dataset
    def _anonymize(text: str) -> str:
        text = _re.sub(r'\d{13}', '[REDACTED-ID]', text)
        text = _re.sub(r'0\d{8,9}', '[REDACTED-PHONE]', text)
        text = _re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED-EMAIL]', text)
        return text

    cleaned_text = _anonymize(narrative_text)

    db_narrative = AINarrativeDataset(
        composite_token=body.composite_token,
        narrative_text=cleaned_text,
        extra_metadata={
            "student_id": body.student_id,
            "teacher_id": str(teacher.id),
            "performance_count": len(performances),
            "avg_percentage": round(avg_pct, 1),
            "model": settings.gemini_model,
        },
        anonymization_status="cleaned",
    )
    db.add(db_narrative)
    await db.commit()

    return {
        "narrative_text": narrative_text,
        "narrative_id": str(db_narrative.id),
        "anonymized": True,
        "usage_metadata": getattr(provider, "last_usage_metadata", {}),
    }
