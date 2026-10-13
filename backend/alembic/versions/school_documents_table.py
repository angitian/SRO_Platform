"""school_documents table (M4 — GovDoc basics)

Revision ID: school_documents_table
Revises: notifications_table
Create Date: 2026-10-13

Master document archive for the SmartDoc pipeline (govdoc-engine.md §6).
`template_id` stays nullable until BYOT (M2) ships document_templates.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'school_documents_table'
down_revision: Union[str, None] = 'notifications_table'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'school_documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('doc_number', sa.String(100), nullable=True),
        sa.Column('doc_date', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('signer_name', sa.String(200), nullable=True),
        sa.Column('signer_position', sa.String(200), nullable=True),
        sa.Column('status', sa.String(20), server_default=sa.text("'draft'"), nullable=False),
        sa.Column('extracted_data', sa.JSON(), nullable=True),
        sa.Column('signed_file_url', sa.String(500), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
    )
    op.create_index('ix_school_documents_school', 'school_documents', ['school_id', 'is_active'])


def downgrade() -> None:
    op.drop_index('ix_school_documents_school', table_name='school_documents')
    op.drop_table('school_documents')
