"""
Pydantic schemas for the timetable API — the API contract the frontend
TypeScript types mirror 1:1 (AGENTS 5).
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ── lesson blocks ────────────────────────────────────────────────────────────
class LessonBlockCreate(BaseModel):
    teacher_id: str
    secondary_teacher_id: Optional[str] = None
    class_teachers: Optional[List[str]] = None  # N-teacher activity blocks
    classroom_id: str
    subject_area: str = Field(..., max_length=100)
    periods_per_week: int = Field(..., ge=1, le=40)
    is_double_period: bool = False
    fixed_day: Optional[int] = Field(None, ge=1, le=5)
    fixed_period: Optional[int] = Field(None, ge=1, le=8)
    is_homeroom: bool = False
    grade_group: Optional[str] = None


class LessonBlockRead(LessonBlockCreate):
    id: str
    school_id: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── solver input / output ────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    academic_year: str
    semester: str
    block_ids: Optional[List[str]] = None  # None = all active blocks of the term
    time_limit_seconds: Optional[float] = 30.0


class SlotAssignmentOut(BaseModel):
    block_id: str
    day: int
    period: int


class PreflightOut(BaseModel):
    ok: bool
    errors: List[str] = []
    warnings: List[str] = []


class GenerateResponse(BaseModel):
    status: str  # OPTIMAL | FEASIBLE | INFEASIBLE
    objective: float = 0.0
    assignments: List[SlotAssignmentOut] = []
    conflicts: List[str] = []
    preflight: PreflightOut


class ValidateMoveRequest(BaseModel):
    block_id: str
    day: int = Field(..., ge=1, le=5)
    period: int = Field(..., ge=1, le=8)


class ValidateMoveResponse(BaseModel):
    allowed: bool
    conflicts: List[str] = []


class PublishRequest(BaseModel):
    academic_year: str
    semester: str
    assignments: List[SlotAssignmentOut]
    result_status: str = "FEASIBLE"


class PublishResponse(BaseModel):
    published: bool
    entries_count: int
    auto_assign: dict = {}
    publish_log_id: str


# ── timetable view ───────────────────────────────────────────────────────────
class TimetableSlot(BaseModel):
    entry_id: str
    day: int
    period: int
    block_id: str
    classroom_id: str
    classroom_name: str
    teacher_id: str
    teacher_name: str
    secondary_teacher_id: Optional[str] = None
    secondary_teacher_name: Optional[str] = None
    subject_area: str
    is_double_period: bool = False
    is_homeroom: bool = False
    grade_group: Optional[str] = None


# ── substitutes / ledger ─────────────────────────────────────────────────────
class SubstituteRequest(BaseModel):
    timetable_entry_id: str
    substitute_teacher_id: str
    date: str  # ISO date
    period: int = Field(..., ge=1, le=8)
    reason: Optional[str] = None


class SubstituteCandidate(BaseModel):
    teacher_id: str
    teacher_name: str
    subject_areas: List[str] = []
    free: bool
    ledger_hours: float = 0.0


class SubstituteLogRead(BaseModel):
    id: str
    original_teacher_id: str
    original_teacher_name: str = ""
    substitute_teacher_id: str
    substitute_teacher_name: str = ""
    date: str
    period: int
    reason: Optional[str] = None
    status: str
    approved_by: Optional[str] = None


class LedgerEntry(BaseModel):
    teacher_id: str
    teacher_name: str
    approved_hours: float
    pending_hours: float
    total_hours: float


class ImportBlocksResponse(BaseModel):
    parsed: int
    errors: List[str] = []
    blocks: List[LessonBlockRead] = []
