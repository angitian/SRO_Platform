"""Add document_assets table + fine-tuning consent columns

Creates the ``document_assets`` table for optimized images extracted from
DOCX/PDF (Pillow-resized, WebP-compressed, stored on disk under
``uploads/images/``) and adds two columns to ``documents``:

- ``consent_for_training`` (Boolean, default False, PDPA opt-in)
- ``source_type`` (String, exam | lesson_plan)

Also adds ``lesson_plans.document_id`` so lesson plans can be linked back
to the raw source document for dataset assembly.

Revision ID: add_document_assets_consent
Revises: clear_student_plaintext_pii
Create Date: 2026-08-26
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Boolean


# revision identifiers, used by Alembic.
revision = 'add_document_assets_consent'
down_revision = 'clear_student_plaintext_pii'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. document_assets table (idempotent)
    if 'document_assets' not in inspector.get_table_names():
        op.create_table(
            'document_assets',
            sa.Column('id', UUID(as_uuid=True), primary_key=True),
            sa.Column('document_id', UUID(as_uuid=True),
                      sa.ForeignKey('documents.id', ondelete='CASCADE'),
                      nullable=False, index=True),
            sa.Column('source_type', sa.String(20), nullable=True),
            sa.Column('asset_type', sa.String(20), nullable=False, server_default='image'),
            sa.Column('file_path', sa.String(500), nullable=False),
            sa.Column('mime_type', sa.String(100), nullable=True),
            sa.Column('file_hash', sa.String(64), nullable=True, index=True),
            sa.Column('file_size', sa.BigInteger, nullable=True),
            sa.Column('original_size', sa.BigInteger, nullable=True),
            sa.Column('width', sa.Integer, nullable=True),
            sa.Column('height', sa.Integer, nullable=True),
            sa.Column('position', sa.Integer, nullable=True),
            sa.Column('context_ref', sa.String(200), nullable=True),
            sa.Column('extra_metadata', sa.JSON, nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True),
                      server_default=sa.func.now()),
        )
        op.create_index('idx_document_assets_doc', 'document_assets', ['document_id'])
        op.create_index('idx_document_assets_hash', 'document_assets', ['file_hash'])

    # 2. documents.consent_for_training + source_type (idempotent)
    doc_cols = {c['name'] for c in inspector.get_columns('documents')}
    with op.batch_alter_table('documents', schema=None) as batch_op:
        if 'consent_for_training' not in doc_cols:
            batch_op.add_column(sa.Column('consent_for_training', Boolean(),
                                          nullable=False, server_default='0'))
        if 'source_type' not in doc_cols:
            batch_op.add_column(sa.Column('source_type', sa.String(20), nullable=True))

    # 3. lesson_plans.document_id (idempotent)
    lp_cols = {c['name'] for c in inspector.get_columns('lesson_plans')}
    with op.batch_alter_table('lesson_plans', schema=None) as batch_op:
        if 'document_id' not in lp_cols:
            batch_op.add_column(sa.Column('document_id', UUID(as_uuid=True),
                                          sa.ForeignKey('documents.id', ondelete='SET NULL'),
                                          nullable=True))
    # Index (idempotent — SQLite doesn't support IF NOT EXISTS in create_index reliably)
    existing_indexes = {i['name'] for i in inspector.get_indexes('lesson_plans')}
    if 'idx_lesson_plans_document_id' not in existing_indexes:
        op.create_index('idx_lesson_plans_document_id', 'lesson_plans', ['document_id'])


def downgrade() -> None:
    op.drop_index('idx_lesson_plans_document_id', table_name='lesson_plans')
    with op.batch_alter_table('lesson_plans', schema=None) as batch_op:
        batch_op.drop_column('document_id')

    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.drop_column('source_type')
        batch_op.drop_column('consent_for_training')

    op.drop_index('idx_document_assets_hash', table_name='document_assets')
    op.drop_index('idx_document_assets_doc', table_name='document_assets')
    op.drop_table('document_assets')
