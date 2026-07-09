"""add project_id to academic_contexts

Revision ID: e2a3b4c5d6e7
Revises: db1486f1850e
Create Date: 2026-07-05 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2a3b4c5d6e7'
down_revision: Union[str, None] = 'db1486f1850e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('academic_contexts', sa.Column('project_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        'fk_academic_contexts_project_id',
        'academic_contexts',
        'projects',
        ['project_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_academic_contexts_project_id', 'academic_contexts', type_='foreignkey')
    op.drop_column('academic_contexts', 'project_id')
