"""Add RLS policies for documents + document_assets (PostgreSQL only)

Enables Row Level Security on the ``documents`` and ``document_assets``
tables and creates policies mirroring the existing ``lesson_plans`` /
``student_performances`` patterns:

- Owner (teacher) sees only documents in projects they own.
- School admin sees documents in their school's projects.
- Platform admin sees all documents.

``document_assets`` inherits access via its ``document_id`` foreign key to
``documents`` (policy joins through ``documents → projects → owner_id``).

This migration is a no-op on SQLite (the dev/test database) — the
``_is_postgresql()`` guard mirrors ``enable_comprehensive_rls_policies.py``.
A static check test in ``tests/kru/unit/test_rls_migration.py`` verifies
the guard and policy names without needing a live PostgreSQL instance.

Revision ID: add_document_assets_rls
Revises: add_document_assets_consent
Create Date: 2026-08-26
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_document_assets_rls'
down_revision = 'add_document_assets_consent'
branch_labels = None
depends_on = None


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if not _is_postgresql():
        return  # RLS is PostgreSQL-only; dev SQLite skips

    # ── documents: ENABLE RLS + policies ──────────────────────────────
    op.execute("ALTER TABLE documents ENABLE ROW LEVEL SECURITY")

    op.execute("""
        CREATE POLICY owner_documents ON documents
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM projects p
                WHERE p.id = documents.project_id
                  AND p.owner_id = current_app_user_id()
                  AND p.is_deleted = false
            )
        )
    """)

    op.execute("""
        CREATE POLICY school_admin_documents ON documents
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN projects p ON p.id = documents.project_id
                JOIN teachers owner_t ON owner_t.user_id = p.owner_id
                WHERE u.id = current_app_user_id()
                  AND u.role = 'school_admin'
                  AND owner_t.school_id = t.school_id
                  AND p.is_deleted = false
            )
        )
    """)

    op.execute("""
        CREATE POLICY admin_documents ON documents
        FOR ALL
        USING (
            EXISTS (SELECT 1 FROM users WHERE id = current_app_user_id() AND role = 'admin')
        )
    """)

    # ── document_assets: ENABLE RLS + policies (inherit via document_id) ──
    op.execute("ALTER TABLE document_assets ENABLE ROW LEVEL SECURITY")

    op.execute("""
        CREATE POLICY owner_document_assets ON document_assets
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM documents d
                JOIN projects p ON p.id = d.project_id
                WHERE d.id = document_assets.document_id
                  AND p.owner_id = current_app_user_id()
                  AND p.is_deleted = false
            )
        )
    """)

    op.execute("""
        CREATE POLICY school_admin_document_assets ON document_assets
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN documents d ON d.id = document_assets.document_id
                JOIN projects p ON p.id = d.project_id
                JOIN teachers owner_t ON owner_t.user_id = p.owner_id
                WHERE u.id = current_app_user_id()
                  AND u.role = 'school_admin'
                  AND owner_t.school_id = t.school_id
                  AND p.is_deleted = false
            )
        )
    """)

    op.execute("""
        CREATE POLICY admin_document_assets ON document_assets
        FOR ALL
        USING (
            EXISTS (SELECT 1 FROM users WHERE id = current_app_user_id() AND role = 'admin')
        )
    """)


def downgrade() -> None:
    if not _is_postgresql():
        return

    # document_assets
    op.execute("DROP POLICY IF EXISTS admin_document_assets ON document_assets")
    op.execute("DROP POLICY IF EXISTS school_admin_document_assets ON document_assets")
    op.execute("DROP POLICY IF EXISTS owner_document_assets ON document_assets")
    op.execute("ALTER TABLE document_assets DISABLE ROW LEVEL SECURITY")

    # documents
    op.execute("DROP POLICY IF EXISTS admin_documents ON documents")
    op.execute("DROP POLICY IF EXISTS school_admin_documents ON documents")
    op.execute("DROP POLICY IF EXISTS owner_documents ON documents")
    op.execute("ALTER TABLE documents DISABLE ROW LEVEL SECURITY")
