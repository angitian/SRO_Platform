---
name: ui-audit
description: Post-deploy live-site UI audit. Inspect the running app, find visual/UX bugs, fix them, and commit atomically. Requires backend + frontend running. Covers B2C/B2B/B2G surfaces.
allowed-tools:
  - read
  - grep
  - glob
  - exec
  - edit
triggers:
  - user
---

# UI Audit — Live-Site Visual & UX Audit + Fix Loop

Adapted from gstack's `/design-review`. Run this skill **after** a feature is deployed locally (or to staging) to catch visual and UX bugs that only appear in the real browser. Unlike `ux-review` (pre-implementation, read-only), this skill inspects the running app and may fix issues with atomic commits.

## Prerequisites

- Backend running on `:8000` (`uvicorn app.main:app --reload ...`)
- Frontend running on `:3000` (`npm run dev:prod` or `npm run dev`)
- A test user account (teacher) and, if testing B2B/B2G, a school-admin account
- Test data: at least one uploaded lesson plan with extraction completed

## Step 1 — Identify the Surfaces to Audit

Determine which segment surfaces are in scope:
- **B2C**: `/login`, `/onboarding`, `/upload`, `/dashboard`, `/plugins/kru/workspace`, `/plugins/kru/analytics`, `/plugins/kru/exam-analyzer`, `/plugins/kru/gradebook`, `/plugins/kru/classroom-report`
- **B2B**: `/admin/users`, `/admin/rbac-management`, `/admin/key-management`, `/admin/curriculum-import`, school-mode views
- **B2G**: OBEC reporting/export views (if implemented), curriculum auditor at `/plugins/kru/curriculum-auditor`

## Step 2 — Inspect Each Surface

For each page in scope, check:

### Visual
- Layout breaks at 375px (phone), 768px (tablet), 1280px (desktop), 1920px (wide)
- Thai text truncation or overflow (Thai has no word boundaries for line-break in some renderers)
- Color contrast below WCAG AA (especially on the analytics dashboard with chart colors)
- Inconsistent spacing/padding vs. other pages
- Broken images or icons
- Loading skeletons missing (page jumps when data loads)

### UX
- Empty states: what does the page look like with zero lesson plans / zero students?
- Error states: what does the page show when the API fails?
- Loading states: is there a spinner/skeleton during extraction?
- Form validation: are Thai error messages clear?
- Navigation: can the user get back to where they came from?
- Action feedback: after clicking "save" or "upload", is there confirmation?

### Accessibility
- Tab order is logical
- Focus visible (`frontend/components/accessibility/focus-visible-provider.tsx`)
- Screen reader announces page changes
- High-contrast toggle works (`high-contrast-toggle.tsx`)
- Skip navigation works (`skip-navigation.tsx`)

### Segment-Specific
- **B2C**: Can a teacher with no school_id reach all core features? Is onboarding under 5 minutes?
- **B2B**: Does a school admin see aggregate views? Is teacher-to-classroom assignment clear?
- **B2G**: Do OBEC reporting views produce clean PDF/CSV exports? Is exported data anonymized?

## Step 3 — Fix Issues (Atomic Commits)

For each issue found:
1. Identify the component file in `frontend/components/` or page in `frontend/app/`.
2. Make the fix.
3. Verify the fix by re-loading the page.
4. Commit atomically:
   ```powershell
   git add <specific-files>
   git commit -m "fix(ui): <description of the visual/ux fix on <page>>"
   ```
5. Do not batch unrelated fixes into one commit — each commit should be revertable independently.

## Step 4 — Cross-Check Against UX Docs

After fixes, re-check against:
- `docs/ANALYTICS_DASHBOARD_UX_BLUEPRINT.md` — does the fixed page match the blueprint layout?
- `docs/archive/UX_UI_ARCHITECTURE_DOCUMENTATION.md` — are all state transitions still signaled in the UI?
- `frontend-mockup/` — does the implemented page match the mockup intent (deviations are OK if justified, but should be noted)?

## Step 5 — Do Not Introduce Regressions

- Run `npm test -- --legacy-peer-deps` after fixes to ensure no component test broke.
- If a fix changes a component used by multiple pages, check all pages that use it.
- Do not change color tokens, spacing scale, or typography outside of `frontend/tailwind.config.ts` conventions.

## Output

Produce a Markdown UI audit report:
1. **Surfaces Audited** — list of pages, by segment.
2. **Issues Found** — table: page, issue, category (visual/UX/accessibility/segment), severity (critical/major/minor), before-fix description.
3. **Fixes Applied** — table: issue, file changed, commit hash, after-fix result.
4. **Issues Deferred** — issues not fixed in this pass, with reason and suggested version target.
5. **Regression Check** — test results, pages re-verified.
6. **UX Doc Alignment** — deviations from blueprint/mockup, justified or to be resolved.

Keep fixes small and verifiable. If an issue requires a design decision (not a clear bug), do not fix it unilaterally — flag it for `ux-review` instead.
