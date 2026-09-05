"""Audit log payload sanitization — PDPA compliance helper.

Strips sensitive keys (passwords, tokens, decryption keys, API keys) and
redacts PII (citizen IDs, phone numbers, emails) from any payload before it
is persisted to an audit log table or emitted to the structured logger.

Reuses the PII regex pattern from
``backend/app/api/v1/kru/_training_dataset.py`` so redaction is consistent
across the codebase.
"""

from __future__ import annotations

import re
from typing import Any

# Keys that must NEVER appear in a persisted/logged payload.
SENSITIVE_KEYS: frozenset[str] = frozenset({
    "password",
    "password_hash",
    "password_confirmation",
    "new_password",
    "old_password",
    "token",
    "access_token",
    "refresh_token",
    "csrf_token",
    "decryption_key",
    "private_key",
    "public_key",
    "api_key",
    "apikey",
    "secret",
    "secret_key",
    "authorization",
    "bearer",
    "credential",
    "credentials",
    "session_id",
    "cookie",
    "cookies",
})

# PII regexes — mirror _anonymize_text in _training_dataset.py.
_CITIZEN_ID_RE = re.compile(r"\d{13}")
_PHONE_RE = re.compile(r"0\d{8,9}")
_EMAIL_RE = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")

_REDACTED = "[REDACTED]"


def _redact_pii(text: str) -> str:
    """Redact Thai citizen IDs, phone numbers, and emails in a string."""
    if not text:
        return text
    text = _CITIZEN_ID_RE.sub("[REDACTED-ID]", text)
    text = _PHONE_RE.sub("[REDACTED-PHONE]", text)
    text = _EMAIL_RE.sub("[REDACTED-EMAIL]", text)
    return text


def sanitize_log_payload(value: Any) -> Any:
    """Recursively sanitize a payload for audit logging.

    - Drops any key in :data:`SENSITIVE_KEYS` (replaced with ``"[REDACTED]"``
      so the key presence is auditable but the value is gone).
    - Redacts PII (citizen ID / phone / email) inside string values.
    - Recurses into dicts, lists, and tuples.

    Returns a JSON-serializable structure safe to store in
    ``AuthAuditLog.details``, ``FileActivityLog.filename``, or to emit via
    ``audit_log()``.
    """
    if isinstance(value, str):
        return _redact_pii(value)
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if isinstance(k, str) and k.lower() in SENSITIVE_KEYS:
                out[k] = _REDACTED
            else:
                out[k] = sanitize_log_payload(v)
        return out
    if isinstance(value, (list, tuple)):
        return [sanitize_log_payload(v) for v in value]
    return value


def truncate_for_log(text: str | None, max_len: int = 2000) -> str | None:
    """Truncate a string for safe persistence in a bounded log column.

    Used for ``LLMUsageLog.error_message`` etc. to prevent prompt content
    from being echoed back into the DB.
    """
    if text is None:
        return None
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."
