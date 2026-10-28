"""
Pydantic schemas for the staff assignment API — the contract the frontend
TypeScript types mirror 1:1 (AGENTS 5). Located in the feature sub-package
(mirrors plugins/kru/timetable/schemas.py).
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

_YEAR_RE = r"^\d{4}$"
_TERM_RE = r"^[12]$"


# ── grid ingestion (Excel upload / clipboard paste share one shape) ─────────
class GridRowIn(BaseModel):
    """One row of the 10-column grid (+ optional email column 11).

    Columns: [รหัสครู | ชื่อ-นามสกุล | กลุ่มสาระ | แผนการเรียน | ห้องประจำชั้น |
              รหัสวิชา | ชื่อวิชา | ห้องที่สอน | คาบ/สัปดาห์ | ครูร่วมสอน | อีเมล]
    Email (optional) enables auto-linking Teacher.user_id ↔ users.id (ADR-0020
    v2) so teachers who log in later find their HR-uploaded profile instead of
    a duplicate UNASSIGNED record.
    """
    teacher_code: Optional[str] = None
    first_name: str = Field(..., min_length=1)
    last_name: str = Field("", max_length=100)   # ชื่อเดียว (ไม่มีนามสกุล) ก็ใช้ได้ — ไฟล์ตารางสอนจริง
    department: Optional[str] = None             # กลุ่มสาระ
    program_type: Optional[str] = "regular"      # regular | mep | ep
    homeroom_classroom: Optional[str] = None     # ห้องประจำชั้น (classroom name)
    subject_code: Optional[str] = None
    subject_name: Optional[str] = None
    classroom_name: Optional[str] = None         # ห้องที่สอน (classroom name)
    periods_per_week: int = Field(1, ge=0, le=40)  # 0 = homeroom-only / แถวไม่มีภาระวิชา
    is_double_period: bool = False               # optional — not in the grid
    secondary_teacher_code: Optional[str] = None  # ครูร่วมสอน
    email: Optional[str] = None                  # คอลัมน์ 11 — auto-link User
    lab_classroom_name: Optional[str] = None     # คอลัมน์ 12 — ห้องปฏิบัติการ (v2)


class BatchSaveRequest(BaseModel):
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    rows: List[GridRowIn] = Field(..., min_length=1)


class RowError(BaseModel):
    row: int          # 1-based grid row
    message: str


class BatchSaveResponse(BaseModel):
    saved_teachers: int = 0       # newly created teacher profiles
    saved_assignments: int = 0    # grid rows successfully applied
    errors: List[RowError] = []
    warnings: List[RowError] = [] # placeholder identifiers ignored (ไม่ merge)


# ── read views ───────────────────────────────────────────────────────────────
class HomeroomAssignmentRead(BaseModel):
    id: str
    classroom_id: str
    classroom_name: Optional[str] = None
    is_primary: bool


class SubjectAssignmentRead(BaseModel):
    id: str
    subject_code: str
    subject_name: str
    classroom_id: str
    classroom_name: Optional[str] = None
    periods_per_week: int
    is_double_period: bool
    secondary_teacher_id: Optional[str] = None
    secondary_teacher_name: Optional[str] = None
    # v5 — multi co-teacher (secondary_teacher_id/name above = คนแรก legacy)
    secondary_teacher_ids: List[str] = []
    secondary_teacher_names: List[str] = []
    # v2 — ห้องปฏิบัติการ
    lab_classroom_id: Optional[str] = None
    lab_classroom_name: Optional[str] = None


class TermAssignmentRead(BaseModel):
    id: str
    teacher_id: str
    teacher_code: Optional[str] = None
    teacher_name: str
    teacher_email: Optional[str] = None          # for grid round-trip (ADR-0020 v2)
    department: Optional[str] = None
    program_type: Optional[str] = "regular"
    max_weekly_periods: int = 22
    homeroom_assignments: List[HomeroomAssignmentRead] = []
    subject_assignments: List[SubjectAssignmentRead] = []
    total_periods_assigned: int = 0
    workload_status: str = "NORMAL"   # NORMAL | OVERLOAD | UNDERLOAD


class StaffAssignmentListResponse(BaseModel):
    items: List[TermAssignmentRead] = []
    total: int = 0
    revision_no: Optional[int] = None   # ADR-0020 v4 — version ที่กำลังดู (None = ไม่มี snapshot)


class TermSnapshotRead(BaseModel):
    academic_year: str
    term: str
    revision_no: int = 1
    label: str = ""              # "เทอม 1" / "เทอม 1-1"
    teacher_count: int = 0
    created_at: Optional[datetime] = None
    created_by_name: Optional[str] = None   # audit — คนสร้าง/แก้
    note: Optional[str] = None


class StaffTermsResponse(BaseModel):
    items: List[TermSnapshotRead] = []
    total: int = 0


class TeacherRosterRead(BaseModel):
    id: str
    teacher_code: Optional[str] = None
    employee_id: Optional[str] = None
    title: Optional[str] = None                    # คำนำหน้า
    first_name: str
    last_name: str
    full_name: str
    email: Optional[str] = None
    department: Optional[str] = None
    program_type: Optional[str] = None
    academic_rank: Optional[str] = None            # ตำแหน่ง/วิทยฐานะ (position)
    academic_roles: List[str] = []                 # บทบาทพิเศษ
    status: Optional[str] = None                   # active | on_leave | seconded
    homeroom_classrooms: List[str] = []            # ห้องประจำชั้น (names) ของเทอมที่ query
    is_active: bool


class TeacherRosterListResponse(BaseModel):
    items: List[TeacherRosterRead] = []
    total: int = 0


# ── clone term ───────────────────────────────────────────────────────────────
class CloneTermRequest(BaseModel):
    source_year: str = Field(..., pattern=_YEAR_RE)
    source_term: str = Field(..., pattern=_TERM_RE)
    target_year: str = Field(..., pattern=_YEAR_RE)
    target_term: str = Field(..., pattern=_TERM_RE)


class CloneTermResponse(BaseModel):
    cloned_teachers: int = 0
    cloned_assignments: int = 0
    target_exists: int = 0            # source teachers already present in target (skipped)
    skipped_inactive: int = 0         # source teachers soft-deleted (skipped)
    skipped_teachers: List[str] = []  # teacher_ids that were skipped


# ── single teacher CRUD (TeacherFormModal) ───────────────────────────────────
class SingleSaveTeacher(BaseModel):
    teacher_code: Optional[str] = None
    employee_id: Optional[str] = None
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[str] = None
    department: Optional[str] = None
    program_type: Optional[str] = "regular"
    academic_rank: Optional[str] = None           # position (วิทยฐานะ)
    title: Optional[str] = None                    # คำนำหน้า
    academic_roles: List[str] = []                 # บทบาทพิเศษ
    status: Optional[str] = None                   # active | on_leave | seconded


class SingleSubjectIn(BaseModel):
    subject_code: str = Field(..., min_length=1)
    subject_name: str = Field(..., min_length=1)
    classroom_name: str = Field(..., min_length=1)
    periods_per_week: int = Field(3, ge=1, le=40)
    is_double_period: bool = False
    secondary_teacher_code: Optional[str] = None
    secondary_teacher_codes: List[str] = []      # v5 — ครูร่วมหลายคน (0 = รหัสเดิม)
    lab_classroom_name: Optional[str] = None     # v2 — ห้องปฏิบัติการ


class SingleSaveRequest(BaseModel):
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    teacher: SingleSaveTeacher
    homeroom_classroom: Optional[str] = None
    subjects: List[SingleSubjectIn] = []


class SingleSaveResponse(BaseModel):
    teacher_id: str
    term_assignment_id: Optional[str] = None
    saved_subjects: int = 0


# ── two-tier entry flow (TeacherProfileModal + TeacherAssignmentDrawer) ──────
class ProfileSaveRequest(BaseModel):
    """Step 1 — master profile + homeroom duties only (no subject load)."""
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    teacher: SingleSaveTeacher
    homeroom_classrooms: List[str] = []            # classroom names (multi)


class ProfileSaveResponse(BaseModel):
    teacher_id: str
    term_assignment_id: Optional[str] = None
    homeroom_saved: int = 0
    revision_no: Optional[int] = None


class SubjectAssignmentIn(BaseModel):
    """Drawer row — one subject may target MULTIPLE classrooms in one row.
    The service expands each row into one flat record per classroom."""
    subject_code: Optional[str] = None            # auto-derived if omitted
    subject_name: str = Field(..., min_length=1)
    classrooms: List[str] = Field(..., min_length=1)   # classroom names (multi)
    periods_per_week: int = Field(3, ge=1, le=40)
    is_double_period: bool = False
    secondary_teacher_code: Optional[str] = None
    secondary_teacher_codes: List[str] = []      # v5 — multi co-teacher (first = secondary_teacher_code)
    lab_classroom_name: Optional[str] = None     # v2 — ห้องปฏิบัติการ


class AssignmentSaveRequest(BaseModel):
    """Step 2 — replace the teacher's subject load for one (year, term)."""
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    homeroom_classrooms: Optional[List[str]] = None  # None = keep existing
    subjects: List[SubjectAssignmentIn] = []


