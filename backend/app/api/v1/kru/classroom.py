# -*- coding: utf-8 -*-
"""Classroom and student endpoints for KRU Plugin."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, delete, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from plugins.kru.models import Classroom, Student, Teacher
from plugins.kru.schemas import ClassroomCreate, ClassroomUpdate, BulkStudentCreate, StudentUpdate
from app.api.dependencies.rbac import _inject_user_context

from ._shared import (
    _get_or_create_school_teacher,
    _get_or_create_teacher,
    _find_or_create_academic_context_for_classroom,
)

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Classroom endpoints (V2.8) ────────────────────────────────────────────────

@router.post("/classrooms", status_code=status.HTTP_201_CREATED)
async def create_classroom(
    payload: ClassroomCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Create a new classroom (subject-agnostic)."""
    import traceback
    try:
        await _inject_user_context(db, current_user.id)

        teacher = await _get_or_create_teacher(db, current_user)

        classroom = Classroom(
            school_id=teacher.school_id,
            teacher_id=teacher.id,
            name=payload.name,
            grade_level=payload.grade_level,
            semester=payload.semester,
            academic_year=payload.academic_year,
            class_size=payload.class_size,
        )
        db.add(classroom)
        await db.commit()

        cid = str(classroom.id)
        cname = classroom.name
        cgrade = classroom.grade_level
        csem = classroom.semester
        cyear = classroom.academic_year
        csize = classroom.class_size
        ccat = classroom.created_at

        return {
            "id": cid,
            "name": cname,
            "grade_level": cgrade,
            "semester": csem,
            "academic_year": cyear,
            "class_size": csize,
            "created_at": ccat.isoformat() if ccat else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"[create_classroom] {type(e).__name__}: {e}\n{tb}")
        raise HTTPException(status_code=500, detail=f"[DEBUG] {type(e).__name__}: {str(e)}")


