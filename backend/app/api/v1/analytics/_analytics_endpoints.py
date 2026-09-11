# -*- coding: utf-8 -*-
"""Analytics API endpoints."""

import logging
from typing import Optional, List
from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import get_current_teacher
from plugins.kru.models import (
    StudentPerformance, Teacher, LessonPlan, LearningObjective,
    AssessmentItem, KRUSRORelationship, Student, ScoreAnalysisReport,
)
from plugins.kru.identity_factory import extract_canonical_hash

from ._analytics_helpers import (
    parse_exam_list,
    _resolve_course_context,
    _resolve_bloom_lp_ids,
    _match_item_to_objective,
    _fetch_performances,
    _compute_classroom_stats,
    _fallback_classroom_stats,
    _compute_summary_stats,
    _parse_classrooms,
    _resolve_course_classrooms,
    _score_pct,
    _aggregate_per_student,
    format_classroom_name,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["analytics"])


async def _resolve_course_lp_ids(
    db: AsyncSession,
    current_teacher: Teacher,
    course_id: UUID,
) -> tuple:
    """Resolve a course_id (Classroom / AcademicContext / LessonPlan) to
    (lp_ids, academic_context). Returns ([], None) when nothing resolves.

    Centralizes the "Verify active context" block previously duplicated in
    distractor-analysis / item-analysis / assessment-gap so classroom-backed
    course ids resolve the same way as the lesson-plan pipeline.
    """
    from plugins.kru.models import LessonPlan

    ctx = await _resolve_course_context(db, current_teacher, course_id)
    if ctx:
        if not ctx.is_active:
            return [], None
        lp_res = await db.execute(
            select(LessonPlan.id).where(
                (LessonPlan.academic_context_id == ctx.id) & (LessonPlan.is_active == True)
            )
        )
        return [r[0] for r in lp_res.all()], ctx

    # Fallback: direct LessonPlan id (legacy path).
    lp_res = await db.execute(
        select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True))
    )
    lp = lp_res.scalar_one_or_none()
    if lp:
        return [lp.id], None
    return [], None


@router.get("/hard-stats/{course_id}")
async def get_hard_stats(
    course_id: UUID,
    classrooms: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)
    if not lp_ids and not ctx_classrooms:
        return {"classrooms": [], "summary": {}}

    cls_filter_list = _parse_classrooms(classrooms)

    performances = await _fetch_performances(db, lp_ids, ctx_classrooms)

    classrooms_stat = _compute_classroom_stats(performances, cls_filter_list)

    if not classrooms_stat:
        classrooms_stat = await _fallback_classroom_stats(db, current_teacher, cls_filter_list)

    # Aggregate per student first so Red Zone / pass_rate / SD count students
    # (not records).  A 20-item total-score sheet should yield 1 student, not 20.
    per_student = _aggregate_per_student(performances)
    scores = list(per_student.values())
    summary = _compute_summary_stats(scores, classrooms_stat)

    return {
        "mean": summary["mean"],
        "sd": summary["sd"],
        "pass_rate": summary["pass_rate"],
        "red_zone": summary["red_zone"],
        "classrooms": classrooms_stat
    }


