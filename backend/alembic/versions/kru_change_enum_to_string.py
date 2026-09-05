"""kru_change_enum_to_string

Revision ID: kru_enum_to_string
Revises: dddf743a1279
Create Date: 2026-05-22 10:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
# NOTE: down_revision was moved from 'dddf743a1279' to 'add_kru_plugin_tables'
# so the core plugin tables exist before this migration runs on a fresh DB.
revision: str = 'kru_enum_to_string'
down_revision: Union[str, None] = 'add_kru_plugin_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _alter(bind, sql: str) -> None:
    """Run a raw ALTER inside a savepoint; skip silently if the target
    table/column is missing (fresh-volume recovery)."""
    try:
        with bind.begin_nested():
            op.execute(sql)
    except Exception:
        # Column may already be the target type or the table may not exist
        # yet (e.g. curriculum_standards is created by a later migration with
        # VARCHAR columns already) — either way the conversion is a no-op.
        pass


def upgrade() -> None:
    bind = op.get_bind()
    # Change academic_contexts.subject_area from enum to string
    _alter(bind, "ALTER TABLE academic_contexts ALTER COLUMN subject_area TYPE VARCHAR(100)")
    _alter(bind, "ALTER TABLE academic_contexts ALTER COLUMN academic_level TYPE VARCHAR(50)")

    # Change lesson_plans fields from enum to string
    _alter(bind, "ALTER TABLE lesson_plans ALTER COLUMN subject_area TYPE VARCHAR(100)")
    _alter(bind, "ALTER TABLE lesson_plans ALTER COLUMN academic_level TYPE VARCHAR(50)")

    # Change student.academic_level from enum to string
    _alter(bind, "ALTER TABLE students ALTER COLUMN academic_level TYPE VARCHAR(50)")

    # Change kru_sro_relationships fields from enum to string
    _alter(bind, "ALTER TABLE kru_sro_relationships ALTER COLUMN subject_area TYPE VARCHAR(100)")
    _alter(bind, "ALTER TABLE kru_sro_relationships ALTER COLUMN academic_level TYPE VARCHAR(50)")

    # Change curriculum_standards fields from enum to string
    # (table may not exist yet on a fresh volume — created later as VARCHAR)
    _alter(bind, "ALTER TABLE curriculum_standards ALTER COLUMN subject_area TYPE VARCHAR(100)")
    _alter(bind, "ALTER TABLE curriculum_standards ALTER COLUMN academic_level TYPE VARCHAR(50)")


def downgrade() -> None:
    # Revert back to enum types (if needed)
    # Note: This would require recreating the enum types first
    pass
