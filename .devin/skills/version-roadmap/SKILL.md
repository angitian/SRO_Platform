---
name: version-roadmap
description: Plan future versions (v2.x → v3.0+) of the SRO education platform. Define scope, phases, milestones, and acceptance criteria using a B2C/B2B/B2G maturity matrix to sequence features.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
---

# Version Roadmap — Education Platform Evolution

Use this skill to plan the sequence of versions that take SRO App V2 from its current state to a full B2C + B2B + B2G education platform. Run after `product-review` has produced a product brief, or as a standalone roadmap refresh.

## Step 1 — Establish the Current Baseline

Read these to understand where the project is today:
- `docs/README.md` (phase status — note it is stale, dated April 2024)
- `docs/v2/plans/COMPREHENSIVE_IMPLEMENTATION_PLAN.md`
- The `phase-0-prerequisites` through `phase-5-integration-deployment` skills under `.devin/skills/`
- `docs/archive/CTO_Consulting_Product_Business_Context.txt`
- `docs/OBEC_INTEGRATION_DESIGN.md`
- `docs/COMPETITIVE_MOAT_ANALYSIS_REPORT.md` (if present)

Summarize: what is shipped, what is in progress, what is planned.

## Step 2 — Apply the B2C/B2B/B2G Maturity Matrix

The platform should mature segment-by-segment. Use this matrix to sequence versions. Each cell is the maturity goal for that segment at that version.

| Version | B2C (teacher) | B2B (school) | B2G (OBEC/gov) |
|---------|---------------|--------------|----------------|
| **v2.x (current)** | Reliable lesson plan upload + extraction + analytics + PDF report | School mode + RBAC + RLS + bulk key mgmt (in progress) | OBEC curriculum import + binding + alignment report |
| **v2.next** | Self-service onboarding, subscription, personal dashboard polish | School admin console, licensing per school, classroom management | OBEC indicator coverage report export |
| **v3.0** | Mobile-responsive PWA, teacher community/sharing | Multi-school district view, SSO, audit dashboard for directors | Standardized OBEC compliance submission package |
| **v3.x+** | AI teaching assistant, personalized learning paths | Marketplace of plugins per school, SLA tiering | Province-level analytics, MOE integration beyond OBEC |

**Sequencing principle:** B2C is the wedge (largest user base, fastest feedback). B2B monetizes the B2C traction. B2G is the legitimacy moat — do it well, but do not let it block B2C/B2B shipping.

## Step 3 — For the Requested Version, Define

1. **Version number and theme** (e.g. "v2.9 — School Admin Console").
2. **Segment focus** (which cell of the matrix).
3. **Scope items** — concrete features, each with:
   - User story
   - Affected files/modules (best guess, to be confirmed by `architecture-review`)
   - Dependency on prior versions
   - Acceptance criteria (testable)
4. **Phases within the version** — break into 2-4 phases mirroring the existing `.devin/skills/phase-N-*/SKILL.md` style.
5. **Milestones** — demoable checkpoints.
6. **Risks & mitigations** — top 3.
7. **What is explicitly deferred** to a later version.

## Step 4 — Update the Workflow Files

For each phase defined above, create or update a `.devin/skills/phase-N-<theme>/SKILL.md` file following the existing format (frontmatter `name` + `description`, then Overview, Prerequisites, Steps with code blocks). This keeps the project's execution convention consistent.

## Step 5 — Output

Produce a Markdown roadmap document containing:
1. **Current Baseline Summary**
2. **Maturity Matrix** (filled in)
3. **This Version's Scope** (table of features with acceptance criteria)
4. **Phase Breakdown** (links to the workflow files created)
5. **Milestone Timeline** (relative, not absolute dates — we do not estimate calendar time)
6. **Risks & Mitigations**
7. **Deferred Items** (with the target version)

Hand off to `architecture-review` for each phase before implementation.