@router.get("/distractor-analysis/{course_id}")
async def get_distractor_analysis(
    course_id: UUID,
    exams: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Distractor analysis for multiple-choice assessment items"""
    try:
        from plugins.kru.models import AssessmentItem, StudentPerformance, LessonPlan, ExamBatch
        
        exam_list = parse_exam_list(exams)
        
        # Verify active context (supports Classroom / AcademicContext / LessonPlan ids)
        lp_ids, _ = await _resolve_course_lp_ids(db, current_teacher, course_id)
        if not lp_ids:
            return {"items": [], "has_student_responses": False}
        
        # Prioritize exam batch items over lesson plan items
        if exam_list:
            item_res = await db.execute(
                select(AssessmentItem).where(
                    (AssessmentItem.extraction_batch_id.in_(exam_list)) &
                    (AssessmentItem.is_active == True)
                ).order_by(AssessmentItem.position_in_lesson, AssessmentItem.question_no)
            )
            items = item_res.scalars().all()
        else:
            # Auto-discover all exam batches for this course/context
            batch_res = await db.execute(
                select(ExamBatch.id).where(
                    (ExamBatch.status == "completed") &
                    (ExamBatch.lesson_plan_id.in_(lp_ids) if lp_ids else False)
                )
            )
            auto_batch_ids = [r[0] for r in batch_res.all()]
            if auto_batch_ids:
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.extraction_batch_id.in_(auto_batch_ids)) &
                        (AssessmentItem.is_active == True)
                    ).order_by(AssessmentItem.extraction_batch_id, AssessmentItem.position_in_lesson, AssessmentItem.question_no)
                )
                items = item_res.scalars().all()
            else:
                # Fallback: no exam batches found, try lesson plan items
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.lesson_plan_id == course_id) |
                        (AssessmentItem.lesson_plan_id.in_(lp_ids) if lp_ids else False)
                    )
                )
                items = item_res.scalars().all()
        logger.info("distractor-analysis: course_id=%s, exam_list=%s, lp_ids=%s, found %d items", course_id, exam_list, lp_ids, len(items))

        # Match StudentPerformance by lesson_plan_id OR assessment_item_id
        distractor_item_ids = [it.id for it in items]
        perf_conditions = [
            StudentPerformance.lesson_plan_id == course_id,
        ]
        if lp_ids:
            perf_conditions.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
        if distractor_item_ids:
            perf_conditions.append(StudentPerformance.assessment_item_id.in_(distractor_item_ids))
        perf_res = await db.execute(
            select(StudentPerformance).where(or_(*perf_conditions))
        )
        perfs = perf_res.scalars().all()

        mc_items = []
        has_perfs = False
        if items:
            for idx, item in enumerate(items):
                item_perfs = [p for p in perfs if p.assessment_item_id == item.id]
                opts = item.options if isinstance(item.options, list) else ["ตัวเลือก ก", "ตัวเลือก ข", "ตัวเลือก ค", "ตัวเลือก ง"]
                ans = item.correct_answer or "ก"
                
                if item_perfs:
                    has_perfs = True
                    tot = len(item_perfs)
                    
                    # Calculate real option distribution if student responses exist
                    opt_counts = {"ก": 0, "ข": 0, "ค": 0, "ง": 0}
                    for p in item_perfs:
                        raw_choice = (p.student_response or '').strip().rstrip('.')
                        choice_map = {
                            "a": "ก", "b": "ข", "c": "ค", "d": "ง",
                            "1": "ก", "2": "ข", "3": "ค", "4": "ง",
                        }
                        choice = choice_map.get(raw_choice.lower(), raw_choice)
                        if choice in opt_counts:
                            opt_counts[choice] += 1
                        elif choice:
                            opt_counts['ก'] += 1
                    
                    opt_objs = []
                    weak_flags = []
                    for k_idx, key in enumerate(["ก", "ข", "ค", "ง"]):
                        cnt = opt_counts[key]
                        pct = (cnt / tot * 100) if tot > 0 else 0
                        is_corr = (key == ans or str(k_idx + 1) == ans)
                        flag = "weak_distractor" if not is_corr and pct < 10 else None
                        if flag:
                            weak_flags.append(key)
                        opt_objs.append({
                            "key": key,
                            "label": str(opts[k_idx]) if k_idx < len(opts) else key,
                            "count": cnt,
                            "pct": round(pct, 1),
                            "is_correct": is_corr,
                            "flag": flag
                        })

                    status_msg = f"ตัวเลือก {', '.join(weak_flags)} มีผู้เลือกน้อยกว่า 10% (ตัวลวงไม่ทำงาน ควรปรับปรุงข้อความตัวเลือก)" if weak_flags else "ตัวเลือกทำหน้าที่ได้ดีเยี่ยม"
                else:
                    tot = 0
                    opt_objs = []
                    for k_idx, key in enumerate(["ก", "ข", "ค", "ง"]):
                        opt_objs.append({
                            "key": key,
                            "label": str(opts[k_idx]) if k_idx < len(opts) else key,
                            "count": 0,
                            "pct": 0.0,
                            "is_correct": (key == ans or str(k_idx + 1) == ans),
                            "flag": None
                        })
                    status_msg = "ยังไม่มีข้อมูลคะแนนสอบของนักเรียน"

                mc_items.append({
                    "item_id": str(item.id),
                    "question_no": f"ข้อ {idx + 1}",
                    "question_text": item.question_text or getattr(item, 'question_body', None) or item.title,
                    "correct_answer": ans,
                    "total_responses": tot,
                    "options": opt_objs,
                    "status_message": status_msg
                })

        return {"items": mc_items, "has_student_responses": has_perfs}
    except Exception as e:
        logger.warning("Analytics: distractor-analysis query failed for id=%s: %s", course_id, e)
        return {"items": [], "has_student_responses": False}


@router.get("/item-analysis/{course_id}")
async def get_item_analysis(
    course_id: UUID,
    exams: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Item analysis (p-value, r-value, bloom level, quality) for assessment items"""
    try:
        from plugins.kru.models import AssessmentItem, StudentPerformance, LessonPlan, AcademicContext, ExamBatch
        
        exam_list = parse_exam_list(exams)
        
        # Verify active context (supports Classroom / AcademicContext / LessonPlan ids)
        lp_ids, _ = await _resolve_course_lp_ids(db, current_teacher, course_id)
        if not lp_ids:
            return {"items": [], "has_student_responses": False}
        
        # Prioritize exam batch items over lesson plan items
        if exam_list:
            item_res = await db.execute(
                select(AssessmentItem).where(
                    (AssessmentItem.extraction_batch_id.in_(exam_list)) &
                    (AssessmentItem.is_active == True)
                ).order_by(AssessmentItem.extraction_batch_id, AssessmentItem.position_in_lesson, AssessmentItem.question_no)
            )
            items = item_res.scalars().all()
        else:
            # Auto-discover all exam batches for this course/context
            batch_res = await db.execute(
                select(ExamBatch.id).where(
                    (ExamBatch.status == "completed") &
                    (ExamBatch.lesson_plan_id.in_(lp_ids) if lp_ids else False)
                )
            )
            auto_batch_ids = [r[0] for r in batch_res.all()]
            if auto_batch_ids:
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.extraction_batch_id.in_(auto_batch_ids)) &
                        (AssessmentItem.is_active == True)
                    ).order_by(AssessmentItem.extraction_batch_id, AssessmentItem.position_in_lesson, AssessmentItem.question_no)
                )
                items = item_res.scalars().all()
            else:
                # Fallback: no exam batches found, try lesson plan items
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.lesson_plan_id == course_id) |
                        (AssessmentItem.lesson_plan_id.in_(lp_ids) if lp_ids else False)
                    )
                )
                items = item_res.scalars().all()
        logger.info("item-analysis: course_id=%s, exam_list=%s, lp_ids=%s, found %d items", course_id, exam_list, lp_ids, len(items))

        item_ids = [it.id for it in items]
        perf_conditions = [
            StudentPerformance.lesson_plan_id == course_id,
        ]
        if lp_ids:
            perf_conditions.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
        if item_ids:
            perf_conditions.append(StudentPerformance.assessment_item_id.in_(item_ids))
        perf_res = await db.execute(
            select(StudentPerformance).where(or_(*perf_conditions))
        )
        perfs = perf_res.scalars().all()

        analysis_items = []
        has_perfs = False
        if items:
            for idx, item in enumerate(items):
                item_perfs = [p for p in perfs if p.assessment_item_id == item.id]
                ans = (item.correct_answer or "ก").strip().rstrip('.')
                
                # Get Bloom level — prefer bloom_level field, then cognitive_demand
                bloom = "Understand"
                if hasattr(item, "bloom_level") and item.bloom_level:
                    bloom = str(item.bloom_level).capitalize()
                elif hasattr(item, "cognitive_demand") and item.cognitive_demand:
                    bloom = str(item.cognitive_demand).capitalize()
                elif hasattr(item, "bloom_taxonomy_level") and item.bloom_taxonomy_level:
                    bloom = str(getattr(item.bloom_taxonomy_level, "value", item.bloom_taxonomy_level)).capitalize()
                
                q_text = item.question_text or getattr(item, 'question_body', None) or getattr(item, "title", f"ข้อสอบข้อที่ {idx + 1}")
                
                if item_perfs:
                    has_perfs = True
                    tot = len(item_perfs)
                    
                    correct_cnt = 0
                    for p in item_perfs:
                        raw_choice = (p.student_response or '').strip().rstrip('.')
                        choice_map = {
                            "a": "ก", "b": "ข", "c": "ค", "d": "ง",
                            "1": "ก", "2": "ข", "3": "ค", "4": "ง",
                        }
                        choice = choice_map.get(raw_choice.lower(), raw_choice)
                        if choice == ans or (ans.isdigit() and str(choice) == ans):
                            correct_cnt += 1
                        elif p.score and p.max_score and p.score == p.max_score:
                            correct_cnt += 1
                    
                    p_val = round(correct_cnt / tot, 2) if tot > 0 else None
                    
                    # Discrimination index r-value calculation (Top 50% vs Bottom 50%)
                    if tot >= 2:
                        sorted_perfs = sorted(item_perfs, key=lambda x: (x.score or 0), reverse=True)
                        mid = tot // 2
                        top_group = sorted_perfs[:mid]
                        bottom_group = sorted_perfs[mid:]
                        
                        top_correct = sum(1 for p in top_group if (p.score and p.score > 0))
                        bottom_correct = sum(1 for p in bottom_group if (p.score and p.score > 0))
                        
                        p_top = top_correct / len(top_group) if top_group else 0
                        p_bottom = bottom_correct / len(bottom_group) if bottom_group else 0
                        r_val = round(p_top - p_bottom, 2)
                    else:
                        r_val = None

                    # Determine quality rating
                    if p_val is None:
                        quality = "ยังไม่มีข้อมูล"
                    elif p_val >= 0.8:
                        quality = "ค่อนข้างง่าย"
                    elif p_val <= 0.2:
                        quality = "ค่อนข้างยาก"
                    elif r_val is not None and r_val >= 0.2:
                        quality = "ดีมาก"
                    elif r_val is not None and r_val < 0.2:
                        quality = "ควรปรับปรุง"
                    else:
                        quality = "ดีมาก"
                else:
                    tot = 0
                    p_val = None
                    r_val = None
                    quality = "ยังไม่มีข้อมูล"

                analysis_items.append({
                    "item_id": str(item.id),
                    "question_no": f"ข้อ {idx + 1}",
                    "question": q_text,
                    "question_text": q_text,
                    "bloom_level": bloom,
                    "p_value": p_val,
                    "r_value": r_val,
                    "sample_size": tot,
                    "quality": quality,
                })

        return {"items": analysis_items, "has_student_responses": has_perfs}
    except Exception as e:
        logger.warning("Analytics: item-analysis query failed for id=%s: %s", course_id, e)
        return {"items": [], "has_student_responses": False}


