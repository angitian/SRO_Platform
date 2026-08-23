---
name: project-audit
description: Perform a full read-only audit of the SRO App V2 codebase — architecture, tech stack, module map, data flow, tech debt, and risks. Outputs a structured audit report.
subagent: true
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Project Audit — SRO App V2

Perform a comprehensive **read-only** audit of the entire project. Do not modify any files. Produce a structured audit report.

## Scope

The project root is `C:\Users\admin\Downloads\Project\SRO_app_V2`. It is a Thai K-12 education platform (FastAPI backend + Next.js frontend) being evolved into a multi-segment product: B2C (individual teachers), B2B (schools), and B2G (OBEC / Thai Ministry of Education).

## Audit Steps

1. **Inventory the tech stack**
   - Read `requirements.txt`, `frontend/package.json`, `pyproject.toml`, `docker-compose.yml`, `Dockerfile*`.
   - List backend framework, ORM, migration tool, frontend framework, test frameworks, deployment tooling.

2. **Map the directory structure** (depth 2–3)
   - `backend/app/{api,config,core,database,models,schemas,services,utils,migrations}`
   - `backend/plugins/{base,kru}` — note that `kru` is the primary domain plugin
   - `frontend/app/{admin,agents,analysis,dashboard,documents,login,onboarding,plugins,settings,upload}`
   - `frontend/components/{kru,ui,layout,...}`, `frontend/lib/`, `frontend/__tests__/`, `frontend/e2e/`
   - `docs/`, `.devin/workflows/`, `.agents/`

3. **Trace the data flow** for the core pipeline:
   - Document upload (`/upload`) → `documents` table → KRU extraction pipeline (`backend/plugins/kru/document_processor.py`, `lesson_plan_parser.py`) → `LessonPlan`, `LearningObjective`, `AssessmentItem` models → OBEC curriculum binding (`obec_db.py`, `curriculum_importer.py`) → analytics (`analytics_engine.py`, `performance_tracker.py`) → PDF report (`pdf_exporter.py`).
   - Note the student performance chain: `StudentPerformance` → `student_id` → `lesson_plan_id` → `assessment_item_id` → `learning_objective_id`.

4. **Inspect the database schema source of truth**
   - Read `docs/DATABASE_SCHEMA.md` and compare against live models in `backend/app/models/` and `backend/plugins/kru/models.py`.
   - Flag any drift between docs and code.

5. **Identify cross-cutting concerns**
   - Auth: `backend/app/api/v1/auth.py`, `services/auth_service.py`, `core/security.py`
   - RBAC: `backend/app/api/dependencies/rbac.py`, RLS migration scripts at repo root (`run_rls_migration.py`, `run_rbac_migration.py`)
   - Encryption / PDPA: `services/encryption.py`, `utils/encryption.py`, `frontend/lib/encryption.ts`, `keyring.ts`, `keyStorage.ts`
   - Plugin system: `backend/core/plugins/`, `backend/plugins/base/`

6. **Catalog existing documentation**
   - List every `*.md` under `docs/` and at repo root with a one-line summary.
   - Note which docs are stale (e.g. `docs/README.md` says "Last Updated: April 2024" and Phase 2-4 are "Coming soon").

7. **Enumerate tech debt and risks**
   - SQLite vs PostgreSQL duality (multiple `.db` files at repo root + `backend/`).
   - UUID format inconsistency (32 vs 36 chars) — see `.agents/AGENTS.md` rule 9.
   - Enum fields changed to String for flexibility.
   - SRO entity relationships commented out in models.
   - OBEC DB is read-only SQLite — needs PostgreSQL migration for production scale.
   - LLM extraction latency and large-file memory constraints.
   - Duplicate API directories (`api/v1/admin` vs `api/v1/endpoints`, `student-performances` vs `student_performances`, `teacher-consents` vs `teacher_consents`) — flag which is canonical.

8. **Map test coverage**
   - Backend: `backend/tests/{integration,kru,performance,phase5,quality,...}` + root-level `test_*.py`
   - Frontend: `frontend/__tests__/{components,lib,performance,realtime,store}`, `frontend/e2e/`
   - Note presence/absence of CI config (`.github/`).

## Output Format

Write the audit as a Markdown report with these sections:
1. Executive Summary (3-5 sentences)
2. Tech Stack Inventory (table)
3. Directory & Module Map (tree)
4. Core Data Flow (with file references using `<ref_file>` / `<ref_snippet>` tags)
5. Database Schema Status (drift findings)
6. Cross-Cutting Concerns (auth, RBAC, encryption, plugins)
7. Documentation Inventory (table with staleness flags)
8. Tech Debt & Risks (ranked by severity)
9. Test Coverage Map
10. Recommendations for the next version (B2C / B2B / B2G lens)

Cite every claim with a concrete file path. If something cannot be verified from the code, say so explicitly — do not guess.
