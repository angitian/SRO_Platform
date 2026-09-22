import asyncio
"""
Curriculum API Router for Standards Import and Management
"""
from typing import List, Optional
import tempfile
import os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.models.user import User
from plugins.kru.models import CurriculumStandard, School, LessonPlan
from plugins.kru.curriculum_importer import CurriculumImporter
from plugins.kru.analysis import check_curriculum_alignment
from plugins.kru.obec_db import get_indicators, get_strands

router = APIRouter(tags=["curriculum"])


@router.post("/import/obec")
async def import_obec(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Import OBEC standards from CSV/JSON"""
    importer = CurriculumImporter(db)
    suffix = ".csv" if (file.filename or '').endswith('.csv') else ".json"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        if (file.filename or '').endswith('.csv'):
            standards = importer.parse_obec_csv(tmp_path)
        else:
            standards = importer.parse_obec_json(tmp_path)
        standards = importer.validate_duplicate(standards)
        inserted = await importer.bulk_insert_to_db(standards)
        return {"status": "success", "inserted": inserted}
    finally:
        os.unlink(tmp_path)


@router.post("/import/moe")
async def import_moe(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Import MOE standards from JSON"""
    importer = CurriculumImporter(db)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        standards = importer.parse_moe_json(tmp_path)
        standards = importer.validate_duplicate(standards)
        inserted = await importer.bulk_insert_to_db(standards)
        return {"status": "success", "inserted": inserted}
    finally:
        os.unlink(tmp_path)


@router.get("/status")
async def get_import_status(db: AsyncSession = Depends(get_db)):
    """Get import status by standard_body"""
    async def count_by_body(body: str) -> int:
        result = await db.execute(
            select(func.count()).where(CurriculumStandard.standard_body == body)
        )
        return result.scalar_one()

    return {
        "OBEC": {"count": await count_by_body('OBEC'), "last_sync": None},
        "MOE": {"count": await count_by_body('MOE'), "last_sync": None},
        "Common Core": {"count": await count_by_body('Common Core'), "last_sync": None},
    }


class SchoolPreferencesRequest(BaseModel):
    school_id: UUID
    standards: List[str]


@router.post("/school-preferences")
async def set_school_preferences(
    body: SchoolPreferencesRequest,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Set curriculum standards preferences for school"""
    result = await db.execute(select(School).where(School.id == body.school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")
    school.default_standards = body.standards
    await db.commit()
    return {"status": "success", "standards": body.standards}


@router.get("/alignment/{lesson_plan_id}")
async def get_curriculum_alignment(
    lesson_plan_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin', 'teacher'])),
    db: AsyncSession = Depends(get_db)
):
    """Check curriculum alignment for a lesson plan"""
    result = await db.execute(
        select(LessonPlan).where(LessonPlan.id == lesson_plan_id)
    )
    lesson_plan = result.scalar_one_or_none()
    if not lesson_plan:
        raise HTTPException(404, "Lesson plan not found")

    alignment = await check_curriculum_alignment(
        lesson_plan=lesson_plan,
        school_id=str(lesson_plan.school_id),
        db=db
    )
    return alignment


@router.get("/obec/indicators")
async def list_obec_indicators(
    subject: Optional[str] = Query(None, description="e.g. คณิตศาสตร์"),
    grade: Optional[str] = Query(None, description="e.g. ป.4"),
    year: Optional[int] = Query(None, description="e.g. 2560"),
    search: Optional[str] = Query(None, description="Keyword search"),
    standard_code: Optional[str] = Query(None, description="e.g. ค1.1"),
    strand: Optional[str] = Query(None, description="e.g. จำนวนและพีชคณิต"),
    indicator_ids: Optional[str] = Query(None, description="Comma-separated indicator_group_id values"),
):
    """
    Read-only list of OBEC indicators from the local SQLite DB (v_indicator_full).
    No auth required — curriculum data is public.
    """
    try:
        if indicator_ids:
            ids = [x.strip() for x in indicator_ids.split(",") if x.strip()]
            from plugins.kru.obec_db import get_indicator_by_group_ids
            items = await asyncio.to_thread(get_indicator_by_group_ids, ids)
        else:
            items = await asyncio.to_thread(
                get_indicators,
                subject_area=subject,
                grade_level=grade,
                curriculum_year=year,
                search=search,
                standard_code=standard_code,
                strand_name=strand,
            )
        return {
            "items": items,
            "total": len(items),
            "filters_applied": {
                "subject": subject,
                "grade": grade,
                "year": year,
                "search": search,
                "standard_code": standard_code,
                "strand": strand,
            },
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OBEC query error: {e}")


@router.get("/obec/strands")
async def list_obec_strands(
    subject: Optional[str] = Query(None, description="e.g. คณิตศาสตร์"),
    grade: Optional[str] = Query(None, description="e.g. ป.4"),
    year: Optional[int] = Query(None, description="e.g. 2560"),
):
    """
    Get distinct strand names for a given subject + grade + year.
    No auth required.
    """
    try:
        strands = await asyncio.to_thread(
            get_strands,
            subject_area=subject,
            grade_level=grade,
            curriculum_year=year,
        )
        return {
            "strands": strands,
            "total": len(strands),
            "filters_applied": {
                "subject": subject,
                "grade": grade,
                "year": year,
            },
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OBEC query error: {e}")