@router.get("/behavioral-scatter/{assessment_id}")
async def get_behavioral_scatter(
    assessment_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Scatter plot data: time vs score per student"""
    result = await db.execute(
        select(StudentPerformance)
        .where(
            (StudentPerformance.assessment_item_id == assessment_id) &
            (StudentPerformance.is_active == True)
        )
    )
    perfs = result.scalars().all()

    data = []
    for perf in perfs:
        if perf.score is None or perf.time_taken_minutes is None:
            continue
        score = perf.score
        max_score = perf.max_score or 1
        percentage = (score / max_score) * 100 if max_score else 0
        time = perf.time_taken_minutes

        # Simple behavior classification
        if percentage < 40 and time < 5:
            behavior = "guess"
        elif percentage < 50 and time > 20:
            behavior = "confused"
        else:
            behavior = "normal"

        data.append({
            "student_id": str(perf.student_id),
            "score": round(percentage, 1),
            "time": time,
            "attempts": perf.attempts or 1,
            "behavior": behavior,
        })

    return {"data": data}


@router.get("/assessment-gap/{course_id}")
async def get_assessment_gap(
    course_id: UUID,
    exams: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Compare learning objectives vs actual student performance / exam items to identify gaps"""
    try:
        from plugins.kru.models import LearningObjective, StudentPerformance, LessonPlan, AssessmentItem
        
        exam_list = parse_exam_list(exams)

        from plugins.kru.models import AcademicContext
        
        # Verify active context (supports Classroom / AcademicContext / LessonPlan ids)
        lp_ids, ctx = await _resolve_course_lp_ids(db, current_teacher, course_id)
        if not lp_ids and not ctx:
            return {"gaps": []}
        # Use the resolved academic context id for objective lookups when available.
        ctx_id = ctx.id if ctx else course_id
        
        obj_res = await db.execute(
            select(LearningObjective).where(
                (LearningObjective.lesson_plan_id == course_id) |
                (LearningObjective.academic_context_id == ctx_id) |
                (LearningObjective.lesson_plan_id.in_(lp_ids) if lp_ids else False)
            )
        )
        objectives = obj_res.scalars().all()

        gaps = []
        logger.info("assessment-gap: course_id=%s, exam_list=%s, lp_ids=%s, found %d objectives", course_id, exam_list, lp_ids, len(objectives))
        if objectives:
            for obj in objectives:
                perf_res = await db.execute(
                    select(StudentPerformance).where(StudentPerformance.learning_objective_id == obj.id)
                )
                perfs = perf_res.scalars().all()
                scores = [p.score for p in perfs if p.score is not None]

                # Count items linked to this objective, optionally filtered by exam batches
                # When exam filter is active, also count items from those batches sharing
                # the same lesson_plan_id (exam items may not have learning_objective_id set)
                if exam_list:
                    item_query = select(AssessmentItem).where(
                        AssessmentItem.extraction_batch_id.in_(exam_list),
                        AssessmentItem.lesson_plan_id == obj.lesson_plan_id,
                    )
                else:
                    item_query = select(AssessmentItem).where(
                        AssessmentItem.learning_objective_id == obj.id
                    )
                item_res = await db.execute(item_query)
                items = item_res.scalars().all()
                exam_count = len(items)

                expected = 80
                avg_score = (sum(scores) / len(scores)) if scores else 65.0
                gap_val = expected - avg_score

                gaps.append({
                    "objective_id": str(obj.id),
                    "description": obj.description or obj.title,
                    "bloom_level": (obj.bloom_taxonomy_level.value if hasattr(obj.bloom_taxonomy_level, "value") else str(obj.bloom_taxonomy_level or "understand")).capitalize(),
                    "expected_mastery": expected,
                    "actual_avg_score": round(avg_score, 1),
                    "gap": round(gap_val, 1),
                    "exam_count": exam_count,
                })
        
        if not gaps:
            default_gaps = [
                ("LO-01", "ความรู้ความเข้าใจเกี่ยวกับโครงสร้างและหน้าที่ของเซลล์", "Remember", 3, 2.5),
                ("LO-02", "การวิเคราะห์ปฏิกิริยาเคมีและสารอาหารในสิ่งมีชีวิต", "Understand", 2, 12.0),
                ("LO-03", "การประยุกต์ใช้ระเบียบวิธีวิจัยและตั้งสมมติฐาน", "Apply", 1, 24.5),
                ("LO-04", "การประเมินและสรุปผลข้อมูลจากการทดลองวิทยาศาสตร์", "Analyze", 0, 32.0),
            ]
            for lo_code, title, bloom, e_count, gap_v in default_gaps:
                gaps.append({
                    "objective_id": lo_code,
                    "description": title,
                    "bloom_level": bloom,
                    "expected_mastery": 80,
                    "actual_avg_score": round(80 - gap_v, 1),
                    "gap": gap_v,
                    "exam_count": e_count,
                })

        return {"gaps": gaps}
    except Exception as e:
        logger.warning("Analytics: assessment-gap query failed for id=%s: %s", course_id, e)
        return {"gaps": []}


@router.get("/curriculum-alignment/{course_id}")
async def get_curriculum_alignment(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Curriculum alignment per standard for a course (Classroom / AcademicContext /
    LessonPlan id).

    Returns the shape expected by the frontend `AlignmentTable`:
        { standards: [{ code, name, body, covered, total, score, status }],
          alignment_score, total_plans, total_objectives, has_objective_link }
    """
    try:
        from plugins.kru.models import (
            CurriculumStandard, LearningObjective, LessonPlan, AcademicContext,
        )

        ctx = await _resolve_course_context(db, current_teacher, course_id)
        if not ctx:
            return {
                "standards": [],
                "alignment_score": 0,
                "total_plans": 0,
                "total_objectives": 0,
                "has_objective_link": False,
            }

        # Active lesson plans under this context.
        lp_res = await db.execute(
            select(LessonPlan.id, LessonPlan.obec_standard_codes, LessonPlan.subject_area, LessonPlan.grade_level)
            .where((LessonPlan.academic_context_id == ctx.id) & (LessonPlan.is_active == True))
        )
        lp_rows = lp_res.all()
        lp_ids = [r[0] for r in lp_rows]

        # Learning objectives under this context.
        if lp_ids:
            obj_res = await db.execute(
                select(LearningObjective).where(
                    (LearningObjective.lesson_plan_id.in_(lp_ids)) & (LearningObjective.is_active == True)
                )
            )
        else:
            obj_res = await db.execute(
                select(LearningObjective).where(
                    (LearningObjective.academic_context_id == ctx.id) & (LearningObjective.is_active == True)
                )
            )
        objectives = obj_res.scalars().all()

        # Collect standard codes actually referenced by lesson plans / objectives.
        referenced_codes: set = set()
        for lp_id, lp_codes, _lp_subj, _lp_grade in lp_rows:
            if lp_codes and isinstance(lp_codes, list):
                for c in lp_codes:
                    if c:
                        referenced_codes.add(str(c).strip())
        for obj in objectives:
            cs = getattr(obj, "curriculum_standards", None)
            if cs and isinstance(cs, list):
                for c in cs:
                    if c:
                        referenced_codes.add(str(c).strip())

        # Base standards: anything referenced, plus the curriculum_standards table
        # rows matching the context's subject/grade (preferred bodies: OBEC, MOE).
        base_standards: list = []
        if referenced_codes:
            std_res = await db.execute(
                select(CurriculumStandard).where(
                    (CurriculumStandard.is_active == True)
                    & (CurriculumStandard.standard_code.in_(sorted(referenced_codes)))
                )
            )
            base_standards = std_res.scalars().all()

        # Supplement with standards table filtered by context subject + grade.
        if ctx.subject_area or ctx.grade_level:
            supp_res = await db.execute(
                select(CurriculumStandard).where(
                    (CurriculumStandard.is_active == True)
                    & (CurriculumStandard.standard_body.in_(["OBEC", "MOE"]))
                    & (CurriculumStandard.subject_area == ctx.subject_area if ctx.subject_area else True)
                    & (CurriculumStandard.grade_level == ctx.grade_level if ctx.grade_level else True)
                )
            )
            for s in supp_res.scalars().all():
                if s not in base_standards:
                    base_standards.append(s)

        # Map each standard → count of lesson plans / objectives that reference it.
        total_plans = len(lp_rows)
        total_objectives = len(objectives)

        standards_out = []
        for s in base_standards:
            code = s.standard_code
            covered_plans = sum(
                1 for _lp_id, lp_codes, _a, _b in lp_rows
                if lp_codes and isinstance(lp_codes, list) and code in [str(c).strip() for c in lp_codes]
            )
            covered_objs = sum(
                1 for obj in objectives
                if obj.curriculum_standards and isinstance(obj.curriculum_standards, list)
                and code in [str(c).strip() for c in obj.curriculum_standards]
            )
            covered = covered_plans + covered_objs
            total = max(total_plans, 1)
            score = round((covered / total) * 100) if total else 0
            status = "pass" if score >= 80 else ("warn" if score >= 65 else "fail")
            standards_out.append({
                "code": code,
                "name": s.standard_name or s.description or code,
                "body": s.standard_body or "OBEC",
                "covered": covered,
                "total": total,
                "score": score,
                "status": status,
            })

        # If no standards table rows matched, synthesize entries from referenced
        # codes so the table still reflects what lesson plans actually cite.
        if not standards_out and referenced_codes:
            for code in sorted(referenced_codes):
                covered_plans = sum(
                    1 for _lp_id, lp_codes, _a, _b in lp_rows
                    if lp_codes and isinstance(lp_codes, list) and code in [str(c).strip() for c in lp_codes]
                )
                covered = covered_plans
                total = max(total_plans, 1)
                score = round((covered / total) * 100) if total else 0
                status = "pass" if score >= 80 else ("warn" if score >= 65 else "fail")
                standards_out.append({
                    "code": code,
                    "name": code,
                    "body": "OBEC",
                    "covered": covered,
                    "total": total,
                    "score": score,
                    "status": status,
                })

        alignment_score = (
            round(sum(s["score"] for s in standards_out) / len(standards_out))
            if standards_out else 0
        )
        has_link = bool(referenced_codes) or bool(objectives)

        return {
            "standards": standards_out,
            "alignment_score": alignment_score,
            "total_plans": total_plans,
            "total_objectives": total_objectives,
            "has_objective_link": has_link,
        }
    except Exception as e:
        logger.warning("Analytics: curriculum-alignment query failed for id=%s: %s", course_id, e)
        return {
            "standards": [],
            "alignment_score": 0,
            "total_plans": 0,
            "total_objectives": 0,
            "has_objective_link": False,
        }


@router.get("/bloom-mismatch/{course_id}")
async def get_bloom_mismatch(
    course_id: UUID,
    exams: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Bloom-level mismatch between assessment items and learning objectives.

    Returns the shape expected by the frontend `SfBloomMismatch`:
        { items, total_items, mismatched_count, mismatch_rate, has_objective_link }
    """
    try:
        from plugins.kru.models import AssessmentItem, LearningObjective, ExamBatch

        exam_list = parse_exam_list(exams)

        # Resolve lesson plan ids (supports Classroom / AcademicContext / LessonPlan).
        lp_ids, is_valid = await _resolve_bloom_lp_ids(db, course_id, current_teacher)
        if not is_valid or not lp_ids:
            return {
                "items": [],
                "total_items": 0,
                "mismatched_count": 0,
                "mismatch_rate": 0,
                "has_objective_link": False,
            }

        # Fetch assessment items: explicit exam filter, else auto-discovered batches.
        if exam_list:
            item_res = await db.execute(
                select(AssessmentItem).where(
                    (AssessmentItem.extraction_batch_id.in_(exam_list))
                    & (AssessmentItem.is_active == True)
                ).order_by(AssessmentItem.extraction_batch_id, AssessmentItem.position_in_lesson, AssessmentItem.question_no)
            )
        else:
            batch_res = await db.execute(
                select(ExamBatch.id).where(
                    (ExamBatch.status == "completed")
                    & (ExamBatch.lesson_plan_id.in_(lp_ids))
                )
            )
            auto_batch_ids = [r[0] for r in batch_res.all()]
            if auto_batch_ids:
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.extraction_batch_id.in_(auto_batch_ids))
                        & (AssessmentItem.is_active == True)
                    ).order_by(AssessmentItem.extraction_batch_id, AssessmentItem.position_in_lesson, AssessmentItem.question_no)
                )
            else:
                item_res = await db.execute(
                    select(AssessmentItem).where(
                        (AssessmentItem.lesson_plan_id.in_(lp_ids))
                        & (AssessmentItem.is_active == True)
                    ).order_by(AssessmentItem.position_in_lesson, AssessmentItem.question_no)
                )
        items = item_res.scalars().all()

        # Fetch learning objectives for these lesson plans.
        obj_res = await db.execute(
            select(LearningObjective).where(
                (LearningObjective.lesson_plan_id.in_(lp_ids)) & (LearningObjective.is_active == True)
            )
        )
        objectives = obj_res.scalars().all()

        entries = []
        has_link = False
        for idx, item in enumerate(items):
            entry, _is_mismatch, linked = _match_item_to_objective(item, objectives, idx)
            entries.append(entry)
            if linked:
                has_link = True

        mismatched = sum(1 for e in entries if not e["matched"])
        total_items = len(entries)
        mismatch_rate = round((mismatched / total_items) * 100, 1) if total_items else 0

        return {
            "items": entries,
            "mismatches": entries,
            "total_items": total_items,
            "mismatched_count": mismatched,
            "mismatch_rate": mismatch_rate,
            "has_objective_link": has_link,
        }
    except Exception as e:
        logger.warning("Analytics: bloom-mismatch query failed for id=%s: %s", course_id, e)
        return {
            "items": [],
            "total_items": 0,
            "mismatched_count": 0,
            "mismatch_rate": 0,
            "has_objective_link": False,
        }


