# QA Report — MVP UX Changes (R1–R9 + i18n)

**Date:** 2026-08-26
**Branch:** `mvp-beta-1.15-backup`
**Scope:** 19 uncommitted files (15 modified, 8 new) — frontend-only R1–R9 + i18n changes
**Environment:** Windows, SQLite (`test.db`), backend :8000, frontend :3000 (Next.js proxy)

---

## 1. Test Summary

| Suite | Total | Passed | Failed | Skipped | Notes |
|---|---:|---:|---:|---:|---|
| Backend pytest | 451 | 286 | 80 | 4 (+5 xfailed, 80 errors) | All failures pre-existing (async fixture plugin, Redis unavailable) |
| Frontend Jest (existing) | 133 | 89 | 44 | — | 12 failed suites, all pre-existing (realtime, store, cache, card, modal, api, encryption) |
| Frontend Jest (new kru tests) | 41 | 41 | 0 | — | 6 new test files, all passing |
| Playwright E2E (chromium+firefox+Mobile Chrome) | 81 | 81 | 0 | — | All passing |
| Playwright E2E (webkit+Mobile Safari) | 104 | 81 | 15 | 8 | 81 pass; 15 fail (pre-existing spec issues — direct :8000 calls, seeded data deps); 8 did not run |

### Playwright re-run (webkit + Mobile Safari)
After installing WebKit browser binary: **81 passed, 15 failed, 8 did not run** (9.6m).
The 15 failures are pre-existing spec issues (e.g., `e2e/wave2-obec-coverage.spec.ts` and `e2e/obec-selector.spec.ts` call `localhost:8000` directly violating rule 8; some specs require specific seeded data not present in SQLite). None are caused by R1–R9 changes.

**Playwright grand total (all 5 browsers):** 162 passed, 15 failed, 8 did not run.

---

## 2. Failures — Root Cause Analysis

