"""
Students API Router with Client-Side Encryption

Sensitive data is encrypted by the client before sending.
The backend only stores encrypted values and never sees plaintext or key bytes.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from uuid import UUID

from app.config.database import get_db
from app.api.dependencies.rbac import get_current_teacher, require_role
from plugins.kru.models import Student, Teacher, TeacherEncryptionKey

router = APIRouter(tags=["students"])


class StudentCreate(BaseModel):
    """Create student with client-side encrypted sensitive data"""
    # Non-sensitive fields (sent as plaintext)
    classroom: str = Field(..., max_length=20)
    grade_level: int
    school_id: UUID

    # Encrypted fields (from client-side encryption)
    encrypted_name: str = Field(..., description="Base64 ciphertext from client AES-GCM")
    encrypted_student_id: str = Field(..., description="Base64 ciphertext from client AES-GCM")
    anonymized_id: str = Field(..., description="Deterministic anonymized ID for display")
    encryption_key_version: int = Field(default=1, description="Key version used for encryption")


class StudentResponse(BaseModel):
    id: str
    classroom: str
    grade_level: int
    school_id: str
    encrypted_name: str
    encrypted_student_id: str
    anonymized_id: str
    encryption_key_version: int
    teacher_id: Optional[str] = None
    created_at: Optional[str] = None


@router.post("", response_model=StudentResponse)
@router.post("/", response_model=StudentResponse)
async def create_student(
    student: StudentCreate,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Create student — client has already encrypted sensitive data."""
    # Verify teacher has an active encryption key
    key_result = await db.execute(
        select(TeacherEncryptionKey).where(
            TeacherEncryptionKey.teacher_id == current_teacher.id,
            TeacherEncryptionKey.is_active == True
        )
    )
    teacher_key = key_result.scalar_one_or_none()

    if not teacher_key:
        raise HTTPException(400, "Teacher encryption key not found. Generate one first.")

    # Store encrypted data directly — backend never decrypts
    db_student = Student(
        school_id=student.school_id,
        classroom=student.classroom,
        grade_level=student.grade_level,
        # Encrypted fields from client
        encrypted_name=student.encrypted_name,
        encrypted_student_id=student.encrypted_student_id,
        anonymized_id=student.anonymized_id,
        encryption_key_version=student.encryption_key_version,
        teacher_id=current_teacher.id,
        # Zero-Knowledge: Plaintext first_name/last_name are not stored
        first_name=None,
        last_name=None,
        student_id=student.anonymized_id,
    )

    db.add(db_student)
    await db.commit()
    await db.refresh(db_student)

    return {
        "id": str(db_student.id),
        "classroom": db_student.classroom,
        "grade_level": db_student.grade_level,
        "school_id": str(db_student.school_id),
        "encrypted_name": db_student.encrypted_name,
        "encrypted_student_id": db_student.encrypted_student_id,
        "anonymized_id": db_student.anonymized_id,
        "encryption_key_version": db_student.encryption_key_version,
        "teacher_id": str(db_student.teacher_id) if db_student.teacher_id else None,
        "created_at": db_student.created_at.isoformat() if db_student.created_at else None,
    }


@router.get("", response_model=List[StudentResponse])
@router.get("/", response_model=List[StudentResponse])
async def list_students(
    classroom: Optional[str] = None,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """List students for current teacher — returns encrypted data for client-side decryption."""
    q = select(Student).where(
        Student.teacher_id == current_teacher.id,
        Student.is_active == True
    )

    if classroom:
        q = q.where(Student.classroom == classroom)

    result = await db.execute(q.order_by(Student.created_at.desc()))
    students = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "classroom": s.classroom,
            "grade_level": s.grade_level,
            "school_id": str(s.school_id) if s.school_id else "",
            "encrypted_name": s.encrypted_name or "",
            "encrypted_student_id": s.encrypted_student_id or "",
            "anonymized_id": s.anonymized_id or "",
            "encryption_key_version": s.encryption_key_version or 1,
            "teacher_id": str(s.teacher_id) if s.teacher_id else None,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in students
    ]


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: UUID,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Get a single student by ID."""
    result = await db.execute(
        select(Student).where(
            Student.id == student_id,
            Student.teacher_id == current_teacher.id,
            Student.is_active == True
        )
    )
    student = result.scalar_one_or_none()

    if not student:
        raise HTTPException(404, "Student not found")

    return {
        "id": str(student.id),
        "classroom": student.classroom,
        "grade_level": student.grade_level,
        "school_id": str(student.school_id) if student.school_id else "",
        "encrypted_name": student.encrypted_name or "",
        "encrypted_student_id": student.encrypted_student_id or "",
        "anonymized_id": student.anonymized_id or "",
        "encryption_key_version": student.encryption_key_version or 1,
        "teacher_id": str(student.teacher_id) if student.teacher_id else None,
        "created_at": student.created_at.isoformat() if student.created_at else None,
    }
