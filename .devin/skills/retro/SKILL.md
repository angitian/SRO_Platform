---
name: retro
description: Version or sprint retrospective — capture what shipped, what broke, what was learned, and store it in a project memory file so future versions benefit.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
---

# Retro — Version Retrospective & Knowledge Capture

Adapted from gstack's `/retro`. Run this skill at the end of each version or sprint. The goal is to capture learnings that would otherwise be lost, and feed them back into the next `version-roadmap` cycle.

## Step 1 — Gather What Shipped

```powershell
git log --oneline v<previous-version>..v<current-version>
```

If no tags exist, use a date range:
```powershell
git log --oneline --since="<date>"
```

Categorize the commits:
- Features (by segment: B2C / B2B / B2G)
- Bug fixes (with root cause if known)
- Security improvements
- Schema migrations
- Docs

## Step 2 — Gather What Broke

Review:
- `backend/logs/` for errors during the version period.
- `docs/archive/backend_logs.txt`.
- Any `docs/archive/BUG_FIX_PLAN.md` or `docs/BUG_AUDIT_REPORT.md` entries created during the version.
- Failed `qa` runs that were fixed mid-version.

For each breakage, capture:
- Symptom
- Root cause (from `investigate` reports, if any)
- Fix
- Whether the same pattern could recur elsewhere

## Step 3 — Capture Learnings

Answer these questions concretely (not with platitudes):

1. **What worked well?** — specific practices, tools, or skills that accelerated this version.
2. **What slowed us down?** — specific blockers: unclear scope, schema drift, LLM flakiness, etc.
3. **What surprised us?** — bugs or user feedback that contradicted assumptions.
4. **What should we do differently next version?** — concrete process changes, not "communicate better".
5. **Which AGENTS.md rule saved us from a bug?** — reinforces the rules.
6. **Which AGENTS.md rule was violated and caused a bug?** — strengthens enforcement.
7. **What tech debt increased?** — new shortcuts taken that need repayment.
8. **What tech debt was paid down?** — refactors or cleanups shipped.

## Step 4 — Update the Memory File

Append to `.devin/RETRO_LOG.md` (create if it does not exist):

```markdown
## Retro: v<version> — <theme> (<date>)

### Shipped
- <features by segment>

### Broke
- <breakages with root causes>

### Worked Well
- <specifics>

### Slowed Us Down
- <specifics>

### Surprises
- <specifics>

### Next Version Process Changes
- <concrete changes>

### Rule Reinforcements
- <which rules saved us / which were violated>

### Tech Debt Delta
- Increased: <items>
- Paid down: <items>
```

## Step 5 — Feed Forward

Identify concrete inputs for the next `version-roadmap` session:
- New tech debt items to sequence into a future version.
- Process changes to adopt (e.g. "always run `architecture-review` before touching encryption").
- Rules to add to `.agents/AGENTS.md` if a new pattern was learned.
- Documentation gaps discovered.

## Step 6 — Persist Decisions as ADRs (rules 11–12)

- Every architectural decision or hard-won lesson from this version gets a record in `docs/adr/` (copy the template from `docs/adr/README.md`, e.g. `ADR-00XX-<slug>.md`), unless an equivalent ADR already covers it.
- If new giant files (>600 lines) appeared during the version, note them for the watchlist; run `python scripts/gen_codebase_map.py` if `docs/CODEBASE_MAP.md` stats are stale.
- Bugs whose lesson is a durable rule → add to `.agents/AGENTS.md` (reactive pattern) AND consider an ADR when it is a design decision.

## Output

Produce a Markdown retro report:
1. **Version Summary** — what shipped, by segment.
2. **Breakage Log** — table of incidents with root causes.
3. **Learnings** — the eight questions answered.
4. **Memory File Update** — confirmation that `.devin/RETRO_LOG.md` was appended.
5. **ADR / Rule Updates** — list of ADRs written and AGENTS.md rules added.
6. **Feed-Forward Items** — list for the next `version-roadmap`.

Keep it honest. A retro that says "everything went well" is useless. If nothing broke, ask whether the team is testing deeply enough.
