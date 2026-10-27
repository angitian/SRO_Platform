"""
Pydantic schemas for the timetable API — the API contract the frontend
TypeScript types mirror 1:1 (AGENTS 5).
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ── lesson blocks ────────────────────────────────────────────────────────────
class FixedSlot(BaseModel):
    """One pinned (day, period) slot — multi-slot activities store a list."""
    day: int = Field(..., ge=1, le=7)
    period: int = Field(..., ge=1, le=12)


class LessonBlockCreate(BaseModel):
    teacher_id: str
    secondary_teacher_id: Optional[str] = None
    class_teachers: Optional[List[str]] = None  # N-teacher activity blocks
    classroom_id: str
    subject_area: str = Field(..., max_length=100)
    periods_per_week: int = Field(..., ge=1, le=40)
    is_double_period: bool = False
    fixed_day: Optional[int] = Field(None, ge=1, le=7)
    fixed_period: Optional[int] = Field(None, ge=1, le=12)
    # Multi-slot pins (POC Fixed_Slots: คาบ "6,7") — takes precedence over
    # fixed_day/fixed_period when present.
    fixed_slots: Optional[List[FixedSlot]] = None
    # Shared-activity key — blocks expanded from one activity row lock to
    # identical slots and count shared supervisors once.
    activity_group: Optional[str] = Field(None, max_length=50)
    # คาบแล็บ — periods/week that must land in room_id.
    lab_periods: Optional[int] = Field(None, ge=0, le=40)
    is_homeroom: bool = False
    grade_group: Optional[str] = None
    # ── Facility & pedagogy flags (SRO_Timetable/logic.md) ──
    room_id: Optional[str] = None
    is_outdoor_pe: bool = False
    is_heavy_subject: bool = False
    # Owning timetable (None = legacy term scope)
    schedule_id: Optional[str] = None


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
    schedule_id: Optional[str] = None      # timetable this solve belongs to (shape + constraints)
    time_limit_seconds: Optional[float] = 30.0


class SlotAssignmentOut(BaseModel):
    block_id: str
    day: int
    period: int


class PreflightOut(BaseModel):
    ok: bool
    errors: List[str] = []
    warnings: List[str] = []


class MissingBlockOut(BaseModel):
    """One (partially) unplaceable block from a PARTIAL solve (P3)."""
    block_id: str
    subject_area: str
    teacher_id: Optional[str] = None
    teacher_name: Optional[str] = None
    classroom_id: Optional[str] = None
    classroom_name: Optional[str] = None
    periods_missing: int


class GenerateResponse(BaseModel):
    status: str  # OPTIMAL | FEASIBLE | PARTIAL | INFEASIBLE
    objective: float = 0.0
    assignments: List[SlotAssignmentOut] = []
    conflicts: List[str] = []
    preflight: PreflightOut
    # P3 — two-phase fallback: blocks the solver could not place.
    missing_blocks: List[MissingBlockOut] = []
    note: Optional[str] = None  # Thai summary e.g. "จัดได้ 285/294 คาบ — ขาด: …"


class ValidateMoveRequest(BaseModel):
    block_id: str
    day: int = Field(..., ge=1, le=7)
    period: int = Field(..., ge=1, le=12)


class ValidateMoveResponse(BaseModel):
    allowed: bool
    conflicts: List[str] = []


class PublishRequest(BaseModel):
    academic_year: str
    semester: str
    assignments: List[SlotAssignmentOut]
    schedule_id: Optional[str] = None  # owning timetable (entries + delete scope)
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
    room_id: Optional[str] = None
    room_name: Optional[str] = None
    is_outdoor_pe: bool = False
    is_heavy_subject: bool = False


# ── rooms (facilities) ───────────────────────────────────────────────────────
class RoomCreate(BaseModel):
    name: str = Field(..., max_length=100)
    capacity: int = Field(40, ge=1, le=1000)
    facility_type: Optional[str] = Field(None, max_length=50)


class RoomRead(RoomCreate):
    id: str
    school_id: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── variant days (per-date master overrides) ─────────────────────────────────
class VariantDayCreate(BaseModel):
    academic_year: str = Field(..., max_length=10)
    semester: str = Field(..., max_length=10)
    variant_date: str  # ISO date (YYYY-MM-DD) — the date this variant applies to
    label: Optional[str] = Field(None, max_length=255)
    reason: Optional[str] = None


class VariantDayRead(BaseModel):
    id: str
    school_id: str
    academic_year: str
    semester: str
    variant_date: str
    day_of_week: int
    label: Optional[str] = None
    reason: Optional[str] = None
    status: str  # draft | active
    created_at: Optional[datetime] = None


class VariantEntryOut(BaseModel):
    block_id: str
    period: Optional[int] = None  # NULL when mode == cut
    mode: str  # pinned | solved | cut


class VariantBlockRequest(BaseModel):
    block_id: str


class VariantPinRequest(VariantBlockRequest):
    period: int = Field(..., ge=1, le=12)


class VariantSlotOut(BaseModel):
    """One (classroom, period) cell of a variant day — master-derived or overridden."""
    classroom_id: str
    classroom_name: str
    period: int
    block_id: Optional[str] = None
    subject_area: Optional[str] = None
    teacher_name: Optional[str] = None
    mode: Optional[str] = None  # pinned | solved | cut | master (default)
    is_double_period: bool = False
    is_homeroom: bool = False
    room_name: Optional[str] = None
    is_outdoor_pe: bool = False
    is_heavy_subject: bool = False


class VariantDayDetail(BaseModel):
    variant: VariantDayRead
    slots: List[VariantSlotOut] = []
    master_entries: List[TimetableSlot] = []
    conflicts: List[str] = []
    solved: bool = False


class VariantSolveRequest(BaseModel):
    time_limit_seconds: Optional[float] = 10.0
    schedule_id: Optional[str] = None  # schedule shape (periods/rules) for the day solver


class VariantSolveResponse(BaseModel):
    status: str  # OPTIMAL | FEASIBLE | INFEASIBLE
    objective: float = 0.0
    assignments: List[SlotAssignmentOut] = []
    conflicts: List[str] = []


# ── substitutes / ledger ─────────────────────────────────────────────────────
class SubstituteRequest(BaseModel):
    timetable_entry_id: str
    substitute_teacher_id: str
    date: str  # ISO date
    period: int = Field(..., ge=1, le=12)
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
    warnings: List[str] = []  # placeholder identifiers ignored (ไม่ merge)
    blocks: List[LessonBlockRead] = []
    # P1 — zero-silent-drops accounting:
    # total_rows == imported + merged + skipped + len(errors)
    total_rows: int = 0
    imported: int = 0
    merged: int = 0
    skipped: int = 0
    upserted_teachers: int = 0
    upserted_classrooms: int = 0
    upserted_rooms: int = 0


# ── public share links (time_table.md §6.2/6.3) ─────────────────────────────
class ShareLinkCreate(BaseModel):
    academic_year: str = Field(..., max_length=10)
    semester: str = Field(..., max_length=10)
    label: Optional[str] = Field(None, max_length=255)


class ShareLinkRead(BaseModel):
    id: str
    school_id: str
    token: str
    academic_year: str
    semester: str
    label: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── teacher workload (ภาระงานครู — logic.md §3.2) ───────────────────────────
class WorkloadRow(BaseModel):
    """Per-teacher workload summary computed from published timetable_entries."""
    teacher_id: str
    teacher_name: str
    periods_per_week: int = 0
    max_per_day: int = 0
    consecutive_max: int = 0
    gaps: int = 0
    daily: List[List[bool]] = []  # 5 days × 8 periods busy mask


class WorkloadResponse(BaseModel):
    academic_year: str
    semester: str
    published: bool  # False = no published entries for this term yet
    rows: List[WorkloadRow] = []


# ── public schedule (no-auth viewer) ────────────────────────────────────────
class PublicScheduleMeta(BaseModel):
    token: str
    school_name: str
    academic_year: str
    semester: str
    version: str  # stable hash — client caches by this
    classrooms: List[str] = []  # classroom names (public)
    teachers: List[str] = []    # teacher names (public)


class PublicScheduleResponse(BaseModel):
    token: str
    school_name: str
    academic_year: str
    semester: str
    version: str
    entries: List[TimetableSlot] = []


# ── timetable schedules (multiple named timetables per term) ─────────────────
class SchedulePeriodIn(BaseModel):
    """One period definition inside a schedule (time + type)."""
    period_num: int = Field(..., ge=1, le=12)
    start_time: Optional[str] = Field(None, max_length=5)  # "08:30"
    end_time: Optional[str] = Field(None, max_length=5)    # "09:20"
    period_type: str = "class"   # class | break | lunch | assembly
    label: Optional[str] = Field(None, max_length=100)


class SchedulePeriodRead(SchedulePeriodIn):
    id: str


class ScheduleClassroomIn(BaseModel):
    classroom_id: Optional[str] = None   # central classroom (None = extra)
    name: str = Field(..., max_length=100)
    grade_level: Optional[int] = None
    is_extra: bool = False


class ScheduleClassroomRead(ScheduleClassroomIn):
    id: str


class ScheduleCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    academic_year: str = Field(..., max_length=10)
    semester: str = Field(..., max_length=10)
    days_per_week: int = Field(5, ge=1, le=7)
    periods_per_day: int = Field(8, ge=1, le=12)
    lunch_periods: Optional[List[int]] = None      # 1-based period numbers
    assembly_slots: Optional[List[dict]] = None    # [{"day":1,"period":1}]
    pe_hot_periods: Optional[List[int]] = None     # 1-based, e.g. [4,5,6]
    # ── optional solver constraints (off | soft | hard) ──
    max_consecutive_mode: str = "soft"
    max_consecutive_limit: int = Field(4, ge=2, le=8)
    heavy_morning_mode: str = "soft"
    # ── POC parity rule packs ──
    optimization_mode: str = "balanced"              # fast | balanced | deep
    workload_balance_mode: str = "soft"
    subject_day_spacing_mode: str = "soft"
    gap_clustering_mode: str = "off"
    am_pm_free_mode: str = "off"
    subject_time_rules: Optional[List[dict]] = None   # subject day/time rules
    teacher_constraints: Optional[dict] = None        # POC Teacher_Constraints
    # initial content
    periods: Optional[List[SchedulePeriodIn]] = None      # None = auto times
    classrooms: Optional[List[ScheduleClassroomIn]] = None


class ScheduleUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    periods_per_day: Optional[int] = Field(None, ge=1, le=12)
    lunch_periods: Optional[List[int]] = None
    assembly_slots: Optional[List[dict]] = None
    pe_hot_periods: Optional[List[int]] = None
    max_consecutive_mode: Optional[str] = None
    max_consecutive_limit: Optional[int] = Field(None, ge=2, le=8)
    heavy_morning_mode: Optional[str] = None
    optimization_mode: Optional[str] = None
    workload_balance_mode: Optional[str] = None
    subject_day_spacing_mode: Optional[str] = None
    gap_clustering_mode: Optional[str] = None
    am_pm_free_mode: Optional[str] = None
    subject_time_rules: Optional[List[dict]] = None
    teacher_constraints: Optional[dict] = None
    periods: Optional[List[SchedulePeriodIn]] = None  # replace all when given
    is_active: Optional[bool] = None


class ScheduleRead(BaseModel):
    id: str
    school_id: str
    name: str
    description: Optional[str] = None
    academic_year: str
    semester: str
    days_per_week: int
    periods_per_day: int
    lunch_periods: Optional[List[int]] = None
    assembly_slots: Optional[List[dict]] = None
    pe_hot_periods: Optional[List[int]] = None
    max_consecutive_mode: str
    max_consecutive_limit: int
    heavy_morning_mode: str
    optimization_mode: str = "balanced"
    workload_balance_mode: str = "soft"
    subject_day_spacing_mode: str = "soft"
    gap_clustering_mode: str = "off"
    am_pm_free_mode: str = "off"
    subject_time_rules: Optional[List[dict]] = None
    teacher_constraints: Optional[dict] = None
    source: str
    source_schedule_id: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime] = None
    periods: List[SchedulePeriodRead] = []
    classrooms: List[ScheduleClassroomRead] = []


class CloneScheduleRequest(BaseModel):
    name: str = Field(..., max_length=255)
    academic_year: Optional[str] = None  # default = source term
    semester: Optional[str] = None
    description: Optional[str] = None


class ScheduleImportSheetSummary(BaseModel):
    """Per-sheet result inside a schedule workbook import (P1 accounting)."""
    sheet: str
    total_rows: int = 0
    imported: int = 0        # lesson blocks created / activity groups expanded
    merged: int = 0          # duplicate rows folded into another row
    upserted: int = 0        # teachers / classrooms / rooms auto-created
    skipped: int = 0
    errors: List[str] = []   # Thai row-level messages, always start "แถว N: "


class ScheduleImportResponse(BaseModel):
    parsed: int
    errors: List[str] = []
    classrooms_created: int = 0
    rooms_created: int = 0
    blocks: List[LessonBlockRead] = []
    # P1 — zero-silent-drops report (every input row accounted for).
    total_rows: int = 0
    imported: int = 0
    merged: int = 0
    skipped: int = 0
    upserted_teachers: int = 0
    upserted_classrooms: int = 0
    upserted_rooms: int = 0
    sheets: List[ScheduleImportSheetSummary] = []
