"""add_classrooms_v2.8

Revision ID: add_classrooms_v2_8
Revises: add_data_identity_decoupling_v2_8
Create Date: 2026-06-13 20:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_classrooms_v2_8'
down_revision: Union[str, None] = 'add_data_identity_decoupling_v2_8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create classrooms table
    op.create_table(
        'classrooms',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('grade_level', sa.Integer, nullable=False),
        sa.Column('semester', sa.String(20), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('class_size', sa.Integer, nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
    )

    # 2. Create classroom_subjects bridge table
    op.create_table(
        'classroom_subjects',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_area', sa.String(100), nullable=False),
        sa.Column('curriculum_year', sa.Integer, nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['classroom_id'], ['classrooms.id'], ondelete='CASCADE'),
    )

    # 3. Indexes for performance
    op.create_index('idx_classrooms_school', 'classrooms', ['school_id'])
    op.create_index('idx_classrooms_teacher', 'classrooms', ['teacher_id'])
    op.create_index('idx_classrooms_active', 'classrooms', ['is_active'])
    op.create_index('idx_classrooms_year_semester', 'classrooms', ['academic_year', 'semester'])
    op.create_index('idx_classroom_subjects_classroom', 'classroom_subjects', ['classroom_id'])
    op.create_index('idx_classroom_subjects_subject', 'classroom_subjects', ['subject_area'])


def downgrade() -> None:
    # Drop indexes first
    op.drop_index('idx_classroom_subjects_subject', 'classroom_subjects')
    op.drop_index('idx_classroom_subjects_classroom', 'classroom_subjects')
    op.drop_index('idx_classrooms_year_semester', 'classrooms')
    op.drop_index('idx_classrooms_active', 'classrooms')
    op.drop_index('idx_classrooms_teacher', 'classrooms')
    op.drop_index('idx_classrooms_school', 'classrooms')

    # Drop tables
    op.drop_table('classroom_subjects')
    op.drop_table('classrooms')
