"""add_teacher_profiles

Revision ID: add_teacher_profiles
Revises: add_data_identity_decoupling_v2_8
Create Date: 2026-06-01 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_teacher_profiles'
down_revision: Union[str, None] = 'add_data_identity_decoupling_v2_8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop if exists (cleanup from previous failed migration attempt)
    op.execute("DROP TABLE IF EXISTS teacher_profiles CASCADE")

    # Create teacher_profiles table
    op.create_table(
        'teacher_profiles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('full_name', sa.String(100), nullable=False),
        sa.Column('teacher_code', sa.String(50), nullable=True),
        sa.Column('school_name', sa.String(200), nullable=False),
        sa.Column('school_id', sa.String(10), nullable=False),
        sa.Column('department', sa.String(100), nullable=True),
        sa.Column('academic_rank', sa.String(100), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), onupdate=sa.text('NOW()'), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
    )

    # Create indexes
    op.create_index('idx_teacher_profile_school_id', 'teacher_profiles', ['school_id'])
    op.create_index('idx_teacher_profile_user_id', 'teacher_profiles', ['user_id'])
    op.create_index('idx_teacher_profile_teacher_code', 'teacher_profiles', ['teacher_code'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_teacher_profile_teacher_code', 'teacher_profiles')
    op.drop_index('idx_teacher_profile_user_id', 'teacher_profiles')
    op.drop_index('idx_teacher_profile_school_id', 'teacher_profiles')

    # Drop table
    op.drop_table('teacher_profiles')
