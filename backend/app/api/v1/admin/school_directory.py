"""
School Directory — admin-only read-only lookup over the Ministry
school catalog (powerbi/master_edu.db, mounted :ro like obec_curriculum.db).

Used by the "เพิ่มโรงเรียน" form to search/browse the 58k-school national
directory and autofill รหัส/ชื่อ/ที่ตั้ง/สังกัด. Creating a School row in
Postgres remains the operational source of truth — this is only a catalog.
"""
import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies.rbac import require_role
from app.models.user import User
from plugins.kru.school_directory import get_filters, get_school, search_schools

router = APIRouter(prefix="/school-directory", tags=["admin"])


@router.get("/search")
async def search_directory(
    q: Optional[str] = Query(None, description="รหัสโรงเรียน (prefix) หรือชื่อ (contains)"),
    province: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    agency: Optional[str] = Query(None, description="สังกัด เช่น สพฐ."),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_role(['admin'])),
):
    """Search the national school directory (name/code + geo/agency filters)."""
    try:
        return await asyncio.to_thread(
            search_schools, q, province, district, agency, limit
        )
    except FileNotFoundError as e:
        raise HTTPException(
            503,
            "ชุดข้อมูลสถานศึกษากระทรวงยังไม่พร้อมใช้งาน (master_edu.db ไม่พบ) — "
            "ตรวจสอบว่า mount เข้า container แล้ว",
        ) from e


@router.get("/schools/{school_code}")
async def get_directory_school(
    school_code: str,
    current_user: User = Depends(require_role(['admin'])),
):
    """Exact lookup by 10-digit ministry school code (autofill by code)."""
    try:
        school = await asyncio.to_thread(get_school, school_code)
    except FileNotFoundError as e:
        raise HTTPException(
            503,
            "ชุดข้อมูลสถานศึกษากระทรวงยังไม่พร้อมใช้งาน (master_edu.db ไม่พบ)",
        ) from e
    if not school:
        raise HTTPException(404, f"ไม่พบโรงเรียนรหัส '{school_code}' ในข้อมูลกระทรวง")
    return school


@router.get("/filters")
async def directory_filters(
    province: Optional[str] = Query(None, description="ถ้าระบุ จะคืน districts ของจังหวัดนั้นด้วย"),
    current_user: User = Depends(require_role(['admin'])),
):
    """Filter options for the directory UI (provinces, agencies, districts)."""
    try:
        return await asyncio.to_thread(get_filters, province)
    except FileNotFoundError as e:
        raise HTTPException(
            503,
            "ชุดข้อมูลสถานศึกษากระทรวงยังไม่พร้อมใช้งาน (master_edu.db ไม่พบ)",
        ) from e
