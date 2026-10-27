# SRO App V2 — Devin CLI Skills

A core set of skills for analyzing the project, planning future versions, and building it out as an education platform serving **B2C** (individual teachers), **B2B** (schools), and **B2G** (OBEC / Thai Ministry of Education).

Inspired by [gstack](https://github.com/garrytan/gstack) but adapted to this project's stack (FastAPI + Next.js + SQLAlchemy/Alembic + Playwright) and domain (Thai K-12 education, OBEC curriculum, PDPA). No external binaries required — these are pure `SKILL.md` knowledge files invoked via Devin CLI.

## Available Skills

### Project Analysis
| Skill | Description |
|-------|-------------|
| `/project-audit` | Full read-only audit of the codebase — architecture, tech stack, module map, data flow, tech debt. Runs as a subagent. |
| `/architecture-review` | Lock architecture, schema, API contracts, security/PDPA touchpoints, and test plan before implementing. |

### Product & Version Planning
| Skill | Description |
|-------|-------------|
| `/product-review` | Product interrogation + CEO-level strategic review. Reframe the idea, find the 10-star value, prioritize segments. |
| `/version-roadmap` | Plan future versions using a B2C/B2B/B2G maturity matrix. Define scope, phases, milestones, acceptance criteria. |

### Domain & Compliance
| Skill | Description |
|-------|-------------|
| `/education-platform` | Domain anchor: Thai K-12 education, OBEC curriculum structure, education platform business models. |
| `/pdpa-compliance` | Mandatory rules for student/personal data — zero-knowledge encryption, consent, key management, retention, audit. |
| `/security-audit` | OWASP Top 10 + STRIDE audit adapted to this project's auth, RBAC/RLS, encryption, and API surfaces. |

### UX / UI
| Skill | Description |
|-------|-------------|
| `/ux-review` | Pre-implementation UX review — score 8 dimensions 0-10 (IA, workflow, accessibility, hierarchy, Thai-locale, segment fit, error states, responsive) for B2C/B2B/B2G. Read-only. |
| `/ui-audit` | Post-deploy live-site audit — inspect running app, find visual/UX bugs, fix with atomic commits. Requires backend + frontend running. |

### Quality
| Skill | Description |
|-------|-------------|
| `/code-review` | Pre-merge review enforcing `.agents/AGENTS.md` rules + production-bug detection. |
| `/qa` | Run backend pytest, frontend Jest, Playwright E2E, and proxy integration tests (through `:3000`, not `:8000`). |

### Debug & Ops
| Skill | Description |
|-------|-------------|
| `/investigate` | Root-cause debugging — reproduce, trace, isolate, confirm, then fix. No fixes without a confirmed cause. |
| `/release` | Versioned release workflow — backup, migrate, test, bump version, update docs, tag. |
| `/retro` | Version retrospective — capture what shipped, what broke, what was learned. Feeds the next roadmap. |

### Existing (kept)
| Skill | Location | Description |
|-------|----------|-------------|
| `db_migration` | `.agents/skills/db_migration/` | Safe Alembic migration workflow (backup → autogenerate → review → upgrade). |

### Legacy Phase Workflows (migrated from `.devin/workflows/`)
| Skill | Description |
|-------|-------------|
| `/phase-0-prerequisites` | Phase 0: Prerequisites & Foundation Fix — แก้โครงสร้างพื้นฐานก่อนเริ่ม Phase 1-5 |
| `/phase-1-rbac` | Phase 1: RBAC + School Mode — สร้างระบบสิทธิ์และโหมดโรงเรียนเป็นพื้นฐาน |
| `/phase-2-anonymization` | Phase 2: Student Anonymization & PDPA — ปกป้องข้อมูลนักเรียน |
| `/phase-3-curriculum` | Phase 3: Curriculum Standards Import — import มาตรฐานหลักสูตร |
| `/phase-4-kru-frontend` | Phase 4: KRU Frontend Mockup Adaptation |
| `/phase-5-integration-deployment` | Phase 5: Integration Testing & Deployment |
| `/startup-system` | ขั้นตอนการเริ่มรันระบบ SRO App (Frontend + Backend) |

> หมายเหตุ: ไฟล์เดิมใน `.devin/workflows/` ถูกลบแล้ว (ผ่าน `devin migrate workflows`). Skill เหล่านี้เป็น legacy build-phase docs — invoke เฉพาะเมื่อทำงานย้อนหลังกับ phase เก่า.
>
> Token-lean: `SKILL.md` ของ phase skills เป็น stub แล้ว — **เนื้อหาขั้นตอนเต็มอยู่ใน `README.md` ของแต่ละ skill** (เช่น `.devin/skills/phase-2-anonymization/README.md`) อ่านไฟล์นั้นเมื่อถูก invoke เพื่อไม่ให้ inflate context ทุกครั้ง.

## Recommended Workflow

For a new version or major feature:

```
/project-audit          (if context is stale)
   ↓
/product-review         (reframe the idea, pick the wedge segment)
   ↓
/version-roadmap        (sequence versions, define this version's scope)
   ↓
/architecture-review    (lock architecture for each phase)
   ↓
/ux-review              (score design 0-10 before implementing UI)
   ↓
  implement             (write code, run db_migration if schema changes)
   ↓
/code-review            (enforce AGENTS.md rules, find prod bugs)
   ↓
/qa                     (full test suite through the proxy)
   ↓
/ui-audit               (live-site visual/UX audit + fix loop)
   ↓
/security-audit         (if auth/encryption/API surface changed)
   ↓
/release                (backup, migrate, test, tag, ship)
   ↓
/retro                  (capture learnings → feed next /version-roadmap)
```

## Domain Skills Are Anchors

`/education-platform` and `/pdpa-compliance` are **reference skills** — other skills cite their rules. Invoke them directly when you need domain context, but expect `architecture-review`, `security-audit`, `code-review`, and `release` to already apply their rules.

## File Locations

```
.devin/skills/
├── README.md                      (this file)
├── project-audit/SKILL.md
├── architecture-review/SKILL.md
├── product-review/SKILL.md
├── version-roadmap/SKILL.md
├── education-platform/SKILL.md
├── pdpa-compliance/SKILL.md
├── security-audit/SKILL.md
├── ux-review/SKILL.md
├── ui-audit/SKILL.md
├── code-review/SKILL.md
├── qa/SKILL.md
├── investigate/SKILL.md
├── release/SKILL.md
└── retro/SKILL.md

.agents/skills/
└── db_migration/SKILL.md          (pre-existing, kept)
```

## Conventions

- Skill content is in **English** (per convention); reports and chat answers are in **Thai**.
- Every skill cites real project paths and docs — no generic advice.
- Skills are static knowledge; update them as the codebase evolves. `/retro` captures drift.
- Scope is 14 core skills (12 + UX/UI pair). gstack extras (browser automation, benchmark, iOS QA) are excluded — they require infrastructure this project does not have.
