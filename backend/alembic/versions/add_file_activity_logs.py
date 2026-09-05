"""add_file_activity_logs

Revision ID: add_file_activity_logs
Revises: add_auth_audit_logs
Create Date: 2026-09-01 15:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_file_activity_logs'
down_revision: Union[str, None] = 'add_auth_audit_logs'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'file_activity_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('classroom_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('filename', sa.String(500), nullable=True),
        sa.Column('row_count', sa.Integer(), nullable=True),
        sa.Column('file_size', sa.BigInteger(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
    )
    op.create_index('idx_file_activity_user', 'file_activity_logs', ['user_id'])
    op.create_index('idx_file_activity_classroom', 'file_activity_logs', ['classroom_id'])
    op.create_index('idx_file_activity_action', 'file_activity_logs', ['action'])
    op.create_index('idx_file_activity_created', 'file_activity_logs', ['created_at'])
    op.create_index('idx_file_activity_action_created', 'file_activity_logs', ['action', 'created_at'])
    op.create_index('idx_file_activity_user_action', 'file_activity_logs', ['user_id', 'action'])


def downgrade() -> None:
    op.drop_index('idx_file_activity_user_action', 'file_activity_logs')
    op.drop_index('idx_file_activity_action_created', 'file_activity_logs')
    op.drop_index('idx_file_activity_created', 'file_activity_logs')
    op.drop_index('idx_file_activity_action', 'file_activity_logs')
    op.drop_index('idx_file_activity_classroom', 'file_activity_logs')
    op.drop_index('idx_file_activity_user', 'file_activity_logs')
    op.drop_table('file_activity_logs')
