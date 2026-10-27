"""Staff assignment tables: teacher_term_assignments + children

Revision ID: staff_assignment_tables
Revises: school_documents_table
Create Date: 2026-10-14

Staff Directory & Term Assignment module (ADR-0020 — ทะเบียนบุคลากรและภาระงานสอน):

- teacher_term_assignments: per-teacher per-term workload snapshot
  (unique uq_teacher_term on school_id/teacher_id/academic_year/term).
- teacher_homeroom_assignments: homeroom duty (ประจำชั้น) of one term snapshot.
- teacher_subject_assignments: subject teaching blocks of one term snapshot
  (unique uq_subject_term_classroom_code on term/classroom/subject_code).

Types follow codebase convention: academic_year String(10) ("2569"),
term String(10) ("1"/"2") — identical to classrooms/timetable/mission-control.
Scope rule (AGENTS 4): all tables carry school_id + is_active where applicable.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'staff_assignment_tables'
down_revision: Union[str, None] = 'school_documents_table'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. teacher_term_assignments
    op.create_table(
        'teacher_term_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('term', sa.String(10), nullable=False),
        sa.Column('department', sa.String(100), nullable=True),
        sa.Column('program_type', sa.String(50), server_default=sa.text("'regular'")),
        sa.Column('max_weekly_periods', sa.Integer, server_default=sa.text('22')),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
        sa.UniqueConstraint('school_id', 'teacher_id', 'academic_year', 'term', name='uq_teacher_term'),
    )
    op.create_index('ix_teacher_term_assignments_school_id', 'teacher_term_assignments', ['school_id'])
    op.create_index('ix_teacher_term_assignments_teacher_id', 'teacher_term_assignments', ['teacher_id'])
    op.create_index('ix_teacher_term_school_term', 'teacher_term_assignments', ['school_id', 'academic_year', 'term'])

    # 2. teacher_homeroom_assignments
    op.create_table(
        'teacher_homeroom_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('term_assignment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('is_primary', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['term_assignment_id'], ['teacher_term_assignments.id']),
        sa.ForeignKeyConstraint(['classroom_id'], ['classrooms.id']),
        sa.UniqueConstraint('term_assignment_id', 'classroom_id', name='uq_homeroom_term_classroom'),
    )
    op.create_index('ix_teacher_homeroom_assignments_term_assignment_id', 'teacher_homeroom_assignments', ['term_assignment_id'])

    # 3. teacher_subject_assignments
    op.create_table(
        'teacher_subject_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('term_assignment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_code', sa.String(50), nullable=False),
        sa.Column('subject_name', sa.String(200), nullable=False),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('periods_per_week', sa.Integer, server_default=sa.text('3')),
        sa.Column('is_double_period', sa.Boolean, server_default=sa.text('false')),
        sa.Column('secondary_teacher_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['term_assignment_id'], ['teacher_term_assignments.id']),
        sa.ForeignKeyConstraint(['classroom_id'], ['classrooms.id']),
        sa.ForeignKeyConstraint(['secondary_teacher_id'], ['teachers.id']),
        sa.UniqueConstraint('term_assignment_id', 'classroom_id', 'subject_code', name='uq_subject_term_classroom_code'),
    )
    op.create_index('ix_teacher_subject_assignments_term_assignment_id', 'teacher_subject_assignments', ['term_assignment_id'])


def downgrade() -> None:
    op.drop_index('ix_teacher_subject_assignments_term_assignment_id', table_name='teacher_subject_assignments')
    op.drop_table('teacher_subject_assignments')
    op.drop_index('ix_teacher_homeroom_assignments_term_assignment_id', table_name='teacher_homeroom_assignments')
    op.drop_table('teacher_homeroom_assignments')
    op.drop_index('ix_teacher_term_school_term', table_name='teacher_term_assignments')
    op.drop_index('ix_teacher_term_assignments_teacher_id', table_name='teacher_term_assignments')
    op.drop_index('ix_teacher_term_assignments_school_id', table_name='teacher_term_assignments')
    op.drop_table('teacher_term_assignments')
