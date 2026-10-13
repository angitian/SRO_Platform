"""
GovDoc plugin models (M4 basics — PLAN_V2_MVP_BUILD.md).

Only `school_documents` lands in this round (extraction → draft archive →
SmartDoc connector). `document_templates` (BYOT, M2) and `teacher_duties`
arrive with the full GovDoc engine — `template_id` stays nullable.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, JSON, String, Text, UUID as SQLUUID
from sqlalchemy.dialects.postgresql import UUID

from app.database.base import Base


class SchoolDocument(Base):
    """Master document archive row (govdoc-engine.md §6).

    ``extracted_data`` = GovDoc canonical JSON (header/narrative/financial/
    schedule_activities/rubric_assessment) — the SmartDoc connector
    (plugins/kru/mission_control/smartdoc_connector.py) maps it into
    academic_calendar_events + teacher_action_tasks.
    """
    __tablename__ = "school_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    template_id = Column(UUID(as_uuid=True), nullable=True)  # document_templates (BYOT M2)
    doc_number = Column(String(100), nullable=True)          # e.g. ศธ 04001/ว 123
    doc_date = Column(DateTime(timezone=True), nullable=True)
    title = Column(String(500), nullable=False)
    signer_name = Column(String(200), nullable=True)
    signer_position = Column(String(200), nullable=True)
    status = Column(String(20), default="draft", nullable=False)  # draft|pending_signature|signed|archived
    extracted_data = Column(JSON, nullable=True)
    signed_file_url = Column(String(500), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_school_documents_school", "school_id", "is_active"),
    )
