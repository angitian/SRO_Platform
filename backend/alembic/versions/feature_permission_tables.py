"""Feature permission tables: feature_permissions + school_feature_overrides

Revision ID: feature_permission_tables
Revises: staff_assignment_tables
Create Date: 2026-10-14

Feature Permission Registry (ADR-0021 — หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ):

- feature_permissions: GLOBAL (platform) per (feature_key, role) — missing row
  = fall back to the built-in default matrix (mirror of the old hardcoded
  APP_ACCESS / require_role lists → empty registry = zero behavior change).
- school_feature_overrides: per-school override — wins over the global row /
  default. school_admin edits are scoped to their own school (ADR-0009).

Scope rule (AGENTS 4): overrides carry school_id; both tables carry
updated_by (User.id) for audit.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'feature_permission_tables'
down_revision: Union[str, None] = 'staff_assignment_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. feature_permissions (global)
    op.create_table(
        'feature_permissions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('feature_key', sa.String(100), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('allowed', sa.Boolean, nullable=False),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.UniqueConstraint('feature_key', 'role', name='uq_feature_permission_key_role'),
    )
    op.create_index('ix_feature_permissions_feature_key', 'feature_permissions', ['feature_key'])

    # 2. school_feature_overrides
    op.create_table(
        'school_feature_overrides',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('feature_key', sa.String(100), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('allowed', sa.Boolean, nullable=False),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.UniqueConstraint('school_id', 'feature_key', 'role', name='uq_school_feature_override'),
    )
    op.create_index('ix_school_feature_overrides_school_id', 'school_feature_overrides', ['school_id'])
    op.create_index('ix_school_feature_overrides_feature_key', 'school_feature_overrides', ['feature_key'])


def downgrade() -> None:
    op.drop_index('ix_school_feature_overrides_feature_key', table_name='school_feature_overrides')
    op.drop_index('ix_school_feature_overrides_school_id', table_name='school_feature_overrides')
    op.drop_table('school_feature_overrides')
    op.drop_index('ix_feature_permissions_feature_key', table_name='feature_permissions')
    op.drop_table('feature_permissions')
