from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from math import sqrt

from app.config.database import get_db
from app.api.dependencies.rbac import get_current_teacher
from plugins.kru.models import StudentPerformance, Teacher, LessonPlan, LearningObjective, AssessmentItem, KRUSRORelationship, CurriculumStandard

router = APIRouter(tags=["analytics"])


@router.get("/hard-stats/{course_id}")
async def get_hard_stats(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Calculate hard statistics: Mean, SD, Pass Rate, Red Zone"""
    result = await db.execute(
        select(StudentPerformance).where(StudentPerformance.lesson_plan_id == course_id)
    )
    performances = result.scalars().all()

    if not performances:
        return {"mean": 0, "sd": 0, "pass_rate": 0, "red_zone": 0}

    scores = [p.score for p in performances if p.score is not None]
    if not scores:
        return {"mean": 0, "sd": 0, "pass_rate": 0, "red_zone": 0}

    mean = sum(scores) / len(scores)
    variance = sum((x - mean) ** 2 for x in scores) / len(scores)
    sd = sqrt(variance)
    pass_rate = sum(1 for s in scores if s >= 60) / len(scores) * 100
    red_zone = sum(1 for s in scores if s < 50)

    return {"mean": round(mean, 2), "sd": round(sd, 2),
            "pass_rate": round(pass_rate, 1), "red_zone": red_zone}


@router.get("/bloom-heatmap/{course_id}")
async def get_bloom_heatmap(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get Bloom's taxonomy heatmap data from LearningObjectives"""
    from plugins.kru.models import LearningObjective, LessonPlan
    result = await db.execute(
        select(LearningObjective.bloom_taxonomy_level)
        .join(LessonPlan, LearningObjective.lesson_plan_id == LessonPlan.id)
        .where(LessonPlan.id == course_id)
    )
    rows = result.all()
    counts: dict = {}
    for (level,) in rows:
        counts[level] = counts.get(level, 0) + 1

    bloom_order = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
    return [{"level": lvl.capitalize(), "count": counts.get(lvl, 0)} for lvl in bloom_order]


@router.get("/curriculum-alignment/{course_id}")
async def get_curriculum_alignment(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get curriculum standards linked to a lesson plan via learning objectives."""
    try:
        from plugins.kru.models import LearningObjective

        # Fetch learning objectives for this course and their curriculum standards
        result = await db.execute(
            select(LearningObjective)
            .where(LearningObjective.lesson_plan_id == course_id)
            .where(LearningObjective.is_active == True)
        )
        objectives = result.scalars().all()

        # Aggregate curriculum standards from objectives
        standards_map: dict = {}
        for obj in objectives:
            stds = obj.curriculum_standards or []
            for std_code in stds:
                standards_map[std_code] = standards_map.get(std_code, 0) + 1

        # Fetch matching CurriculumStandard records
        std_items = []
        if standards_map:
            codes = list(standards_map.keys())
            result2 = await db.execute(
                select(CurriculumStandard).where(CurriculumStandard.code.in_(codes))
            )
            db_standards = result2.scalars().all()

            for s in db_standards:
                covered = standards_map.get(s.code, 0)
                total = len(objectives) if objectives else 1
                score = round((covered / total) * 100, 1)
                status = "pass" if score >= 60 else "warning" if score >= 40 else "fail"
                std_items.append({
                    "code": s.code,
                    "name": s.name,
                    "body": s.body.value if hasattr(s.body, "value") else s.body,
                    "covered": covered,
                    "total": total,
                    "score": score,
                    "status": status,
                })

        # Sort by score descending
        std_items.sort(key=lambda x: x["score"], reverse=True)

        return {
            "alignment_score": round(sum(i["score"] for i in std_items) / len(std_items), 1) if std_items else 0,
            "aligned_standards": [i["code"] for i in std_items if i["status"] == "pass"],
            "misaligned_objectives": [],
            "standards": std_items,
        }
    except Exception as e:
        import logging
        logging.warning("Analytics: curriculum-alignment query failed: %s", e)
        return {
            "alignment_score": 0,
            "aligned_standards": [],
            "misaligned_objectives": [],
            "standards": [],
        }


@router.get("/item-analysis/{assessment_id}")
async def get_item_analysis(
    assessment_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Item analysis: p-value (difficulty) and r-value (discrimination) per question"""
    result = await db.execute(
        select(AssessmentItem, StudentPerformance)
        .join(StudentPerformance, StudentPerformance.assessment_item_id == AssessmentItem.id)
        .where(AssessmentItem.lesson_plan_id == assessment_id)
    )
    rows = result.all()

    from collections import defaultdict
    item_data = defaultdict(list)
    for item, perf in rows:
        if perf.score is not None and item.max_points:
            item_data[item.id].append({
                "score": perf.score,
                "max": item.max_points,
                "question": item.question_text or item.title,
            })

    analysis = []
    for item_id, perfs in item_data.items():
        scores = [p["score"] for p in perfs]
        max_scores = [p["max"] for p in perfs]
        proportions = [s / m for s, m in zip(scores, max_scores)]
        p_value = sum(proportions) / len(proportions) if proportions else 0

        # Simple discrimination: top 27% vs bottom 27%
        n = len(proportions)
        if n >= 4:
            sorted_props = sorted(proportions)
            top = sorted_props[int(n * 0.73):]
            bot = sorted_props[:int(n * 0.27)]
            r_value = sum(top) / len(top) - sum(bot) / len(bot) if top and bot else 0
        else:
            r_value = 0

        analysis.append({
            "item_id": str(item_id),
            "question": perfs[0]["question"],
            "p_value": round(p_value, 3),
            "r_value": round(r_value, 3),
            "sample_size": n,
        })

    return {"items": analysis}


@router.get("/behavioral-scatter/{assessment_id}")
async def get_behavioral_scatter(
    assessment_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Scatter plot data: time vs score per student"""
    result = await db.execute(
        select(StudentPerformance)
        .where(StudentPerformance.assessment_item_id == assessment_id)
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
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Compare learning objectives vs actual student performance to identify gaps"""
    try:
        result = await db.execute(
            select(LearningObjective, StudentPerformance)
            .join(StudentPerformance, StudentPerformance.learning_objective_id == LearningObjective.id)
            .where(LearningObjective.lesson_plan_id == course_id)
        )
        rows = result.all()

        from collections import defaultdict
        obj_data = defaultdict(list)
        for obj, perf in rows:
            if perf.score is not None:
                obj_data[obj.id].append(perf.score)

        gaps = []
        for obj_id, scores in obj_data.items():
            avg_score = sum(scores) / len(scores)
            result_obj = await db.execute(select(LearningObjective).where(LearningObjective.id == obj_id))
            obj = result_obj.scalar_one()
            expected = obj.expected_mastery_level or 80
            gaps.append({
                "objective_id": str(obj_id),
                "description": obj.description or obj.title,
                "bloom_level": obj.bloom_taxonomy_level,
                "expected_mastery": expected,
                "actual_avg_score": round(avg_score, 1),
                "gap": round(expected - avg_score, 1),
            })

        return {"gaps": gaps}
    except Exception as e:
        import logging
        logging.warning("Analytics: assessment-gap query failed: %s", e)
        return {"gaps": []}


@router.get("/knowledge-map/{course_id}")
async def get_knowledge_map(
    course_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Return SRO knowledge graph nodes and edges for a course"""
    result = await db.execute(
        select(KRUSRORelationship)
        .where(
            (KRUSRORelationship.source_entity_id == course_id) |
            (KRUSRORelationship.target_entity_id == course_id)
        )
    )
    rels = result.scalars().all()

    nodes = {}
    edges = []
    for rel in rels:
        src = str(rel.source_entity_id)
        tgt = str(rel.target_entity_id)
        nodes[src] = {"id": src, "type": rel.source_entity_type}
        nodes[tgt] = {"id": tgt, "type": rel.target_entity_type}
        edges.append({
            "source": src,
            "target": tgt,
            "type": rel.relationship_type,
            "strength": rel.relationship_strength,
        })

    return {
        "nodes": list(nodes.values()),
        "edges": edges,
    }
