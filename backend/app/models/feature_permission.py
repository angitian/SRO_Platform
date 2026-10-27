"""
Feature Permission Registry models (ADR-0021 — หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ).

Two layers:
  feature_permissions         — GLOBAL defaults per (feature_key, role)
  school_feature_overrides    — per-school overrides (school_admin scoped)

Resolution order (see app/services/permission_service.py):
  school override → global row → built-in default matrix (safety floor).
The built-in defaults mirror the previous hardcoded APP_ACCESS / require_role
lists, so an empty registry behaves exactly like the old code (zero-risk).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.base import Base


class FeaturePermission(Base):
    """Global (platform-wide) feature permission per (feature_key, role).

    ``allowed=False`` explicitly denies a role even if the built-in default
    allows it; ``allowed=True`` grants beyond the default. Missing row =
    fall back to the built-in default matrix.
    """
    __tablename__ = "feature_permissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_key = Column(String(100), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    allowed = Column(Boolean, nullable=False)
    updated_by = Column(UUID(as_uuid=True), nullable=True)  # User.id
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("feature_key", "role", name="uq_feature_permission_key_role"),
    )


class SchoolFeatureOverride(Base):
    """Per-school feature override — wins over the global row / default.

    ``allowed=None`` (row absent) = inherit global/default. Kept as an
    explicit table (not a JSON column on schools) so each (school, feature,
    role) cell is auditable and mergeable.
    """
    __tablename__ = "school_feature_overrides"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False, index=True)
    feature_key = Column(String(100), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    allowed = Column(Boolean, nullable=False)
    updated_by = Column(UUID(as_uuid=True), nullable=True)  # User.id
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    school = relationship("School")

    __table_args__ = (
        UniqueConstraint("school_id", "feature_key", "role", name="uq_school_feature_override"),
    )
