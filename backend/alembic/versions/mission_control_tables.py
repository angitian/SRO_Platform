"""Mission Control tables: events, daily instances, pacing, lost periods, tasks

Revision ID: mission_control_tables
Revises: timetable_tables
Create Date: 2026-10-13

M10 core (PLAN_V2_MVP_BUILD.md) — feature docs/v2/features/academic-mission-control.md §7:

- academic_calendar_events   — Layer 2 overlay (HOLIDAY/CEREMONY/EXAM_PERIOD/ACTIVITY)
- daily_schedule_instances   — rolling-horizon materialization (UNIQUE date+slot+class)
- course_pacing_trackers     — per class/subject/term pacing + 80% hours telemetry
- lost_teaching_periods      — deficit ledger (suppressed slots + make-up)
- teacher_action_tasks       — Layer 3 checklist (deadlines from GovDoc/SmartDoc or manual)

Idempotency (engineering checkpoint #2): the nightly generator only updates
instances with operational_status == 'SCHEDULED'; manual overrides
(SUBSTITUTED/CANCELLED/attendance_checked) are never overwritten.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'mission_control_tables'
down_revision: Union[str, None] = 'timetable_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'academic_calendar_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('term', sa.String(10), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('event_type', sa.String(20), nullable=False),
        sa.Column('start_date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('end_date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('start_period_num', sa.Integer, nullable=True),
        sa.Column('end_period_num', sa.Integer, nullable=True),
        sa.Column('affects_teaching', sa.Boolean, server_default=sa.text('true'), nullable=False),
        sa.Column('affected_grade_levels', sa.JSON(), nullable=True),
        sa.Column('event_metadata', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
    )
    op.create_index('ix_calendar_events_school_dates', 'academic_calendar_events', ['school_id', 'start_date', 'end_date'])

    op.create_table(
        'daily_schedule_instances',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('calendar_date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('slot_index', sa.Integer, nullable=False),
        sa.Column('class_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_id', sa.String(100), nullable=True),
        sa.Column('assigned_teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('actual_teacher_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('room_id', sa.String(100), nullable=True),
        sa.Column('operational_status', sa.String(30), server_default=sa.text("'SCHEDULED'"), nullable=False),
        sa.Column('event_disruption_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('attendance_checked', sa.Boolean, server_default=sa.text('false'), nullable=False),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['class_id'], ['classrooms.id']),
        sa.ForeignKeyConstraint(['assigned_teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['actual_teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['event_disruption_id'], ['academic_calendar_events.id']),
        sa.UniqueConstraint('calendar_date', 'slot_index', 'class_id', name='uq_daily_schedule_slot'),
    )
    op.create_index('ix_daily_schedule_date_class', 'daily_schedule_instances', ['calendar_date', 'class_id'])
    op.create_index('ix_daily_schedule_date_teacher', 'daily_schedule_instances', ['calendar_date', 'assigned_teacher_id'])

    op.create_table(
        'course_pacing_trackers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('term', sa.String(10), nullable=False),
        sa.Column('class_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_id', sa.String(100), nullable=False),
        sa.Column('mandated_total_periods', sa.Integer, server_default=sa.text('40'), nullable=False),
        sa.Column('min_attendance_threshold_pct', sa.Integer, server_default=sa.text('80'), nullable=False),
        sa.Column('total_scheduled_periods', sa.Integer, server_default=sa.text('0'), nullable=False),
        sa.Column('total_lost_periods', sa.Integer, server_default=sa.text('0'), nullable=False),
        sa.Column('total_actual_taught_periods', sa.Integer, server_default=sa.text('0'), nullable=False),
        sa.Column('total_made_up_periods', sa.Integer, server_default=sa.text('0'), nullable=False),
        sa.Column('expected_curriculum_milestone', sa.String(255), nullable=True),
        sa.Column('actual_verified_milestone', sa.String(255), nullable=True),
        sa.Column('pacing_status', sa.String(20), server_default=sa.text("'ON_TRACK'"), nullable=False),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['class_id'], ['classrooms.id']),
        sa.UniqueConstraint('class_id', 'subject_id', 'academic_year', 'term', name='uq_pacing_class_subject_term'),
    )

    op.create_table(
        'lost_teaching_periods',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tracker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('disrupted_date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('slot_index', sa.Integer, nullable=False),
        sa.Column('reason', sa.String(255), nullable=True),
        sa.Column('event_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_made_up', sa.Boolean, server_default=sa.text('false'), nullable=False),
        sa.Column('make_up_date', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('make_up_slot_index', sa.Integer, nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['tracker_id'], ['course_pacing_trackers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['event_id'], ['academic_calendar_events.id']),
    )
    op.create_index('ix_lost_periods_tracker', 'lost_teaching_periods', ['tracker_id'])

    op.create_table(
        'teacher_action_tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('task_category', sa.String(30), nullable=False),
        sa.Column('due_datetime', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('source_smartdoc_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('source_document_title', sa.String(500), nullable=True),
        sa.Column('is_completed', sa.Boolean, server_default=sa.text('false'), nullable=False),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('reminder_days_before', sa.Integer, server_default=sa.text('3'), nullable=False),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
    )
    op.create_index('ix_action_tasks_teacher_due', 'teacher_action_tasks', ['teacher_id', 'due_datetime'])


def downgrade() -> None:
    op.drop_index('ix_action_tasks_teacher_due', table_name='teacher_action_tasks')
    op.drop_table('teacher_action_tasks')
    op.drop_index('ix_lost_periods_tracker', table_name='lost_teaching_periods')
    op.drop_table('lost_teaching_periods')
    op.drop_table('course_pacing_trackers')
    op.drop_index('ix_daily_schedule_date_teacher', table_name='daily_schedule_instances')
    op.drop_index('ix_daily_schedule_date_class', table_name='daily_schedule_instances')
    op.drop_table('daily_schedule_instances')
    op.drop_index('ix_calendar_events_school_dates', table_name='academic_calendar_events')
    op.drop_table('academic_calendar_events')
