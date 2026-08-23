---
name: product-review
description: Product interrogation + CEO-level strategic review. Reframe the feature idea, find the 10-star value, challenge scope, and prioritize across B2C/B2B/B2G segments before any code is written.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Product Review — Office Hours + CEO Review

Adapted from gstack's `/office-hours` and `/plan-ceo-review`. Use this skill **before** `architecture-review` and `version-roadmap` whenever a new feature or version is being considered.

## Phase 1 — Office Hours (Interrogation)

Ask the user the six forcing questions, one at a time, and listen for hypotheticals vs. concrete pain:

1. **The pain** — What specifically hurts today? Demand a concrete recent example, not a hypothetical. ("Last week I uploaded 30 lesson plans and 12 failed OBEC binding and I had to fix them by hand.")
2. **The user** — Who exactly feels the pain? A teacher, a school admin, an OBEC official? Get to a single persona, not "everyone".
3. **The workaround** — What do they do today instead? This is your competitor.
4. **The stakes** — What happens if this is never built? If the answer is "nothing", stop.
5. **The 10-star outcome** — If this worked perfectly, what would the user's day look like? Push past "it saves time" to a specific magical moment.
6. **The smallest valuable thing** — What is the thinnest slice that delivers the magical moment?

Push back on vague framing. Reframe "a dashboard for analytics" into "a teacher sees which OBEC indicator their class is weakest on, within 5 seconds of opening the app".

## Phase 2 — CEO Review (Strategic Challenge)

Now challenge the reframed idea on four dimensions:

### A. The 10-Star Product
- What is the version of this that a Thai teacher would tell another teacher about at lunch?
- What is the version that a school director would buy for the whole school?
- What is the version that OBEC would cite as a model implementation?
- If none of these are clear, the scope is wrong.

### B. Scope Mode (pick one)
- **Mode 1 — Thin slice**: ship the smallest magical moment to one segment this version.
- **Mode 2 — Wedge**: pick one segment as the wedge (usually B2C teachers), defer the others.
- **Mode 3 — Platform**: only if the foundation (RBAC, multi-tenancy, OBEC binding) is already proven in production.
- **Mode 4 — Moat**: invest in the differentiator that competitors cannot copy easily (e.g. OBEC curriculum alignment depth, PDPA-compliant zero-knowledge analytics).

Default recommendation for this project: **Mode 2 (Wedge)** unless the user argues otherwise.

### C. Segment Prioritization Matrix

For the proposed feature, score each segment 0-3 on:
- Pain severity today
- Willingness to pay / adopt
- Strategic fit with the project's existing assets (OBEC DB, encryption, plugin system)
- Time-to-value for that segment

The highest total is the wedge segment for this version.

| Segment | Pain | WTP | Fit | TTV | Total |
|---------|------|-----|-----|-----|-------|
| B2C teacher | ? | ? | ? | ? | ? |
| B2B school | ? | ? | ? | ? | ? |
| B2G OBEC | ? | ? | ? | ? | ? |

### D. What NOT to Build
Explicitly list features that are tempting but should be cut from this version. Common traps:
- Building B2G reporting before B2B school mode is stable.
- Building a marketplace before the core extraction pipeline is reliable.
- Building mobile apps before the web flow is proven.

## Output

Produce a Markdown product brief:
1. **Reframed Problem** — one sentence, concrete.
2. **Persona** — the single user who feels the pain.
3. **10-Star Outcome** — the magical moment, described concretely.
4. **Scope Mode** — which mode, and why.
5. **Segment Prioritization Matrix** — filled in with reasoning.
6. **Smallest Valuable Thing** — the thin slice to ship.
7. **Explicit Cuts** — what is NOT in this version.
8. **Open Questions** — what still needs validation with real users.

Hand off to `version-roadmap` next.
