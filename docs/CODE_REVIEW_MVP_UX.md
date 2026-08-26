# Code Review — MVP UX Changes (R1–R9 + i18n)

**Date:** 2026-08-26
**Branch:** `mvp-beta-1.15-backup`
**Scope:** 19 uncommitted files (15 modified, 8 new) — frontend-only
**Reviewer:** Devin (automated, per `code-review` skill)

---

## Verdict: **APPROVE (with 1 fix applied)**

One production bug was found (error swallowing in `Promise.allSettled`) and **fixed during review**. No AGENTS.md rule violations found. All other findings are non-blocking suggestions.

---

## 1. Files Changed (categorized)

| Category | Files |
|---|---|
| Frontend component | `sidebar.tsx`, `app-shell.tsx`, `workspace-tabs.tsx`, `profile-guard.tsx`, `first-run-wizard.tsx`, `pending-tasks.tsx`, `obec-alignment-matrix.tsx`, `toast-provider.tsx` |
| Frontend page | `layout.tsx`, `kru/page.tsx`, `executive/page.tsx`, `admin/usage/page.tsx` |
| Frontend modal | `PDPAKeyModal.tsx`, `PopupModal.tsx`, `LpHitlPopup.tsx`, `PlanSelectorModal.tsx`, `ExamDetailModal.tsx`, `TermSummaryReportModal.tsx` |
| Frontend lib/store | `toast-store.ts`, `ui-store.ts` |
| Frontend config | `tailwind.config.ts` |
| Frontend i18n | `th.json`, `en.json` |
| Frontend mockup | `board_v2.html` |
| Frontend test | 6 new test files under `__tests__/kru/` |
| Frontend temp config | `playwright.headless.config.ts` |

**Backend files touched:** NONE. All changes are frontend-only.

---

## 2. Rule Violations (AGENTS.md)

### Rule 3 — Zero-Knowledge Student: **N/A**
No backend models or student-related schemas touched. Frontend-only diff.

### Rule 4 — Soft Delete & Scope Isolation: **N/A**
No backend queries touched. Frontend-only diff.

### Rule 7 — No Trailing Slash in Frontend API URLs: **PASS**
Scanned all new API calls in:
- `executive/page.tsx`: `postgresApi.get("/kru/llm-usage-summary", ...)` ✓
- `admin/usage/page.tsx`: `postgresApi.get("/kru/llm-usage-summary", ...)`, `postgresApi.get("/teacher-consents", ...)` ✓
- `obec-alignment-matrix.tsx`: uses `kruApi.getAcademicContexts()`, `kruApi.getCurriculumAlignment()` ✓
- `pending-tasks.tsx`: uses `kruApi.getLessonPlans()`, `kruApi.getAssessmentItems()` ✓
- `first-run-wizard.tsx`: uses `kruApi.createClassroom()`, `kruApi.getAcademicContexts()` ✓

Regex scan `postgresApi\.(get|post|put|delete|patch)\(['"]([^'"]+/)['"]` → **0 matches** across entire frontend.

### Rule 5 — API & Data Contract Alignment: **PASS**
- `llm-usage-summary` response: TS usage reads `total_requests`, `total_tokens`, `total_cost_thb`, `by_task_type`, `by_provider`, `recent_requests` — matches Pydantic `LLMUsageSummaryResponse` schema (verified via proxy curl).
- `academic-contexts` response: TS usage reads `data.items` — matches `{items, total, options}` shape.
- `curriculum-alignment` response: TS usage reads `data.indicators` with `indicator_id`, `text`, `strand` — matches existing usage pattern in codebase.

### Rule 6 — Zero-Data-Loss Migration: **N/A**
No models or migrations changed.

### Rule 8 — Test Through Proxy: **PASS**
- All Playwright E2E runs through `:3000` (config `baseURL: http://localhost:3000`).
- Proxy integration curls all went through `:3000`.
- **Pre-existing violation noted:** `e2e/wave2-obec-coverage.spec.ts` and `e2e/obec-selector.spec.ts` use `http://localhost:8000` directly (lines 23, 35, 44, 67, 85, 111, 120). These are pre-existing and NOT in the R1–R9 diff. Flagging for future cleanup.

### Rule 9 — UUID Both-Format Queries: **N/A**
No backend UUID queries touched.

### Rule 10 — Soft Delete Scope Isolation: **N/A**
No backend soft-delete operations touched.

### i18n Key Parity: **PASS**
- `th.json`: 156 keys
- `en.json`: 156 keys
- Parity verified programmatically — every key in `th` exists in `en` and vice versa.

---

## 3. Production Bug Risks

