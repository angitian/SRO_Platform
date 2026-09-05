"""add_auth_audit_logs

Revision ID: add_auth_audit_logs
Revises: add_document_assets_rls
Create Date: 2026-09-01 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_auth_audit_logs'
down_revision: Union[str, None] = 'add_document_assets_rls'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'auth_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('event', sa.String(50), nullable=False),
        sa.Column('success', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
    )
    op.create_index('idx_auth_audit_user', 'auth_audit_logs', ['user_id'])
    op.create_index('idx_auth_audit_event', 'auth_audit_logs', ['event'])
    op.create_index('idx_auth_audit_created', 'auth_audit_logs', ['created_at'])
    op.create_index('idx_auth_audit_event_created', 'auth_audit_logs', ['event', 'created_at'])
    op.create_index('idx_auth_audit_user_event', 'auth_audit_logs', ['user_id', 'event'])


def downgrade() -> None:
    op.drop_index('idx_auth_audit_user_event', 'auth_audit_logs')
    op.drop_index('idx_auth_audit_event_created', 'auth_audit_logs')
    op.drop_index('idx_auth_audit_created', 'auth_audit_logs')
    op.drop_index('idx_auth_audit_event', 'auth_audit_logs')
    op.drop_index('idx_auth_audit_user', 'auth_audit_logs')
    op.drop_table('auth_audit_logs')
