---
name: security-audit
description: OWASP Top 10 + STRIDE security audit adapted to SRO App V2 — auth flows, RBAC/RLS bypass, encryption key handling, API exposure, and PDPA data flows.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Security Audit — OWASP Top 10 + STRIDE

Adapted from gstack's `/cso`. Run this skill before any version that touches auth, RBAC, encryption, or external API surfaces, and as a periodic audit.

## Scope

Audit the SRO App V2 codebase for security issues. Focus areas, in priority order for this project:
1. Authentication & authorization (RBAC, RLS)
2. Encryption & key management (PDPA)
3. API exposure & input validation
4. Secrets & configuration
5. Dependency vulnerabilities

## OWASP Top 10 — Project-Specific Checks

### A01 — Broken Access Control
- Read `backend/app/api/dependencies/rbac.py` — verify `require_role`, `require_school_access`, `require_classroom_access`, `get_current_teacher` are applied to every endpoint that touches tenant-scoped data.
- Read every router in `backend/app/api/v1/` and `backend/plugins/kru/` — flag any endpoint missing an RBAC dependency.
- Check RLS policies: `run_rls_migration.py`, `run_rbac_migration.py`, `run_comprehensive_rls_migration.py` at repo root. Verify policies exist on `student_performances`, `lesson_plans`, `assessment_items`, `learning_objectives`.
- Test: can a teacher from school A read school B's data via direct API call? (Should be blocked by RLS + RBAC.)

### A02 — Cryptographic Failures
- Invoke the `pdpa-compliance` skill mentally and verify every rule.
- Check `backend/app/services/encryption.py` and `frontend/lib/encryption.ts` for: hardcoded keys, weak algorithms, missing IVs, ECB mode, key reuse.
- Verify keys are never logged, never returned in API responses, never committed (scan for `secret`, `key`, `password` in `backend/.env.example` and `.env.example` — ensure no real values).
- Check `frontend/lib/keyStorage.ts` — keys in browser storage must be encrypted at rest in the browser.

### A03 — Injection
- Backend uses SQLAlchemy ORM — check for any raw SQL string concatenation (grep for `execute(`, `text(`, f-strings with SQL).
- Check `backend/app/services/postgresql_utils.py` for raw query patterns.
- Frontend: check for any `dangerouslySetInnerHTML` usage that could XSS (especially in report rendering, `kru/templates/*.html`).

### A04 — Insecure Design
- Check that the duplicate API directories (`admin` vs `endpoints`, `student-performances` vs `student_performances`, `teacher-consents` vs `teacher_consents`) do not create unauthenticated shadow endpoints. Flag which is canonical and which should be removed.

### A05 — Security Misconfiguration
- Check CORS config in `backend/app/main.py`.
- Check `docker-compose.yml` and `Dockerfile*` for: running as root, exposed debug ports, default passwords.
- Check `frontend/next.config.js` for security headers (CSP, HSTS).

### A06 — Vulnerable & Outdated Components
- Run `pip list --outdated` (backend) and `npm audit` (frontend) — summarize high/critical findings.
- Check `requirements.txt` and `frontend/package.json` for pinned vs floating versions.

### A07 — Identification & Authentication Failures
- Read `backend/app/api/v1/auth.py` and `services/auth_service.py` — check: password hashing (bcrypt/argon2?), JWT expiry, refresh token rotation, session fixation.
- Check `frontend/lib/auth.ts` and `frontend/lib/token-utils.ts` — token storage (localStorage vs httpOnly cookie), token refresh logic.

### A08 — Software & Data Integrity Failures
- Check for unsigned dependencies, unverified LLM responses used directly in DB writes (extraction pipeline must validate LLM output before persisting).

### A09 — Security Logging & Monitoring Failures
- Verify `backend/app/core/audit.py` is wired into every student-data write path.
- Verify `backend/app/core/sentry.py` does not leak PII.
- Check that RBAC access decisions are logged to `access_audit_logs`.

### A10 — Server-Side Request Forgery
- Check LLM provider calls (`backend/app/services/llm/`) for user-controlled URLs.
- Check any webhook or callback endpoints.

## STRIDE Threat Modeling

For each critical flow, model the six threat categories:

| Flow | Spoofing | Tampering | Repudiation | Info Disclosure | DoS | Elevation of Privilege |
|------|----------|-----------|-------------|-----------------|-----|------------------------|
| Teacher login | ? | ? | ? | ? | ? | ? |
| Document upload + extraction | ? | ? | ? | ? | ? | ? |
| Student performance write | ? | ? | ? | ? | ? | ? |
| OBEC binding | ? | ? | ? | ? | ? | ? |
| PDF report generation | ? | ? | ? | ? | ? | ? |
| School admin key rotation | ? | ? | ? | ? | ? | ? |

Fill each cell with the threat (if any) and the existing mitigation (or "none — required").

## Output

Produce a Markdown security audit report:
1. **Executive Summary** — overall risk level, top 3 findings.
2. **OWASP Findings** — one section per category (A01-A10), each with: finding, severity, file/line, recommendation.
3. **STRIDE Threat Model** — the table above, filled in.
4. **PDPA Cross-Check** — reference the `pdpa-compliance` skill's checklist.
5. **Remediation Priorities** — ranked list with suggested version target.

Cite every finding with a file path and line number. Do not report theoretical issues without a concrete code location.