@router.get("/classrooms")
async def get_classrooms(
    academic_year: Optional[str] = Query(None),
    semester: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List classrooms for the current teacher."""
    await _inject_user_context(db, current_user.id)

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        return {"items": [], "total": 0}

    q = select(Classroom).where(
        and_(Classroom.teacher_id == teacher.id, Classroom.is_active == True)
    )

    if academic_year:
        q = q.where(Classroom.academic_year == academic_year)
    if semester:
        q = q.where(Classroom.semester == semester)

    result = await db.execute(q.order_by(Classroom.created_at.desc()))
    classrooms = result.scalars().all()

    # P16-audit (Step 2): aggregate real student counts per classroom name.
    # Student.classroom is a name string (not FK), so we group by name and
    # match against Classroom.name. This lets the dashboard show the real
    # student count instead of the configured class_size capacity.
    count_stmt = (
        select(Student.classroom, func.count(Student.id))
        .where(
            Student.teacher_id == teacher.id,
            Student.is_active == True,
        )
        .group_by(Student.classroom)
    )
    count_rows = (await db.execute(count_stmt)).all()
    student_counts = {row[0]: row[1] for row in count_rows}

    items = []
    for c in classrooms:
        items.append({
            "id": str(c.id),
            "name": c.name,
            "grade_level": c.grade_level,
            "semester": c.semester,
            "academic_year": c.academic_year,
            "class_size": c.class_size,
            "student_count": student_counts.get(c.name, 0),
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        })

    return {
        "items": items,
        "total": len(items),
    }


@router.patch("/classrooms/{classroom_id}")
async def update_classroom(
    classroom_id: str,
    payload: ClassroomUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update an existing classroom."""
    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    res = await db.execute(
        select(Classroom).where(
            and_(
                Classroom.id == cid,
                Classroom.teacher_id == teacher.id,
                Classroom.is_active == True,
            )
        )
    )
    classroom = res.scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found")

    update_fields = payload.model_dump(exclude_none=True)
    for field, value in update_fields.items():
        if hasattr(classroom, field):
            setattr(classroom, field, value)

    classroom.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(classroom)

    return {
        "id": str(classroom.id),
        "name": classroom.name,
        "grade_level": classroom.grade_level,
        "semester": classroom.semester,
        "academic_year": classroom.academic_year,
        "class_size": classroom.class_size,
        "updated_at": classroom.updated_at.isoformat() if classroom.updated_at else None,
    }


@router.delete("/classrooms/{classroom_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_classroom(
    classroom_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete a classroom by setting is_active = False."""
    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    teacher = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = teacher.scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    res = await db.execute(
        select(Classroom).where(
            and_(
                Classroom.id == cid,
                Classroom.teacher_id == teacher.id,
                Classroom.is_active == True,
            )
        )
    )
    classroom = res.scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found")

    classroom.is_active = False
    classroom.updated_at = datetime.now(timezone.utc)
    await db.commit()


@router.post("/classrooms/{classroom_id}/academic-context")
async def resolve_classroom_academic_context(
    classroom_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Find-or-create an AcademicContext (+ Project) bound to a Classroom.

    Used by the workspace when a classroom-backed course card is opened so
    that lesson-plan upload (which requires `academic_context_id` + a project)
    works without a schema migration.
    """
    try:
        cid = uuid.UUID(classroom_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classroom_id")

    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    ).scalar_one_or_none()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    classroom = (
        await db.execute(
            select(Classroom).where(
                and_(
                    Classroom.id == cid,
                    Classroom.teacher_id == teacher.id,
                    Classroom.is_active == True,
                )
            )
        )
    ).scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found")

    ctx, created = await _find_or_create_academic_context_for_classroom(
        db, current_user, classroom
    )
    return {
        "id": str(ctx.id),
        "project_id": str(ctx.project_id) if ctx.project_id else None,
        "created": created,
    }


# ── Student endpoints ─────────────────────────────────────────────────────────

@router.post("/students/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_create_students(
    payload: BulkStudentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Bulk create encrypted student records from browser-uploaded CSV."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    classroom_ids = {item.classroom_id for item in payload.items}
    cls_result = await db.execute(
        select(Classroom).where(Classroom.id.in_(classroom_ids))
    )
    cls_map = {str(c.id): c for c in cls_result.scalars().all()}

    rows = []
    for item in payload.items:
        cls = cls_map.get(str(item.classroom_id))
        rows.append({
            "id": uuid.uuid4(),
            "school_id": school.id,
            "teacher_id": teacher.id,
            "student_id": item.anonymized_id,
            "first_name": "",
            "last_name": "",
            "anonymized_id": item.anonymized_id,
            "encrypted_name": item.encrypted_name,
            "encrypted_student_id": item.encrypted_student_id,
            "encryption_key_version": item.encryption_key_version,
            "classroom": cls.name if cls else "",
            "grade_level": cls.grade_level if cls else 0,
        })

    await db.execute(
        pg_insert(Student).values(rows).on_conflict_do_nothing()
    )
    await db.commit()

    return {"created": len(rows)}


@router.get("/students")
async def list_students(
    classroom_id: Optional[str] = Query(None, description="Classroom UUID"),
    classroom_name: Optional[str] = Query(None, description="Classroom name token, e.g. ป.2/1"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """List active students for a given classroom (encrypted data for client-side decryption)."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    # Resolve classroom by UUID or by name/token
    target_name = classroom_name
    classroom = None
    if classroom_id:
        try:
            cid = uuid.UUID(classroom_id)
            cls_res = await db.execute(
                select(Classroom).where(
                    and_(
                        Classroom.id == cid,
                        Classroom.teacher_id == teacher.id,
                        Classroom.is_active == True,
                    )
                )
            )
            classroom = cls_res.scalar_one_or_none()
        except ValueError:
            # classroom_id is a name/token (e.g. "CU.2/1" or "ป.2/1")
            target_name = classroom_id

    if not classroom and target_name:
        cls_res = await db.execute(
            select(Classroom).where(
                and_(
                    Classroom.name == target_name,
                    Classroom.teacher_id == teacher.id,
                    Classroom.is_active == True,
                )
            ).limit(1)
        )
        classroom = cls_res.scalar_one_or_none()

    # Query students by classroom name if found, else fallback to all active students for teacher
    cls_filter_name = classroom.name if classroom else (target_name if target_name and not target_name.startswith(("http", "23", "15")) else None)
    
    query_conditions = [
        Student.teacher_id == teacher.id,
        Student.school_id == school.id,
        Student.is_active == True,
    ]
    if cls_filter_name:
        query_conditions.append(Student.classroom == cls_filter_name)

    result = await db.execute(
        select(Student).where(and_(*query_conditions)).order_by(Student.created_at.asc())
    )
    students = result.scalars().all()

    # Fallback: If filtered query returned 0 students AND we couldn't
    # resolve a specific classroom (legacy name token / academic-context
    # UUID that doesn't match a Classroom row), fetch all active students
    # for the teacher. When a real classroom was resolved but simply has
    # no students yet, return an empty list so the UI can prompt the
    # teacher to add students to that classroom.
    if not students and cls_filter_name and classroom is None:
        fallback_res = await db.execute(
            select(Student).where(
                and_(
                    Student.teacher_id == teacher.id,
                    Student.school_id == school.id,
                    Student.is_active == True,
                )
            ).order_by(Student.created_at.asc())
        )
        students = fallback_res.scalars().all()

    return {
        "items": [
            {
                "id": str(s.id),
                "anonymized_id": s.anonymized_id or "",
                "encrypted_name": s.encrypted_name or "",
                "encrypted_student_id": s.encrypted_student_id or "",
                "classroom": s.classroom or "",
                "grade_level": s.grade_level or 0,
                "encryption_key_version": s.encryption_key_version or 1,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in students
        ]
    }


@router.patch("/students/{student_id}")
async def update_student(
    student_id: str,
    payload: StudentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Update encrypted fields of a student record."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    try:
        sid = uuid.UUID(student_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid student_id")

    result = await db.execute(
        select(Student).where(
            and_(
                Student.id == sid,
                Student.teacher_id == teacher.id,
                Student.is_active == True,
            )
        )
    )
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if payload.encrypted_name is not None:
        student.encrypted_name = payload.encrypted_name
    if payload.encrypted_student_id is not None:
        student.encrypted_student_id = payload.encrypted_student_id

    student.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(student)

    return {
        "id": str(student.id),
        "anonymized_id": student.anonymized_id or "",
        "encrypted_name": student.encrypted_name or "",
        "encrypted_student_id": student.encrypted_student_id or "",
        "classroom": student.classroom or "",
        "grade_level": student.grade_level or 0,
        "encryption_key_version": student.encryption_key_version or 1,
        "updated_at": student.updated_at.isoformat() if student.updated_at else None,
    }


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
) -> None:
    """Soft-delete a student by setting is_active = False."""
    school, teacher = await _get_or_create_school_teacher(db, current_user)

    try:
        sid = uuid.UUID(student_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid student_id")

    result = await db.execute(
        select(Student).where(
            and_(
                Student.id == sid,
                Student.teacher_id == teacher.id,
                Student.is_active == True,
            )
        )
    )
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    student.is_active = False
    student.updated_at = datetime.now(timezone.utc)
    await db.commit()
