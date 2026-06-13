"""
Teacher Profile endpoints for SRO App V2
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, Any

from app.api.deps import get_database_session, get_current_user
from app.schemas.teacher_profile import TeacherProfileCreate, TeacherProfileUpdate, TeacherProfileRead
from app.models.teacher_profile import TeacherProfile
from app.models.user import User

router = APIRouter()


@router.get("/me", response_model=TeacherProfileRead)
async def get_my_teacher_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Get current user's teacher profile"""
    result = await db.execute(
        select(TeacherProfile).where(
            TeacherProfile.user_id == str(current_user.id),
            TeacherProfile.is_deleted == False
        )
    )
    profile = result.scalar_one_or_none()

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Teacher profile not found. Please create your profile first."
        )

    return TeacherProfileRead.from_orm(profile)


@router.post("/me", response_model=TeacherProfileRead)
async def create_my_teacher_profile(
    profile_data: TeacherProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Create teacher profile for current user"""
    # Check if profile already exists
    result = await db.execute(
        select(TeacherProfile).where(
            TeacherProfile.user_id == str(current_user.id),
            TeacherProfile.is_deleted == False
        )
    )
    existing = result.scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Teacher profile already exists. Use PUT to update."
        )

    # Create new profile
    new_profile = TeacherProfile(
        user_id=str(current_user.id),
        full_name=profile_data.full_name,
        teacher_code=profile_data.teacher_code,
        school_name=profile_data.school_name,
        school_id=profile_data.school_id,
        department=profile_data.department,
        academic_rank=profile_data.academic_rank,
    )

    db.add(new_profile)
    await db.commit()
    await db.refresh(new_profile)

    return TeacherProfileRead.from_orm(new_profile)


@router.put("/me", response_model=TeacherProfileRead)
async def update_my_teacher_profile(
    profile_data: TeacherProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> TeacherProfileRead:
    """Update current user's teacher profile (create if not exists)"""
    result = await db.execute(
        select(TeacherProfile).where(
            TeacherProfile.user_id == str(current_user.id),
            TeacherProfile.is_deleted == False
        )
    )
    profile = result.scalar_one_or_none()

    if profile is None:
        # Create new profile from update data (upsert behavior)
        if not profile_data.full_name or not profile_data.school_name or not profile_data.school_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="full_name, school_name, and school_id are required when creating a new profile"
            )

        new_profile = TeacherProfile(
            user_id=str(current_user.id),
            full_name=profile_data.full_name,
            teacher_code=profile_data.teacher_code,
            school_name=profile_data.school_name,
            school_id=profile_data.school_id,
            department=profile_data.department,
            academic_rank=profile_data.academic_rank,
        )
        db.add(new_profile)
        await db.commit()
        await db.refresh(new_profile)
        return TeacherProfileRead.from_orm(new_profile)

    # Update existing profile
    update_dict = profile_data.dict(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)

    return TeacherProfileRead.from_orm(profile)
