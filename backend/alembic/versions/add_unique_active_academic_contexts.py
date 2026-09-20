"""academic_contexts unique active per owner

Revision ID: add_unique_active_academic_contexts
Revises: reconcile_model_schema_fresh_db
Create Date: 2026-09-20

Prevents the race condition where two concurrent requests auto-create the same
AcademicContext for one classroom (observed 2026-09-20: two rows for classroom
"2/1" created 0.8ms apart, causing "Multiple rows were found" 500s in
`_find_or_create_academic_context_for_classroom`).

Partial index only covers active rows, so deactivating a context and recreating
it with the same fields remains possible.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'add_unique_active_academic_contexts'
down_revision: Union[str, None] = 'reconcile_model_schema_fresh_db'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_academic_contexts_owner_active_unique
        ON academic_contexts (owner_id, name, academic_level, grade_level, semester, academic_year)
        WHERE is_active = true
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_academic_contexts_owner_active_unique")