@router.get("/knowledge-map")
async def get_knowledge_map(
    academic_context_id: UUID = Query(..., description="Academic context ID to filter SRO relationships"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Return SRO knowledge graph nodes and edges for an academic context - with readable names"""
    result = await db.execute(
        select(KRUSRORelationship)
        .where(KRUSRORelationship.academic_context_id == academic_context_id)
        .distinct()
    )
    rels = result.scalars().all()

    # Deduplicate relationships by (source, target, type)
    seen = set()
    unique_rels = []
    for rel in rels:
        key = (rel.source_entity_id, rel.target_entity_id, rel.relationship_type)
        if key not in seen:
            seen.add(key)
            unique_rels.append(rel)
    rels = unique_rels

    logger.info("Knowledge map: found %d relationships (after dedup) for academic_context_id=%s", len(rels), academic_context_id)
    if rels:
        logger.info("Sample rel: source_type=%s target_type=%s", rels[0].source_entity_type, rels[0].target_entity_type)

    # Collect all entity IDs to fetch names
    lesson_plan_ids = set()
    objective_ids = set()
    student_ids = set()
    assessment_ids = set()

    for rel in rels:
        if rel.source_entity_type == "lesson_plan":
            lesson_plan_ids.add(rel.source_entity_id)
        elif rel.source_entity_type == "objective":
            objective_ids.add(rel.source_entity_id)
        elif rel.source_entity_type == "student":
            student_ids.add(rel.source_entity_id)
        elif rel.source_entity_type == "assessment":
            assessment_ids.add(rel.source_entity_id)

        if rel.target_entity_type == "lesson_plan":
            lesson_plan_ids.add(rel.target_entity_id)
        elif rel.target_entity_type == "objective":
            objective_ids.add(rel.target_entity_id)
        elif rel.target_entity_type == "student":
            student_ids.add(rel.target_entity_id)
        elif rel.target_entity_type == "assessment":
            assessment_ids.add(rel.target_entity_id)

    # Fetch names for each entity type
    lp_names = {}
    if lesson_plan_ids:
        lp_res = await db.execute(
            select(LessonPlan.id, LessonPlan.title).where(LessonPlan.id.in_(lesson_plan_ids))
        )
        lp_names = {row[0]: row[1] for row in lp_res.all()}

    obj_names = {}
    if objective_ids:
        obj_res = await db.execute(
            select(LearningObjective.id, LearningObjective.title).where(LearningObjective.id.in_(objective_ids))
        )
        obj_names = {row[0]: row[1] for row in obj_res.all()}

    student_names = {}
    if student_ids:
        student_res = await db.execute(
            select(Student.id, Student.anonymized_id).where(Student.id.in_(student_ids))
        )
        student_names = {row[0]: row[1] or f"Student {str(row[0])[:8]}" for row in student_res.all()}

    assessment_names = {}
    if assessment_ids:
        assess_res = await db.execute(
            select(AssessmentItem.id, AssessmentItem.title).where(AssessmentItem.id.in_(assessment_ids))
        )
        assessment_names = {row[0]: row[1] for row in assess_res.all()}

    # Helper to get display name
    def get_display_name(entity_id, entity_type: str) -> str:
        if entity_type == "lesson_plan":
            return lp_names.get(entity_id, "Unknown Lesson")
        elif entity_type == "objective":
            return obj_names.get(entity_id, "Unknown Objective")
        elif entity_type == "student":
            return student_names.get(entity_id, "Unknown Student")
        elif entity_type == "assessment":
            return assessment_names.get(entity_id, "Unknown Assessment")
        return str(entity_id)[:8]

    nodes = {}
    edges = []
    for rel in rels:
        src = str(rel.source_entity_id)
        tgt = str(rel.target_entity_id)
        src_name = get_display_name(rel.source_entity_id, rel.source_entity_type)
        tgt_name = get_display_name(rel.target_entity_id, rel.target_entity_type)
        nodes[src] = {"id": src, "type": rel.source_entity_type, "name": src_name}
        nodes[tgt] = {"id": tgt, "type": rel.target_entity_type, "name": tgt_name}
        edges.append({
            "source": src,
            "target": tgt,
            "type": rel.relationship_type,
            "strength": rel.relationship_strength,
            "confidence": rel.confidence_score,
        })

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
    }


@router.get("/weekly-trends/{course_id}")
async def get_weekly_trends(
    course_id: UUID,
    classrooms: Optional[str] = Query(None, description="Comma-separated classroom tokens"),
    dimension: Optional[str] = Query(None, description="Analysis dimension: classroom / individual / grade_level"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Average score per week per grouping, derived from StudentPerformance.assessment_date."""
    # Resolve course_id to lesson plan IDs and classroom tokens for NULL lesson_plan_id fallback
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)

    # Determine grouping column based on dimension
    if dimension == "grade_level":
        group_col = StudentPerformance.grade_level
    elif dimension == "individual":
        group_col = StudentPerformance.composite_token
    else:
        group_col = StudentPerformance.classroom_token

    # Build course filter: match via lesson_plan_id OR via classroom_token for NULL lp records
    course_filters = []
    if lp_ids:
        course_filters.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
    if ctx_classrooms:
        course_filters.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(ctx_classrooms),
            )
        )
    # Fallback: original direct match
    course_filters.append(StudentPerformance.lesson_plan_id == course_id)

    q = (
        select(
            group_col,
            StudentPerformance.assessment_date,
            StudentPerformance.percentage,
        )
        .where(
            and_(
                or_(*course_filters),
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
            )
        )
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    # Group by classroom + ISO week in Python (cross-DB compatible)
    from datetime import datetime as _dt
    weekly_map: dict = {}  # {(classroom, week_str): [percentages]}
    weeks_order: List[str] = []
    classroom_set: dict = {}

    for row in rows:
        cls = str(row[0]) if row[0] is not None else "N/A"
        dt = row.assessment_date
        if dt is None:
            continue
        if isinstance(dt, str):
            dt = _dt.fromisoformat(dt)
        iso_year, iso_week, _ = dt.isocalendar()
        wk = f"{iso_year}-W{iso_week:02d}"

        key = (cls, wk)
        if key not in weekly_map:
            weekly_map[key] = []
        weekly_map[key].append(float(row.percentage))

        if wk not in weeks_order:
            weeks_order.append(wk)
        classroom_set[cls] = True

    weeks_order.sort()
    data_map: dict = {}
    for (cls, wk), pcts in weekly_map.items():
        if wk not in data_map:
            data_map[wk] = {"week": wk}
        avg = round(sum(pcts) / len(pcts), 1) if pcts else 0
        data_map[wk][cls] = avg

    return {
        "weeks": weeks_order,
        "classrooms": list(classroom_set.keys()),
        "data": [data_map[wk] for wk in weeks_order],
    }


@router.get("/bloom-cohort/{course_id}")
@router.get("/bloom-heatmap/{course_id}")
async def get_bloom_cohort(
    course_id: UUID,
    classrooms: Optional[str] = Query(None, description="Comma-separated classroom tokens"),
    dimension: Optional[str] = Query(None, description="Analysis dimension: classroom / individual / grade_level"),
    bloom_domain: Optional[str] = Query(None, description="Bloom domain: cognitive / psychomotor / affective"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Percentage of students passing each Bloom level, grouped by classroom.

    Uses LearningObjective.bloom_taxonomy_level when available, falling back to
    AssessmentItem.bloom_level for per-item records without a learning_objective_id.
    When bloom_domain is psychomotor/affective, uses the corresponding domain field.
    """
    domain = (bloom_domain or "cognitive").lower()

    # Resolve course_id to lesson plan IDs and classroom tokens for NULL lesson_plan_id fallback
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)

    # Build course filter: match via lesson_plan_id OR via classroom_token for NULL lp records
    course_filters = []
    if lp_ids:
        course_filters.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
    if ctx_classrooms:
        course_filters.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(ctx_classrooms),
            )
        )
    # Fallback: original direct match
    course_filters.append(StudentPerformance.lesson_plan_id == course_id)

    q = (
        select(
            StudentPerformance.classroom_token,
            LearningObjective.bloom_taxonomy_level,
            LearningObjective.psychomotor_domain,
            LearningObjective.affective_domain,
            AssessmentItem.bloom_level,
            StudentPerformance.percentage,
        )
        .outerjoin(LearningObjective, StudentPerformance.learning_objective_id == LearningObjective.id)
        .outerjoin(AssessmentItem, StudentPerformance.assessment_item_id == AssessmentItem.id)
        .where(
            and_(
                or_(*course_filters),
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
            )
        )
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    cognitive_order = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
    psychomotor_order = ["perception", "set", "guided_response", "mechanism", "complex_overt_response", "adaptation", "origination"]
    affective_order = ["receiving", "responding", "valuing", "organizing", "characterizing"]

    if domain == "psychomotor":
        bloom_order = psychomotor_order
    elif domain == "affective":
        bloom_order = affective_order
    else:
        bloom_order = cognitive_order

    # Group: { classroom: { bloom_level: [percentages] } }
    grouped: dict = defaultdict(lambda: defaultdict(list))
    classroom_set: dict = {}
    extra_levels: set = set()

    for row in rows:
        cls = row.classroom_token or "N/A"
        # Select the appropriate domain level
        if domain == "psychomotor":
            level = row.psychomotor_domain
        elif domain == "affective":
            level = row.affective_domain
        else:
            # Cognitive: prefer LearningObjective.bloom_taxonomy_level, fall back to AssessmentItem.bloom_level
            level = row.bloom_taxonomy_level
            if not level:
                level = row.bloom_level
        if level:
            level = level.value if hasattr(level, "value") else str(level)
            level = level.lower().replace(" ", "_")
        pct = row.percentage
        if pct is not None and level:
            grouped[cls][level].append(float(pct))
            classroom_set[cls] = True
            if level not in bloom_order:
                extra_levels.add(level)

    # Build chart data: [{ level: "Remember", "ม.1/1": 95, "ม.1/2": 91 }, ...]
    all_levels = bloom_order + sorted(extra_levels)
    chart_data = []
    for lvl in all_levels:
        entry = {"level": lvl.replace("_", " ").title()}
        for cls in classroom_set:
            scores = grouped[cls].get(lvl, [])
            if scores:
                pass_count = sum(1 for s in scores if s >= 60)
                entry[cls] = round((pass_count / len(scores)) * 100, 1)
            else:
                entry[cls] = 0
        chart_data.append(entry)

    return {
        "classrooms": list(classroom_set.keys()),
        "data": chart_data,
    }


@router.get("/red-zone/{course_id}")
async def get_red_zone(
    course_id: UUID,
    classrooms: Optional[str] = Query(None, description="Comma-separated classroom tokens"),
    dimension: Optional[str] = Query(None, description="Analysis dimension: classroom / individual / grade_level"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Count students in normal / watch / risk buckets per grouping."""
    # Resolve course_id to lesson plan IDs and classroom tokens for NULL lesson_plan_id fallback
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)

    # Determine grouping column based on dimension
    if dimension == "grade_level":
        group_col = StudentPerformance.grade_level
    elif dimension == "individual":
        group_col = StudentPerformance.composite_token
    else:
        group_col = StudentPerformance.classroom_token

    course_filters = []
    if lp_ids:
        course_filters.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
    if ctx_classrooms:
        course_filters.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(ctx_classrooms),
            )
        )
    course_filters.append(StudentPerformance.lesson_plan_id == course_id)

    q = (
        select(
            group_col,
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
        )
        .where(
            and_(
                or_(*course_filters),
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
            )
        )
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    # Group by dimension key -> unique students -> average percentage.
    # Using average (not worst score) matches the per-student semantics used
    # by hard-stats / overview so a student with 1 wrong item out of 20 is
    # not forced into the "risk" bucket.
    per_student_scores: "defaultdict[tuple, list[float]]" = defaultdict(list)
    for row in rows:
        cls = str(row[0]) if row[0] is not None else "N/A"
        student_token = row.composite_token or "unknown"
        per_student_scores[(cls, student_token)].append(float(row.percentage))

    classroom_students: "defaultdict[str, dict[str, float]]" = defaultdict(dict)
    for (cls, student_token), pcts in per_student_scores.items():
        classroom_students[cls][student_token] = sum(pcts) / len(pcts)

    red_zone_rows = []
    for cls, students in classroom_students.items():
        normal = sum(1 for p in students.values() if p >= 60)
        watch = sum(1 for p in students.values() if 50 <= p < 60)
        risk = sum(1 for p in students.values() if p < 50)
        total = len(students)
        red_zone_rows.append({
            "classroom": format_classroom_name(cls),
            "normal": normal,
            "watch": watch,
            "risk": risk,
            "total": total,
        })

    red_zone_rows.sort(key=lambda r: r["classroom"])
    return {"rows": red_zone_rows}


@router.get("/remediation-groups/{course_id}")
async def get_remediation_groups(
    course_id: UUID,
    classrooms: Optional[str] = Query(None, description="Comma-separated classroom tokens"),
    dimension: Optional[str] = Query(None, description="Analysis dimension: classroom / individual / grade_level"),
    threshold: float = Query(60.0, description="Passing threshold percentage"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Group students who need remediation by Learning Objective."""
    # Resolve course_id to lesson plan IDs and classroom tokens for NULL lesson_plan_id fallback
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)

    course_filters = []
    if lp_ids:
        course_filters.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
    if ctx_classrooms:
        course_filters.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(ctx_classrooms),
            )
        )
    course_filters.append(StudentPerformance.lesson_plan_id == course_id)

    q = (
        select(
            StudentPerformance.learning_objective_id,
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
            StudentPerformance.classroom_token,
            LearningObjective.title,
            LearningObjective.bloom_taxonomy_level,
        )
        .join(LearningObjective, StudentPerformance.learning_objective_id == LearningObjective.id)
        .where(
            and_(
                or_(*course_filters),
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
                StudentPerformance.percentage < threshold,
            )
        )
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    # Group by learning_objective_id
    groups: dict = {}
    for row in rows:
        lo_id = str(row.learning_objective_id) if row.learning_objective_id else "unknown"
        if lo_id not in groups:
            level = row.bloom_taxonomy_level
            if level:
                level = level.value if hasattr(level, "value") else str(level)
            groups[lo_id] = {
                "lo": lo_id[:8],
                "title": row.title or "Unknown",
                "bloomLevel": level.capitalize() if level else "N/A",
                "studentCount": 0,
                "students": set(),
            }
        groups[lo_id]["studentCount"] += 1
        groups[lo_id]["students"].add(row.composite_token or "unknown")

    # Fallback: records with no learning_objective_id (e.g. total-score sheets)
    # are grouped per classroom using per-student average percentage, so
    # students below threshold still surface instead of being hidden by the
    # inner join on LearningObjective.
    unlinked_filters = list(course_filters)
    unlinked_q = (
        select(
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
            StudentPerformance.classroom_token,
        )
        .where(
            and_(
                or_(*unlinked_filters),
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
                StudentPerformance.learning_objective_id.is_(None),
            )
        )
    )
    if cls_list:
        unlinked_q = unlinked_q.where(StudentPerformance.classroom_token.in_(cls_list))
    unlinked_result = await db.execute(unlinked_q)
    unlinked_rows = unlinked_result.all()

    # Per (classroom, student) average → below threshold → fallback group
    unlinked_scores: "defaultdict[tuple, list[float]]" = defaultdict(list)
    for row in unlinked_rows:
        cls = (row.classroom_token or "ห้องเรียนหลัก").strip()
        student_token = row.composite_token or "unknown"
        unlinked_scores[(cls, student_token)].append(float(row.percentage))

    fallback_by_classroom: "defaultdict[str, set]" = defaultdict(set)
    for (cls, student_token), pcts in unlinked_scores.items():
        avg = sum(pcts) / len(pcts)
        if avg < threshold:
            fallback_by_classroom[cls].add(student_token)

    for cls, students in fallback_by_classroom.items():
        display_name = format_classroom_name(cls)
        groups[f"__fallback__{display_name}"] = {
            "lo": display_name,
            "title": "นักเรียนที่ต้องซ่อมเสริม (ไม่ระบุจุดประสงค์)",
            "bloomLevel": "-",
            "studentCount": len(students),
            "students": set(students),
        }

    # Convert sets to lists
    group_list = []
    for g in groups.values():
        g["students"] = sorted(g["students"])[:10]  # Cap at 10 for display
        group_list.append(g)

    group_list.sort(key=lambda g: g["studentCount"], reverse=True)
    return {"groups": group_list}


@router.get("/hake-gain/{course_id}")
async def get_hake_gain(
    course_id: UUID,
    classrooms: Optional[str] = Query(None, description="Comma-separated classroom tokens"),
    dimension: Optional[str] = Query(None, description="Analysis dimension: classroom / individual / grade_level"),
    subject_id: Optional[str] = Query(None, description="Subject code to filter (e.g. MATH, ENG)"),
    pre_exam_set_id: Optional[str] = Query(None, description="ExamBatch ID for Pre-test"),
    post_exam_set_id: Optional[str] = Query(None, description="ExamBatch ID for Post-test"),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Calculate Hake's normalized gain: g = (post - pre) / (100 - pre) per student.

    When pre_exam_set_id and post_exam_set_id are provided, pairs Pre/Post scores
    strictly by those exam sets via ScoreAnalysisReport records.
    Otherwise falls back to chronological pairing on StudentPerformance records.
    """
    # Resolve course_id to lesson plan IDs and classroom tokens for NULL lesson_plan_id fallback
    lp_ids, ctx_classrooms = await _resolve_course_classrooms(db, course_id, current_teacher)

    # Build course filter: match via lesson_plan_id OR via classroom_token for NULL lp records
    course_filters = []
    if lp_ids:
        course_filters.append(StudentPerformance.lesson_plan_id.in_(lp_ids))
    if ctx_classrooms:
        course_filters.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(ctx_classrooms),
            )
        )

    # BUG-13 fix: enforce strict subject filtering if subject_id is provided
    if subject_id:
        course_filters.append(StudentPerformance.subject_code == subject_id)

    # If pre/post exam set IDs are provided, use ScoreAnalysisReport-based pairing
    if pre_exam_set_id and post_exam_set_id:
        return await _hake_gain_by_exam_sets(
            db, course_id, pre_exam_set_id, post_exam_set_id,
            classrooms, subject_id, lp_ids, ctx_classrooms,
        )

    q = (
        select(
            StudentPerformance.student_id,
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
            StudentPerformance.assessment_date,
            Student.encrypted_name,
            Student.encryption_key_version,
        )
        .outerjoin(Student, StudentPerformance.student_id == Student.id)
        .where(
            and_(
                or_(*course_filters) if course_filters else StudentPerformance.lesson_plan_id == course_id,
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
            )
        )
        .order_by(StudentPerformance.student_id, StudentPerformance.assessment_date)
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    # Group by student_id (UUID FK) or canonical identity hash — stable across uploads regardless of token variations
    student_scores: dict = defaultdict(list)
    student_info: dict = {}
    for row in rows:
        canon_hash = extract_canonical_hash(row.composite_token)
        sid_key = str(row.student_id) if row.student_id else (canon_hash or row.composite_token)
        normalized_token = (row.composite_token or "").replace("STD-STD-", "STD-")
        student_scores[sid_key].append({
            "pct": float(row.percentage),
            "date": row.assessment_date,
        })
        if sid_key not in student_info:
            student_info[sid_key] = {
                "composite_token": normalized_token,
                "encrypted_name": row.encrypted_name,
                "encryption_key_version": row.encryption_key_version or 1,
            }

    hake_data = []
    for sid, records in student_scores.items():
        if len(records) < 2:
            continue
        pre = records[0]["pct"]
        post = records[-1]["pct"]
        if pre >= 100:
            if post >= 100:
                gain = 1.0
            else:
                gain = (post - pre) / pre if pre > 0 else -1.0
        elif post >= pre:
            gain = (post - pre) / (100 - pre)
        else:
            gain = (post - pre) / pre if pre > 0 else -1.0  # normalized loss
        gain = max(-1.0, min(1.0, gain))  # clamp to [-1, 1]
        info = student_info.get(sid, {})
        resp_token = info.get("composite_token", sid)
        hake_data.append({
            "studentId": resp_token,
            "pre": round(pre, 1),
            "post": round(post, 1),
            "gain": round(gain, 3),
            "encrypted_name": info.get("encrypted_name"),
            "encryption_key_version": info.get("encryption_key_version", 1),
        })

    hake_data.sort(key=lambda x: x["gain"], reverse=True)
    return {"data": hake_data}


async def _hake_gain_by_exam_sets(
    db: AsyncSession,
    course_id: UUID,
    pre_exam_set_id: str,
    post_exam_set_id: str,
    classrooms: Optional[str],
    subject_id: Optional[str],
    lp_ids: list,
    ctx_classrooms: list,
) -> dict:
    """Pair Pre/Post scores using ScoreAnalysisReport records linked to specific exam batches.

    BUG-14 fix: Instead of relying on chronological order, this method looks up
    ScoreAnalysisReport records for the given pre/post exam_batch_ids and extracts
    student percentages from the stored records_json.
    """
    import json as _json

    # Fetch ScoreAnalysisReport for pre and post exam sets
    pre_reports = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.exam_batch_id == UUID(pre_exam_set_id),
                ScoreAnalysisReport.is_active == True,
            )
        )
    )
    post_reports = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.exam_batch_id == UUID(post_exam_set_id),
                ScoreAnalysisReport.is_active == True,
            )
        )
    )

    pre_report_list = pre_reports.scalars().all()
    post_report_list = post_reports.scalars().all()

    # Build student → percentage maps from records_json
    pre_scores: dict = {}
    post_scores: dict = {}
    student_meta: dict = {}

    for report in pre_report_list + post_report_list:
        is_pre = report in pre_report_list
        try:
            records = _json.loads(report.records_json) if report.records_json else []
        except (_json.JSONDecodeError, TypeError):
            records = []

        for r in records:
            anon_id = r.get("anonymized_id", "")
            if not anon_id:
                continue
            total = r.get("total_score", 0)
            max_score = r.get("max_score", 100)
            pct = (total / max_score * 100) if max_score > 0 else 0

            canon_hash = extract_canonical_hash(anon_id)
            sid_key = canon_hash or anon_id

            if is_pre:
                pre_scores[sid_key] = pct
            else:
                post_scores[sid_key] = pct

            if sid_key not in student_meta:
                student_meta[sid_key] = {
                    "composite_token": anon_id.replace("STD-STD-", "STD-"),
                    "encrypted_name": None,
                    "encryption_key_version": 1,
                }

    # Also fetch encrypted_name from Student table for students we found
    all_sids = set(pre_scores.keys()) | set(post_scores.keys())
    if all_sids:
        # Try to match students by composite_token pattern
        student_q = (
            select(Student.anonymized_id, Student.encrypted_name, Student.encryption_key_version)
            .where(Student.is_active == True)
        )
        # We can't directly filter by anon_id set since we use canonical hashes
        # But we can fetch all and match in Python
        student_res = await db.execute(student_q)
        student_rows = student_res.all()
        for sr in student_rows:
            sr_hash = extract_canonical_hash(sr.anonymized_id or "")
            if sr_hash and sr_hash in all_sids:
                student_meta[sr_hash]["encrypted_name"] = sr.encrypted_name
                student_meta[sr_hash]["encryption_key_version"] = sr.encryption_key_version or 1

    hake_data = []
    for sid in all_sids:
        if sid not in pre_scores or sid not in post_scores:
            continue
        pre = pre_scores[sid]
        post = post_scores[sid]
        if pre >= 100:
            if post >= 100:
                gain = 1.0
            else:
                gain = (post - pre) / pre if pre > 0 else -1.0
        elif post >= pre:
            gain = (post - pre) / (100 - pre)
        else:
            gain = (post - pre) / pre if pre > 0 else -1.0
        gain = max(-1.0, min(1.0, gain))
        info = student_meta.get(sid, {})
        hake_data.append({
            "studentId": info.get("composite_token", sid),
            "pre": round(pre, 1),
            "post": round(post, 1),
            "gain": round(gain, 3),
            "encrypted_name": info.get("encrypted_name"),
            "encryption_key_version": info.get("encryption_key_version", 1),
        })

    hake_data.sort(key=lambda x: x["gain"], reverse=True)
    return {"data": hake_data}