class AssignmentSaveResponse(BaseModel):
    teacher_id: str
    term_assignment_id: str
    saved_subjects: int = 0                        # flat rows written
    total_periods: int = 0
    revision_no: Optional[int] = None


# ── merge duplicate teachers (ADR-0020 v3) ────────────────────────────────────
class MergeTeachersRequest(BaseModel):
    target_teacher_id: str
    source_teacher_ids: List[str] = Field(..., min_length=1)


class MergeTeachersResponse(BaseModel):
    moved_snapshots: int = 0
    merged_children: int = 0
    skipped_children: int = 0
    moved_classrooms: int = 0
    moved_user: bool = False
    deleted_sources: int = 0


# ── teacher duty roster (ตารางครูเวร — contract v6) ─────────────────────────
class DutyIn(BaseModel):
    """One duty row — teacher resolved by code (fallback: name) like the roster."""
    id: Optional[str] = None                     # update when set
    teacher_code: Optional[str] = None           # preferred identifier
    teacher_name: Optional[str] = None           # fallback identifier
    location: Optional[str] = None               # สถานที่ (auto-create into duty_locations)
    time_slot: Optional[str] = None              # เช้า/กลางวัน/เย็น
    duty_date: Optional[str] = None              # ชื่อวัน หรือ YYYY-MM-DD
    day: Optional[int] = Field(None, ge=1, le=7) # derived if omitted
    notes: Optional[str] = None


