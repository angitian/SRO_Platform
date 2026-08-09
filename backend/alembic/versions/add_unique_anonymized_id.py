"""add unique constraint on students.anonymized_id

Revision ID: add_unique_anon_id
Revises: add_owner_id_to_ctx
Create Date: 2026-08-04 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_unique_anon_id'
down_revision: Union[str, None] = 'add_owner_id_to_ctx'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Remove duplicate rows — keep only the oldest row per anonymized_id
    #    Uses correlated subquery (works with both SQLite and PostgreSQL)
    op.execute("""
        DELETE FROM students
        WHERE anonymized_id IS NOT NULL
          AND anonymized_id <> ''
          AND created_at > (
            SELECT MIN(b.created_at)
            FROM students b
            WHERE b.anonymized_id = students.anonymized_id
          )
    """)

    # 2) Drop the existing non-unique index and replace with a UNIQUE constraint
    #    Use batch mode for SQLite compatibility (SQLite cannot ALTER TABLE ADD CONSTRAINT)
    op.drop_index('idx_students_anonymized_id', table_name='students')
    with op.batch_alter_table('students') as batch_op:
        batch_op.create_unique_constraint(
            'uq_students_anonymized_id', ['anonymized_id']
        )


def downgrade() -> None:
    with op.batch_alter_table('students') as batch_op:
        batch_op.drop_constraint('uq_students_anonymized_id', type_='unique')
    op.create_index('idx_students_anonymized_id', 'students', ['anonymized_id'])
