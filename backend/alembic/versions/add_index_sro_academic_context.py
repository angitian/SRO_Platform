"""add index on kru_sro_relationships.academic_context_id

Revision ID: f3b4c5d6e7f8
Revises: e2a3b4c5d6e7
Create Date: 2026-07-19 22:45:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'f3b4c5d6e7f8'
down_revision: Union[str, None] = 'e2a3b4c5d6e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        'ix_kru_sro_relationships_academic_context_id',
        'kru_sro_relationships',
        ['academic_context_id'],
    )


def downgrade() -> None:
    op.drop_index(
        'ix_kru_sro_relationships_academic_context_id',
        table_name='kru_sro_relationships',
    )
