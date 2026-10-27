---
name: ux-review
description: Pre-implementation UX/UI review. Score each design dimension 0-10 (information architecture, workflow, accessibility, visual hierarchy, Thai-locale fit) for B2C/B2B/B2G segments. Read-only review anchored to existing UX docs and mockups.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
---

# UX Review — Pre-Implementation Design Gate

Adapted from gstack's `/plan-design-review`. Run this skill **before** implementing any user-facing feature or page. The goal is to catch design problems while they are still cheap to fix. This is a read-only review — do not edit code.

## Source Material in This Project

Read these before reviewing:
- `docs/archive/UX_UI_ARCHITECTURE_DOCUMENTATION.md` — state-event matrix, processing states, KRU plugin status flow
- `docs/ANALYTICS_DASHBOARD_UX_BLUEPRINT.md` — page architecture, 3-column workspace layout, DB table mapping
- `docs/ANALYTICS_DASHBOARD_V2_PLAN.md` — dashboard v2 plan
- `docs/KRU_ANALYTICS_ARCHITECTURE.md` — analytics architecture
- `frontend-mockup/` — HTML mockups (`analytics.html`, `classroom-report.html`, `courses.html`, `dashboard_v2.html`, `executive.html`, `workspace.html`, `index.html`)
- `docs/archive/kru_ui_mockup.html` — KRU workspace mockup
- `frontend/components/accessibility/` — existing accessibility components (accessible-form, accessible-modal, accessible-notification, accessible-table, focus-visible-provider, high-contrast-toggle, keyboard-trap, screen-reader-only, skip-navigation)
- `frontend/components/kru/` — implemented KRU components
- `frontend/lib/i18n/` — internationalization setup

## Review Dimensions (score each 0-10)

For each dimension, explain what a 10 looks like, then score the proposed design and explain the gap.

### 1. Information Architecture (0-10)
- **10**: A teacher finds what they need within 2 clicks. Navigation matches their mental model (by course → by class → by lesson plan → by student), not the DB schema.
- Check: does the proposed page/feature fit the existing nav structure in `frontend/app/`? Does it duplicate an existing route? Is the labeling in Thai consistent with `frontend-mockup/` and the UX blueprint?

### 2. Workflow & Task Flow (0-10)
- **10**: The user completes the core task (upload lesson plan → see OBEC alignment → export report) without backtracking, and every state transition (`UPLOADED → PROCESSING → COMPLETED/FAILED`) has a clear UI signal.
- Check: trace the user's path through the app. Are loading states, error states, and empty states all designed? Reference the state-event matrix in `docs/archive/UX_UI_ARCHITECTURE_DOCUMENTATION.md`.

### 3. Accessibility (0-10)
- **10**: WCAG 2.1 AA compliant; keyboard-navigable; screen-reader friendly; high-contrast mode works; Thai text scales without breaking layout.
- Check: does the design use the existing `frontend/components/accessibility/` components? Are new components held to the same standard? Is color contrast sufficient for Thai text (which is denser than Latin)?

### 4. Visual Hierarchy & Density (0-10)
- **10**: The most important information (student performance, OBEC alignment score, extraction confidence) is visually dominant; secondary actions are de-emphasized but discoverable.
- Check: against the 3-column layout in `ANALYTICS_DASHBOARD_UX_BLUEPRINT.md`, does the new design respect the established hierarchy? Is information density appropriate for a teacher glancing at a screen in a school lab?

### 5. Thai-Locale Fit (0-10)
- **10**: All labels in Thai; Thai text wraps correctly; Thai numerals and date formats where appropriate; OBEC terminology matches what teachers actually say (e.g. "ตัวชี้วัด", "สายการเรียน", "กลุ่มสาระ").
- Check: does the design use Thai-first copy? Are there hardcoded English labels that should be Thai? Does `frontend/lib/i18n/` cover the new strings?

### 6. Segment Fit (0-10, scored per segment)
Score the design separately for each segment, because the same page may serve all three poorly:

- **B2C (teacher)**: Does it work for a single teacher with no school context? Is onboarding self-explanatory? Can they reach value in under 5 minutes?
- **B2B (school admin/director)**: Does it provide an aggregate view across teachers/classes? Can a director see school-wide OBEC compliance without drilling into individual teachers?
- **B2G (OBEC official)**: Does it produce a standardized, exportable view (PDF/CSV) suitable for submission? Is the data anonymized/aggregated appropriately for external reporting?

### 7. Error & Edge-Case States (0-10)
- **10**: Every failure mode (LLM extraction fails, OBEC binding unmatched, encryption key missing, file too large, network offline) has a specific, actionable UI state — not a generic "something went wrong".
- Check: list the failure modes from `docs/archive/UX_UI_ARCHITECTURE_DOCUMENTATION.md` and confirm each has a designed state.

### 8. Mobile/Responsive (0-10)
- **10**: The core flow (upload, view alignment, export) works on a tablet (768px) and a phone (375px), even if advanced analytics are desktop-only.
- Check: school labs may use tablets; teachers may check reports on their phones. Does the design degrade gracefully?

## Output

Produce a Markdown UX review:
1. **Design Summary** — what is being reviewed (page/feature), which segment(s).
2. **Dimension Scores** — table: dimension, score, what a 10 looks like, gap.
3. **Segment Fit** — B2C / B2B / B2G scores with reasoning.
4. **Strengths** — what the design gets right.
5. **Blocking Issues** — must-fix before implementation (score ≤ 4 on any dimension).
6. **Recommendations** — concrete changes, referencing specific mockup files or components to reuse.
7. **Open Questions** — what needs user validation before building.

Do not proceed to implementation if any dimension scores ≤ 4. Hand back to `product-review` or `architecture-review` to resolve blocking issues.
