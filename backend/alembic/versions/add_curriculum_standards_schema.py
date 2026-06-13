"""add_curriculum_standards_schema

Revision ID: add_curriculum_standards_schema
Revises: add_curriculum_standards_table
Create Date: 2026-05-24 15:19:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_curriculum_standards_schema'
down_revision: Union[str, None] = 'add_curriculum_standards_table'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # สร้าง school_curriculum_standards junction table
    op.create_table(
        'school_curriculum_standards',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('standard_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('effective_date', sa.Date(), nullable=False, server_default=sa.text('CURRENT_DATE')),
        sa.Column('expiry_date', sa.Date()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['standard_id'], ['curriculum_standards.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('school_id', 'standard_id')
    )
    
    op.create_index('idx_school_curriculum_standards_school', 'school_curriculum_standards', ['school_id'])
    op.create_index('idx_school_curriculum_standards_standard', 'school_curriculum_standards', ['standard_id'])
    
    # เพิ่ม preferred_standards column ใน teachers
    op.add_column('teachers', sa.Column('preferred_standards', postgresql.JSON(), nullable=False, server_default='[]'))
    
    # เพิ่ม default_standards column ใน schools
    op.add_column('schools', sa.Column('default_standards', postgresql.JSON(), nullable=False, server_default='["OBEC", "MOE"]'))


def downgrade() -> None:
    op.drop_column('schools', 'default_standards')
    op.drop_column('teachers', 'preferred_standards')
    
    op.drop_index('idx_school_curriculum_standards_standard', 'school_curriculum_standards')
    op.drop_index('idx_school_curriculum_standards_school', 'school_curriculum_standards')
    op.drop_table('school_curriculum_standards')
