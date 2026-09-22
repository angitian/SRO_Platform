# -*- coding: utf-8 -*-
"""Helper functions for score upload, analytics, and report endpoints."""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from plugins.kru.models import (
    Student, StudentPerformance, Classroom, Teacher, PerformanceLevel,
    ExamBatch, AssessmentItem,
)

logger = logging.getLogger(__name__)


async def _get_classroom_students(
    db: AsyncSession,
    teacher: Teacher,
    classroom_id: str,
) -> List[Dict[str, Any]]:
    """Fetch active students for a classroom."""
    try:
        cls_res = await db.execute(
            select(Classroom).where(
                and_(
                    Classroom.id == UUID(classroom_id),
                    Classroom.teacher_id == teacher.id,
                )
            )
        )
        cls = cls_res.scalar_one_or_none()
        if not cls:
            raise HTTPException(status_code=404, detail="Classroom not found")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    result = await db.execute(
        select(Student).where(
            and_(
                Student.classroom == cls.name,
                Student.teacher_id == teacher.id,
                Student.school_id == teacher.school_id,
                Student.is_active == True,
            )
        ).order_by(Student.created_at.asc())
    )
    students = result.scalars().all()
    return [
        {
            "id": str(s.id),
            "anonymized_id": s.anonymized_id or "",
            "encrypted_name": s.encrypted_name or "",
            "encrypted_student_id": s.encrypted_student_id or "",
            "encryption_key_version": s.encryption_key_version or 1,
            "classroom": s.classroom or "",
            "grade_level": s.grade_level or 0,
        }
        for s in students
    ]


async def _get_exam_batch_items(
    db: AsyncSession,
    teacher: Teacher,
    exam_batch_id: str,
) -> List[Dict[str, Any]]:
    """Fetch AssessmentItems for a given ExamBatch, ordered by question_no.

    Verifies teacher ownership of the exam batch before returning items.
    """
    try:
        batch_uuid = UUID(exam_batch_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid exam_batch_id")

    # Verify teacher owns this exam batch
    # ExamBatch.teacher_id stores User.id; teacher.user_id is the same User.id
    batch_res = await db.execute(
        select(ExamBatch).where(
            and_(
                ExamBatch.id == batch_uuid,
                ExamBatch.teacher_id == teacher.user_id,
            )
        )
    )
    batch = batch_res.scalar_one_or_none()
    if not batch:
        raise HTTPException(status_code=403, detail="Exam batch not found or not owned by teacher")

    result = await db.execute(
        select(AssessmentItem).where(
            and_(
                AssessmentItem.extraction_batch_id == batch_uuid,
                AssessmentItem.is_active == True,
            )
        ).order_by(AssessmentItem.question_no)
    )
    items = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "question_no": a.question_no or (idx + 1),
            "title": a.title or f"Item {a.question_no or idx + 1}",
            "max_points": float(a.max_points or 1.0),
            "bloom_level": a.bloom_level,
            "obec_indicators": a.obec_indicators if a.obec_indicators else [],
            "lesson_plan_id": str(a.lesson_plan_id) if a.lesson_plan_id else None,
            "learning_objective_id": str(a.learning_objective_id) if a.learning_objective_id else None,
        }
        for idx, a in enumerate(items)
    ]


def _suggest_mappings(
    score_cols: List[str],
    assessment_items: List[Dict[str, Any]],
) -> Dict[str, str]:
    """Auto-suggest column mappings by matching question numbers in column names."""
    import re as _re
    suggestions: Dict[str, str] = {}

    col_qnums: List[tuple] = []
    for col in score_cols:
        col_lower = str(col).lower().strip()
        m = _re.search(r'(?:q|question|item|#)?\s*(\d+)', col_lower)
        if m:
            col_qnums.append((col, int(m.group(1))))
        else:
            col_qnums.append((col, None))

    used_cols = set()
    for item in assessment_items:
        q_no = item.get("question_no")
        if q_no is None:
            continue
        for col, qn in col_qnums:
            if qn == q_no and col not in used_cols:
                suggestions[item["id"]] = col
                used_cols.add(col)
                break

    remaining_cols = [c for c in score_cols if c not in used_cols]
    remaining_items = [item for item in assessment_items if item["id"] not in suggestions]
    for item, col in zip(remaining_items, remaining_cols):
        suggestions[item["id"]] = col

    return suggestions


