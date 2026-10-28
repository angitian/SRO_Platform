"""
Staff Directory & Term Assignment Models (ทะเบียนบุคลากรและภาระงานสอน — ADR-0020).

Dual-layer design:
  Layer 1 — master teacher roster: `teachers` (existing, single source of truth,
            see plugins/kru/models.py — Single Teacher Profile Rule).
  Layer 2 — term assignment snapshots: `teacher_term_assignments` +
            `teacher_homeroom_assignments` + `teacher_subject_assignments`,
            one snapshot per (academic_year, term) e.g. 1/2569, 2/2569.

Why new tables instead of reusing `TeacherClassroomAssignment` /
`TimetableLessonBlock`: both existing tables lack a per-term workload snapshot
with `max_weekly_periods` / `program_type`, and TimetableLessonBlock has no
year/term scoping (it is a global active set per school). See ADR-0020.

Types follow the codebase-wide convention: `academic_year` String(10) ("2569"),
`term` String(10) ("1"/"2") — identical to classrooms / timetable_entries /
mission-control tables (NOT Integer as originally drafted).

Relationships reference Teacher/Classroom by SQLAlchemy string names — all
models share the same Base registry (app.database.base), so no direct imports
are needed here (avoids the circular-import chain documented in excel_parser).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.base import Base


class TermSnapshot(Base):
    """Term snapshot revision (ADR-0020 v4 — ประวัติเทอม).

    One row = one saved version of a term's workload (เทอม 1 = revision 1,
    เทอม 1-1 = revision 2, ...). Every successful write that touches a term
    (batch-save / single / clone) creates a new revision with audit
    (created_by + created_by_name + created_at) so history is preserved.
    """
    __tablename__ = "term_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    academic_year = Column(String(10), nullable=False)      # e.g. "2569"
    term = Column(String(10), nullable=False)               # "1" | "2"
    revision_no = Column(Integer, nullable=False)           # 1, 2, 3 … per (school, year, term)
    note = Column(String(200), nullable=True)
    created_by = Column(UUID(as_uuid=True), nullable=True)  # users.id
    created_by_name = Column(String(100), nullable=True)    # denormalized (กัน user ถูกลบ)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint(
            "school_id", "academic_year", "term", "revision_no",
            name="uq_term_snapshot_revision",
        ),
        Index("ix_term_snapshot_term", "school_id", "academic_year", "term"),
    )


class TeacherTermAssignment(Base):
    """Per-teacher per-term workload snapshot (Layer 2 master).

    One row = one teacher in one (academic_year, term). Child rows carry the
    homeroom duty and subject teaching load. ``max_weekly_periods`` is the
    workload ceiling (default 22) used to classify NORMAL/OVERLOAD/UNDERLOAD.
    """
    __tablename__ = "teacher_term_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    snapshot_id = Column(UUID(as_uuid=True), ForeignKey("term_snapshots.id"), nullable=True, index=True)
    academic_year = Column(String(10), nullable=False)      # e.g. "2569"
    term = Column(String(10), nullable=False)               # "1" | "2"
    department = Column(String(100), nullable=True)         # กลุ่มสาระ
    program_type = Column(String(50), default="regular")    # regular | mep | ep
    max_weekly_periods = Column(Integer, default=22)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    teacher = relationship("Teacher", back_populates="term_assignments")
    school = relationship("School")
    snapshot = relationship("TermSnapshot", foreign_keys=[snapshot_id])
    homeroom_assignments = relationship(
        "TeacherHomeroomAssignment", back_populates="term_assignment",
        cascade="all, delete-orphan",
    )
    subject_assignments = relationship(
        "TeacherSubjectAssignment", back_populates="term_assignment",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        # หนึ่งแถวต่อ (ครู, ปี, เทอม) **ต่อ revision** — แต่ละ version มี ta ของตัวเอง
        # (re-point จะทำลายประวัติเก่า — ADR-0020 v4)
        UniqueConstraint(
            "school_id", "teacher_id", "academic_year", "term", "snapshot_id",
            name="uq_teacher_term_snapshot",
        ),
        Index("ix_teacher_term_school_term", "school_id", "academic_year", "term"),
    )


class TeacherHomeroomAssignment(Base):
    """Homeroom duty (ประจำชั้น) of a teacher for one term snapshot."""
    __tablename__ = "teacher_homeroom_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    term_assignment_id = Column(
        UUID(as_uuid=True), ForeignKey("teacher_term_assignments.id"),
        nullable=False, index=True,
    )
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    is_primary = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    term_assignment = relationship("TeacherTermAssignment", back_populates="homeroom_assignments")
    classroom = relationship("Classroom")

    __table_args__ = (
        UniqueConstraint("term_assignment_id", "classroom_id", name="uq_homeroom_term_classroom"),
    )


class TeacherSubjectAssignment(Base):
    """One subject teaching block of a teacher for one term snapshot."""
    __tablename__ = "teacher_subject_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    term_assignment_id = Column(
        UUID(as_uuid=True), ForeignKey("teacher_term_assignments.id"),
        nullable=False, index=True,
    )
    subject_code = Column(String(50), nullable=False)
    subject_name = Column(String(200), nullable=False)
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    periods_per_week = Column(Integer, default=3)
    is_double_period = Column(Boolean, default=False)
    secondary_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)
    # v5 contract — co-teacher หลายคน (JSON array of teacher UUID strings);
    # secondary_teacher_id above = คนแรก (legacy compat)
    secondary_teacher_ids = Column(JSON, nullable=True)
    # v2 contract — ห้องปฏิบัติการ (nullable FK → classrooms)
    lab_classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    term_assignment = relationship("TeacherTermAssignment", back_populates="subject_assignments")
    classroom = relationship("Classroom", foreign_keys=[classroom_id])
    lab_classroom = relationship("Classroom", foreign_keys=[lab_classroom_id])
    secondary_teacher = relationship("Teacher", foreign_keys=[secondary_teacher_id])

    __table_args__ = (
        UniqueConstraint(
            "term_assignment_id", "classroom_id", "subject_code",
            name="uq_subject_term_classroom_code",
        ),
    )


class DutyLocation(Base):
    """จุดเวร master registry (ตารางครูเวร — contract v6)."""
    __tablename__ = "duty_locations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    duties = relationship("TeacherDuty", back_populates="location")

    __table_args__ = (
        UniqueConstraint("school_id", "name", name="uq_duty_location_school_name"),
    )


class TeacherDuty(Base):
    """เวรครูหนึ่งรายการ ต่อ (ปี, เทอม) — soft-delete ตาม PDPA."""
    __tablename__ = "teacher_duties"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    location_id = Column(UUID(as_uuid=True), ForeignKey("duty_locations.id"), nullable=True)
    academic_year = Column(String(10), nullable=False)      # e.g. "2569"
    term = Column(String(10), nullable=False)               # "1" | "2"
    time_slot = Column(String(50), nullable=True)           # เช้า/กลางวัน/เย็น
    duty_date = Column(String(30), nullable=True)           # ชื่อวัน หรือ YYYY-MM-DD
    day = Column(Integer, nullable=True)                    # 1-7 derived
    notes = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    teacher = relationship("Teacher")
    location = relationship("DutyLocation", back_populates="duties")

    __table_args__ = (
        Index("ix_teacher_duties_school_term", "school_id", "academic_year", "term"),
    )


class SchoolActivity(Base):
    """กิจกรรมพิเศษ & คาบล็อก (prototype kru-staff contract v2) —
    fixed-period activity rows the timetable locks per grade band
    (ลูกเสือ/ชุมนุม/โฮมรูม). `band` uses the GradeGroup convention from
    timetable_lesson_blocks.grade_group so the solver can consume it later."""
    __tablename__ = "school_activities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    name = Column(String(120), nullable=False)
    band = Column(String(30), nullable=True)          # GradeGroup band; null = ทุกช่วงชั้น
    day = Column(Integer, nullable=True)              # 1-7
    periods = Column(JSON, nullable=True)             # [1,2,3] — locked period numbers
    tags = Column(JSON, nullable=True)                # ["ลูกเสือ", "พิเศษ"]
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)
    teacher_names = Column(JSON, nullable=True)        # รายชื่อครูทั้งหมดจากไฟล์นำเข้า
    academic_year = Column(String(10), nullable=True)
    term = Column(String(10), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    school = relationship("School")
    teacher = relationship("Teacher")

    __table_args__ = (
        Index("ix_school_activities_school", "school_id", "is_active"),
    )
