---
name: qa
description: Verification workflow — run backend pytest, frontend Jest, and Playwright E2E. Always test through the Next.js proxy (port 3000), never the direct backend (port 8000).
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# QA — Test Execution & Verification

Adapted from gstack's `/qa`. Run this skill to verify a feature or version before release. The goal is to exercise the real stack, not mock it.

## Prerequisites

- Backend virtualenv at `backend/venv/` (Windows: `backend\venv\Scripts\activate`)
- Frontend dependencies installed (`frontend/node_modules/`)
- PostgreSQL running (via `docker-compose up -d db`) OR SQLite for local tests
- Both servers running: backend on `:8000`, frontend on `:3000`

## Step 1 — Backend Tests

```powershell
cd backend
venv\Scripts\python.exe -m pytest tests/ -v
```

If a specific area is in scope:
```powershell
venv\Scripts\python.exe -m pytest tests/kru/ -v
venv\Scripts\python.exe -m pytest tests/integration/ -v
venv\Scripts\python.exe -m pytest test_rbac.py test_encryption.py test_security.py -v
```

Capture: total tests, passed, failed, skipped. Investigate every failure.

## Step 2 — Frontend Unit Tests (Jest)

```powershell
cd frontend
npm test -- --legacy-peer-deps
```

Or a specific test:
```powershell
npm test -- --legacy-peer-deps -- __tests__/components
```

## Step 3 — Frontend E2E (Playwright)

```powershell
cd frontend
npx playwright test
```

Or a specific spec:
```powershell
npx playwright test e2e/<spec>.spec.ts
```

## Step 4 — Integration Test Through the Proxy (MANDATORY)

Per AGENTS.md rule 8: test through `http://localhost:3000/api/v1/...` (Next.js proxy), NOT `http://localhost:8000/api/v1/...` (direct backend). The proxy can strip headers on redirects — direct tests won't catch this.

For each new or changed endpoint, run a curl through the proxy:

```powershell
# Example: get lesson plans through the proxy
curl -i http://localhost:3000/api/v1/kru/lesson-plans -H "Authorization: Bearer <token>"
```

Verify:
- No 307/308 redirect (trailing-slash issue, rule 7).
- Authorization header is preserved (not dropped).
- Response shape matches the Pydantic schema.

## Step 5 — Smoke Test the Critical Flows

Manually (or via Playwright) walk through:
1. Login as a teacher.
2. Upload a lesson plan (`/upload`).
3. Wait for extraction to complete (check status: `pending` → `processing` → `completed`).
4. Verify OBEC binding appears on the lesson plan.
5. View analytics dashboard.
6. Export a PDF report.
7. (If school mode) Login as school admin, verify isolation between teachers.

## Step 6 — PDPA Smoke Test

- Verify no plaintext student name appears in any API response (grep the response body for known student names — should find none).
- Verify the `students` table contains only `anonymized_id`, `encrypted_name`, `encrypted_student_id` (query the DB directly).

## Output

Produce a Markdown QA report:
1. **Test Summary** — table: suite, total, passed, failed, skipped.
2. **Failures** — each with the failing test name, error message, and root-cause hypothesis.
3. **Proxy Integration Results** — pass/fail per endpoint tested through `:3000`.
4. **Critical Flow Smoke Test** — pass/fail per step.
5. **PDPA Smoke Test** — pass/fail.
6. **Verdict** — ready-for-release / needs-fixes / blocked.

Do not mark ready-for-release if any failure is unexplained.
