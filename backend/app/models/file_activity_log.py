"""FileActivityLog model — file & score activity persistence (PDPA-compliant).

Records upload / template download / score save / report export events.
Filenames and details are sanitized via ``sanitize_log_payload`` before
insert. Append-only (no soft-delete mixin).
"""

from sqlalchemy import Column, String, Integer, BigInteger, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from datetime import datetime, timezone
import uuid

from ..config.database import Base


class FileActivityLog(Base):
    """Append-only audit trail for file & score activity."""
    __tablename__ = "file_activity_logs"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User who triggered the activity",
    )
    classroom_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="Classroom context if applicable",
    )
    action = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Activity: file_upload, template_download, score_save, report_export",
    )
    filename = Column(
        String(500),
        nullable=True,
        comment="Sanitized filename (no path traversal, no PII)",
    )
    row_count = Column(
        Integer,
        nullable=True,
        comment="Number of rows in uploaded/saved data",
    )
    file_size = Column(
        BigInteger,
        nullable=True,
        comment="File size in bytes",
    )
    ip_address = Column(
        String(45),
        nullable=True,
        comment="Client IP address",
    )
    details = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Sanitized metadata (no passwords/tokens/keys)",
    )
    error = Column(
        Text,
        nullable=True,
        comment="Sanitized error message if the activity failed",
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        Index("idx_file_activity_action_created", "action", "created_at"),
        Index("idx_file_activity_user_action", "user_id", "action"),
    )

    def __repr__(self) -> str:
        return f"<FileActivityLog(id={self.id}, action={self.action})>"
