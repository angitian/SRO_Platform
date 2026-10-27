"""Timetable share links — public no-login viewer for a term timetable

Revision ID: timetable_share_links
Revises: timetable_studio_variants_rooms
Create Date: 2026-10-16

Feature: SRO_Timetable time_table.md §6.2/6.3 (Public Viewer + QR/PDF) —
one unguessable token per (school, year, semester). The public schedule
exposes ONLY classroom/subject/teacher/period (no student names — PDPA).

- timetable_share_links — token, academic_year, semester, label, created_by
  (is_active toggle = revoke link; soft-delete)

Follows the same conventions as timetable_studio_variants_rooms
(PostgreSQL UUID + gen_random_uuid(), idempotent DDL guards in alembic/env.py).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'timetable_share_links'
down_revision: Union[str, None] = 'timetable_studio_variants_rooms'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'timetable_share_links',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('token', sa.String(43), nullable=False, unique=True),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10), nullable=False),
        sa.Column('label', sa.String(255), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('school_id', 'academic_year', 'semester', name='uq_share_link_school_term'),
    )
    op.create_index('ix_share_links_school', 'timetable_share_links', ['school_id', 'is_active'])


def downgrade() -> None:
    op.drop_index('ix_share_links_school', table_name='timetable_share_links')
    op.drop_table('timetable_share_links')