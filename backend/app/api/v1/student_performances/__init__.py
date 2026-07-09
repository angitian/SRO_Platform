"""Student Performance API Endpoints for V2.8 Data-Identity Decoupling

Query statistics directly via plaintext metadata columns without decryption.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session, get_current_active_user
from plugins.kru.models import StudentPerformance, AINarrativeDataset

router = APIRouter()


@router.get("/stats")
async def get_performance_stats(
    classroom_token: str,
    academic_year: str,
    subject_code: Optional[str] = None,
    grade_level: Optional[int] = None,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Get performance statistics for classroom report with student details and Bloom levels."""
    # Get distinct subjects available
    subjects_query = select(StudentPerformance.subject_code).where(
        StudentPerformance.classroom_token == classroom_token
    ).distinct()
    subjects_res = await db.execute(subjects_query)
    available_subjects = [row[0] for row in subjects_res.all() if row[0]]
    
    # Get distinct years available
    years_query = select(StudentPerformance.academic_year).where(
        StudentPerformance.classroom_token == classroom_token
    ).distinct()
    years_res = await db.execute(years_query)
    available_years = [row[0] for row in years_res.all() if row[0]]
    
    # Get student performances grouped by composite_token
    query = select(
        StudentPerformance.composite_token,
        func.avg(StudentPerformance.score).label("avg_score"),
        func.avg(StudentPerformance.percentage).label("avg_percentage"),
        func.count(StudentPerformance.id).label("count"),
        StudentPerformance.grade_level,
        StudentPerformance.subject_code
    ).where(
        and_(
            StudentPerformance.classroom_token == classroom_token,
            StudentPerformance.academic_year == academic_year
        )
    )
    
    if subject_code:
        query = query.where(StudentPerformance.subject_code == subject_code)
    if grade_level:
        query = query.where(StudentPerformance.grade_level == grade_level)
    
    query = query.group_by(
        StudentPerformance.composite_token,
        StudentPerformance.grade_level,
        StudentPerformance.subject_code
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # Transform to frontend-expected structure
    students = []
    for row in rows:
        pct = round(row.avg_percentage, 1) if row.avg_percentage else 0
        if pct >= 80:
            level = "excellent"
        elif pct >= 70:
            level = "good"
        elif pct >= 60:
            level = "satisfactory"
        elif pct >= 50:
            level = "needs_improvement"
        else:
            level = "unsatisfactory"
        
        students.append({
            "id": row.composite_token,
            "anon": row.composite_token,
            "pct": pct,
            "score": round(row.avg_score, 1) if row.avg_score else 0,
            "max": 100,
            "level": level,
            "narrative": f"นักเรียน {row.composite_token} มีคะแนนเฉลี่ย {pct}% ในวิชา {row.subject_code or 'คณิตศาสตร์'}",
            "strengths": ["ข้อมูลจากระบบ"],
            "weaknesses": [],
            "suggestions": [],
            "next_steps": [],
            "teacher_note": ""
        })
    
    # Calculate real Bloom levels by joining StudentPerformance and LearningObjective
    bloom_levels = []
    try:
        from plugins.kru.models import LearningObjective
        bloom_query = (
            select(
                LearningObjective.bloom_taxonomy_level,
                func.avg(StudentPerformance.percentage).label("avg_pct")
            )
            .join(LearningObjective, StudentPerformance.learning_objective_id == LearningObjective.id)
            .where(
                and_(
                    StudentPerformance.classroom_token == classroom_token,
                    StudentPerformance.academic_year == academic_year
                )
            )
        )
        if subject_code:
            bloom_query = bloom_query.where(StudentPerformance.subject_code == subject_code)
        if grade_level:
            bloom_query = bloom_query.where(StudentPerformance.grade_level == grade_level)
            
        bloom_query = bloom_query.group_by(LearningObjective.bloom_taxonomy_level)
        bloom_res = await db.execute(bloom_query)
        bloom_rows = bloom_res.all()
        
        BLOOM_MAP = {
            "remember": "จำ (Remember)",
            "understand": "เข้าใจ (Understand)",
            "apply": "ประยุกต์ (Apply)",
            "analyze": "วิเคราะห์ (Analyze)",
            "evaluate": "ประเมิน (Evaluate)",
            "create": "สร้าง (Create)",
        }
        
        if bloom_rows:
            bloom_levels = [
                {
                    "label": BLOOM_MAP.get(
                        row[0].value if hasattr(row[0], "value") else str(row[0]).lower().strip(), 
                        str(row[0])
                    ),
                    "pct": round(float(row[1]), 1) if row[1] is not None else 0.0
                }
                for row in bloom_rows if row[0] is not None
            ]
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning("Error calculating real Bloom levels: %s", str(e))
        
    # Fallback to zeroed levels if query returned empty or failed, ensuring UI won't crash
    if not bloom_levels:
        bloom_levels = [
            { "label": "จำ (Remember)", "pct": 0 },
            { "label": "เข้าใจ (Understand)", "pct": 0 },
            { "label": "ประยุกต์ (Apply)", "pct": 0 },
            { "label": "วิเคราะห์ (Analyze)", "pct": 0 },
            { "label": "ประเมิน (Evaluate)", "pct": 0 },
            { "label": "สร้าง (Create)", "pct": 0 },
        ]
    
    return {
        "students": students,
        "bloom_levels": bloom_levels,
        "available_subjects": available_subjects or ["คณิตศาสตร์", "วิทยาศาสตร์", "ภาษาไทย"],
        "available_years": available_years or [academic_year],
        "subject": subject_code or "คณิตศาสตร์",
        "classroom_token": classroom_token,
        "academic_year": academic_year
    }


@router.get("/longitudinal/{master_token_prefix}")
async def get_longitudinal_data(
    master_token_prefix: str,  # e.g., "STD-999"
    academic_year: Optional[str] = None,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Query longitudinal progression via composite_token LIKE 'STD-999-%'."""
    query = select(
        StudentPerformance.composite_token,
        StudentPerformance.grade_level,
        StudentPerformance.classroom_token,
        StudentPerformance.academic_year,
        StudentPerformance.subject_code,
        func.avg(StudentPerformance.score).label("avg_score")
    ).where(
        StudentPerformance.composite_token.ilike(f"{master_token_prefix}-%")
    )
    
    if academic_year:
        query = query.where(StudentPerformance.academic_year == academic_year)
    
    query = query.group_by(
        StudentPerformance.composite_token,
        StudentPerformance.grade_level,
        StudentPerformance.classroom_token,
        StudentPerformance.academic_year,
        StudentPerformance.subject_code
    ).order_by(StudentPerformance.academic_year)
    
    result = await db.execute(query)
    rows = result.all()
    
    return {
        "master_token_prefix": master_token_prefix,
        "data": [
            {
                "composite_token": row.composite_token,
                "grade_level": row.grade_level,
                "classroom_token": row.classroom_token,
                "academic_year": row.academic_year,
                "subject_code": row.subject_code,
                "avg_score": round(row.avg_score, 2) if row.avg_score else None
            }
            for row in rows
        ]
    }


class BulkPerformanceItem(BaseModel):
    composite_token: str
    score: float
    max_score: float
    subject_code: str
    classroom_token: str
    academic_year: str
    assessment_date: str  # ISO date YYYY-MM-DD


@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_create_performances(
    items: List[BulkPerformanceItem],
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Bulk insert student performances from uploaded Excel scores.

    Upserts by (composite_token, assessment_date, subject_code).
    Calculates percentage automatically.
    """
    created = 0
    updated = 0

    for item in items:
        percentage = (item.score / item.max_score * 100) if item.max_score > 0 else 0.0
        assessment_dt = datetime.strptime(item.assessment_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)

        # Check existing
        existing_query = select(StudentPerformance).where(
            and_(
                StudentPerformance.composite_token == item.composite_token,
                StudentPerformance.assessment_date == assessment_dt,
                StudentPerformance.subject_code == item.subject_code,
            )
        )
        existing_res = await db.execute(existing_query)
        existing = existing_res.scalar_one_or_none()

        if existing:
            existing.score = item.score
            existing.max_score = item.max_score
            existing.percentage = percentage
            existing.classroom_token = item.classroom_token
            existing.academic_year = item.academic_year
            existing.updated_at = datetime.now(timezone.utc)
            updated += 1
        else:
            # Extract metadata from composite_token for indexing
            # Format: STD-<hash>-G<grade>-C<class>-Y<year>-<subject>
            parts = item.composite_token.split("-")
            grade_level = None
            if len(parts) >= 4:
                try:
                    grade_level = int(parts[3].replace("G", ""))
                except ValueError:
                    pass

            perf = StudentPerformance(
                student_id=None,  # Anonymous; linked via composite_token only
                composite_token=item.composite_token,
                score=item.score,
                max_score=item.max_score,
                percentage=percentage,
                subject_code=item.subject_code,
                classroom_token=item.classroom_token,
                academic_year=item.academic_year,
                grade_level=grade_level,
                assessment_date=assessment_dt,
                is_active=True,
            )
            db.add(perf)
            created += 1

    await db.commit()
    return {
        "created": created,
        "updated": updated,
        "total": len(items),
    }
