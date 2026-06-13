"""add_user_id_to_teachers

Revision ID: add_user_id_to_teachers
Revises: add_user_onboarding_fields
Create Date: 2026-05-24 14:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_user_id_to_teachers'
down_revision: Union[str, None] = 'add_user_onboarding_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'teachers',
        sa.Column('user_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('users.id', ondelete='SET NULL'),
                  nullable=True, unique=True)
    )
    op.create_index('idx_teachers_user_id', 'teachers', ['user_id'])


def downgrade() -> None:
    op.drop_index('idx_teachers_user_id', 'teachers')
    op.drop_column('teachers', 'user_id')
