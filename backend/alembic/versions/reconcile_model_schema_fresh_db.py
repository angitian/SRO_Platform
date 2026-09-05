"""reconcile_model_schema_fresh_db

Reconcile fresh-volume schema drift between the legacy migration chain and
the CURRENT SQLAlchemy models.

The chain's 001-era CREATE TABLE used different column names (e.g.
``metadata``) and never added several columns the models gained later (they
were created via ``Base.metadata.create_all`` on legacy volumes, not via
migrations). On a fresh PostgreSQL volume the app then fails at runtime with
"column doc_metadata of relation documents does not exist".

This migration (idempotent, savepoint-guarded):
  1. adds every model column missing from an existing table,
  2. renames the legacy columns (metadata -> doc_metadata, etc.) when the
     model's canonical name is still absent.

Existing volumes are unaffected: their columns already match the models, so
every guard skips.

Revision ID: reconcile_model_schema_fresh_db
Revises: add_curriculum_standards_schema
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
# down_revision is the previous single head (add_file_activity_logs) — this
# migration must NOT create a new head or `alembic upgrade head` fails with
# "Multiple head revisions are present".
revision: str = 'reconcile_model_schema_fresh_db'
down_revision: Union[str, None] = 'add_file_activity_logs'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Legacy column name -> model column name (renamed in the models over time)
LEGACY_RENAMES = {
    'documents': {'metadata': 'doc_metadata'},
    'entities': {'metadata': 'entity_metadata'},
    'text_chunks': {'metadata': 'chunk_metadata'},
    'knowledge_graph': {'metadata': 'edge_metadata'},
    'sros': {'relationship': 'relationship_type'},
}


def upgrade() -> None:
    # Import order mirrors app/main.py (avoids the circular import).
    from app.models.user import User  # noqa: F401
    from app.models.base import Base
    import plugins.kru.models  # noqa: F401

    bind = op.get_bind()
    insp = sa.inspect(bind)

    for table in Base.metadata.sorted_tables:
        name = table.name
        if not insp.has_table(name):
            continue
        db_cols = {c["name"] for c in insp.get_columns(name)}

        # 1. Legacy renames (only when the canonical name is missing)
        for legacy, canonical in LEGACY_RENAMES.get(name, {}).items():
            if legacy in db_cols and canonical not in db_cols:
                try:
                    with bind.begin_nested():
                        op.alter_column(name, legacy, new_column_name=canonical)
                except Exception:
                    pass

        # 2. Add any model column missing from the table
        db_cols = {c["name"] for c in insp.get_columns(name)}
        for col in table.columns:
            if col.name not in db_cols:
                try:
                    with bind.begin_nested():
                        op.add_column(
                            name,
                            sa.Column(col.name, col.type, nullable=col.nullable),
                        )
                except Exception:
                    pass


def downgrade() -> None:
    # Reversing a schema reconciliation is intentionally a no-op — dropping
    # columns could lose data on volumes where they were created via
    # create_all. Restore from a backup if a downgrade is ever needed.
    pass
