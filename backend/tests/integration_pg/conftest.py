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
migrations (production deploy path) instead of create_all.
"""
import os

import pytest

_IS_POSTGRES = os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql")

pytestmark = pytest.mark.skipif(
    not _IS_POSTGRES,
    reason="Layer-2 tests require TEST_DATABASE_URL=postgresql+asyncpg://...",
)
