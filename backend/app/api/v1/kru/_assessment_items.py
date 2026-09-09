# -*- coding: utf-8 -*-
"""Assessment item and student performance endpoints."""

import logging
import uuid
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, Form, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy import select, and_, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session, validate_project_access
from app.models.user import User
from app.models.document import Document
from plugins.kru.models import (
    LessonPlan, AssessmentItem, ExamBatch,
    Student, StudentPerformance, AssessmentType,
    DocumentAsset,
)
from app.api.dependencies.rbac import _inject_user_context

from plugins.kru.schemas import AssessmentItemUpdateRequest, FinalizeReviewRequest
from plugins.kru.docx_exporter import export_exam_docx

from ._shared import _get_or_create_school_teacher, _enum_val

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Assessment Item endpoints ─────────────────────────────────────────────────

@router.post("/assessment-items/bulk")
async def bulk_create_assessment_items(
    payload: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Bulk upsert assessment items for a lesson plan."""
    await _inject_user_context(db, current_user.id)
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    lesson_plan_id = payload.get("lesson_plan_id")
    document_id = payload.get("document_id")
    items_data = payload.get("items", [])
    source_type_val = payload.get("source_type")
    if not source_type_val:
        source_type_val = "exam" if document_id else "lesson_plan"

    if not lesson_plan_id:
        raise HTTPException(status_code=422, detail="lesson_plan_id is required")
    if not items_data:
        raise HTTPException(status_code=422, detail="items array is required")

    try:
        lp_uuid = uuid.UUID(lesson_plan_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    lp_res = await db.execute(
        select(LessonPlan).where(
            and_(
                LessonPlan.id == lp_uuid,
                LessonPlan.teacher_id == teacher.id,
            )
        )
    )
    lesson_plan = lp_res.scalar_one_or_none()
    if not lesson_plan:
        raise HTTPException(status_code=404, detail="Lesson plan not found")

    # Upsert strategy: match by id or question_body_hash, UPDATE if found, CREATE if not.
    # This prevents duplicate rows when user saves edits to Wave 2 extracted items.

    upserted = []
    errors = []
    DIFFICULTY_MAP = {
        "easy": 2, "medium": 3, "hard": 4,
        "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
    }

    for idx, item in enumerate(items_data):
        try:
            assess_type_val = item.get("assessment_type", "formative")
            try:
                assess_type = AssessmentType(assess_type_val)
            except ValueError:
                assess_type = AssessmentType("formative")

            diff_val = item.get("difficulty_level")
            if isinstance(diff_val, str):
                diff_val = DIFFICULTY_MAP.get(diff_val.lower(), 3)
            elif diff_val is None:
                diff_val = 3
            try:
                diff_val = int(diff_val)
            except (ValueError, TypeError):
                diff_val = 3

            # ── Upsert: try to find existing item by id or question_body_hash ──
            existing_item = None

            # Try match by id
            item_id = item.get("id")
            if item_id:
                try:
                    item_uuid = uuid.UUID(item_id) if isinstance(item_id, str) else item_id
                    ex_res = await db.execute(
                        select(AssessmentItem).where(AssessmentItem.id == item_uuid)
                    )
                    existing_item = ex_res.scalar_one_or_none()
                except (ValueError, Exception):
                    pass

            # Try match by question_body_hash (compute from question_text)
            if not existing_item:
                q_text = item.get("question_text") or ""
                q_hash = hashlib.sha256(q_text.strip().encode("utf-8")).hexdigest() if q_text.strip() else None
                if q_hash:
                    ex_res = await db.execute(
                        select(AssessmentItem).where(
                            and_(
                                AssessmentItem.lesson_plan_id == lp_uuid,
                                AssessmentItem.question_body_hash == q_hash,
                                AssessmentItem.is_active == True,
                            )
                        )
                    )
                    existing_items = ex_res.scalars().all()
                    existing_item = existing_items[0] if existing_items else None

            bloom_val = item.get("bloom_level") or item.get("cognitive_demand")
            cog_val = item.get("cognitive_demand") or item.get("bloom_level")
            extraction_batch = item.get("extraction_batch_id")
            try:
                extraction_batch_uuid = uuid.UUID(extraction_batch) if extraction_batch else None
            except (ValueError, TypeError):
                extraction_batch_uuid = None

            if existing_item:
                # ── UPDATE existing item ──
                existing_item.title = item.get("title", f"Question {idx + 1}")
                existing_item.description = item.get("description")
                existing_item.assessment_type = assess_type
                existing_item.question_text = item.get("question_text")
                existing_item.question_type = item.get("question_type")
                existing_item.options = item.get("options")
                existing_item.correct_answer = item.get("correct_answer")
                existing_item.scoring_rubric = item.get("scoring_rubric")
                existing_item.max_points = float(item.get("max_points", 1.0))
                existing_item.difficulty_level = diff_val
                existing_item.cognitive_demand = cog_val
                existing_item.bloom_level = bloom_val
                existing_item.content_area = item.get("content_area")
                existing_item.curriculum_standards = item.get("curriculum_standards", [])
                existing_item.assessed_skills = item.get("assessed_skills", [])
                existing_item.position_in_lesson = item.get("position_in_lesson", idx + 1)
                existing_item.is_active = True
                # Preserve extraction_batch_id if it was already set or if provided
                if extraction_batch_uuid and not existing_item.extraction_batch_id:
                    existing_item.extraction_batch_id = extraction_batch_uuid
                existing_item.source_type = source_type_val
                upserted.append(existing_item)
            else:
                # ── CREATE new item ──
                ai = AssessmentItem(
                    lesson_plan_id=lp_uuid,
                    document_id=document_id if document_id else None,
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
                    cognitive_demand=cog_val,
                    bloom_level=bloom_val,
                    content_area=item.get("content_area"),
                    curriculum_standards=item.get("curriculum_standards", []),
                    assessed_skills=item.get("assessed_skills", []),
                    position_in_lesson=item.get("position_in_lesson", idx + 1),
                    is_active=True,
                    source_type=source_type_val,
                    extraction_batch_id=extraction_batch_uuid,
                )
                db.add(ai)
                upserted.append(ai)
        except Exception as e:
            logger.warning(f"Failed to upsert assessment item {idx}: {str(e)}")
            errors.append({"index": idx, "message": str(e)})
            continue

    await db.flush()

    if document_id:
        try:
            doc_uuid = uuid.UUID(document_id)
            doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
            doc = doc_res.scalar_one_or_none()
            if doc:
                doc.processing_status = "completed"
        except Exception as e:
            logging.warning(f"Failed to update document status: {e}")

    await db.commit()

    return {
        "saved": len(upserted),
        "total": len(items_data),
        "errors": errors if errors else None,
        "lesson_plan_id": lesson_plan_id,
        "document_id": document_id,
        "message": f"Successfully saved {len(upserted)} assessment items",
    }


@router.get("/assessment-items")
async def get_assessment_items(
    lesson_plan_id: Optional[str] = Query(None),
    document_id: Optional[str] = Query(None),
    academic_context_id: Optional[str] = Query(None),
    assessment_type: Optional[str] = Query(None),
    source_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    # Diagnostic: Log query parameters
    logger.info(
        "KRU: get_assessment_items called - lesson_plan_id=%s, document_id=%s, source_type=%s, teacher_id=%s",
        lesson_plan_id, document_id, source_type, teacher.id
    )

    # Sanitize string & integer query parameters
    lesson_plan_id = lesson_plan_id if isinstance(lesson_plan_id, str) else None
    document_id = document_id if isinstance(document_id, str) else None
    academic_context_id = academic_context_id if isinstance(academic_context_id, str) else None
    assessment_type = assessment_type if isinstance(assessment_type, str) else None
    source_type = source_type if isinstance(source_type, str) else None
    page = page if isinstance(page, int) else 1
    size = size if isinstance(size, int) else 50

    use_teacher_filter = True
    # Base query: filter by is_active only when document_id is NOT provided
    q = select(AssessmentItem).where(
        and_(
            AssessmentItem.teacher_id == teacher.id,
            AssessmentItem.is_active == True
        )
    )

    if lesson_plan_id:
        try:
            q = q.where(AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id))
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

    if document_id:
        try:
            validated_doc_uuid = uuid.UUID(document_id)
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid document_id")

        # assessment_items may store document_id with hyphens (36 chars) or without (32 chars)
        # depending on how the row was created. Try both formats.
        doc_id_hyphenated = str(validated_doc_uuid)
        doc_id_plain = validated_doc_uuid.hex

        # When document_id is provided, rebuild query WITHOUT is_active filter
        # so that soft-deleted items from previous batches are still returned
        if lesson_plan_id:
            try:
                link_check = await db.execute(
                    select(func.count(AssessmentItem.id)).where(
                        AssessmentItem.document_id.in_([doc_id_hyphenated, doc_id_plain]),
                        AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id),
                    )
                )
                linked_count = link_check.scalar() or 0
                if linked_count == 0:
                    lesson_plan_id = None
            except (ValueError, TypeError, AttributeError):
                pass

        # Build query with document_id but WITHOUT is_active filter
        q = select(AssessmentItem).where(
            AssessmentItem.document_id.in_([doc_id_hyphenated, doc_id_plain])
        )
        if lesson_plan_id:
            q = q.where(AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id))

        # Check if teacher_id filter excludes all items — if so, skip it
        count_with_teacher = await db.execute(
            select(func.count()).select_from(
                q.where(AssessmentItem.teacher_id == teacher.id).subquery()
            )
        )
        if (count_with_teacher.scalar() or 0) == 0:
            logger.info(
                "KRU: get_assessment_items - no items with teacher_id filter, skipping it (document_id=%s)",
                document_id
            )
            use_teacher_filter = False
        else:
            q = q.where(AssessmentItem.teacher_id == teacher.id)

    if academic_context_id:
        try:
            ctx_uuid = uuid.UUID(academic_context_id)
            q = q.join(LessonPlan, AssessmentItem.lesson_plan_id == LessonPlan.id)
            q = q.where(LessonPlan.academic_context_id == ctx_uuid)
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(status_code=400, detail="Invalid academic_context_id")

    if assessment_type:
        try:
            q = q.where(AssessmentItem.assessment_type == AssessmentType(assessment_type))
        except ValueError:
            pass

    if source_type:
        q = q.where(AssessmentItem.source_type == source_type)

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar() or 0

    # Diagnostic: Log query result count
    logger.info(
        "KRU: get_assessment_items query result - total=%d, document_id=%s, teacher_id=%s",
        total, document_id, teacher.id
    )

    q = q.order_by(AssessmentItem.position_in_lesson).offset((page - 1) * size).limit(size)
    res = await db.execute(q)
    items_db = res.scalars().all()

    # Diagnostic: Log actual items returned
    logger.info(
        "KRU: get_assessment_items fetched %d items (page=%d, size=%d), sample=%s",
        len(items_db), page, size,
        {"id": str(items_db[0].id), "doc_id": items_db[0].document_id, "teacher_id": str(items_db[0].teacher_id)} if items_db else "(empty)"
    )

    items = [
        {
            "id": str(a.id),
            "lesson_plan_id": str(a.lesson_plan_id) if a.lesson_plan_id else None,
            # academic_context_id is not a column on AssessmentItem; it lives
            # on the parent LessonPlan. We batch-resolve it below so consumers
            # (e.g. PendingTasks workspace links) can navigate to the course
            # without an extra round-trip. None when the item has no lesson
            # plan or the lesson plan has no academic_context_id.
            "academic_context_id": None,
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
            "source_type": a.source_type,
            # P13-followup: image provenance for rendering in card/preview.
            # ``raw_extracted_json`` carries the full wave2 item dict (including
            # ``images`` from the deterministic parser). ``parent_image_url`` is
            # set by ``_save_wave2_exam_items`` when the first image is present.
            "images": ((a.raw_extracted_json or {}).get("images") or []),
            "parent_image_url": getattr(a, 'parent_image_url', None),
            # Part/section info — backfilled from ExamBatch.structured_json.parts
            # below when available. None when the exam has no detected parts.
            "part_no": None,
            "part_title": None,
            "part_instruction": None,
        }
        for a in items_db
    ]

    # Batch-resolve academic_context_id for each item via its LessonPlan.
    # AssessmentItem has no academic_context_id column; the course context
    # lives on LessonPlan. Without this, PendingTasks cannot build a working
    # `?course=` link for pending exam items.
    lp_ids_for_ctx = {
        uuid.UUID(it["lesson_plan_id"])
        for it in items
        if it.get("lesson_plan_id")
    }
    if lp_ids_for_ctx:
        ctx_res = await db.execute(
            select(LessonPlan.id, LessonPlan.academic_context_id).where(
                LessonPlan.id.in_(lp_ids_for_ctx)
            )
        )
        ctx_map: Dict[str, Optional[str]] = {
            str(lp_id): (str(ac_ctx) if ac_ctx else None)
            for lp_id, ac_ctx in ctx_res.all()
        }
        for it in items:
            lp_id = it.get("lesson_plan_id")
            if lp_id and lp_id in ctx_map:
                it["academic_context_id"] = ctx_map[lp_id]

    # P13-followup: backfill images for legacy items extracted before this
    # change. Walk the most recent ExamBatch for the document and merge
    # ``structured_json.questions[].images`` by ``question_no`` (fallback to
    # ``position_in_lesson``). Only fills items that have no images yet.
    if document_id and items:
        try:
            # ExamBatch.document_id is UUID(as_uuid=True) but stored in plain
            # hex format in SQLite. Use raw SQL to bypass ORM type conversion.
            doc_uuid_bf = uuid.UUID(document_id)
            from sqlalchemy import text as sa_text
            batch_res = await db.execute(
                sa_text(
                    "SELECT structured_json FROM exam_batches "
                    "WHERE document_id IN (:dashed, :plain) "
                    "ORDER BY created_at DESC LIMIT 1"
                ),
                {"dashed": str(doc_uuid_bf), "plain": doc_uuid_bf.hex},
            )
            batch_row = batch_res.fetchone()
            if batch_row and batch_row[0]:
                sj = batch_row[0] if isinstance(batch_row[0], dict) else json.loads(batch_row[0])
                structured_qs = (sj or {}).get("questions") or []
                # Index by question_no then by position for fallback matching
                by_qno: Dict[Any, Dict[str, Any]] = {}
                by_pos: Dict[int, Dict[str, Any]] = {}
                for sq in structured_qs:
                    imgs = sq.get("images") or []
                    if not imgs:
                        continue
                    qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
                    pos = sq.get("global_q") or qno
                    if qno is not None:
                        by_qno[qno] = sq
                    if pos is not None:
                        try:
                            by_pos[int(pos)] = sq
                        except (TypeError, ValueError):
                            pass
                for it in items:
                    if it.get("images"):
                        continue
                    qno = it.get("question_no")
                    pos = it.get("position_in_lesson")
                    src = by_qno.get(qno) if qno is not None else None
                    if not src and pos is not None:
                        try:
                            src = by_pos.get(int(pos))
                        except (TypeError, ValueError):
                            pass
                    if src:
                        imgs = src.get("images") or []
                        if imgs:
                            it["images"] = imgs
                            if not it.get("parent_image_url") and imgs:
                                it["parent_image_url"] = imgs[0]
        except Exception as e:
            logger.warning("KRU: get_assessment_items image backfill failed: %s", e)

    obec_coverage = None
    parts_summary = None
    if document_id:
        try:
            doc_uuid = uuid.UUID(document_id)
            doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
            doc = doc_res.scalar_one_or_none()
            if doc and doc.doc_metadata:
                obec_coverage = doc.doc_metadata.get("obec_coverage")
                parts_summary = doc.doc_metadata.get("parts")
                logger.info("KRU: get_assessment_items - doc found=%s, doc_metadata_keys=%s", doc is not None, list(doc.doc_metadata.keys()) if doc.doc_metadata else None)
            else:
                logger.warning("KRU: get_assessment_items - doc not found or no metadata, doc=%s, has_metadata=%s", doc is not None, doc.doc_metadata is not None if doc else False)
        except Exception as e:
            logging.warning(f"Failed to load obec_coverage from document metadata: {e}")

    # Backfill part_no/part_title/part_instruction on each item from the most
    # recent ExamBatch.structured_json for this document. The deterministic
    # parser groups questions into parts (Part 1 : Choose the correct answer.)
    # but that info is not stored on AssessmentItem directly — we reconstruct
    # the mapping here so the frontend can render section headings in the
    # preview paper, review cards, and exam table.
    if document_id and items:
        try:
            # ExamBatch.document_id is a UUID(as_uuid=True) column, but the
            # data is stored in plain hex format (32 chars, no dashes) in
            # SQLite. The ORM's UUID type normalizes query params to dashed
            # format, which doesn't match. Use raw SQL to compare strings.
            doc_uuid_bf = uuid.UUID(document_id)
            from sqlalchemy import text as sa_text
            batch_res = await db.execute(
                sa_text(
                    "SELECT structured_json FROM exam_batches "
                    "WHERE document_id IN (:dashed, :plain) "
                    "ORDER BY created_at DESC LIMIT 1"
                ),
                {"dashed": str(doc_uuid_bf), "plain": doc_uuid_bf.hex},
            )
            batch_row = batch_res.fetchone()
            if batch_row and batch_row[0]:
                structured = batch_row[0] if isinstance(batch_row[0], dict) else json.loads(batch_row[0])
                structured_parts = structured.get("parts") or []
                qno_to_part: Dict[Any, Dict[str, Any]] = {}
                for p in structured_parts:
                    part_info = {
                        "part_no": p.get("part_no"),
                        "part_title": p.get("part_title"),
                        "part_instruction": p.get("instructions"),
                    }
                    for sq in (p.get("questions") or []):
                        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
                        if qno is not None and qno not in qno_to_part:
                            qno_to_part[qno] = part_info
                for it in items:
                    qno = it.get("question_no")
                    pos = it.get("position_in_lesson")
                    part_info = qno_to_part.get(qno) if qno is not None else None
                    if not part_info and pos is not None:
                        part_info = qno_to_part.get(pos)
                    if part_info:
                        it["part_no"] = part_info.get("part_no")
                        it["part_title"] = part_info.get("part_title")
                        it["part_instruction"] = part_info.get("part_instruction")
                if not parts_summary and structured_parts:
                    parts_summary = [
                        {
                            "part_no": p.get("part_no"),
                            "part_title": p.get("part_title"),
                            "instructions": p.get("instructions"),
                        }
                        for p in structured_parts
                        if p.get("part_title") or p.get("instructions")
                    ]
        except Exception as e:
            logger.warning("KRU: get_assessment_items part backfill failed: %s", e)

    logger.info(
        "KRU: get_assessment_items - document_id=%s, items_count=%d, obec_coverage_present=%s, sample_item=%s",
        document_id, len(items), bool(obec_coverage),
        items[0] if items else "(empty)"
    )

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
        "obec_coverage": obec_coverage,
        "parts": parts_summary,
    }


# ── Document image asset serving (P13-followup) ──────────────────────────────
# Serves optimized image files extracted from DOCX/PDF so the frontend can
# render them in the exam card / preview via the Next.js proxy without a
# separate StaticFiles mount. Auth is the same cookie/Bearer flow used by the
# rest of the KRU endpoints; access is scoped through the document's project.

@router.get("/documents/{document_id}/assets/{filename}")
async def get_document_asset(
    document_id: str,
    filename: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """Serve an optimized image asset belonging to a document.

    Security:
    - ``filename`` is sanitized via ``os.path.basename`` so path traversal
      (e.g. ``../../etc/passwd``) is rejected.
    - The document must exist and the caller must have access to its project
      (``validate_project_access``).
    - A ``DocumentAsset`` row matching the document (both UUID formats) and
      filename must exist — this prevents serving arbitrary files from the
      uploads directory.
    """
    # Path traversal guard: filename must be a bare basename
    if not filename or os.path.basename(filename) != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    try:
        doc_uuid = uuid.UUID(document_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid document_id")

    doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
    doc = doc_res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Scope check via project ownership
    if doc.project_id:
        await validate_project_access(str(doc.project_id), current_user, db)

    # Look up the DocumentAsset row. DocumentAsset.document_id is a UUID
    # column, so a single equality query suffices (no both-format dance needed
    # — that's only for AssessmentItem.document_id which is String(36)).
    asset_res = await db.execute(
        select(DocumentAsset).where(
            and_(
                DocumentAsset.document_id == doc_uuid,
                DocumentAsset.file_path.like(f"%/{filename}"),
            )
        ).limit(1)
    )
    asset = asset_res.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found for this document")

    # Resolve the on-disk file. Asset file_path is stored as
    # ``uploads/images/<filename>`` (forward slashes) relative to the backend
    # working directory.
    rel_path = asset.file_path
    # Normalize to OS path and guard again against escaping uploads/
    abs_path = os.path.abspath(rel_path)
    uploads_root = os.path.abspath("uploads")
    if not abs_path.startswith(uploads_root + os.sep) and abs_path != uploads_root:
        raise HTTPException(status_code=400, detail="Invalid asset path")
    if not os.path.exists(abs_path) or not os.path.isfile(abs_path):
        raise HTTPException(status_code=404, detail="Asset file missing on disk")

    media_type = asset.mime_type or "application/octet-stream"
    return FileResponse(abs_path, media_type=media_type, filename=filename)


@router.get("/documents/{document_id}/original")
async def get_document_original(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """Serve the original uploaded file for a document (lesson plan / exam).

    Used by the analytics data-browser "แผนการสอน" tab so a teacher can
    re-download the source .docx/.pdf they uploaded. Same security model as
    ``get_document_asset``: caller must own the document's project, and the
    on-disk path must resolve inside ``uploads/``.

    Unlike the asset endpoint, this serves the original file referenced by
    ``Document.file_path`` (the raw upload), not an extracted image asset.
    """
    try:
        doc_uuid = uuid.UUID(document_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid document_id")

    doc_res = await db.execute(select(Document).where(Document.id == doc_uuid))
    doc = doc_res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.is_deleted:
        raise HTTPException(status_code=404, detail="Document not found")

    # Scope check via project ownership (same as get_document_asset).
    if doc.project_id:
        await validate_project_access(str(doc.project_id), current_user, db)

    rel_path = doc.file_path
    if not rel_path:
        raise HTTPException(status_code=404, detail="Document has no stored file")
    abs_path = os.path.abspath(rel_path)
    uploads_root = os.path.abspath("uploads")
    # Path traversal guard: resolved path must live under uploads/.
    if not abs_path.startswith(uploads_root + os.sep) and abs_path != uploads_root:
        raise HTTPException(status_code=400, detail="Invalid file path")
    if not os.path.exists(abs_path) or not os.path.isfile(abs_path):
        raise HTTPException(status_code=404, detail="Original file missing on disk")

    # Derive a friendly download filename from the stored metadata if present,
    # else fall back to the basename of the on-disk file.
    filename = doc.filename or os.path.basename(abs_path)
    # Best-effort media type from extension.
    ext = os.path.splitext(filename)[1].lower()
    media_type = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".doc": "application/msword",
        ".txt": "text/plain",
    }.get(ext, "application/octet-stream")

    logger.info(
        "[DOC-ORIGINAL] user=%s doc=%s filename=%s",
        current_user.id, doc_uuid, filename,
    )
    return FileResponse(abs_path, media_type=media_type, filename=filename)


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
        logger.warning("KRU: assessments query failed: %s", e)
        return {"items": [], "total": 0}


# ── HITL: per-item edit + review finalize (P4) ───────────────────────────────

@router.patch("/assessment-items/{item_id}")
async def update_assessment_item(
    item_id: str,
    payload: AssessmentItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Human-in-the-loop: edit a single extracted assessment item.

    Only the fields provided in the payload are updated. The item must belong
    to the current teacher's scope (is_active + teacher ownership).
    """
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid assessment item id")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(AssessmentItem).where(
            and_(
                AssessmentItem.id == item_uuid,
                AssessmentItem.is_active == True,
                AssessmentItem.teacher_id == teacher.id,
            )
        )
    )
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    updates = payload.model_dump(exclude_none=True)
    for field, value in updates.items():
        if hasattr(item, field):
            setattr(item, field, value)
    item.updated_at = datetime.now(timezone.utc)
    # edited content → back to pending_review unless it was already verified
    if item.review_status == "needs_review":
        item.review_status = "pending_review"
    await db.commit()
    await db.refresh(item)

    return {
        "id": str(item.id),
        "question_no": item.question_no,
        "question_body": item.question_body,
        "question_type_v2": item.question_type_v2,
        "choices": item.choices,
        "bloom_level": item.bloom_level,
        "difficulty_label": item.difficulty_label,
        "review_status": item.review_status,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@router.post("/assessment-items/{item_id}/finalize-review")
async def finalize_assessment_item_review(
    item_id: str,
    payload: FinalizeReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Transition a single item's review_status (pending_review → verified etc.)."""
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid assessment item id")

    status = payload.status
    if status not in ("verified", "needs_review", "pending_review"):
        raise HTTPException(status_code=422, detail="status must be verified|needs_review|pending_review")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    res = await db.execute(
        select(AssessmentItem).where(
            and_(
                AssessmentItem.id == item_uuid,
                AssessmentItem.is_active == True,
                AssessmentItem.teacher_id == teacher.id,
            )
        )
    )
    item = res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    item.review_status = status
    item.updated_at = datetime.now(timezone.utc)
    if status == "verified":
        item.verified_at = datetime.now(timezone.utc)
        item.reviewed_by = current_user.id
    await db.commit()
    await db.refresh(item)

    return {
        "id": str(item.id),
        "review_status": item.review_status,
        "verified_at": item.verified_at.isoformat() if item.verified_at else None,
        "reviewed_by": str(item.reviewed_by) if item.reviewed_by else None,
    }


@router.post("/assessment-items/batch-finalize-review")
async def batch_finalize_assessment_review(
    item_ids: List[str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Bulk transition: mark all item ids as verified (single review pass)."""
    if not item_ids:
        raise HTTPException(status_code=422, detail="item_ids is required")

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    uuids = []
    for raw in item_ids:
        try:
            uuids.append(uuid.UUID(raw))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid item id: {raw}")

    res = await db.execute(
        select(AssessmentItem).where(
            and_(
                AssessmentItem.id.in_(uuids),
                AssessmentItem.is_active == True,
                AssessmentItem.teacher_id == teacher.id,
            )
        )
    )
    items = res.scalars().all()
    now = datetime.now(timezone.utc)
    for item in items:
        item.review_status = "verified"
        item.verified_at = now
        item.reviewed_by = current_user.id
        item.updated_at = now
    await db.commit()

    return {"updated": len(items), "requested": len(uuids)}


# ── Export: clean .docx + round-trip re-import (P5) ─────────────────────────

@router.post("/exam-items/export-docx")
async def export_exam_items_docx(
    batch_id: Optional[str] = Form(None),
    document_id: Optional[str] = Form(None),
    lesson_plan_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """Export extracted assessment items as a clean .docx (renderToDocx port).

    Filters by extraction_batch_id (preferred) or document_id/lesson_plan_id.
    Questions render with body + borderless 2-column options; instructions and
    parts come from the batch structured_json when available (Decision A1).
    """
    from fastapi.responses import Response

    school, teacher = await _get_or_create_school_teacher(db, current_user)
    q = select(AssessmentItem).where(
        and_(
            AssessmentItem.is_active == True,
            AssessmentItem.teacher_id == teacher.id,
        )
    )
    if batch_id:
        try:
            q = q.where(AssessmentItem.extraction_batch_id == uuid.UUID(batch_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid batch_id")
    elif document_id:
        q = q.where(AssessmentItem.document_id.in_([document_id, uuid.UUID(document_id).hex]))
    elif lesson_plan_id:
        try:
            q = q.where(AssessmentItem.lesson_plan_id == uuid.UUID(lesson_plan_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")
    else:
        raise HTTPException(status_code=422, detail="batch_id, document_id, or lesson_plan_id required")

    q = q.order_by(AssessmentItem.question_no, AssessmentItem.position_in_lesson)
    res = await db.execute(q)
    items = res.scalars().all()

    if not items:
        raise HTTPException(status_code=404, detail="No assessment items found")

    title = "ชุดข้อสอบ"
    instructions = ""
    parts = None
    if batch_id:
        try:
            batch_res = await db.execute(
                select(ExamBatch).where(ExamBatch.id == uuid.UUID(batch_id))
            )
            batch = batch_res.scalar_one_or_none()
            if batch:
                structured = batch.structured_json or {}
                title = structured.get("title") or batch.source_filename or title
                instructions = structured.get("instructions") or ""
                parts = structured.get("parts")
        except Exception as e:
            logger.warning("Export: could not load batch structured_json: %s", e)

    questions = [
        {
            "no": it.question_no or (idx + 1),
            "question_body": it.question_body or it.question_text,
            "choices": (it.choices if isinstance(it.choices, list) else []) or (it.options or []),
            "images": [it.parent_image_b64] if it.parent_image_b64 else [],
        }
        for idx, it in enumerate(items)
    ]

    content = export_exam_docx(
        title=title,
        instructions=instructions,
        parts=parts,
        questions=questions if not parts else None,
    )
    filename = f"exam_export_{batch_id or document_id or lesson_plan_id}.docx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/reimport-docx")
async def reimport_edited_docx(
    file: UploadFile = File(...),
    document_id: Optional[str] = Form(None),
    batch_id: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Docx round-trip (Layer 4): teacher edits the exported .docx in Word,
    re-uploads it, and we diff/merge against the saved items by
    question_body_hash — changed questions update in place (same id),
    identical questions stay untouched, new questions are created, and removed
    questions are reported (not deleted) for the reviewer to confirm.
    """
    from plugins.kru.docx_payload import docx_to_payload as _docx_to_payload
    from plugins.kru.document_processor import extract_text_from_path
    import tempfile, os, asyncio

    content = await validate_upload_file(file)
    suffix = Path(file.filename).suffix.lower()
    if suffix != ".docx":
        raise HTTPException(status_code=422, detail="reimport supports .docx only")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        payload, _ = await asyncio.to_thread(_docx_to_payload, tmp_path, "exam")
        structured = payload.get("structured_json") or {}
        incoming = structured.get("questions") or []

        school, teacher = await _get_or_create_school_teacher(db, current_user)
        q = select(AssessmentItem).where(
            and_(
                AssessmentItem.is_active == True,
                AssessmentItem.teacher_id == teacher.id,
            )
        )
        if batch_id:
            try:
                q = q.where(AssessmentItem.extraction_batch_id == uuid.UUID(batch_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid batch_id")
        elif document_id:
            q = q.where(AssessmentItem.document_id.in_([document_id, uuid.UUID(document_id).hex]))
        else:
            raise HTTPException(status_code=422, detail="batch_id or document_id required")

        res = await db.execute(q)
        existing = res.scalars().all()
        existing_by_hash: Dict[str, AssessmentItem] = {}
        for it in existing:
            if it.question_body_hash:
                existing_by_hash[it.question_body_hash] = it

        updated = []
        created = []
        unchanged = 0
        for idx, qs in enumerate(incoming):
            body = (qs.get("question") or "").strip()
            if not body:
                continue
            q_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
            choices = qs.get("options") or []
            match = existing_by_hash.get(q_hash)
            if match:
                # In-place update of edited fields (id preserved)
                changes = []
                if (match.question_body or "").strip() != body:
                    match.question_body = body
                    changes.append("question_body")
                new_choices = [str(c) for c in choices]
                old_choices = match.choices if isinstance(match.choices, list) else []
                if [str(c) for c in old_choices] != new_choices:
                    match.choices = new_choices
                    changes.append("choices")
                if changes:
                    match.updated_at = datetime.now(timezone.utc)
                    if match.review_status == "verified":
                        match.review_status = "pending_review"
                    updated.append({"id": str(match.id), "question_no": match.question_no or idx + 1,
                                    "changes": changes})
                else:
                    unchanged += 1
            else:
                new_item = AssessmentItem(
                    teacher_id=teacher.id,
                    title=f"Question {idx + 1}",
                    question_text=body,
                    question_body=body,
                    question_no=qs.get("part_q_no") or idx + 1,
                    choices=[str(c) for c in choices],
                    question_type_v2="MULTIPLE_CHOICE",
                    source_type="exam",
                    assessment_type=AssessmentType.SUMMATIVE,
                    question_body_hash=q_hash,
                    review_status="pending_review",
                    extraction_batch_id=uuid.UUID(batch_id) if batch_id else None,
                )
                db.add(new_item)
                await db.flush()
                created.append({"id": str(new_item.id), "question_no": new_item.question_no})

        await db.commit()

        existing_hashes = {it.question_body_hash for it in existing if it.question_body_hash}
        incoming_hashes = set()
        for qs in incoming:
            body = (qs.get("question") or "").strip()
            if body:
                incoming_hashes.add(hashlib.sha256(body.encode("utf-8")).hexdigest())
        removed_candidates = [
            {"id": str(it.id), "question_no": it.question_no, "question_body": (it.question_body or "")[:80]}
            for it in existing
            if it.question_body_hash and it.question_body_hash not in incoming_hashes
        ]

        return {
            "incoming_questions": len(incoming),
            "unchanged": unchanged,
            "updated": updated,
            "created": created,
            "removed_candidates": removed_candidates,
            "message": "นำเข้าไฟล์ที่แก้ไขแล้ว — ตรวจสอบ removed_candidates ก่อนยืนยันการลบ",
        }
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ── Student Performance endpoints ─────────────────────────────────────────────

@router.get("/student-performances")
async def get_student_performances(
    lesson_plan_id: Optional[str] = Query(None),
    assessment_item_id: Optional[str] = Query(None),
    academic_context_id: Optional[str] = Query(None, description="Filter via LessonPlan.academic_context_id"),
    anonymized: bool = Query(True, description="Return anonymized student IDs"),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Return student performance records with strengths/weaknesses analysis."""
    try:
        school, teacher = await _get_or_create_school_teacher(db, current_user)
        q = (
            select(StudentPerformance, Student)
            .outerjoin(Student, StudentPerformance.student_id == Student.id)
            .join(LessonPlan, StudentPerformance.lesson_plan_id == LessonPlan.id, isouter=True)
            .where(
                and_(
                    StudentPerformance.is_active == True,
                    or_(
                        LessonPlan.teacher_id == teacher.id,
                        LessonPlan.id.is_(None),
                    ),
                )
            )
        )

        if lesson_plan_id:
            try:
                q = q.where(StudentPerformance.lesson_plan_id == uuid.UUID(lesson_plan_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid lesson_plan_id")

        if academic_context_id:
            try:
                ctx_uuid = uuid.UUID(academic_context_id)
                q = q.where(
                    and_(LessonPlan.academic_context_id == ctx_uuid, LessonPlan.is_active == True)
                )
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid academic_context_id")

        if assessment_item_id:
            try:
                q = q.where(StudentPerformance.assessment_item_id == uuid.UUID(assessment_item_id))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid assessment_item_id")

        total_res = await db.execute(select(func.count()).select_from(q.subquery()))
        total = total_res.scalar() or 0

        q = q.order_by(StudentPerformance.assessment_date.desc()).offset((page - 1) * size).limit(size)
        res = await db.execute(q)
        rows = res.all()

        perfs = [r[0] for r in rows]
        scores = [p.score for p in perfs if p.score is not None]
        avg_score = round(sum(scores) / len(scores), 2) if scores else None
        max_score = max(scores) if scores else None
        min_score = min(scores) if scores else None

        items = []
        for p, stud in rows:
            anon_id = (stud.anonymized_id if stud and stud.anonymized_id else f"STD-{str(p.student_id)[:8].upper()}") if anonymized else str(p.student_id)
            items.append({
                "id": str(p.id),
                "student_id": anon_id,
                "raw_student_id": str(p.student_id),
                "anonymized_id": stud.anonymized_id if stud else None,
                "encrypted_name": stud.encrypted_name if stud else None,
                "encryption_key_version": stud.encryption_key_version if stud else 1,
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
        logger.warning("KRU: student-performances query failed: %s", e)
        return {
            "items": [], "total": 0, "page": page, "size": size,
            "stats": {"avg_score": None, "max_score": None, "min_score": None, "count": 0},
        }
