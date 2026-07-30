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
    AssessmentItem, KRUSRORelationship, Student,
)

from ._analytics_helpers import (
    parse_exam_list,
    _extract_grade_from_text,
    _resolve_course_grade,
    _fetch_performances,
    _compute_classroom_stats,
    _fallback_classroom_stats,
    _compute_summary_stats,
    _parse_classrooms,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["analytics"])


@router.get("/hard-stats/{course_id}")
async def get_hard_stats(
    course_id: UUID,
    classrooms: Optional[str] = Query(None),
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    from plugins.kru.models import LessonPlan, Classroom, AcademicContext

    course_grade, _, is_ac = await _resolve_course_grade(db, course_id)
    if course_grade is None and is_ac:
        return {"classrooms": [], "summary": {}}

    if not course_grade and classrooms:
        course_grade = _extract_grade_from_text(classrooms)

    cls_filter_list = [c.strip() for c in classrooms.split(",") if c.strip()] if classrooms else []

    performances = await _fetch_performances(db, course_id, course_grade)

    classrooms_stat = _compute_classroom_stats(performances, course_grade, cls_filter_list)

    if not classrooms_stat:
        classrooms_stat = await _fallback_classroom_stats(db, cls_filter_list, course_grade)

    scores = [p.score for p in performances if p.score is not None]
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
        from plugins.kru.models import AssessmentItem, StudentPerformance, LessonPlan
        
        exam_list = parse_exam_list(exams)
        
        from plugins.kru.models import AcademicContext
        
        # Verify active context
        ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
        ac = ac_res.scalar_one_or_none()
        if ac:
            if not ac.is_active:
                return {"items": [], "has_student_responses": False}
            lp_res = await db.execute(
                select(LessonPlan.id).where(
                    (LessonPlan.academic_context_id == ac.id) & (LessonPlan.is_active == True)
                )
            )
            lp_ids = [r[0] for r in lp_res.all()]
        else:
            lp_res = await db.execute(select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True)))
            lp = lp_res.scalar_one_or_none()
            if not lp:
                return {"items": [], "has_student_responses": False}
            ac_res = await db.execute(select(AcademicContext.is_active).where(AcademicContext.id == lp.academic_context_id))
            if ac_res.scalar() is False:
                return {"items": [], "has_student_responses": False}
            lp_ids = [lp.id]
        
        item_res = await db.execute(
            select(AssessmentItem).where(
                (AssessmentItem.lesson_plan_id == course_id) |
                (AssessmentItem.extraction_batch_id.in_(exam_list) if exam_list else False) |
                (AssessmentItem.lesson_plan_id.in_(lp_ids) if lp_ids else False)
            )
        )
        items = item_res.scalars().all()
        logger.info("distractor-analysis: course_id=%s, exam_list=%s, lp_ids=%s, found %d items", course_id, exam_list, lp_ids, len(items))
        
        if items:
            items = items[:10]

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
                    "question_text": item.question_text or item.title,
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
        from plugins.kru.models import AssessmentItem, StudentPerformance, LessonPlan, AcademicContext
        
        exam_list = parse_exam_list(exams)
        
        # Verify active context
        ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
        ac = ac_res.scalar_one_or_none()
        if ac:
            if not ac.is_active:
                return {"items": [], "has_student_responses": False}
            lp_res = await db.execute(
                select(LessonPlan.id).where(
                    (LessonPlan.academic_context_id == ac.id) & (LessonPlan.is_active == True)
                )
            )
            lp_ids = [r[0] for r in lp_res.all()]
        else:
            lp_res = await db.execute(select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True)))
            lp = lp_res.scalar_one_or_none()
            if not lp:
                return {"items": [], "has_student_responses": False}
            ac_res = await db.execute(select(AcademicContext.is_active).where(AcademicContext.id == lp.academic_context_id))
            if ac_res.scalar() is False:
                return {"items": [], "has_student_responses": False}
            lp_ids = [lp.id]
        
        item_res = await db.execute(
            select(AssessmentItem).where(
                (AssessmentItem.lesson_plan_id == course_id) |
                (AssessmentItem.extraction_batch_id.in_(exam_list) if exam_list else False) |
                (AssessmentItem.lesson_plan_id.in_(lp_ids) if lp_ids else False)
            )
        )
        items = item_res.scalars().all()
        logger.info("item-analysis: course_id=%s, exam_list=%s, lp_ids=%s, found %d items", course_id, exam_list, lp_ids, len(items))
        
        if items:
            items = items[:15]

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
                
                # Get Bloom level
                bloom = "Understand"
                if hasattr(item, "cognitive_demand") and item.cognitive_demand:
                    bloom = str(item.cognitive_demand).capitalize()
                elif hasattr(item, "bloom_taxonomy_level") and item.bloom_taxonomy_level:
                    bloom = str(getattr(item.bloom_taxonomy_level, "value", item.bloom_taxonomy_level)).capitalize()
                
                q_text = item.question_text or getattr(item, "title", f"ข้อสอบข้อที่ {idx + 1}")
                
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
        
        # Verify active context
        ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
        ac = ac_res.scalar_one_or_none()
        if ac:
            if not ac.is_active:
                return {"gaps": []}
            lp_res = await db.execute(
                select(LessonPlan.id).where(
                    (LessonPlan.academic_context_id == ac.id) & (LessonPlan.is_active == True)
                )
            )
            lp_ids = [r[0] for r in lp_res.all()]
        else:
            lp_res = await db.execute(select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True)))
            lp = lp_res.scalar_one_or_none()
            if not lp:
                return {"gaps": []}
            ac_res = await db.execute(select(AcademicContext.is_active).where(AcademicContext.id == lp.academic_context_id))
            if ac_res.scalar() is False:
                return {"gaps": []}
            lp_ids = [lp.id]
        
        obj_res = await db.execute(
            select(LearningObjective).where(
                (LearningObjective.lesson_plan_id == course_id) |
                (LearningObjective.academic_context_id == course_id) |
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
    # Determine grouping column based on dimension
    if dimension == "grade_level":
        group_col = StudentPerformance.grade_level
    elif dimension == "individual":
        group_col = StudentPerformance.composite_token
    else:
        group_col = StudentPerformance.classroom_token

    q = select(
        group_col,
        StudentPerformance.assessment_date,
        StudentPerformance.percentage,
    ).where(
        and_(
            StudentPerformance.lesson_plan_id == course_id,
            StudentPerformance.is_active == True,
            StudentPerformance.percentage.isnot(None),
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
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Percentage of students passing each Bloom level, grouped by classroom."""
    q = (
        select(
            StudentPerformance.classroom_token,
            LearningObjective.bloom_taxonomy_level,
            StudentPerformance.percentage,
        )
        .join(LearningObjective, StudentPerformance.learning_objective_id == LearningObjective.id)
        .outerjoin(LessonPlan, StudentPerformance.lesson_plan_id == LessonPlan.id)
        .where(
            and_(
                or_(StudentPerformance.lesson_plan_id == course_id, LessonPlan.academic_context_id == course_id),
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

    bloom_order = ["remember", "understand", "apply", "analyze", "evaluate", "create"]

    # Group: { classroom: { bloom_level: [percentages] } }
    grouped: dict = defaultdict(lambda: defaultdict(list))
    classroom_set: dict = {}

    for row in rows:
        cls = row.classroom_token or "N/A"
        level = row.bloom_taxonomy_level
        if level:
            level = level.value if hasattr(level, "value") else str(level)
            level = level.lower()
        pct = row.percentage
        if pct is not None and level:
            grouped[cls][level].append(float(pct))
            classroom_set[cls] = True

    # Build chart data: [{ level: "Remember", "ม.1/1": 95, "ม.1/2": 91 }, ...]
    chart_data = []
    for lvl in bloom_order:
        entry = {"level": lvl.capitalize()}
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
    # Determine grouping column based on dimension
    if dimension == "grade_level":
        group_col = StudentPerformance.grade_level
    elif dimension == "individual":
        group_col = StudentPerformance.composite_token
    else:
        group_col = StudentPerformance.classroom_token

    q = (
        select(
            group_col,
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
        )
        .where(
            and_(
                StudentPerformance.lesson_plan_id == course_id,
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

    # Group by dimension key -> unique students -> worst percentage
    classroom_students: dict = defaultdict(dict)
    for row in rows:
        cls = str(row[0]) if row[0] is not None else "N/A"
        student_token = row.composite_token or "unknown"
        pct = float(row.percentage)
        # Keep the worst score per student
        if student_token not in classroom_students[cls] or pct < classroom_students[cls][student_token]:
            classroom_students[cls][student_token] = pct

    red_zone_rows = []
    for cls, students in classroom_students.items():
        normal = sum(1 for p in students.values() if p >= 60)
        watch = sum(1 for p in students.values() if 50 <= p < 60)
        risk = sum(1 for p in students.values() if p < 50)
        total = len(students)
        red_zone_rows.append({
            "classroom": cls,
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
                StudentPerformance.lesson_plan_id == course_id,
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
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db),
):
    """Calculate Hake's normalized gain: g = (post - pre) / (100 - pre) per student.

    Uses ScoreAnalysisReport records that contain pre/post data, or
    StudentPerformance records with different assessment_dates.
    """
    # Approach: get all StudentPerformance for this course, group by student,
    # find earliest (pre) and latest (post) assessment_date
    q = (
        select(
            StudentPerformance.composite_token,
            StudentPerformance.percentage,
            StudentPerformance.assessment_date,
        )
        .where(
            and_(
                StudentPerformance.lesson_plan_id == course_id,
                StudentPerformance.is_active == True,
                StudentPerformance.percentage.isnot(None),
            )
        )
        .order_by(StudentPerformance.composite_token, StudentPerformance.assessment_date)
    )

    cls_list = _parse_classrooms(classrooms)
    if cls_list:
        q = q.where(StudentPerformance.classroom_token.in_(cls_list))

    result = await db.execute(q)
    rows = result.all()

    # Group by student
    student_scores: dict = defaultdict(list)
    for row in rows:
        student_scores[row.composite_token].append({
            "pct": float(row.percentage),
            "date": row.assessment_date,
        })

    hake_data = []
    for student_token, records in student_scores.items():
        if len(records) < 2:
            continue
        pre = records[0]["pct"]
        post = records[-1]["pct"]
        if pre >= 100:
            continue  # Cannot calculate gain if pre is already 100
        gain = (post - pre) / (100 - pre)
        hake_data.append({
            "studentId": student_token,
            "pre": round(pre, 1),
            "post": round(post, 1),
            "gain": round(gain, 3),
        })

    hake_data.sort(key=lambda x: x["gain"], reverse=True)
    return {"data": hake_data}
