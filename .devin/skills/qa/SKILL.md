---
name: qa
description: Verification workflow — run backend pytest, frontend Jest, and Playwright E2E. Always test through the Next.js proxy (port 3000), never the direct backend (port 8000). Token-lean: quiet output, targeted runs, CI owns the full battery.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# QA — Test Execution & Verification (Token-Lean)

Adapted from gstack's `/qa`. The goal is to exercise the real stack, not mock it — **while spending as few tokens as possible**.

## Cost Rules (always)

1. **Quiet by default**: `pytest -q --tb=short -p no:warnings` (already the project default in `pyproject.toml`). Reserve `-v --tb=long` for ONE failing test:
   ```powershell
   venv\Scripts\python.exe -m pytest tests/kru/unit/test_x.py::test_y -v --tb=long
   ```
2. **Targeted while iterating**: run only the affected test file(s) — not the whole suite — after each change:
   ```powershell
   venv\Scripts\python.exe -m pytest tests/kru/unit/test_timetable_solver.py -q
   ```
3. **Full suite once, at the end**:
   ```powershell
   venv\Scripts\python.exe -m pytest tests/ -q
   ```
4. **Never cat log files** (`pytest_all.log`, `*.log`): use `tail -50 <file>` or `grep "FAILED|ERROR" <file>` instead. Logs can be 100k+ tokens.
5. **Scan output, don't read it whole**: when a run prints a lot, re-check with
   `... 2>&1 | grep -E "FAILED|ERROR|passed|failed"` (PowerShell: `... 2>&1 | Select-String "FAILED|ERROR|passed|failed"`).
6. **CI owns breadth**: `.github/workflows/deploy-postgresql.yml` already runs the full battery (SQLite + PG integration + Jest + Playwright + lint + tsc) on push/PR. After local targeted tests pass, push and let CI verify the rest — that costs zero tokens.
7. **Playwright locally = chromium + line reporter**:
   ```powershell
   npx playwright test e2e/<spec>.spec.ts --project=chromium --reporter=line
   ```
   The full 5-browser matrix runs in CI only (`npm run test:e2e` with `CI=true`).

## Step 0 — Pick the Verification Lane (do this FIRST)

Classify the change with the matrix in `.agents/AGENTS.md` rule 17 and run ONLY that lane. Most fixes land in the **UI-only lane**:

```
# UI-only lane (presentational change, no lib/ or types/ touched):
cd frontend
grep -E "from ['\"](@/lib|@/types)" <changed files>     # must be empty — else it is NOT UI-only
npx tsc --noEmit                                       # only if types changed
npx jest __tests__/<matching>.test.tsx                 # targeted file only
npx playwright test e2e/<spec>.spec.ts --project=chromium --reporter=line   # ONE spec from TEST_MAP
```

Pick test files from `docs/TEST_MAP.md` (module → pytest/jest/e2e). If the map has no row for the file you changed, regenerate it: `python scripts/gen_test_map.py`.

## Prerequisites

- Backend virtualenv at `backend/venv/` (Windows: `backend\venv\Scripts\activate`)
- Frontend dependencies installed (`frontend/node_modules/`)
- PostgreSQL running (via `docker-compose up -d db`) OR SQLite for local tests
- Both servers running: backend on `:8000`, frontend on `:3000`

## Step 1 — Backend Tests

```powershell
cd backend
venv\Scripts\python.exe -m pytest tests/kru/unit/test_timetable_solver.py -q   # targeted
venv\Scripts\python.exe -m pytest tests/ -q                                   # full, once
```

Capture: total tests, passed, failed, skipped. Investigate every failure — but investigate the *code*, not by re-reading output.

## Step 2 — Frontend Unit Tests (Jest)

```powershell
cd frontend
npm test -- --legacy-peer-deps
```

## Step 3 — Frontend E2E (Playwright)

The system is modular — run only the specs that touch the changed surface (see Spec Map below), not all 73.

