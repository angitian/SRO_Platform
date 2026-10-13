"""Timetable tables: lesson_blocks, entries, publish_logs, substitute_logs

Revision ID: timetable_tables
Revises: rbac_v2_roles_and_teacher_fields
Create Date: 2026-10-13

M5/M6 (PLAN_V2_MVP_BUILD.md) — Timetable Phase B + v2 (feature docs/v2/features/timetable.md):
- timetable_lesson_blocks: master block definitions for the CP-SAT solver.
  `class_teachers` (JSON array) = N-teacher activity blocks (grade_group:
  ลูกเสือ/ชุมนุม/โฮมรูม) — all bound teachers lock to the same slot, workload
  1 period/week per teacher (engineering checkpoint #1).
- timetable_entries: materialized slots (Layer 1 frozen master) with unique
  constraints preventing classroom/teacher/secondary-teacher double-booking.
- timetable_publish_logs: audit trail + constraints snapshot per publish.
- substitute_logs: Substitute Workload Ledger (sro 2.01 มิติ 2).

Scope rule (AGENTS 4): all tables carry school_id + is_active where applicable.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'timetable_tables'
down_revision: Union[str, None] = 'rbac_v2_roles_and_teacher_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. timetable_lesson_blocks
    op.create_table(
        'timetable_lesson_blocks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('secondary_teacher_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('class_teachers', sa.JSON(), nullable=True),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_area', sa.String(100), nullable=False),
        sa.Column('periods_per_week', sa.Integer, nullable=False),
        sa.Column('is_double_period', sa.Boolean, server_default=sa.text('false')),
        sa.Column('fixed_day', sa.Integer, nullable=True),
        sa.Column('fixed_period', sa.Integer, nullable=True),
        sa.Column('is_homeroom', sa.Boolean, server_default=sa.text('false')),
        sa.Column('grade_group', sa.String(20), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['secondary_teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['classroom_id'], ['classrooms.id']),
    )
    op.create_index('ix_timetable_blocks_school', 'timetable_lesson_blocks', ['school_id', 'is_active'])

    # 2. timetable_entries — Layer 1 frozen master
    op.create_table(
        'timetable_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10), nullable=False),
        sa.Column('day_of_week', sa.Integer, nullable=False),
        sa.Column('period_number', sa.Integer, nullable=False),
        sa.Column('lesson_block_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('secondary_teacher_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['lesson_block_id'], ['timetable_lesson_blocks.id']),
        sa.ForeignKeyConstraint(['classroom_id'], ['classrooms.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['secondary_teacher_id'], ['teachers.id']),
        sa.UniqueConstraint('classroom_id', 'day_of_week', 'period_number', 'academic_year', 'semester',
                            name='uq_timetable_entry_classroom_slot'),
        sa.UniqueConstraint('teacher_id', 'day_of_week', 'period_number', 'academic_year', 'semester',
                            name='uq_timetable_entry_teacher_slot'),
        sa.UniqueConstraint('secondary_teacher_id', 'day_of_week', 'period_number', 'academic_year', 'semester',
                            name='uq_timetable_entry_secondary_slot'),
    )
    op.create_index('ix_timetable_entries_school_term', 'timetable_entries', ['school_id', 'academic_year', 'semester'])

    # 3. timetable_publish_logs
    op.create_table(
        'timetable_publish_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10), nullable=False),
        sa.Column('published_by', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('entries_count', sa.Integer, nullable=False),
        sa.Column('constraints_snapshot', sa.JSON(), nullable=True),
        sa.Column('result', sa.String(20), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['published_by'], ['users.id']),
    )

    # 4. substitute_logs — Substitute Workload Ledger
    op.create_table(
        'substitute_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('original_teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('substitute_teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timetable_entry_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('period', sa.Integer, nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), server_default=sa.text("'pending'"), nullable=False),
        sa.Column('approved_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('approved_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['original_teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['substitute_teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['timetable_entry_id'], ['timetable_entries.id']),
        sa.ForeignKeyConstraint(['approved_by'], ['users.id']),
    )
    op.create_index('ix_substitute_logs_school_date', 'substitute_logs', ['school_id', 'date'])


def downgrade() -> None:
    op.drop_index('ix_substitute_logs_school_date', table_name='substitute_logs')
    op.drop_table('substitute_logs')
    op.drop_table('timetable_publish_logs')
    op.drop_index('ix_timetable_entries_school_term', table_name='timetable_entries')
    op.drop_table('timetable_entries')
    op.drop_index('ix_timetable_blocks_school', table_name='timetable_lesson_blocks')
    op.drop_table('timetable_lesson_blocks')