class DutyRead(BaseModel):
    id: str
    teacher_id: str
    teacher_code: Optional[str] = None
    teacher_name: Optional[str] = None
    location_id: Optional[str] = None
    location: Optional[str] = None
    time_slot: Optional[str] = None
    duty_date: Optional[str] = None
    day: Optional[int] = None
    notes: Optional[str] = None
    is_active: bool


class DutyListResponse(BaseModel):
    items: List[DutyRead] = []
    total: int = 0


class DutySaveRequest(BaseModel):
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    duty: DutyIn


class BulkDutyItem(DutyIn):
    pass


class BulkDutyRequest(BaseModel):
    academic_year: str = Field(..., pattern=_YEAR_RE)
    term: str = Field(..., pattern=_TERM_RE)
    items: List[BulkDutyItem] = Field(..., min_length=1)


class BulkDutyResponse(BaseModel):
    created: int = 0
    skipped: int = 0
    errors: List[RowError] = []
    warnings: List[RowError] = []   # e.g. new locations auto-created


# ── ทะเบียนห้องเรียน (rooms registry — classrooms table, additive fields) ──────
class RoomIn(BaseModel):
    id: Optional[str] = None                    # มี id = update, ไม่มี = create
    name: str
    room_type: Optional[str] = None             # homeroom | lab | special
    grade_level: Optional[int] = None           # เว้นว่าง → infer จากชื่อห้อง
    building: Optional[str] = None
    floor: Optional[str] = None
    tags: Optional[List[str]] = None
    teacher_code: Optional[str] = None          # ครูประจำห้อง (classrooms.teacher_id)
    teacher_name: Optional[str] = None          # fallback identifier (exact full name)
    class_size: Optional[int] = None
    is_active: bool = True


class RoomUsage(BaseModel):
    """ห้องถูกใช้กับชั้น/วิชา/ครูไหนบ้าง (ย่อ-ขยาย ในทะเบียนห้องเรียน)."""
    grade_level: Optional[int] = None
    subject_name: Optional[str] = None
    teacher_name: Optional[str] = None
    teacher_code: Optional[str] = None
    periods_per_week: int = 0


class RoomRead(BaseModel):
    id: str
    name: str
    room_type: Optional[str] = None
    grade_level: Optional[int] = None
    building: Optional[str] = None
    floor: Optional[str] = None
    tags: Optional[List[str]] = None
    teacher_id: Optional[str] = None
    teacher_name: Optional[str] = None
    teacher_code: Optional[str] = None
    class_size: Optional[int] = None
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    is_active: bool = True
    used_grades: List[int] = []  # ระดับชั้นที่ห้องนี้ถูกใช้สอนจริง (badge หลายชั้น lab/พิเศษ)
    usages: List[RoomUsage] = []


class RoomListResponse(BaseModel):
    items: List[RoomRead]
    total: int


# ── กิจกรรมพิเศษ & คาบล็อก (school_activities — GradeGroup convention) ─────────
class ActivityIn(BaseModel):
    id: Optional[str] = None
    name: str
    band: Optional[str] = None                  # GradeGroup band; null = ทุกช่วงชั้น
    day: Optional[int] = None                   # 1-7
    periods: Optional[List[int]] = None         # locked period numbers
    tags: Optional[List[str]] = None
    teacher_id: Optional[str] = None            # resolved UUID wins
    teacher_code: Optional[str] = None          # fallback: resolve by code
    teacher_name: Optional[str] = None          # fallback: resolve by exact full name
    teacher_names: Optional[List[str]] = None   # ครูหลายคนจากไฟล์นำเข้า (คั่นจุลภาค)
    is_active: bool = True


class ActivityRead(BaseModel):
    id: str
    name: str
    band: Optional[str] = None
    day: Optional[int] = None
    periods: Optional[List[int]] = None
    tags: Optional[List[str]] = None
    teacher_id: Optional[str] = None
    teacher_name: Optional[str] = None
    teacher_code: Optional[str] = None
    teacher_names: Optional[List[str]] = None   # รายชื่อครูทั้งหมด (แสดงครบ)
    teacher_codes: Optional[List[Optional[str]]] = None  # รหัสครูเรียงตาม teacher_names (resolve เจอเท่านั้น)
    academic_year: Optional[str] = None
    term: Optional[str] = None
    is_active: bool = True


class ActivityListResponse(BaseModel):
    items: List[ActivityRead]
    total: int


class RoomSaveRequest(BaseModel):
    academic_year: str
    term: str
    room: RoomIn


class ActivitySaveRequest(BaseModel):
    academic_year: str
    term: str
    activity: ActivityIn
