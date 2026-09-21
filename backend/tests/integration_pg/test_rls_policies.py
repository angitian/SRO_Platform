# -*- coding: utf-8 -*-
"""RLS policy registration tests (layer 2).

The RLS migrations (enable_rls_policies, enable_comprehensive_rls_policies,
add_document_assets_rls) create per-table policies on PostgreSQL. SQLite has
no RLS, so the legacy suite never exercised these. These tests verify the
policies actually landed on a migrated fresh DB — the same state production
reaches after `alembic upgrade head`.
"""
from sqlalchemy import text

# Policy names asserted across the three RLS migrations.
EXPECTED_POLICIES = {
    "owner_documents": "documents",
    "school_admin_documents": "documents",
    "admin_documents": "documents",
    "owner_document_assets": "document_assets",
    "school_admin_document_assets": "document_assets",
    "admin_document_assets": "document_assets",
    "students_teacher_policy": "student_performances",
    "admin_full_access": "student_performances",
    "school_admin_full_access": "student_performances",
    "teacher_classroom_access": "student_performances",
    "teacher_school_mode_access": "student_performances",
    "viewer_read_access": "student_performances",
    "teacher_own_lessons": "lesson_plans",
    "school_admin_lessons": "lesson_plans",
    "admin_lessons": "lesson_plans",
}


async def _existing_policies(db_session) -> set:
    async with db_session.bind.connect() as conn:
        rows = await conn.execute(
            text("SELECT policyname, tablename FROM pg_policies")
        )
        return {(r[0], r[1]) for r in rows.fetchall()}


async def test_rls_policies_registered(db_session):
    existing = await _existing_policies(db_session)
    missing = {
        (name, table)
        for name, table in EXPECTED_POLICIES.items()
        if (name, table) not in existing
    }
    assert not missing, f"Missing RLS policies on fresh DB: {sorted(missing)}"


async def test_rls_enabled_on_tables(db_session):
    """RLS is enabled on the guarded tables."""
    async with db_session.bind.connect() as conn:
        rows = await conn.execute(
            text(
                "SELECT relname FROM pg_class "
                "WHERE relrowsecurity = true "
                "AND relname IN ('documents','document_assets',"
                "'student_performances','lesson_plans')"
            )
        )
        enabled = {r[0] for r in rows.fetchall()}
    expected = {"documents", "document_assets", "student_performances", "lesson_plans"}
    assert expected.issubset(enabled), f"RLS not enabled on: {expected - enabled}"
