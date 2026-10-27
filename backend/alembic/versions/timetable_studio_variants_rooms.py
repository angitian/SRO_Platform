"""Timetable Studio — rooms/facilities + variant days (master-safe day overrides)

Revision ID: timetable_studio_variants_rooms
Revises: term_snapshot_tables
Create Date: 2026-10-15

Feature docs: SRO_Timetable/logic.md + docs/adr/<timetable-studio> (see plan)

- rooms                        — capacity-aware facilities (lab/computer_room/gym)
- timetable_lesson_blocks     + room_id / is_outdoor_pe / is_heavy_subject
  (solver constraints: room uniqueness + capacity, PE thermal rule, cognitive load)
- timetable_variant_days       — per-date override of the master timetable
  (master stays untouched; PINNED / CUT / SOLVED per block)
- timetable_variant_entries    — one block's placement (or removal) in a variant day

Follows the same conventions as mission_control_tables / staff_assignment_tables
(PostgreSQL UUID + gen_random_uuid(), idempotent DDL guards in alembic/env.py).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'timetable_studio_variants_rooms'
down_revision: Union[str, None] = 'term_snapshot_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── rooms ─────────────────────────────────────────────────────────────
    op.create_table(
        'rooms',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('capacity', sa.Integer, server_default=sa.text('40'), nullable=False),
        sa.Column('facility_type', sa.String(50), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
    )
    op.create_index('ix_rooms_school', 'rooms', ['school_id', 'is_active'])

    # ── timetable_lesson_blocks additions ─────────────────────────────────
    # batch_alter_table: SQLite cannot ALTER to add FK constraints — the
    # copy-and-move strategy is required (PostgreSQL passes through unchanged).
    with op.batch_alter_table('timetable_lesson_blocks') as batch:
        batch.add_column(sa.Column('room_id', postgresql.UUID(as_uuid=True), nullable=True))
        batch.add_column(sa.Column('is_outdoor_pe', sa.Boolean, server_default=sa.text('false'), nullable=False))
        batch.add_column(sa.Column('is_heavy_subject', sa.Boolean, server_default=sa.text('false'), nullable=False))
        batch.create_foreign_key(
            'fk_timetable_lesson_blocks_room',
            'rooms', ['room_id'], ['id'],
        )

    # ── timetable_variant_days ────────────────────────────────────────────
    op.create_table(
        'timetable_variant_days',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10), nullable=False),
        sa.Column('variant_date', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('day_of_week', sa.Integer, nullable=False),
        sa.Column('label', sa.String(255), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), server_default=sa.text("'draft'"), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('school_id', 'variant_date', name='uq_variant_day_school_date'),
    )
    op.create_index('ix_variant_days_school', 'timetable_variant_days', ['school_id', 'variant_date'])

    # ── timetable_variant_entries ─────────────────────────────────────────
    op.create_table(
        'timetable_variant_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('variant_day_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('block_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period', sa.Integer, nullable=True),
        sa.Column('mode', sa.String(20), server_default=sa.text("'solved'"), nullable=False),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['variant_day_id'], ['timetable_variant_days.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['block_id'], ['timetable_lesson_blocks.id']),
        sa.UniqueConstraint('variant_day_id', 'block_id', name='uq_variant_day_block'),
    )
    op.create_index('ix_variant_entries_day', 'timetable_variant_entries', ['variant_day_id'])


def downgrade() -> None:
    op.drop_index('ix_variant_entries_day', table_name='timetable_variant_entries')
    op.drop_table('timetable_variant_entries')
    op.drop_index('ix_variant_days_school', table_name='timetable_variant_days')
    op.drop_table('timetable_variant_days')
    with op.batch_alter_table('timetable_lesson_blocks') as batch:
        batch.drop_constraint('fk_timetable_lesson_blocks_room', type_='foreignkey')
        batch.drop_column('is_heavy_subject')
        batch.drop_column('is_outdoor_pe')
        batch.drop_column('room_id')
    op.drop_index('ix_rooms_school', table_name='rooms')
    op.drop_table('rooms')
