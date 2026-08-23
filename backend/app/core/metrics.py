"""
Prometheus metrics integration (Phase 3.2).

Exposes a `/metrics` endpoint via `prometheus-fastapi-instrumentator` when the
package is installed. Gracefully no-ops otherwise so dev/CI without the package
keep working.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

from app.config.settings import settings

logger = logging.getLogger(__name__)

_instrumented = False


def setup_metrics(app: FastAPI) -> bool:
    """Instrument the FastAPI app with Prometheus metrics.

    Returns True if instrumentation was applied, False if disabled or the
    package is not installed.
    """
    global _instrumented
    if _instrumented:
        return True
    if not settings.metrics_enabled:
        logger.info("Prometheus metrics disabled via settings.")
        return False

    try:
        from prometheus_fastapi_instrumentator import Instrumentator  # type: ignore
    except ImportError:
        logger.warning(
            "prometheus-fastapi-instrumentator is not installed — "
            "install with `pip install prometheus-fastapi-instrumentator`. "
            "Metrics endpoint will return a stub."
        )
        _register_stub_endpoint(app)
        return False

    Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        excluded_handlers=[settings.metrics_path, "/health", "/docs", "/redoc"],
    ).instrument(app).expose(
        app,
        endpoint=settings.metrics_path,
        include_in_schema=False,
        tags=["monitoring"],
    )
    _instrumented = True
    logger.info("Prometheus metrics enabled at %s", settings.metrics_path)
    return True


def _register_stub_endpoint(app: FastAPI) -> None:
    """Register a stub /metrics endpoint when the instrumentator is absent."""

    @app.get(settings.metrics_path, include_in_schema=False, response_class=PlainTextResponse)
    async def metrics_stub() -> str:
        # Minimal Prometheus exposition format so scrapers don't error out.
        return (
            "# HELP sro_metrics_stub Indicates the prometheus instrumentator is not installed\n"
            "# TYPE sro_metrics_stub gauge\n"
            "sro_metrics_stub 1\n"
        )
