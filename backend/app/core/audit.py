"""
Lightweight audit logging helper for Phase 1.

Writes structured audit events to the standard logging system.
Phase 3 will add database persistence via Alembic migration.

Usage:
    from app.core.audit import audit_log, AuditAction
    await audit_log(AuditAction.AUTHENTICATE, "user", user_id, success=True)
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Dict, Any

from app.core.audit_sanitize import sanitize_log_payload

logger = logging.getLogger("audit")


class AuditAction(str, Enum):
    """Audit action types — kept compatible with core_system AuditAction."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    ACCESS = "access"
    AUTHENTICATE = "authenticate"
    AUTHORIZE = "authorize"
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFY = "email_verify"
    KEY_EXPORT = "key_export"
    KEY_IMPORT = "key_import"
    KEY_ROTATION = "key_rotation"
    DATA_EXPORT = "data_export"        # PDPA Right to Access
    DATA_DELETION = "data_deletion"    # PDPA Right to Erasure


def audit_log(
    action: AuditAction,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[str] = None,
    success: bool = True,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> str:
    """Log an audit event.

    Writes a structured JSON log entry to the 'audit' logger.
    Returns the audit_id for reference.

    Note: This is a synchronous function (no DB write in Phase 1).
    Phase 3 will add async DB persistence.
    """
    audit_id = str(uuid.uuid4())
    entry = {
        "audit_id": audit_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action.value,
        "resource_type": resource_type,
        "resource_id": str(resource_id) if resource_id else None,
        "user_id": str(user_id) if user_id else None,
        "success": success,
        "ip_address": ip_address,
        "user_agent": user_agent,
        # Sanitize details so secrets/PII never reach the structured logger.
        "details": sanitize_log_payload(details or {}),
    }

    # Never log raw secrets/tokens/passwords — only metadata
    logger.info(json.dumps(entry, default=str, ensure_ascii=False))
    return audit_id
