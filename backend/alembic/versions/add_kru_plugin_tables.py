"""add_kru_plugin_tables

Create the core KRU/app plugin tables that the migration chain never created.

On existing databases these tables were created by
``Base.metadata.create_all`` (the SQLite/fresh-DB baseline path). On a fresh
PostgreSQL volume the chain then failed at ``kru_change_enum_to_string`` with
"relation academic_contexts does not exist". This migration inserts the
missing tables (from the CURRENT model definitions) into the chain right
before that migration; the idempotent-DDL guards in ``alembic/env.py`` make
the later "add column" migrations replay cleanly on top.

Revision ID: add_kru_plugin_tables
Revises: dddf743a1279
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_kru_plugin_tables'
down_revision: Union[str, None] = 'dddf743a1279'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tables that exist in the models but are NOT created by any other migration.
# exam_batches is included even though add_exam_ingestion_v12 creates it
# LATER — assessment_items has a FK to it, so create_all needs it present now.
# The idempotent-DDL guards in alembic/env.py make the later create_table a
# harmless no-op.
MISSING_TABLES = [
    'schools',
    'teachers',
    'students',
    'academic_contexts',
    'lesson_plans',
    'learning_objectives',
    'assessment_items',
    'exam_batches',
    'student_performances',
    'kru_sro_relationships',
    'kru_metadata',
    'user_plugin_settings',
    'extraction_runs',
]


def upgrade() -> None:
    # Import order mirrors app/main.py (avoids the app.models <-> kru.models
    # circular import): importing app.models.user first registers the app
    # package, then plugins.kru.models registers the KRU tables.
    from app.models.user import User  # noqa: F401
    from app.models.base import Base
    import plugins.kru.models  # noqa: F401

    bind = op.get_bind()
    insp = sa.inspect(bind)
    # sorted_tables = dependency order (FK-safe), filtered to the missing set
    targets = [
        t
        for t in Base.metadata.sorted_tables
        if t.name in MISSING_TABLES and not insp.has_table(t.name)
    ]
    if not targets:
        return  # no-op — all tables already present
    Base.metadata.create_all(bind=bind, tables=targets)


def downgrade() -> None:
    from app.models.user import User  # noqa: F401
    from app.models.base import Base

    bind = op.get_bind()
    for name in reversed(MISSING_TABLES):
        if name in Base.metadata.tables:
            try:
                Base.metadata.tables[name].drop(bind)
            except Exception:
                pass
