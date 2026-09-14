"""
School lookup endpoints (search + verify) backed by the MOE/OBEC school catalog.

Data source: docs/v2/school68.xlsx — "สถานศึกษาตามสังกัดของประเทศไทย 2568"
(catalog.moe.go.th). License: Open Data Common (ข้อมูลสาธารณะ).
School names/codes are organisational data, not personal data (PDPA n/a).

Read-only endpoints; auth required (get_current_user).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from plugins.kru.models import School

router = APIRouter(tags=["schools"])


class SchoolRead(BaseModel):
    """School record returned by search/verify endpoints."""

    code: str
    name: str
    department_code: Optional[str] = None
    department_name: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    sub_district: Optional[str] = None
    postcode: Optional[str] = None
    school_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    model_config = {"from_attributes": True}


class SchoolSearchResponse(BaseModel):
    results: List[SchoolRead]
    total: int


class SchoolVerifyResponse(BaseModel):
    found: bool
    school: Optional[SchoolRead] = None


def _to_read(school: School) -> SchoolRead:
    lat = float(school.latitude) if school.latitude is not None else None
    lon = float(school.longitude) if school.longitude is not None else None
    return SchoolRead(
        code=school.code,
        name=school.name,
        department_code=school.department_code,
        department_name=school.department_name,
        province=school.province,
        district=school.district,
        sub_district=school.sub_district,
        postcode=school.postcode,
        school_type=school.school_type,
        latitude=lat,
        longitude=lon,
    )


@router.get("/search", response_model=SchoolSearchResponse)
async def search_schools(
    q: str = Query(..., min_length=1, max_length=100, description="ชื่อโรงเรียน หรือ prefix ของรหัสสถานศึกษา"),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> SchoolSearchResponse:
    """ค้นหาโรงเรียนตามชื่อ (ILIKE) หรือรหัสสถานศึกษา (prefix)"""
    term = q.strip()
    stmt = (
        select(School)
        .where(
            or_(
                School.name.ilike(f"%{term}%"),
                School.code.ilike(f"{term}%"),
            )
        )
        .order_by(School.name.asc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    schools = result.scalars().all()
    return SchoolSearchResponse(results=[_to_read(s) for s in schools], total=len(schools))


@router.get("/verify", response_model=SchoolVerifyResponse)
async def verify_school(
    school_id: str = Query(..., pattern=r"^\d{10}$", description="รหัสสถานศึกษา 10 หลัก"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> SchoolVerifyResponse:
    """ตรวจสอบรหัสสถานศึกษา 10 หลัก — คืนชื่อโรงเรียนทางการถ้าพบในข้อมูล MOE 2568"""
    result = await db.execute(select(School).where(School.code == school_id))
    school = result.scalar_one_or_none()
    if school is None:
        return SchoolVerifyResponse(found=False, school=None)
    return SchoolVerifyResponse(found=True, school=_to_read(school))
