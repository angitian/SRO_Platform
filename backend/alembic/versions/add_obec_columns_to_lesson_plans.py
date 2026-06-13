"""add_obec_columns_to_lesson_plans

Revision ID: add_obec_columns_to_lesson_plans
Revises: db548f4b6a68
Create Date: 2026-06-12 00:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'add_obec_columns_to_lesson_plans'
down_revision: Union[str, None] = 'db548f4b6a68'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add OBEC curriculum binding columns to lesson_plans
    op.add_column('lesson_plans', sa.Column('obec_strand_name', sa.String(200), nullable=True))
    op.add_column('lesson_plans', sa.Column('obec_standard_codes', sa.JSON, nullable=True))
    op.add_column('lesson_plans', sa.Column('obec_indicator_ids', sa.JSON, nullable=True))
    op.add_column('lesson_plans', sa.Column('obec_curriculum_year', sa.Integer, nullable=True))

    # Add indexes for common query patterns
    op.create_index('ix_lesson_plans_obec_strand_name', 'lesson_plans', ['obec_strand_name'])
    op.create_index('ix_lesson_plans_obec_curriculum_year', 'lesson_plans', ['obec_curriculum_year'])


def downgrade() -> None:
    op.drop_index('ix_lesson_plans_obec_curriculum_year', table_name='lesson_plans')
    op.drop_index('ix_lesson_plans_obec_strand_name', table_name='lesson_plans')
    op.drop_column('lesson_plans', 'obec_curriculum_year')
    op.drop_column('lesson_plans', 'obec_indicator_ids')
    op.drop_column('lesson_plans', 'obec_standard_codes')
    op.drop_column('lesson_plans', 'obec_strand_name')
