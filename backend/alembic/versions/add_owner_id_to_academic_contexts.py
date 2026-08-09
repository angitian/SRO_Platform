"""add owner_id to academic_contexts for per-user data isolation

Revision ID: add_owner_id_to_ctx
Revises: 6c76160664c4
Create Date: 2026-07-31 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_owner_id_to_ctx'
down_revision: Union[str, None] = '6c76160664c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('academic_contexts', sa.Column('owner_id', sa.UUID(), nullable=True))
    op.create_index('ix_academic_contexts_owner_id', 'academic_contexts', ['owner_id'])
    op.create_foreign_key(
        'fk_academic_contexts_owner_id',
        'academic_contexts',
        'users',
        ['owner_id'],
        ['id'],
    )

    # Backfill owner_id from projects.owner_id via project_id join
    op.execute("""
        UPDATE academic_contexts
        SET owner_id = subq.owner_id
        FROM (
            SELECT p.owner_id, ac.id
            FROM academic_contexts ac
            JOIN projects p ON ac.project_id = p.id
            WHERE ac.owner_id IS NULL AND p.owner_id IS NOT NULL
        ) AS subq
        WHERE academic_contexts.id = subq.id
    """)


def downgrade() -> None:
    op.drop_constraint('fk_academic_contexts_owner_id', 'academic_contexts', type_='foreignkey')
    op.drop_index('ix_academic_contexts_owner_id', table_name='academic_contexts')
    op.drop_column('academic_contexts', 'owner_id')
