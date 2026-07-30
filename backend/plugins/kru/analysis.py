"""
KRU Analysis Module for Curriculum Alignment
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from plugins.kru.models import School, CurriculumStandard, LessonPlan


def calculate_alignment(learning_objectives: list, standards: list) -> float:
    """Calculate alignment score between learning objectives and curriculum standards"""
    if not learning_objectives or not standards:
        return 0.0
    
    # Simple alignment calculation - can be enhanced with NLP
    aligned_count = 0
    for objective in learning_objectives:
        for standard in standards:
            # Check if objective matches any standard's learning expectations
            if any(expectation in str(objective).lower() for expectation in standard.learning_expectations):
                aligned_count += 1
                break
    
    return (aligned_count / len(learning_objectives)) * 100 if learning_objectives else 0.0


async def check_curriculum_alignment(
    lesson_plan: LessonPlan, school_id: str, db: AsyncSession
) -> dict:
    """Check if lesson plan aligns with curriculum standards"""
    school_result = await db.execute(
        select(School).where((School.id == school_id) & (School.is_active == True))
    )
    school = school_result.scalar_one_or_none()
    preferred_bodies = school.default_standards if school else ["OBEC", "MOE"]

    # Get subject area and grade level from lesson plan or academic context
    subject_area = getattr(lesson_plan, 'subject_area', None)
    grade_level = getattr(lesson_plan, 'grade_level', None)
    
    # Try to get from academic context if not directly on lesson plan
    if not subject_area or not grade_level and hasattr(lesson_plan, 'academic_context'):
        subject_area = lesson_plan.academic_context.subject_area
        grade_level = lesson_plan.academic_context.grade_level

    std_result = await db.execute(
        select(CurriculumStandard).where(
            CurriculumStandard.is_active == True,
            CurriculumStandard.standard_body.in_(preferred_bodies),
            CurriculumStandard.subject_area == subject_area if subject_area else True,
            CurriculumStandard.grade_level == grade_level if grade_level else True
        )
    )
    standards = std_result.scalars().all()

    learning_objectives = getattr(lesson_plan, 'learning_objectives', [])
    alignment_score = calculate_alignment(learning_objectives, standards)

    return {
        "alignment_score": alignment_score,
        "aligned_standards": [s.standard_code for s in standards],
        "misaligned_objectives": []
    }
