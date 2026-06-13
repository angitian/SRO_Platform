"""
Admin API Router for RBAC Management
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import require_role
from app.models.user import User
from plugins.kru.models import School, TeacherClassroomAssignment
from plugins.kru.schemas import TeacherClassroomAssignmentCreate

router = APIRouter(tags=["admin"])


@router.get("/users")
async def get_all_users(
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User))
    return result.scalars().all()


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    role: str,
    current_user: User = Depends(require_role(['admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    if role not in ['admin', 'school_admin', 'teacher', 'viewer']:
        raise HTTPException(400, "Invalid role")
    user.role = role
    await db.commit()
    return {"status": "success", "role": role}


@router.post("/teacher-classroom-assignments")
async def create_assignment(
    assignment: TeacherClassroomAssignmentCreate,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    db_assignment = TeacherClassroomAssignment(**assignment.model_dump())
    db.add(db_assignment)
    await db.commit()
    await db.refresh(db_assignment)
    return db_assignment


@router.delete("/teacher-classroom-assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(TeacherClassroomAssignment).where(TeacherClassroomAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(404, "Assignment not found")
    await db.delete(assignment)
    await db.commit()
    return {"status": "success"}


@router.put("/schools/{school_id}/mode")
async def toggle_school_mode(
    school_id: UUID,
    enabled: bool,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")
    school.school_mode_enabled = enabled
    await db.commit()
    return {"status": "success", "school_mode_enabled": enabled}
