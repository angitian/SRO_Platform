"""
Teacher Profile endpoints for SRO App V2
Single Source of Truth: Powered by Teacher model in plugins.kru.models
"""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_database_session, get_current_user
from app.schemas.teacher_profile import TeacherProfileCreate, TeacherProfileUpdate, TeacherProfileRead
from app.models.user import User
from plugins.kru.models import Teacher, School

router = APIRouter()


def _build_profile_response(teacher: Teacher, school: Optional[School]) -> TeacherProfileRead:
    """Helper to convert Teacher + School into TeacherProfileRead response."""
    return TeacherProfileRead(
        id=teacher.id,
        user_id=teacher.user_id,
        full_name=f"{teacher.first_name} {teacher.last_name}".strip() if teacher.last_name else teacher.first_name,
        teacher_code=teacher.teacher_code or teacher.employee_id or "",
        school_name=school.name if school else "",
        school_id=school.code if (school and school.code) else "1000000000",
        department=teacher.department,
        academic_rank=teacher.academic_rank,
        created_at=teacher.created_at,
        updated_at=teacher.updated_at,
    )


async def _get_or_create_school(db: AsyncSession, school_name: str, school_code: str) -> School:
    """Find or create School by code."""
    result = await db.execute(select(School).where(School.code == school_code))
    school = result.scalar_one_or_none()
    if not school:
        school = School(name=school_name, code=school_code)
        db.add(school)
        await db.flush()
    elif school.name != school_name:
        school.name = school_name
        await db.flush()
    return school


@router.get("/me", response_model=TeacherProfileRead)
async def get_my_teacher_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Get current user's teacher profile"""
    result = await db.execute(
        select(Teacher).where(
            Teacher.user_id == uuid.UUID(str(current_user.id)),
            Teacher.is_active == True
        )
    )
    teacher = result.scalar_one_or_none()

    if teacher is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher profile not found. Please create your profile first."
        )

    school_res = await db.execute(select(School).where(School.id == teacher.school_id))
    school = school_res.scalar_one_or_none()

    return _build_profile_response(teacher, school)


@router.post("/me", response_model=TeacherProfileRead)
async def create_my_teacher_profile(
    profile_data: TeacherProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Create teacher profile for current user"""
    # Check if profile already exists
    result = await db.execute(
        select(Teacher).where(
            Teacher.user_id == uuid.UUID(str(current_user.id)),
            Teacher.is_active == True
        )
    )
    existing = result.scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Teacher profile already exists. Use PUT to update."
        )

    # Get or create school
    school = await _get_or_create_school(db, profile_data.school_name, profile_data.school_id)

    name_parts = profile_data.full_name.split(" ", 1)
    first_name = name_parts[0]
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    new_teacher = Teacher(
        user_id=uuid.UUID(str(current_user.id)),
        school_id=school.id,
        first_name=first_name,
        last_name=last_name,
        email=str(current_user.email),
        employee_id=profile_data.teacher_code or f"USR-{str(current_user.id)[:8].upper()}",
        teacher_code=profile_data.teacher_code,
        department=profile_data.department,
        academic_rank=profile_data.academic_rank,
    )

    db.add(new_teacher)
    await db.commit()
    await db.refresh(new_teacher)

    return _build_profile_response(new_teacher, school)


@router.put("/me", response_model=TeacherProfileRead)
async def update_my_teacher_profile(
    profile_data: TeacherProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Update current user's teacher profile (create if not exists)"""
    result = await db.execute(
        select(Teacher).where(
            Teacher.user_id == uuid.UUID(str(current_user.id)),
            Teacher.is_active == True
        )
    )
    teacher = result.scalar_one_or_none()

    if teacher is None:
        # Upsert behavior if not exists
        if not profile_data.full_name or not profile_data.school_name or not profile_data.school_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="full_name, school_name, and school_id are required when creating a new profile"
            )

        school = await _get_or_create_school(db, profile_data.school_name, profile_data.school_id)
        name_parts = profile_data.full_name.split(" ", 1)
        new_teacher = Teacher(
            user_id=uuid.UUID(str(current_user.id)),
            school_id=school.id,
            first_name=name_parts[0],
            last_name=name_parts[1] if len(name_parts) > 1 else "",
            email=str(current_user.email),
            employee_id=profile_data.teacher_code or f"USR-{str(current_user.id)[:8].upper()}",
            teacher_code=profile_data.teacher_code,
            department=profile_data.department,
            academic_rank=profile_data.academic_rank,
        )
        db.add(new_teacher)
        await db.commit()
        await db.refresh(new_teacher)
        return _build_profile_response(new_teacher, school)

    # Update existing teacher
    if profile_data.school_id or profile_data.school_name:
        school_res = await db.execute(select(School).where(School.id == teacher.school_id))
        cur_school = school_res.scalar_one_or_none()
        s_code = profile_data.school_id or (cur_school.code if cur_school else "1000000000")
        s_name = profile_data.school_name or (cur_school.name if cur_school else "School")
        school = await _get_or_create_school(db, s_name, s_code)
        teacher.school_id = school.id
    else:
        school_res = await db.execute(select(School).where(School.id == teacher.school_id))
        school = school_res.scalar_one_or_none()

    if profile_data.full_name:
        name_parts = profile_data.full_name.split(" ", 1)
        teacher.first_name = name_parts[0]
        teacher.last_name = name_parts[1] if len(name_parts) > 1 else ""

    if profile_data.teacher_code is not None:
        teacher.teacher_code = profile_data.teacher_code
        teacher.employee_id = profile_data.teacher_code
    if profile_data.department is not None:
        teacher.department = profile_data.department
    if profile_data.academic_rank is not None:
        teacher.academic_rank = profile_data.academic_rank

    await db.commit()
    await db.refresh(teacher)

    return _build_profile_response(teacher, school)