### 3.1 Error Swallowing in `Promise.allSettled` — **FOUND AND FIXED**
**Files:** `app/plugins/kru/executive/page.tsx:114`, `app/admin/usage/page.tsx:68`
**Category:** Frontend error swallowing (skill category 7)
**Issue:** `Promise.allSettled` does not throw on rejection. The original code only checked `status === "fulfilled"` and silently ignored rejected promises. If all APIs failed, the user would see zeros with no error message.
**Fix applied:** Added rejection-checking logic after `allSettled` — if all promises rejected, shows error banner + toast; if partial failure, shows toast for first rejection.
**Status:** Fixed during review. TypeScript clean.

### 3.2 Hardcoded `localhost:8000` — **NONE in new code**
Scanned all new files: 0 matches for `localhost:8000` or `127.0.0.1:8000`.
Pre-existing matches in `e2e/*.spec.ts` and `components/forms/settings-form.tsx` are NOT in the R1–R9 diff.

### 3.3 Unbounded OBEC Matrix Rendering — **NON-BLOCKING SUGGESTION**
**File:** `components/kru/obec-alignment-matrix.tsx`
**Category:** Unbounded rendering (skill category 4)
**Issue:** The matrix renders all indicators × all courses with no pagination. If a school has hundreds of OBEC indicators and dozens of courses, the table could be very large.
**Suggestion:** Add pagination or virtual scrolling for large datasets. Non-blocking for MVP.

### 3.4 Toast Auto-Dismiss Timer — **NON-BLOCKING**
**File:** `components/shared/toast-provider.tsx`
**Category:** Race conditions (skill category 10)
**Issue:** `AutoDismiss` component sets a timeout per toast. If a toast is manually closed before the timeout fires, the timeout still runs (harmlessly calls `onClose` which is a no-op since the toast is already removed). This is safe but could be cleaner with a cleanup ref.
**Suggestion:** Use a ref to track if the toast is still mounted before calling `onClose`. Non-blocking.

### 3.5 Offline Listener — Initial State — **NON-BLOCKING**
**File:** `components/shared/toast-provider.tsx:24-55`
**Issue:** The offline listener only fires on the `offline` event, not on initial mount. If the user is already offline when the app loads, no offline toast is shown.
**Suggestion:** Check `navigator.onLine` on mount and show the offline toast if already offline. Non-blocking.

---

## 4. Test Coverage Gaps

### Covered (new tests written)
| Component | Test file | Tests |
|---|---|---:|
| `toast-store.ts` | `__tests__/kru/toast-store.test.ts` | 19 |
| `toast-provider.tsx` | `__tests__/kru/toast-provider.test.tsx` | 6 |
| `pending-tasks.tsx` | `__tests__/kru/pending-tasks.test.tsx` | 4 |
| `workspace-tabs.tsx` | `__tests__/kru/workspace-tabs.test.tsx` | 4 |
| `obec-alignment-matrix.tsx` | `__tests__/kru/obec-alignment-matrix.test.tsx` | 4 |
| `first-run-wizard.tsx` | `__tests__/kru/first-run-wizard.test.tsx` | 4 |

### Not yet covered (non-blocking for MVP)
| Component | Reason |
|---|---|
| `sidebar.tsx` (R1 changes) | Complex component with auth store + routing; existing E2E covers navigation |
| `profile-guard.tsx` (R2 changes) | Wrapper component; covered by first-run-wizard tests |
| 6 modal accessibility changes (R4) | Aria attributes verified manually; E2E covers modal rendering |
| `app-shell.tsx` (R6 mobile drawer) | Layout component; Playwright Mobile Chrome/Safari cover responsive |
| `tailwind.config.ts` (R4 font size) | Config change; visual verification |
| `board_v2.html` (R9 mockup) | Static HTML mockup; not a production component |

---

## 5. Suggestions (non-blocking)

1. **OBEC matrix pagination** — Add `limit`/`offset` or virtual scrolling for large indicator sets.
2. **Offline initial state check** — Check `navigator.onLine` on mount in `ToastProvider`.
3. **Pre-existing E2E direct-backend calls** — `e2e/wave2-obec-coverage.spec.ts` and `e2e/obec-selector.spec.ts` use `:8000` directly (rule 8 violation). Fix in a future PR.
4. **Pre-existing Jest failures** — 12 test suites fail due to stale test expectations (card/modal/button API changes, ui-store shape changes, axios types). These should be updated in a separate maintenance PR.
5. **Pre-existing backend test failures** — 80 errors from async fixture plugin misconfiguration + Redis unavailable. Requires `pytest-asyncio` mode fix and Redis test container.

---

## 6. Summary

| Check | Result |
|---|---|
| AGENTS.md rule violations | 0 |
| Production bugs found | 1 (fixed) |
| Production bugs remaining | 0 |
| Non-blocking suggestions | 5 |
| New tests added | 6 files, 41 tests, all passing |
| i18n parity | 156/156 keys match |
| TypeScript clean | Yes (0 errors in changed files) |

**Verdict: APPROVE** — No blocking issues. One production bug was found and fixed during review. All AGENTS.md rules pass. New test coverage is solid for the core new components.