def _calc_performance_level(pct: float) -> PerformanceLevel:
    """Calculate performance level from percentage."""
    if pct >= 80:
        return PerformanceLevel.EXCELLENT
    elif pct >= 70:
        return PerformanceLevel.GOOD
    elif pct >= 60:
        return PerformanceLevel.SATISFACTORY
    elif pct >= 50:
        return PerformanceLevel.NEEDS_IMPROVEMENT
    else:
        return PerformanceLevel.UNSATISFACTORY


async def _upsert_total_score(
    db: AsyncSession,
    r: Dict[str, Any],
    pct: float,
    perf_level: PerformanceLevel,
    composite_token: str,
    classroom_token: str,
    grade_level: int,
    academic_year: str,
    now: datetime,
    lesson_plan_id: Optional[str] = None,
) -> int:
    """Upsert total StudentPerformance record. Returns 1 if new record created, 0 if updated.

    Matches on student_id + classroom + academic_year + assessment_item_id IS NULL + assessment_date
    so that Pre-test and Post-test uploads create separate records.
    """
    existing_res = await db.execute(
        select(StudentPerformance).where(
            and_(
                StudentPerformance.student_id == UUID(r["student_id"]),
                StudentPerformance.classroom_token == classroom_token,
                StudentPerformance.academic_year == academic_year,
                StudentPerformance.assessment_item_id.is_(None),
                StudentPerformance.assessment_date == now,
                StudentPerformance.is_active == True,
            )
        ).limit(1)
    )
    existing = existing_res.scalar_one_or_none()

    lp_uuid = UUID(lesson_plan_id) if lesson_plan_id else None

    if existing:
        existing.score = r["total_score"]
        existing.max_score = r["max_score"]
        existing.percentage = round(pct, 1)
        existing.performance_level = perf_level
        existing.composite_token = composite_token
        if lp_uuid:
            existing.lesson_plan_id = lp_uuid
        return 0
    else:
        perf = StudentPerformance(
            student_id=UUID(r["student_id"]),
            score=r["total_score"],
            max_score=r["max_score"],
            percentage=round(pct, 1),
            performance_level=perf_level,
            assessment_date=now,
            is_active=True,
            composite_token=composite_token,
            grade_level=grade_level,
            classroom_token=classroom_token,
            academic_year=academic_year,
            subject_code="",
            lesson_plan_id=lp_uuid,
        )
        db.add(perf)
        return 1


