# -*- coding: utf-8 -*-
"""Static check for the documents/document_assets RLS migration.

Validates that ``add_document_assets_rls.py`` follows the established
pattern from ``enable_comprehensive_rls_policies.py``:

- Has a ``_is_postgresql()`` guard so SQLite dev/test is unaffected.
- Enables RLS on both ``documents`` and ``document_assets``.
- Creates owner / school_admin / admin policies on both tables.
- Has a matching ``downgrade()`` that drops policies + disables RLS.

No live PostgreSQL instance is required — this is a source-level audit.
"""
import importlib.util
from pathlib import Path

import pytest


def _load_migration_module():
    """Import the migration file directly by path."""
    mig_path = Path(__file__).resolve().parents[3] / "alembic" / "versions" / "add_document_assets_rls.py"
    assert mig_path.exists(), f"Migration file not found: {mig_path}"
    spec = importlib.util.spec_from_file_location("add_document_assets_rls", mig_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, mig_path.read_text(encoding="utf-8")


def test_migration_has_postgresql_guard():
    mod, source = _load_migration_module()
    assert hasattr(mod, "_is_postgresql"), "Migration must define _is_postgresql()"
    assert "dialect.name == \"postgresql\"" in source, "Guard must check dialect.name"


def test_migration_revises_add_document_assets_consent():
    mod, _ = _load_migration_module()
    assert mod.down_revision == "add_document_assets_consent", (
        "RLS migration must chain after add_document_assets_consent"
    )


def test_migration_enables_rls_on_both_tables():
    _, source = _load_migration_module()
    assert "ENABLE ROW LEVEL SECURITY" in source
    assert "ALTER TABLE documents ENABLE ROW LEVEL SECURITY" in source
    assert "ALTER TABLE document_assets ENABLE ROW LEVEL SECURITY" in source


def test_migration_creates_owner_policies():
    _, source = _load_migration_module()
    assert "CREATE POLICY owner_documents ON documents" in source
    assert "CREATE POLICY owner_document_assets ON document_assets" in source


def test_migration_creates_school_admin_policies():
    _, source = _load_migration_module()
    assert "CREATE POLICY school_admin_documents ON documents" in source
    assert "CREATE POLICY school_admin_document_assets ON document_assets" in source


def test_migration_creates_admin_policies():
    _, source = _load_migration_module()
    assert "CREATE POLICY admin_documents ON documents" in source
    assert "CREATE POLICY admin_document_assets ON document_assets" in source


def test_migration_policies_use_current_app_user_id():
    _, source = _load_migration_module()
    # All policies must reference the app-level user helper, not a hardcoded role
    assert source.count("current_app_user_id()") >= 6, (
        "Expected at least 6 current_app_user_id() references (3 policies × 2 tables)"
    )


def test_migration_downgrade_drops_policies_and_disables_rls():
    _, source = _load_migration_module()
    assert "DROP POLICY IF EXISTS admin_document_assets" in source
    assert "DROP POLICY IF EXISTS owner_documents" in source
    assert "DISABLE ROW LEVEL SECURITY" in source


def test_migration_upgrade_is_noop_on_sqlite():
    """The upgrade() function must early-return when _is_postgresql() is False."""
    mod, _ = _load_migration_module()
    # Monkey-patch op.get_bind to simulate SQLite
    class _FakeBind:
        dialect = type("D", (), {"name": "sqlite"})()
    class _FakeOp:
        def get_bind(self):
            return _FakeBind()
        def execute(self, *a, **kw):
            raise AssertionError("op.execute must not be called on SQLite")
    import alembic
    orig_op = alembic.op
    try:
        # The migration uses `from alembic import op` — patch the module-level op
        import sys
        alembic_op_mod = sys.modules.get("alembic.op") or __import__("alembic.op", fromlist=["op"])
        for attr in ("get_bind", "execute"):
            setattr(alembic_op_mod, attr, getattr(_FakeOp(), attr))
        mod.upgrade()  # should return without calling op.execute
        mod.downgrade()
    finally:
        pass  # don't bother restoring — test process is isolated
