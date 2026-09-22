# -*- coding: utf-8 -*-
"""Layer-2 integration tests: run ONLY against a real PostgreSQL.

These tests catch the class of bugs that passed the legacy SQLite unit suite
but broke on deploy (native PG enums, migration-created unique indexes / RLS
policies, uuid format handling, real constraint enforcement).

Run (requires a test PostgreSQL, e.g. mode-1 harness):
    docker run -d --name sro-test-pg -p 5433:5432 \
      -e POSTGRES_DB=sro_test -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=testpass \
      -v sro_test_pg_data:/var/lib/postgresql/data postgres:15-alpine
    $env:TEST_DATABASE_URL="postgresql+asyncpg://postgres:testpass@localhost:5433/sro_test"
    venv\\Scripts\\python.exe -m pytest tests/integration_pg/ -v

The parent tests/conftest.py detects the PG URL and replays Alembic
migrations (production deploy path) instead of create_all. When
TEST_DATABASE_URL is not a PostgreSQL URL, every test here is skipped so the
plain `pytest tests/` run stays green on SQLite.
"""
import os

import pytest

_IS_POSTGRES = os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql")

_SKIP_REASON = "Layer-2 tests require TEST_DATABASE_URL=postgresql+asyncpg://..."


def pytest_collection_modifyitems(config, items):
    """Skip this directory's tests when not pointed at a real PostgreSQL.

    IMPORTANT: the hook is session-wide — `items` contains every collected
    test, so filter by nodeid; otherwise the whole suite gets skipped.
    Nodeids are relative to the pytest rootdir (repo root -> they start with
    ``backend/tests/integration_pg/``) and use os.sep on Windows, so match
    the normalized substring ``tests/integration_pg/``.
    """
    if not _IS_POSTGRES:
        skip = pytest.mark.skip(reason=_SKIP_REASON)
        for item in items:
            nodeid = str(item.nodeid).replace("\\", "/")
            if "tests/integration_pg/" in nodeid:
                item.add_marker(skip)