async def _upsert_item_scores(
    db: AsyncSession,
    r: Dict[str, Any],
    item_lp_map: Dict[str, Optional[str]],
    composite_token: str,
    classroom_token: str,
    grade_level: int,
    academic_year: str,
    now: datetime,
    item_lo_map: Optional[Dict[str, Optional[str]]] = None,
) -> None:
    """Upsert per-item StudentPerformance records."""
    for isc in r.get("item_scores", []):
        ai_id = isc.get("assessment_item_id")
        if not ai_id:
            continue
        item_score = isc.get("score", 0.0)
        item_max = isc.get("max_points", 1.0)
        item_pct = (item_score / item_max * 100) if item_max > 0 else 0
        item_level = _calc_performance_level(item_pct)

        lp_id_str = item_lp_map.get(str(ai_id))
        try:
            lp_uuid = UUID(lp_id_str) if lp_id_str else None
        except (ValueError, TypeError):
            lp_uuid = None
        try:
            ai_uuid = UUID(str(ai_id))
        except (ValueError, TypeError):
            continue

        lo_id_str = item_lo_map.get(str(ai_id)) if item_lo_map else None
        try:
            lo_uuid = UUID(lo_id_str) if lo_id_str else None
        except (ValueError, TypeError):
            lo_uuid = None

        existing_res = await db.execute(
            select(StudentPerformance).where(
                and_(
                    StudentPerformance.student_id == UUID(r["student_id"]),
                    StudentPerformance.assessment_item_id == ai_uuid,
                    StudentPerformance.classroom_token == classroom_token,
                    StudentPerformance.academic_year == academic_year,
                    StudentPerformance.is_active == True,
                )
            ).limit(1)
        )
        existing = existing_res.scalar_one_or_none()

        if existing:
            existing.score = item_score
            existing.max_score = item_max
            existing.percentage = round(item_pct, 1)
            existing.performance_level = item_level
            existing.assessment_date = now
            if lp_uuid:
                existing.lesson_plan_id = lp_uuid
            if lo_uuid:
                existing.learning_objective_id = lo_uuid
        else:
            item_perf = StudentPerformance(
                student_id=UUID(r["student_id"]),
                assessment_item_id=ai_uuid,
                lesson_plan_id=lp_uuid,
                learning_objective_id=lo_uuid,
                score=item_score,
                max_score=item_max,
                percentage=round(item_pct, 1),
                performance_level=item_level,
                assessment_date=now,
                is_active=True,
                composite_token=composite_token,
                grade_level=grade_level,
                classroom_token=classroom_token,
                academic_year=academic_year,
                subject_code="",
            )
            db.add(item_perf)


async def _fetch_course_indicators(db: AsyncSession, academic_context_id) -> list:
    """Fetch OBEC course indicators for enrichment."""
    from plugins.kru.models import AcademicContext
    c_res = await db.execute(
        select(AcademicContext).where(AcademicContext.id == academic_context_id)
    )
    context = c_res.scalar_one_or_none()
    if context and context.subject_area and context.grade_level:
        try:
            from plugins.kru.obec_db import get_indicators as get_obec_indicators
            grade_num = context.grade_level
            if 1 <= grade_num <= 6:
                grade_str = f"ป.{grade_num}"
            else:
                grade_str = f"ม.{grade_num - 6}"
            return await asyncio.to_thread(
                get_obec_indicators, subject_area=context.subject_area, grade_level=grade_str
            )
        except Exception as e:
            logger.warning(f"Failed to fetch course indicators for mapping: {e}")
    return []


