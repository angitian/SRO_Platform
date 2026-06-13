"""add_curriculum_standards_table

Revision ID: add_curriculum_standards_table
Revises: add_encryption_tables
Create Date: 2026-05-24 15:19:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_curriculum_standards_table'
down_revision: Union[str, None] = 'add_encryption_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'curriculum_standards',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('standard_code', sa.String(50), nullable=False),
        sa.Column('standard_name', sa.String(500), nullable=False),
        sa.Column('standard_body', sa.String(50), nullable=False),
        sa.Column('subject_area', sa.String(100)),
        sa.Column('grade_level', sa.Integer()),
        sa.Column('strand', sa.String(200)),
        sa.Column('substrand', sa.String(200)),
        sa.Column('description', sa.Text()),
        sa.Column('learning_expectations', postgresql.JSON(), server_default='[]'),
        sa.Column('performance_indicators', postgresql.JSON(), server_default='[]'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.UniqueConstraint('standard_code', 'standard_body', name='uq_curriculum_standard')
    )
    op.create_index('idx_curriculum_standards_body', 'curriculum_standards', ['standard_body'])
    op.create_index('idx_curriculum_standards_subject', 'curriculum_standards', ['subject_area', 'grade_level'])


def downgrade() -> None:
    op.drop_index('idx_curriculum_standards_subject', 'curriculum_standards')
    op.drop_index('idx_curriculum_standards_body', 'curriculum_standards')
    op.drop_table('curriculum_standards')
