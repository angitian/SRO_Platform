"""add_user_onboarding_fields

Revision ID: add_user_onboarding_fields
Revises: dddf743a1279
Create Date: 2026-05-18 20:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_user_onboarding_fields'
down_revision: Union[str, None] = 'dddf743a1279'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing columns to users table
    op.add_column('users', sa.Column('onboarding_completed', sa.Boolean(), nullable=False, server_default='false', comment='Whether user has completed onboarding'))
    op.add_column('users', sa.Column('persona', sa.String(length=50), nullable=True, comment='User persona (teacher, researcher, both, etc.)'))
    
    # Create index for onboarding_completed
    op.create_index('idx_user_onboarding_completed', 'users', ['onboarding_completed'])


def downgrade() -> None:
    # Remove the columns and index
    op.drop_index('idx_user_onboarding_completed', 'users')
    op.drop_column('users', 'persona')
    op.drop_column('users', 'onboarding_completed')
