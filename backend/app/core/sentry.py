"""
Sentry integration for backend error tracking (Phase 3.1).

Initializes Sentry ASGI middleware when `sentry_dsn` is configured. Gracefully
no-ops when the `sentry-sdk` package is not installed or no DSN is set, so dev
and CI environments without Sentry keep working.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_initialized = False


def init_sentry() -> bool:
    """Initialize Sentry SDK if configured. Returns True if active."""
    global _initialized
    if _initialized:
        return True

    from app.config.settings import settings

    if not settings.sentry_dsn:
        logger.info("Sentry DSN not configured — error tracking disabled.")
        return False

    try:
        import sentry_sdk  # type: ignore
        from sentry_sdk.integrations.fastapi import FastApiIntegration  # type: ignore
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration  # type: ignore
        from sentry_sdk.integrations.logging import LoggingIntegration  # type: ignore
    except ImportError:
        logger.warning(
            "sentry-sdk is not installed — install with `pip install sentry-sdk[fastapi]`. "
            "Error tracking will remain disabled."
        )
        return False

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.sentry_environment,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
            LoggingIntegration(level=logging.INFO, event_level=logging.ERROR),
        ],
        send_default_pii=False,  # PDPA: never send PII to Sentry
    )
    _initialized = True
    logger.info("Sentry initialized (env=%s).", settings.sentry_environment)
    return True