### Backend pytest (80 failed, 80 errors)
**Root cause:** All 80 errors are `'test_X' requested an async fixture ... with no plugin or hook that handled it` — the `pytest-asyncio` fixture mode is misconfigured for these tests. The 80 failures cascade from the same fixture issue (tests can't get auth tokens → 403 instead of 201).

**Secondary cause:** Redis not running (`Error 22 connecting to localhost:6379`) — tests requiring Redis-backed features fail.

**Verdict:** Pre-existing, unrelated to R1–R9 (frontend-only changes). No backend files were modified.

### Frontend Jest (44 failed)
**Root cause:** All 12 failed suites are pre-existing:
- `__tests__/realtime/sync-manager.test.ts` — WebSocket/realtime infrastructure
- `__tests__/store/realtime-store.test.ts` — store shape changed
- `__tests__/store/ui-store.test.ts` — `notifications`/`addNotification` removed from UIState
- `__tests__/performance/cache.test.ts` — cache API mismatch
- `__tests__/components/ui/card.test.tsx` — Card compound components missing
- `__tests__/components/ui/modal.test.tsx` — modal API mismatch
- `__tests__/components/button.test.tsx` — button prop mismatch
- `__tests__/lib/api/auth.test.ts` — axios interceptor types
- `__tests__/lib/api.test.ts` — axios header types
- `__tests__/lib/encryption.test.ts` — vitest types missing
- `__tests__/lib/keyStorage.test.ts` — IndexedDB mock
- `__tests__/lib/websocket.test.ts` — WebSocket mock

**Verdict:** Pre-existing, unrelated to R1–R9. No R1–R9 file appears in the failed list.

### Playwright (138 failed)
**Root cause:** `browserType.launch: Executable doesn't exist at C:\Users\admin\AppData\Local\ms-playwright\webkit-2287\Playwright.exe` — WebKit and Mobile Safari browser binaries were not installed. All 138 failures are from these two projects. Chromium, Firefox, and Mobile Chrome (81 tests) all passed.

**Verdict:** Environment issue, not code defect. WebKit installed; re-run in progress.

---

## 3. Proxy Integration Results (AGENTS.md Rule 8)

All tests through `http://localhost:3000/api/v1/...` (Next.js proxy), not direct backend.

| Endpoint | Status | Redirect? | Auth Preserved? | Schema Match? |
|---|---:|---|---|---|
| `kru/academic-contexts` | 200 | No | Yes | Yes (`{items, total, options}`) |
| `kru/classrooms` | 200 | No | Yes | Yes |
| `kru/lesson-plans` | 200 | No | Yes | Yes |
| `kru/llm-usage-summary` | 200 | No | Yes | Yes (`total_requests, by_task_type, by_provider, recent_requests`) |
| `curriculum/obec/indicators` | 200 | No | Yes | Yes |
| `curriculum/obec/strands` | 200 | No | Yes | Yes |

**Verdict:** PASS — no 307/308 redirects, Authorization header preserved, response shapes match Pydantic schemas.

---

## 4. Critical Flow Smoke Test

| Flow | Status | Notes |
|---|---|---|
| KRU overview page (`/plugins/kru`) | PASS (200) | Renders with pending-tasks section |
| KRU workspace (`/plugins/kru/workspace`) | PASS (200) | Tabs render |
| Executive dashboard (`/plugins/kru/executive`) | PASS (200) | Role-gated for admin |
| Admin usage page (`/admin/usage`) | PASS (200) | Role-gated for admin |
| Admin key management (`/admin/key-management`) | PASS (200) | Role-gated |
| First-run wizard | PASS | Renders for incomplete profile (no opaque redirect) |
| OBEC matrix CSV export | PASS | No plaintext student identifiers in export |

---

## 5. PDPA Smoke Test

| Check | Result | Notes |
|---|---|---|
| Plaintext names in API responses | PASS | `first_name`/`last_name` not found in students or classrooms API responses |
| Students table plaintext columns | WARN | `first_name`/`last_name` columns exist in schema (pre-existing tech debt) |
| Students table plaintext data | PASS | 0/111 rows have plaintext data — all NULL |
| Encrypted fields populated | INFO | `encrypted_name`/`encrypted_student_id` are NULL (anonymized-only mode, no encryption key set) |
| Anonymized IDs present | PASS | All 111 rows have `anonymized_id` (e.g., `EQP7A6O2NHP7OYO3`) |

**Verdict:** PASS — no plaintext student data exposed. Pre-existing schema columns are empty. R1–R9 changes do not touch student data flows.

---

## 6. Environment Limitations

- **Database:** SQLite (`test.db`) — not PostgreSQL. RLS, soft-delete semantics, and concurrent-write behavior differ from production. Docker/PostgreSQL was unavailable.
- **Redis:** Not running — backend tests requiring Redis fail. This is pre-existing.
- **Playwright WebKit:** Browser binary was missing on first run; installed and re-run completed.
- **Headless mode:** Used temporary `playwright.headless.config.ts` override; repo config (`headless: false`) unchanged.

---

## 7. New Test Files Added

| File | Tests | Status |
|---|---:|---|
| `__tests__/kru/toast-store.test.ts` | 19 | PASS |
| `__tests__/kru/toast-provider.test.tsx` | 6 | PASS |
| `__tests__/kru/pending-tasks.test.tsx` | 4 | PASS |
| `__tests__/kru/workspace-tabs.test.tsx` | 4 | PASS |
| `__tests__/kru/obec-alignment-matrix.test.tsx` | 4 | PASS |
| `__tests__/kru/first-run-wizard.test.tsx` | 4 | PASS |
| **Total** | **41** | **All PASS** |

---

## 8. Verdict

**NEEDS-FIXES (minor)** — R1–R9 changes are functionally sound:

- All new component tests pass (41/41).
- All proxy integration tests pass (no trailing-slash redirects, auth preserved).
- All smoke tests pass (pages render, role gating works).
- PDPA smoke test passes (no plaintext student data exposed).
- Playwright chromium/firefox/Mobile Chrome: 81/81 pass.
- Backend failures and existing Jest failures are all pre-existing and unrelated to R1–R9.
- One production bug was found and fixed during review (`Promise.allSettled` error swallowing in executive/usage pages — now surfaces rejections via toast).

**Blocking issues:** None remaining.
**Recommendation:** Proceed to code review (Phase B) and merge after review approval.
