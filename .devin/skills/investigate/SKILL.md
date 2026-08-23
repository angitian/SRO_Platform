---
name: investigate
description: Systematic root-cause debugging. Reproduce, trace the code path, isolate the cause, then fix. No fixes without an identified root cause.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Investigate — Root-Cause Debugging

Adapted from gstack's `/investigate`. Use this skill whenever a bug, error, or unexpected behavior is reported. The discipline: **no fixes until the root cause is identified and confirmed**.

## Step 1 — Reproduce Reliably

- Get the exact steps, input, environment, and error message from the user or the report.
- Reproduce locally. If you cannot reproduce, do not guess — gather more info (logs, browser console, DB state).
- For backend issues: check `backend/logs/` and `backend_logs.txt` at repo root.
- For frontend issues: check browser console and `frontend/lib/logger.ts` output.

## Step 2 — Trace the Code Path

Starting from the error point, trace backwards:

- **API error**: Find the endpoint in `backend/app/api/v1/` or `backend/plugins/kru/` → trace into the service layer (`backend/app/services/`) → trace into the model/DB query.
- **Frontend error**: Find the component in `frontend/app/` or `frontend/components/` → trace the API call in `frontend/lib/kru-api.ts` or `frontend/lib/api.ts` → trace to the backend endpoint.
- **DB error**: Check the model in `backend/app/models/` or `backend/plugins/kru/models.py` → check the migration in `backend/alembic/versions/` → check `docs/DATABASE_SCHEMA.md` for the intended schema.

Use `<ref_snippet>` tags to cite the exact lines you trace through.

## Step 3 — Isolate the Root Cause

Form a hypothesis: "The bug occurs because <X> at <file:line> when <condition>."

Confirm the hypothesis by:
- Adding a targeted print/log statement at the suspected point (temporary — remove after).
- OR writing a minimal reproduction test.
- OR querying the DB to confirm the data state matches the hypothesis.

Do not proceed to a fix until the hypothesis is confirmed.

## Step 4 — Common Root Causes in This Project

Check these first — they are the project's known weak spots:

1. **UUID format mismatch** — querying a UUID column with a raw string instead of both formats (AGENTS.md rule 9). Symptoms: "record not found" when the record exists.
2. **Trailing slash redirect** — frontend calls `documents/` instead of `documents`, gets 307/308, Authorization header dropped, 401 (AGENTS.md rule 7).
3. **Async/sync DB mismatch** — sync query on an async session, or missing `await`. Symptoms: `RuntimeError: await ...` or silent no-op.
4. **Soft-delete filter missing** — query returns "deleted" records or duplicates. AGENTS.md rule 4.
5. **Encryption key not loaded** — decryption returns garbage or empty string because the school key wasn't loaded into the keyring.
6. **OBEC binding mismatch** — subject area normalization (e.g. "math" vs "คณิตศาสตร์") fails. Check `obec_db.py` normalization map.
7. **LLM output schema drift** — LLM returns a shape the parser doesn't expect, extraction silently fails. Check `lesson_plan_parser.py` and `prompts.py`.
8. **Duplicate API directory** — code hits `student-performances/` but the canonical router is `student_performances/` (or vice versa). Confirm which is wired in `backend/app/api/router.py`.

## Step 5 — Propose the Fix

Once the root cause is confirmed:
1. Describe the fix and why it addresses the root cause (not just the symptom).
2. Identify all other places the same root cause pattern exists (grep for the anti-pattern).
3. Hand off to `code-review` after implementing — do not skip review for "obvious" fixes.

## Output

Produce a Markdown investigation report:
1. **Symptom** — what was observed.
2. **Reproduction** — exact steps.
3. **Code Path Traced** — file:line citations.
4. **Root Cause** — the confirmed hypothesis.
5. **Evidence** — the log/test/DB query that confirmed it.
6. **Fix Proposal** — what to change, and where else the same pattern exists.

If the root cause cannot be confirmed, say so explicitly and list what additional information is needed. Do not fabricate a cause.
