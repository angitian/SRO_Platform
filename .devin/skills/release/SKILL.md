---
name: release
description: Versioned release workflow — backup DB, apply Alembic migrations, run full test suite, bump version, update release notes, git tag. Leverages the existing db_migration skill.
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Release — Versioned Ship Workflow

Adapted from gstack's `/ship`. Run this skill when a version is ready to ship. It enforces the project's zero-data-loss and test-through-proxy rules.

## Prerequisites

- All code changes are committed and pushed.
- `code-review` and `qa` skills have passed on the branch.
- The version number and theme are decided (from `version-roadmap`).

## Step 1 — Pre-Release Backup (MANDATORY)

Per AGENTS.md rule 6, never apply schema changes without a backup.

```powershell
cd backend
venv\Scripts\python.exe scripts\backup_db.py
```

Confirm the backup file exists in `backend/backups/` before proceeding.

## Step 2 — Apply Database Migrations (if any)

If the release includes schema changes, follow the `db_migration` skill workflow:

```powershell
cd backend
venv\Scripts\python.exe -m alembic upgrade head
```

Verify the migration applied cleanly. If it fails, restore from the Step 1 backup and stop.

## Step 3 — Run the Full Test Suite

Run the `qa` skill in full:
- Backend pytest (`backend/tests/`)
- Frontend Jest (`frontend/__tests__/`)
- Playwright E2E (`frontend/e2e/`)
- Proxy integration tests through `:3000`

Do not proceed if any test fails unexplained.

## Step 4 — Bump the Version

Determine the current version (check `docs/RELEASE_NOTES_BETA_1.2_1.3.md` or any `VERSION` file, or git tags):

```powershell
git tag --list "v*" --sort=-v:refname | Select-Object -First 5
```

Decide the next version:
- **Patch** (v2.8.1): bug fixes only, no schema changes.
- **Minor** (v2.9): new features, backward-compatible schema changes.
- **Major** (v3.0): breaking changes, new segment focus, or architecture shift.

Update the version in:
- `pyproject.toml` (if it has a version field)
- `frontend/package.json` (`version` field)
- Any version constant in `backend/app/config/settings.py`

## Step 5 — Update Release Notes

Append to `docs/RELEASE_NOTES_BETA_1.2_1.3.md` (or create a new `docs/RELEASE_NOTES_v<VERSION>.md` if the existing file's range no longer applies):

```markdown
## v<VERSION> — <theme> (<date>)

### Added
- <feature> (<segment: B2C/B2B/B2G>)

### Changed
- <change>

### Fixed
- <fix> — root cause: <one-liner>

### Security
- <security improvement>

### Migration Notes
- <alembic revision id>: <description>
- Backup required before upgrade.
```

## Step 6 — Update Documentation

Run the equivalent of gstack's `/document-release`: ensure `docs/` reflects what was shipped. Specifically:
- Update `docs/README.md` phase status if a phase completed.
- Update `docs/DATABASE_SCHEMA.md` if schema changed.
- Update `docs/API_DOCUMENTATION.md` if endpoints changed.
- Update `docs/DEPLOYMENT_GUIDE.md` if deployment changed.

## Step 7 — Commit, Tag, and Push

```powershell
git add -A
git commit -m "Release v<VERSION>: <theme>"
git tag v<VERSION>
git push origin main
git push origin v<VERSION>
```

Only push if the user explicitly approves (per Devin's git rules — do not push without explicit instruction).

## Step 8 — Post-Release Verification

- Verify the deployed instance (if any) is healthy.
- Run a smoke test of the critical flows (see `qa` skill Step 5).
- Monitor `backend/logs/` for the first 30 minutes.

## Output

Produce a Markdown release record:
1. **Version** — number and theme.
2. **Segment Focus** — B2C / B2B / B2G.
3. **Changelog** — the release notes section.
4. **Migration** — revision id, backup confirmation.
5. **Test Results** — summary from Step 3.
6. **Git** — commit hash, tag.
7. **Post-Release Status** — smoke test result, any incidents.

If any step fails, stop and report — do not attempt to force the release.
