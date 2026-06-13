"""Student Performance API Endpoints for V2.8 Data-Identity Decoupling

Query statistics directly via plaintext metadata columns without decryption.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.api.dependencies.auth import get_current_active_user
from app.api.dependencies.rbac import require_role
from app.plugins.kru.models import StudentPerformance, AINarrativeDataset

router = APIRouter()


@router.get("/stats")
async def get_performance_stats(
    classroom_token: str,
    academic_year: str,
    subject_code: Optional[str] = None,
    grade_level: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user)
):
    """Get performance statistics grouped by composite_token via plaintext columns."""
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
    
    return {
        "data": [
            {
                "composite_token": row.composite_token,
                "avg_score": round(row.avg_score, 2) if row.avg_score else None,
                "avg_percentage": round(row.avg_percentage, 2) if row.avg_percentage else None,
                "count": row.count,
                "grade_level": row.grade_level,
                "subject_code": row.subject_code
            }
            for row in rows
        ],
        "classroom_token": classroom_token,
        "academic_year": academic_year,
        "subject_code": subject_code,
        "grade_level": grade_level
    }


@router.get("/longitudinal/{master_token_prefix}")
async def get_longitudinal_data(
    master_token_prefix: str,  # e.g., "STD-999"
    academic_year: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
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
