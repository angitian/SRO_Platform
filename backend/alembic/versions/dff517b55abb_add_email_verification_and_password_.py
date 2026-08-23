"""add email verification and password reset fields to users

Revision ID: dff517b55abb
Revises: add_unique_anon_id
Create Date: 2026-08-11 20:24:13.831377

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dff517b55abb'
down_revision: Union[str, None] = 'add_unique_anon_id'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add email verification fields
    op.add_column('users', sa.Column('email_verified', sa.Boolean(),
        nullable=False, server_default='0'))
    op.add_column('users', sa.Column('email_verification_token', sa.String(255),
        nullable=True))
    op.add_column('users', sa.Column('email_verification_sent_at',
        sa.DateTime(timezone=True), nullable=True))

    # Add password reset fields
    op.add_column('users', sa.Column('password_reset_token', sa.String(255),
        nullable=True))
    op.add_column('users', sa.Column('password_reset_sent_at',
        sa.DateTime(timezone=True), nullable=True))

    # Indexes for token lookups
    op.create_index(op.f('ix_users_email_verified'), 'users', ['email_verified'], unique=False)
    op.create_index(op.f('ix_users_email_verification_token'), 'users',
        ['email_verification_token'], unique=False)
    op.create_index(op.f('ix_users_password_reset_token'), 'users',
        ['password_reset_token'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_users_password_reset_token'), table_name='users')
    op.drop_index(op.f('ix_users_email_verification_token'), table_name='users')
    op.drop_index(op.f('ix_users_email_verified'), table_name='users')
    op.drop_column('users', 'password_reset_sent_at')
    op.drop_column('users', 'password_reset_token')
    op.drop_column('users', 'email_verification_sent_at')
    op.drop_column('users', 'email_verification_token')
    op.drop_column('users', 'email_verified')
