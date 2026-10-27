"""Subject catalog schemas (ทะเบียนวิชาเรียน)."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class SubjectTeacherRead(BaseModel):
    id: str
    teacher_code: Optional[str] = None
    first_name: str
    last_name: Optional[str] = None


class SubjectRead(BaseModel):
    id: str
    name: str
    subject_code: Optional[str] = None
    subject_area: Optional[str] = None
    grade_levels: List[int] = []
    tags: List[str] = []
    auto_created: bool = False
    is_active: bool = True
    card_count: int = 0              # academic_contexts linked to this subject
    teachers: List[SubjectTeacherRead] = []


class SubjectListResponse(BaseModel):
    subjects: List[SubjectRead] = []


class SubjectCreate(BaseModel):
    name: str = Field(..., max_length=200)
    subject_code: Optional[str] = Field(None, max_length=50)
    subject_area: Optional[str] = Field(None, max_length=100)
    grade_levels: List[int] = []
    tags: List[str] = []
    teacher_ids: List[str] = []


class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    subject_code: Optional[str] = Field(None, max_length=50)
    subject_area: Optional[str] = Field(None, max_length=100)
    grade_levels: Optional[List[int]] = None
    tags: Optional[List[str]] = None
    is_active: Optional[bool] = None
    auto_created: Optional[bool] = None  # ส่ง False เพื่อยืนยัน (เคลียร์ 'สร้างอัตโนมัติ')
    teacher_ids: Optional[List[str]] = None


class SubjectDetailResponse(BaseModel):
    subject: SubjectRead


class SubjectDeleteResponse(BaseModel):
    deleted: str
