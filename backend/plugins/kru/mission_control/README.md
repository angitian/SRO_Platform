# Mission Control (M10 core)

Rolling-horizon calendar + curriculum pacing engine layered over the frozen
master timetable (`timetable_entries` — never edited here).

## Why it exists

A static timetable decays fast (วันหยุด/กีฬาสี/ไหว้ครู/ภารกิจราชการ). This
package materializes daily instances (T₀→T₀+14), overlays academic calendar
events, keeps a deficit ledger, proposes deterministic make-up windows, and
reports pacing/80%-hours telemetry — without ever re-solving the school.

## Contract

* `materialize_horizon(db, school_id, start, end)` — missing-only upsert.
  **Idempotent (checkpoint #2):** never overwrites rows whose status is not
  SCHEDULED or whose attendance_checked is true.
* `apply_event_overlay(db, school_id, event)` — suppress SCHEDULED slots →
  `lost_teaching_periods` + tracker counters (dedupe per slot).
* `suggest_makeup` / `confirm_makeup` — Common Free Windows (teacher AND
  classroom free); deterministic only.
* `refresh_pacing` / `risk_radar` — projected effective hours vs mandated;
  AT_RISK_HOURS < 82%, BEHIND > 15% lost. Telemetry, not enforcement.
* `sync_document_events_and_tasks` — SmartDoc connector (dedupe by
  metadata.smartdoc_id); extraction itself lives in plugins/govdoc (Phase 4).

## Rules enforced here

* 3-layer non-destructive (ADR-0017): master baseline untouched.
* UUID both-format (AGENTS 9) + school_id scope + is_active (AGENTS 4).
* Workers run on APScheduler (app/scheduler.py), not Celery (decision pending).