```powershell
cd frontend
npm run test:e2e:timetable          # ตัวอย่าง: งาน Timetable Studio (3 tests)
npm run test:e2e -- e2e/<spec>.spec.ts   # spec เดี่ยวที่ไม่มี script
```

### E2E Spec Map (module-scoped) — อัปเดตเมื่อเพิ่ม spec ใหม่

| Module / งานที่แก้ | Script ใช้ | Tests | เงื่อนไข |
|---|---|---|---|
| Timetable Studio (ADR-0022) | `test:e2e:timetable` | 3 | แก้ solver/workspace/variant/pin-cut-solve (specs เพิ่มเติม: `timetable-phase2.spec.ts` 2, `timetable-workflow.spec.ts` 1 — รันเฉพาะถ้าแตะ phase นั้น) |
| KRU upload / extraction / analytics | `test:e2e:kru` | 9 | แก้ workspace, upload, score, report |
| Auth + RBAC / Feature Permissions | `test:e2e:auth-rbac` | 10 | แก้ login/register/role/permission/RLS |
| Curriculum / OBEC import | `test:e2e:curriculum` | 9 | แก้ importer/selector/obec_coverage |
| Encryption / PDPA / audit | `test:e2e:audit` | 14 | แก้ encryption, keyring, audit log, sro |
| Shell v2 / sidebar / dashboard | `test:e2e:shell` | 11 | แก้ layout, nav, AppShell, home |
| Settings (Gemini) | `test:e2e:settings` | 2 | แก้ settings page |
| ข้ามหลายโมดูล (layout/auth/API layer) | `test:e2e:shell` + `test:e2e:auth-rbac` แล้วค่อย `test:e2e:full-flow` | 11+10+12 | เปลี่ยน shared component / API client / proxy |
| Full battery (ทุกอย่าง) | `npm run test:e2e` | 73 × 5 เบราว์เซอร์ | **CI เท่านั้น** (GitHub Actions) |

ทุก script รัน chromium ตัวเดียว + line reporter (token-lean). ต้องการ debug UI: `npm run test:e2e:headed` หรือ `npm run test:e2e:ui`.

## Step 4 — Integration Test Through the Proxy (MANDATORY)

Per AGENTS.md rule 8: test through `http://localhost:3000/api/v1/...` (Next.js proxy), NOT `http://localhost:8000/api/v1/...` (direct backend). The proxy can strip headers on redirects — direct tests won't catch this.

For each new or changed endpoint, run a curl through the proxy (grep the response, don't dump it):

```powershell
curl -si http://localhost:3000/api/v1/kru/lesson-plans -H "Authorization: Bearer <token>" | Select-Object -First 40
```

Verify:
- No 307/308 redirect (trailing-slash issue, rule 7).
- Authorization header is preserved (not dropped).
- Response shape matches the Pydantic schema (check just the keys, e.g. `ConvertFrom-Json ... | Get-Member`).

## Step 5 — Smoke Test the Critical Flows

Only when the feature touches a critical flow, walk through (via Playwright spec, not by hand):
1. Login as a teacher.
2. Upload a lesson plan (`/upload`).
3. Wait for extraction: `pending` → `processing` → `completed`.
4. Verify OBEC binding appears.
5. View analytics dashboard.

Prefer an automated spec for this — a manual walkthrough costs many turns.

## Step 6 — PDPA Smoke Test

- Verify no plaintext student name in API responses: grep the response body for known student names (should find none).
- Verify `students` table columns are only `anonymized_id`, `encrypted_name`, `encrypted_student_id` (query the DB directly).

## Output

Produce a **short** Markdown QA report (tokens are spent here too — be brief):
1. **Summary** — table: suite, total, passed, failed, skipped.
2. **Failures** — failing test name + one-line error + root-cause hypothesis.
3. **Proxy results** — pass/fail per endpoint tested.
4. **Verdict** — ready-for-release / needs-fixes / blocked.

Do not mark ready-for-release if any failure is unexplained.
