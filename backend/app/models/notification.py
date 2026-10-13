"""
Notification model — cross-cutting in-app notification hub (Phase 3 —
PLAN_V2_MVP_BUILD.md M8-lite).

Decision: in-app hub only this round (no VAPID/Service Worker push) — the
table/API/service are the contract; push delivery plugs in later without
schema changes.
"""
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UUID as SQLUUID,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from .base import BaseModel


class Notification(BaseModel):
    """One notification row per recipient user.

    ref_type/ref_id keep the notification linked to the source record
    (timetable publish log, substitute log, task, event) for deep links.
    """
    __tablename__ = "notifications"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=True)
    type = Column(String(30), nullable=False, index=True)  # timetable|substitute|task|event|system
    title = Column(String(255), nullable=False)
    body = Column(String(2000), nullable=True)
    ref_type = Column(String(30), nullable=True)
    ref_id = Column(UUID(as_uuid=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "read_at"),
    )

    @property
    def read(self) -> bool:
        return self.read_at is not None
