"""add_kru_assessment_maps

Revision ID: add_kru_assessment_maps
Revises: add_universal_exam_fields
Create Date: 2026-07-07 21:05:00.000000

Create the kru_assessment_maps table to track teacher usage rights
on items from the universal exam bank.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def _is_postgresql() -> bool:
    """Return True if the current migration dialect is PostgreSQL."""
    return op.get_bind().dialect.name == "postgresql"


def _uuid_type():
    """Return PostgreSQL UUID type or SQLite String(36)."""
    return postgresql.UUID(as_uuid=True) if _is_postgresql() else sa.String(36)


def _now():
    """Return dialect-appropriate current timestamp expression."""
    return sa.text('NOW()') if _is_postgresql() else sa.text('CURRENT_TIMESTAMP')


def _gen_uuid():
    """Return dialect-appropriate UUID generation expression."""
    return sa.text('gen_random_uuid()') if _is_postgresql() else sa.text("lower(hex(randomblob(16)))")


# revision identifiers
revision: str = 'add_kru_assessment_maps'
down_revision: Union[str, None] = 'add_universal_exam_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'kru_assessment_maps',
        # ── Primary Key ──────────────────────────────────────────────
        sa.Column('id',
                  _uuid_type(),
                  primary_key=True,
                  server_default=_gen_uuid()),

        # ── Teacher side ─────────────────────────────────────────────
        sa.Column('teacher_id',
                  _uuid_type(),
                  nullable=False),
        sa.Column('classroom_id',
                  _uuid_type(),
                  nullable=True),
        sa.Column('academic_context_id',
                  _uuid_type(),
                  nullable=True),

        # ── Exam item side (central repository reference) ────────────
        sa.Column('exam_item_id',
                  _uuid_type(),
                  nullable=False),

        # ── Usage context ────────────────────────────────────────────
        sa.Column('usage_type',
                  sa.String(30),
                  nullable=False,
                  server_default='online_exam'),
        sa.Column('display_order', sa.Integer, nullable=True),
        sa.Column('custom_points', sa.Numeric(5, 2), nullable=True),
        sa.Column('is_shuffled',
                  sa.Boolean,
                  nullable=False,
                  server_default=sa.text('false')),

        # ── Lifecycle ────────────────────────────────────────────────
        sa.Column('assigned_at',
                  sa.TIMESTAMP(timezone=True),
                  server_default=_now()),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('is_active',
                  sa.Boolean,
                  nullable=False,
                  server_default=sa.text('true')),
        sa.Column('created_at',
                  sa.TIMESTAMP(timezone=True),
                  server_default=_now()),
        sa.Column('updated_at',
                  sa.TIMESTAMP(timezone=True),
                  server_default=_now()),

        # ── Foreign Keys ────────────────────────────────────────────
        sa.ForeignKeyConstraint(
            ['teacher_id'], ['teachers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(
            ['classroom_id'], ['classrooms.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(
            ['academic_context_id'], ['academic_contexts.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(
            ['exam_item_id'], ['assessment_items.id'], ondelete='CASCADE'),

        # ── Unique Constraint ──────────────────────────────────────
        sa.UniqueConstraint(
            'teacher_id', 'exam_item_id', 'usage_type',
            name='uq_kru_map_teacher_item_usage'
        ),
    )

    # ── Indexes ────────────────────────────────────────────────────
    op.create_index(
        'idx_kru_maps_teacher',
        'kru_assessment_maps',
        ['teacher_id', 'is_active']
    )
    op.create_index(
        'idx_kru_maps_classroom',
        'kru_assessment_maps',
        ['classroom_id', 'usage_type']
    )
    op.create_index(
        'idx_kru_maps_item',
        'kru_assessment_maps',
        ['exam_item_id']
    )
    if _is_postgresql():
        op.create_index(
            'idx_kru_maps_teacher_active',
            'kru_assessment_maps',
            ['teacher_id'],
            postgresql_where=sa.text('is_active = true')
        )
    else:
        op.create_index(
            'idx_kru_maps_teacher_active',
            'kru_assessment_maps',
            ['teacher_id']
        )


def downgrade() -> None:
    op.drop_index('idx_kru_maps_teacher_active', 'kru_assessment_maps')
    op.drop_index('idx_kru_maps_item', 'kru_assessment_maps')
    op.drop_index('idx_kru_maps_classroom', 'kru_assessment_maps')
    op.drop_index('idx_kru_maps_teacher', 'kru_assessment_maps')
    op.drop_table('kru_assessment_maps')
