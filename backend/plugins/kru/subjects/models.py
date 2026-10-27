"""School Subject Catalog Models (ทะเบียนวิชาเรียน — master รายวิชาต่อโรงเรียน).

Layer-0 master for subject identity across the platform:

* ``school_subjects`` — one row per (วิชา × รหัสวิชา) in a school. A subject may
  span several grade bands via ``grade_levels`` (JSON int list, รายชั้นเจาะจง
  e.g. [1, 2, 3]); identical names across grades are *different rows* because
  OBEC codes encode the grade (ค11101 = ป.1, ค12101 = ป.2) — so the unique key
  is ``(school_id, name, subject_code)``, not name alone. NULL codes are
  treated as distinct by Postgres; the service layer guards duplicates.
* ``school_subject_teachers`` — the ครูประจำวิชา pool (ทีมครูผู้สอนวิชานั้น).
  M2M join; a teacher is auto-linked when they get assigned the subject in a
  workload save (factual link, idempotent).

Downstream consumers keep denormalized ``subject_code``/``subject_name`` on
their own rows (ADR-0020 snapshots stay stable) — the catalog is the *lookup*
that resolves names to canonical codes + the teacher pool, not a live FK on
every save.

Types follow the codebase-wide convention (UUID PKs, ``is_active`` soft-delete,
timezone-aware timestamps). All models share the same Base registry —
relationships use string names to avoid the circular-import chain.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.base import Base


class SchoolSubject(Base):
    """One catalog subject row (วิชา × รหัส) in a school.

    ``grade_levels`` is a JSON int list (ป.1=1 … ม.6=12, อ.1-3=13-15 —
    kindergarten keeps 13-15 so it never collides with ป.1-3) —
    empty list = grade-agnostic (auto-created row awaiting curation).
    ``auto_created`` marks rows created by an import so the UI can badge them
    for review (may lack กลุ่มสาระ / ช่วงชั้น until curated).
    """
    __tablename__ = "school_subjects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    subject_code = Column(String(50), nullable=True)   # รหัส สพฐ. — NULL when unknown/auto
    subject_area = Column(String(100), nullable=True)  # กลุ่มสาระ (Thai label)
    grade_levels = Column(JSON, nullable=True)         # [4,5,6] — รายชั้นเจาะจง
    tags = Column(JSON, nullable=True)                 # ["โครงการขยะข้าว", ...] — กรอง/จัดกลุ่มตามโครงการ
    auto_created = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships (string names — shared Base registry)
    school = relationship("School")
    teachers = relationship(
        "SchoolSubjectTeacher", back_populates="subject",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        # Per-grade uniqueness: identical names with different OBEC codes are
        # distinct subjects (คณิตศาสตร์ ค11101 ≠ ค12101). NULL codes are
        # distinct rows in Postgres — the service dedupes (name, NULL code)
        # pairs at write time.
        UniqueConstraint("school_id", "name", "subject_code", name="uq_subject_school_name_code"),
        Index("ix_subject_school_active", "school_id", "is_active"),
    )


class SchoolSubjectTeacher(Base):
    """ครูประจำวิชา — teacher pool for a catalog subject (M2M)."""
    __tablename__ = "school_subject_teachers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subject_id = Column(
        UUID(as_uuid=True), ForeignKey("school_subjects.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    subject = relationship("SchoolSubject", back_populates="teachers")
    teacher = relationship("Teacher")

    __table_args__ = (
        UniqueConstraint("subject_id", "teacher_id", name="uq_subject_teacher_pair"),
    )
