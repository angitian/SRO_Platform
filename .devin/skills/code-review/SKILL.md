---
name: code-review
description: Pre-merge code review that enforces AGENTS.md rules (UUID both-format queries, no trailing-slash API URLs, soft-delete scope isolation, schema/API contract alignment) and finds bugs that pass CI but break in prod.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
---

# Code Review — Pre-Merge Gate

Adapted from gstack's `/review`. Run this skill on any branch with changes before merging. The goal is to catch bugs that pass CI but break in production, and to enforce the project rules in `.agents/AGENTS.md`.

## Step 1 — Gather the Diff

```powershell
git diff origin/main...HEAD
```

If reviewing staged changes only:
```powershell
git diff --staged
```

Identify every file changed and categorize: backend model, backend schema, backend router, backend service, frontend lib, frontend component, frontend page, migration, config, docs.

## Step 2 — Enforce Project Rules (AGENTS.md)

Check every changed file against these rules. Any violation is a blocking review comment.

### Rule 3 — Zero-Knowledge Student
- If `backend/plugins/kru/models.py` or any student-related model is touched: verify no plaintext `first_name`/`last_name` is added to the `students` table. Only `anonymized_id`, `encrypted_name`, `encrypted_student_id`.

### Rule 4 — Soft Delete & Scope Isolation
- Every new query that reads tenant-scoped data must filter `is_active == True` and scope by `teacher_id` or `school_id`.
- Soft-deleting `AssessmentItem` must include `document_id` in the filter (rule 10).

### Rule 7 — No Trailing Slash in Frontend API URLs
- In `frontend/lib/kru-api.ts` and `frontend/lib/api.ts`: no API path may end with `/`.
- New backend routers with `@router.get("/")` must also add `@router.get("")` alias.

### Rule 9 — UUID Both-Format Queries
- Any new query on a UUID column must convert to `uuid.UUID` first and query both formats:
  ```python
  doc_uuid = uuid.UUID(document_id)
  Model.column.in_([str(doc_uuid), doc_uuid.hex])
  ```
- Grep the diff for raw UUID string comparisons — flag each one.

### Rule 5 — API & Data Contract Alignment
- If a Pydantic schema in `backend/app/schemas/` or `backend/plugins/kru/schemas.py` changed: verify the corresponding TypeScript interface in `frontend/lib/` or `frontend/types/` matches 100%.

### Rule 6 — Zero-Data-Loss Migration
- If models changed: verify an Alembic migration was generated (check `backend/alembic/versions/` for a new file in the diff). Verify `upgrade()` and `downgrade()` are both present and non-destructive.

### Rule 11 — Codebase Map Updated
- If the change adds a feature, moves a module, or changes a feature's main files: verify `docs/CODEBASE_MAP.md` (§3 module table / §4 feature→file index) was updated in the same PR.
- New module without a `README.md`? Flag it (rule 11 requires one).

### Rule 12 — ADR for Architectural Decisions
- If the change is an architectural decision (schema change, new provider, flow redesign, dependency policy): verify an ADR exists in `docs/adr/` in the same PR. Missing ADR for a structural change = blocking comment.

### Rule 13 — File Size
- Any NEW file over 600 lines → blocking comment: must be split into sub-modules.
- Any file growing past 600 lines → non-blocking note to add it to the `CODEBASE_MAP.md` §6 watchlist.

## Step 3 — Find Bugs That Pass CI But Break in Prod

Beyond the rules, check for:

1. **Async/sync mismatch** — SQLAlchemy async session used with sync calls, or vice versa. This project uses async DB patterns (see the `phase-0-prerequisites` skill under `.devin/skills/`).
2. **Missing `await`** — common in async service code; CI does not catch this if the test path doesn't exercise it.
3. **N+1 queries** — new endpoints that loop over records and query inside the loop.
4. **Unbounded queries** — `query.all()` on a table that can grow large; should be paginated.
5. **LLM output not validated** — extraction pipeline writes LLM responses to DB without schema validation.
6. **Encryption key not loaded** — code that decrypts student data without checking the school key is present.
7. **Frontend error swallowing** — `try/catch` that silently returns empty data, hiding real failures from the user.
8. **Hardcoded localhost URLs** — `http://localhost:8000` in frontend code that should use the proxy.
9. **Missing `is_active` filter** — new queries that return soft-deleted records.
10. **Race conditions** — concurrent writes to the same lesson plan without optimistic locking.

## Step 4 — Check Tests

- For every new endpoint or service function: is there a test in `backend/tests/`?
- For every new frontend component: is there a test in `frontend/__tests__/` or an E2E in `frontend/e2e/`?
- Tests must go through the Next.js proxy (`:3000/api/v1`), not direct backend (`:8000`) — rule 8.

## Output

Produce a Markdown review:
1. **Verdict** — approve / request-changes / block.
2. **Rule Violations** — list, each with file:line and the rule number violated.
3. **Production Bug Risks** — list, each with file:line and the category from Step 3.
4. **Test Coverage Gaps** — list of untested new code.
5. **Suggestions** — non-blocking improvements.

Be specific. Every comment must point to a file and line. Do not give generic advice.
