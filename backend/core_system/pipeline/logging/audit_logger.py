"""Audit logging mixin — audit log methods for StructuredLogger."""

import uuid
import json
import logging
from dataclasses import asdict
from typing import Dict, List, Optional, Any

from .models import AuditAction, AuditLogEntry

logger = logging.getLogger(__name__)


class AuditMixin:
    """Mixin providing audit logging methods for StructuredLogger."""

    async def log_audit(
        self,
        action: AuditAction,
        resource_type: str,
        resource_id: Optional[str],
        user_id: Optional[str],
        success: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> str:
        """Log an audit event"""
        try:
            audit_entry = AuditLogEntry(
                audit_id=str(uuid.uuid4()),
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                user_id=user_id,
                ip_address=ip_address,
                user_agent=user_agent,
                success=success,
                details=details or {}
            )

            self.audit_logs.append(audit_entry)
            await self._write_audit_to_file(audit_entry)

            return audit_entry.audit_id

        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            raise

    async def _write_audit_to_file(self, audit_entry: AuditLogEntry) -> None:
        """Write audit entry to file"""
        try:
            handler = self.handlers.get("audit")

            if handler:
                audit_message = json.dumps(asdict(audit_entry), default=str)

                import logging as _logging
                record = _logging.LogRecord(
                    name="audit",
                    level=_logging.INFO,
                    pathname="",
                    lineno=0,
                    msg=audit_message,
                    args=(),
                    exc_info=None
                )
                handler.emit(record)

        except Exception as e:
            logger.error(f"Failed to write audit to file: {e}")
