"""
Academic Mission Control sub-package (M10 core — PLAN_V2_MVP_BUILD.md).

Ownership: rolling-horizon materialization, event overlay + deficit ledger,
deterministic make-up matching, pacing telemetry, and the SmartDoc connector.
See docs/v2/features/academic-mission-control.md.
"""
from .rolling_horizon import grade_band, materialize_horizon, apply_event_overlay
from .deficit_ledger import record_lost_periods_from_instances, list_unmade_up
from .makeup import suggest_makeup, confirm_makeup
from .pacing import refresh_pacing, risk_radar
from .smartdoc_connector import sync_document_events_and_tasks

__all__ = [
    "grade_band",
    "materialize_horizon",
    "apply_event_overlay",
    "record_lost_periods_from_instances",
    "list_unmade_up",
    "suggest_makeup",
    "confirm_makeup",
    "refresh_pacing",
    "risk_radar",
    "sync_document_events_and_tasks",
]