async def _fetch_assessment_items_tiered(db: AsyncSession, report) -> list:
    """Fetch AssessmentItems using 3-tier fallback strategy."""
    # Tier 1: Direct match by exam_batch_id
    ai_result = await db.execute(
        select(AssessmentItem).where(
            and_(
                AssessmentItem.extraction_batch_id == report.exam_batch_id,
                AssessmentItem.is_active == True,
            )
        ).order_by(AssessmentItem.question_no)
    )
    ai_list = ai_result.scalars().all()

    # Tier 2: Document fallback
    if not ai_list and report.exam_batch_id:
        from plugins.kru.models import ExamBatch
        eb_res = await db.execute(
            select(ExamBatch).where(ExamBatch.id == report.exam_batch_id)
        )
        exam_batch = eb_res.scalar_one_or_none()
        if exam_batch and exam_batch.document_id:
            doc_id = exam_batch.document_id
            logger.warning(
                f"[BATCH MISMATCH] Report direct query (batch: {report.exam_batch_id}) returned 0 items. "
                f"Falling back to Tier 2: document_id={doc_id}"
            )
            ai_result = await db.execute(
                select(AssessmentItem).where(
                    and_(
                        AssessmentItem.document_id == doc_id,
                        AssessmentItem.is_active == True,
                    )
                ).order_by(AssessmentItem.question_no)
            )
            ai_list = ai_result.scalars().all()

    # Tier 3: Context fallback
    if not ai_list:
        lesson_plan_id = None
        exam_batch = None
        if report.exam_batch_id:
            from plugins.kru.models import ExamBatch
            eb_res = await db.execute(
                select(ExamBatch).where(ExamBatch.id == report.exam_batch_id)
            )
            exam_batch = eb_res.scalar_one_or_none()
        if exam_batch and exam_batch.lesson_plan_id:
            lesson_plan_id = exam_batch.lesson_plan_id

        lp_ids = []
        if lesson_plan_id:
            lp_ids.append(str(lesson_plan_id))
        if not lp_ids and report.academic_context_id:
            from plugins.kru.models import LessonPlan as KruLessonPlan
            lp_res = await db.execute(
                select(KruLessonPlan.id).where(
                    and_(
                        KruLessonPlan.academic_context_id == report.academic_context_id,
                        KruLessonPlan.is_active == True if hasattr(KruLessonPlan, 'is_active') else True
                    )
                )
            )
            lp_ids = [str(r[0]) for r in lp_res.fetchall()]

        if lp_ids:
            logger.warning(
                f"[BATCH MISMATCH] Report direct & document queries returned 0 items. "
                f"Falling back to Tier 3: lesson_plan_ids={lp_ids}"
            )
            ai_result = await db.execute(
                select(AssessmentItem).where(
                    and_(
                        AssessmentItem.lesson_plan_id.in_(lp_ids),
                        AssessmentItem.is_active == True,
                    )
                ).order_by(AssessmentItem.question_no)
            )
            ai_list = ai_result.scalars().all()

        # Tier 3b: If lesson_plan_id query returned 0 items, try academic_context_id
        if not ai_list and report.academic_context_id:
            from plugins.kru.models import LessonPlan as KruLessonPlan
            lp_res = await db.execute(
                select(KruLessonPlan.id).where(
                    and_(
                        KruLessonPlan.academic_context_id == report.academic_context_id,
                        KruLessonPlan.is_active == True if hasattr(KruLessonPlan, 'is_active') else True
                    )
                )
            )
            ctx_lp_ids = [str(r[0]) for r in lp_res.fetchall()]
            if ctx_lp_ids:
                logger.warning(
                    f"[BATCH MISMATCH] Tier 3 lesson_plan_id query returned 0 items. "
                    f"Falling back to academic_context_id lesson plans: {ctx_lp_ids}"
                )
                ai_result = await db.execute(
                    select(AssessmentItem).where(
                        and_(
                            AssessmentItem.lesson_plan_id.in_(ctx_lp_ids),
                            AssessmentItem.is_active == True,
                        )
                    ).order_by(AssessmentItem.question_no)
                )
                ai_list = ai_result.scalars().all()

    return ai_list


def _enrich_item_analysis(item_analysis: list, ai_list: list, course_indicators: list) -> None:
    """Enrich item_analysis with OBEC/Bloom metadata from AssessmentItems."""
    ai_map = {(ai.question_no or (idx + 1)): ai for idx, ai in enumerate(ai_list)}
    for ia in item_analysis:
        ai_obj = ai_map.get(ia.get("item_no"))
        if ai_obj:
            ia["bloom_level"] = ai_obj.bloom_level or ""
            code = ai_obj.obec_indicator_code or ""
            indicators = ai_obj.obec_indicators or []
            text = ai_obj.obec_indicator_text or ""

            if code.isdigit() and course_indicators:
                idx = int(code) - 1
                if 0 <= idx < len(course_indicators):
                    ind = course_indicators[idx]
                    std_code = ind.get("standard_code") or ""
                    if std_code and len(std_code) > 1 and not std_code[1].isspace():
                        std_code = std_code[0] + " " + std_code[1:]
                    grade_lbl = ind.get("grade_level") or ""
                    ind_num = ind.get("indicator_number") or ""
                    code = f"{std_code} {grade_lbl}/{ind_num}"
                    text = f"{code} {ind.get('indicator_description') or ''}"
                    indicators = [ind.get("indicator_group_id") or ""]

            ia["obec_indicator_code"] = code
            ia["obec_indicator_text"] = text
            ia["obec_indicators"] = indicators
            ia["max_points"] = ai_obj.max_points or 0
            ia["title"] = ai_obj.title or ""
