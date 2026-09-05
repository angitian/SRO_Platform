"""AuthAuditLog model — security & auth event persistence (PDPA-compliant).

Stores login/register/password/export/delete events with ip_address and
user_agent. Every `details` payload MUST be passed through
`sanitize_log_payload()` before insert (see app.core.audit_sanitize).

This model intentionally does NOT use SoftDeleteMixin — audit rows are
immutable append-only records. Retention is governed by DATA_RETENTION_POLICY.
"""

from sqlalchemy import Column, String, Boolean, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from datetime import datetime, timezone
import uuid

from ..config.database import Base


class AuthAuditLog(Base):
    """Append-only audit trail for authentication & security events."""
    __tablename__ = "auth_audit_logs"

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
        comment="User involved in the event (NULL for failed login with unknown identifier)",
    )
    event = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Event type: login_success, login_failed, logout, register, password_change, password_reset, decrypt_key_access, export_data, delete_account",
    )
    success = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Whether the event succeeded (e.g. login_success=True, login_failed=False)",
    )
    ip_address = Column(
        String(45),
        nullable=True,
        comment="Client IP address (IPv4 or IPv6)",
    )
    user_agent = Column(
        Text,
        nullable=True,
        comment="Client User-Agent string",
    )
    details = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Sanitized event metadata (NEVER contains passwords/tokens/keys — see sanitize_log_payload)",
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        index=True,
    )

    __table_args__ = (
        Index("idx_auth_audit_event_created", "event", "created_at"),
        Index("idx_auth_audit_user_event", "user_id", "event"),
    )

    def __repr__(self) -> str:
        return f"<AuthAuditLog(id={self.id}, event={self.event}, success={self.success})>"
