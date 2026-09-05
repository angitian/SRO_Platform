"""File activity recording helper — PDPA-compliant.

Single entry point for persisting ``FileActivityLog`` rows. Filenames and
details are sanitized via ``sanitize_log_payload`` before insert.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_sanitize import sanitize_log_payload, truncate_for_log
from app.models.file_activity_log import FileActivityLog

logger = logging.getLogger(__name__)


async def record_file_activity(
    db: AsyncSession,
    *,
    user_id: Any,
    action: str,
    classroom_id: Any = None,
    filename: Optional[str] = None,
    row_count: Optional[int] = None,
    file_size: Optional[int] = None,
    ip_address: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    error: Optional[str] = None,
) -> None:
    """Persist a FileActivityLog row (non-fatal on error).

    ``filename`` and ``details`` are sanitized; ``error`` is truncated.
    """
    try:
        row = FileActivityLog(
            user_id=user_id,
            classroom_id=classroom_id,
            action=action,
            filename=sanitize_log_payload(filename) if filename else None,
            row_count=row_count,
            file_size=file_size,
            ip_address=ip_address,
            details=sanitize_log_payload(details or {}),
            error=truncate_for_log(error, 2000),
        )
        db.add(row)
        await db.flush()
    except Exception as exc:
        logger.warning("FileActivityLog persist failed (non-fatal): %s", exc)
