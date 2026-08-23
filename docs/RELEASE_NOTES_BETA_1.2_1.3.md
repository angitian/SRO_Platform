# Release Notes — Beta 1.2 & 1.3

## Beta 1.2 — Public Beta Blockers (Phase 1)

### Password-Protected Key Export/Import
- Teacher and School key generators now require a password (≥8 chars) to export keys
- Keys are encrypted using PBKDF2 (100k iterations) + AES-256-GCM before download
- Key upload form detects password-protected files and prompts for password
- Legacy plaintext key files remain importable for backward compatibility

### Environment & Infrastructure
- `.env.production.example` and `backend/.env.example` updated with all missing env vars
- Added `COOKIE_SECURE`, `CSRF_SECRET`, `REDIS_URL`, `SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_DSN`, `GOOGLE_CLIENT_SECRET`
- Redis service added to `docker-compose.yml` with healthcheck and persistent volume
- `COOKIE_SECURE=true` enforced in production config with warning comment

## Beta 1.3 — Hardening (Phase 2)

### CSP Enforcement
- Content-Security-Policy switched from `Report-Only` to enforced mode
- CSP `report-uri /api/csp-report` endpoint added to backend (logs violations)
- CSP exempt from CSRF protection (public reporting endpoint)

### AI Narrative Generation
- New endpoint `POST /api/v1/kru/generate-ai-narrative` generates per-student narrative reports using Gemini LLM
- Fetches student performance data, builds Thai-language prompt, calls LLM provider
- Generated narratives are anonymized (PII redacted) and stored via `ai_narrative_dataset`
- Rate limited at 30 requests/minute (AI endpoint tier)
- Frontend `handleRunAI` in `tab-ai-sro-report.tsx` and `tab-ai-workspace.tsx` now calls real API
- Loading toast updated from "coming soon" to "processing"

### Sentry Error Tracking
- Backend Sentry integration (`app/core/sentry.py`) initialized on startup when `SENTRY_DSN` is set
- Frontend Sentry SDK initialized when `NEXT_PUBLIC_SENTRY_DSN` is set
- Both gracefully no-op when DSN is empty (dev/CI)
- `sendDefaultPii: false` enforced for PDPA compliance
- `NEXT_PUBLIC_SENTRY_DSN` added to docker-compose build args and environment

### CSRF + Cookie Auth Flow
- httpOnly cookies for JWT access/refresh tokens with `Secure`, `SameSite=Lax` flags
- Double-submit CSRF cookie pattern: `sro_csrf_token` cookie + `X-CSRF-Token` header
- Axios interceptors automatically attach CSRF token for all state-changing requests
- Auth endpoints (login/register/refresh/forgot-password/reset-password) exempt from CSRF
- Token refresh flow: 401 → auto-refresh via httpOnly cookie → retry request

### Rate Limiting
- Redis-backed rate limiting with in-memory fallback
- AI endpoints (including new `generate-ai-narrative`): 30 req/min
- Auth endpoints: 15 req/min
- Nginx AI endpoint rate limit zone updated to include `generate-ai-narrative`

## Files Modified

### Frontend
- `frontend/components/TeacherKeyGenerator.tsx` — password-protected key export
- `frontend/components/SchoolKeyGenerator.tsx` — password-protected key export
- `frontend/components/KeyUploadForm.tsx` — password-protected key import + legacy support
- `frontend/components/kru/tabs/tab-ai-sro-report.tsx` — real AI narrative API call
- `frontend/components/kru/tabs/tab-ai-workspace.tsx` — real AI diagnostic API call
- `frontend/lib/kru-api.ts` — added `generateAINarrative` method
- `frontend/lib/api.ts` — CSRF interceptors (already existed, verified)
- `frontend/next.config.js` — CSP enforced mode + report-uri
- `frontend/nginx.conf` — CSP enforced mode + new AI endpoint in rate limit zone

### Backend
- `backend/app/api/router.py` — CSP report endpoint + CSRF exemption + rate limit rule
- `backend/app/api/v1/kru/_score_endpoints.py` — `generate-ai-narrative` endpoint
- `backend/app/config/settings.py` — production warning for `cookie_secure`
- `backend/.env.example` — missing env vars added

### Infrastructure
- `docker-compose.yml` — Redis service, Sentry env vars for frontend
- `.env.production.example` — all missing env vars + `NEXT_PUBLIC_SENTRY_DSN`

### Documentation
- `docs/DEPLOYMENT_GUIDE.md` — Redis, Sentry, cookie security, CSRF, pre-deployment checklist
- `docs/API_DOCUMENTATION.md` — CSP report, AI narrative, PDPA endpoints, auth notes

## Pending (Phase 3)
- Load testing (requires running infrastructure)
- Security re-check (requires running infrastructure)
- Git commit of all changes
