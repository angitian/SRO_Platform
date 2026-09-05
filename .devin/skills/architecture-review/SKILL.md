---
name: architecture-review
description: Lock architecture, data flow, API contracts, DB schema alignment, security/PDPA touchpoints, and test plan BEFORE implementing any feature or version. Read-only review.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Architecture Review — Pre-Implementation Gate

Run this skill **before** writing any feature code or planning a new version. The goal is to lock the architecture so implementation does not drift. This is a read-only review — do not edit code.

## Inputs

Ask the user (or infer from the request) for:
- The feature or version being planned (e.g. "B2B school licensing", "v2.9 OBEC reporting", "B2C teacher self-service onboarding").
- The target segment emphasis: B2C, B2B, B2G, or a combination.

## Review Checklist

### 1. Schema Alignment (MANDATORY)
- Read `docs/DATABASE_SCHEMA.md` — this is the Single Source of Truth.
- Read the relevant models in `backend/app/models/` and `backend/plugins/kru/models.py`.
- Confirm the proposed change does not contradict:
  - The Single Teacher Profile rule (`Teacher.user_id` ↔ `users.id`, no separate `teacher_profiles`).
  - The Zero-Knowledge Student rule (`students` table never stores plaintext names).
  - Soft-delete + scope isolation (`is_active == True`, scoped by `teacher_id` / `school_id`).
- If a schema change is required, flag it and require the `db_migration` skill workflow (backup → Alembic autogenerate → review → upgrade).

### 2. API Contract Alignment
- Locate the relevant routers in `backend/app/api/v1/` and plugin routers under `backend/plugins/kru/`.
- Confirm Pydantic schemas in `backend/app/schemas/` and `backend/plugins/kru/schemas.py` match the frontend TypeScript interfaces in `frontend/lib/` and `frontend/types/`.
- Enforce the no-trailing-slash rule (AGENTS.md rule 7) for any new endpoint.

### 3. Data Flow Trace
- Trace the full path: frontend call (`frontend/lib/kru-api.ts`, `frontend/lib/api.ts`) → Next.js proxy (`/api/v1/...`) → FastAPI router → service layer → model → DB.
- Identify every table written to and read from.
- Identify every external dependency (LLM provider, OBEC SQLite DB, Redis, file storage).

### 4. Security & PDPA Touchpoints
- Does the change touch student data? If yes, invoke the `pdpa-compliance` skill mentally and list every encryption/consent/anonymization requirement.
- Does the change touch auth or RBAC? List every role that gains or loses access.
- Does the change introduce a new API surface? List auth requirements.

### 5. Multi-Tenancy & Segment Impact
- B2C: Does the change work for an individual teacher with no `school_id`?
- B2B: Does the change respect `school_id` isolation and school-admin role boundaries?
- B2G: Does the change produce or consume OBEC curriculum standards / reporting data?

### 6. Edge Cases & Failure Modes
- LLM extraction failure / timeout.
- Large file upload.
- Concurrent writes to the same lesson plan.
- Missing OBEC indicator mapping.
- Encryption key rotation mid-flow.

### 7. Test Plan
- Backend: which tests in `backend/tests/` need to be added or updated?
- Frontend: which tests in `frontend/__tests__/` or `frontend/e2e/`?
- Integration: must the test go through the Next.js proxy (`:3000`), not direct backend (`:8000`) — AGENTS.md rule 8.

### 8. Codebase Map & Docs Alignment (rules 11–12)
- Does the change create/move a module or change a feature's main files? If yes, note the required update to `docs/CODEBASE_MAP.md` (§3 module table, §4 feature→file index).
- Does the touched module have a `README.md`? If not, one must be created during implementation.
- Is this an architectural decision (structure/contract/data)? If yes, an ADR must be written — see output item 9.

## Output

Produce a Markdown review document with:
1. **Decision Summary** — approved / approved-with-conditions / blocked, and why.
2. **Schema Impact** — tables touched, migrations required.
3. **API Contract** — endpoints added/changed, request/response shapes.
4. **Data Flow Diagram** — text/ASCII trace with file references.
5. **Security & PDPA Findings** — required controls.
6. **Segment Impact Matrix** — B2C / B2B / B2G rows × impact columns.
7. **Edge Cases** — list with mitigation.
8. **Test Plan** — concrete file paths and test names to add.
9. **ADR Draft** — if this is an architectural decision, include a draft ADR (copy the template from `docs/adr/README.md`) to be committed with the implementation, and the CODEBASE_MAP/README updates required.

Do not proceed to implementation until this review is approved.
