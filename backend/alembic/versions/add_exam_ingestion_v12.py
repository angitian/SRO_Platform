"""add_exam_ingestion_v12

Revision ID: add_exam_ingestion_v12
Revises: add_kru_assessment_maps
Create Date: 2026-07-10 00:00:00.000000

Add Schema v1.2 columns to assessment_items (question_body_hash, choices_reference,
bloom_level, obec_indicators, associated_objects).
Create exam_batches, taxonomy_cache, and llm_usage_log tables.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def _json_type():
    return postgresql.JSONB(astext_type=sa.Text()) if _is_postgresql() else sa.JSON()


def _uuid_type():
    return postgresql.UUID(as_uuid=True) if _is_postgresql() else sa.String(36)


def _now():
    return sa.text('NOW()') if _is_postgresql() else sa.text('CURRENT_TIMESTAMP')


def _gen_uuid():
    return sa.text('gen_random_uuid()') if _is_postgresql() else sa.text("lower(hex(randomblob(16)))")


revision: str = 'add_exam_ingestion_v12'
down_revision: Union[str, None] = 'add_kru_assessment_maps'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ══════════════════════════════════════════════════════════════
    # STEP 1: Add Schema v1.2 columns to assessment_items (if not exists)
    # ══════════════════════════════════════════════════════════════
    # Use batch mode with check for SQLite compatibility
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('assessment_items')]

    if 'question_body_hash' not in columns:
        op.add_column('assessment_items', sa.Column('question_body_hash', sa.String(64), nullable=True))
    if 'choices_reference' not in columns:
        op.add_column('assessment_items', sa.Column('choices_reference', sa.String(100), nullable=True))
    if 'bloom_level' not in columns:
        op.add_column('assessment_items', sa.Column('bloom_level', sa.String(30), nullable=True))
    if 'obec_indicators' not in columns:
        op.add_column('assessment_items', sa.Column('obec_indicators', _json_type(), nullable=True))
    if 'associated_objects' not in columns:
        op.add_column('assessment_items', sa.Column('associated_objects', _json_type(), nullable=True))

    # Create indexes if not exist
    indexes = [idx['name'] for idx in inspector.get_indexes('assessment_items')]
    if 'idx_items_question_body_hash' not in indexes:
        op.create_index('idx_items_question_body_hash', 'assessment_items', ['question_body_hash'])
    if 'idx_items_bloom_level' not in indexes:
        op.create_index('idx_items_bloom_level', 'assessment_items', ['bloom_level'])

    # ══════════════════════════════════════════════════════════════
    # STEP 2: exam_batches table (if not exists)
    # ══════════════════════════════════════════════════════════════
    if 'exam_batches' not in inspector.get_table_names():
        op.create_table(
            'exam_batches',
            sa.Column('id', _uuid_type(), primary_key=True, server_default=_gen_uuid()),
            sa.Column('source_filename', sa.String(500), nullable=False),
            sa.Column('document_id', _uuid_type(), nullable=True),
            sa.Column('lesson_plan_id', _uuid_type(), nullable=True),
            sa.Column('teacher_id', _uuid_type(), nullable=True),
            sa.Column('status', sa.String(30), nullable=False, server_default='pending'),
            sa.Column('pipeline_version', sa.String(30), nullable=True, server_default='spatial-graph-v1.0.0'),
            sa.Column('layout_type', sa.String(30), nullable=True),
            sa.Column('total_items_extracted', sa.Integer, nullable=True),
            sa.Column('raw_llm_response', _json_type(), nullable=True),
            sa.Column('filtered_telemetry', _json_type(), nullable=True),
            sa.Column('error_message', sa.Text, nullable=True),
            sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=True),
            sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
            sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=_now()),
            sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=_now()),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['lesson_plan_id'], ['lesson_plans.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='SET NULL'),
        )
        op.create_index('idx_exam_batches_status', 'exam_batches', ['status'])
        op.create_index('idx_exam_batches_teacher', 'exam_batches', ['teacher_id'])
        op.create_index('idx_exam_batches_document', 'exam_batches', ['document_id'])

    # ══════════════════════════════════════════════════════════════
    # STEP 3: taxonomy_cache table (if not exists)
    # ══════════════════════════════════════════════════════════════
    if 'taxonomy_cache' not in inspector.get_table_names():
        op.create_table(
            'taxonomy_cache',
            sa.Column('id', _uuid_type(), primary_key=True, server_default=_gen_uuid()),
            sa.Column('question_body_hash', sa.String(64), nullable=False, unique=True),
            sa.Column('bloom_level', sa.String(30), nullable=True),
            sa.Column('obec_indicators', _json_type(), nullable=True),
            sa.Column('source', sa.String(30), nullable=False, server_default='LLM_ANALYSIS'),
            sa.Column('llm_model', sa.String(100), nullable=True),
            sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=_now()),
            sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=_now()),
        )
        op.create_index('idx_taxonomy_cache_hash', 'taxonomy_cache', ['question_body_hash'], unique=True)

    # ══════════════════════════════════════════════════════════════
    # STEP 4: llm_usage_log table (if not exists)
    # ══════════════════════════════════════════════════════════════
    if 'llm_usage_log' not in inspector.get_table_names():
        op.create_table(
            'llm_usage_log',
            sa.Column('id', _uuid_type(), primary_key=True, server_default=_gen_uuid()),
            sa.Column('user_id', _uuid_type(), nullable=True),
            sa.Column('exam_batch_id', _uuid_type(), nullable=True),
            sa.Column('provider', sa.String(50), nullable=False),
            sa.Column('model', sa.String(100), nullable=False),
            sa.Column('task_type', sa.String(50), nullable=False),
            sa.Column('prompt_tokens', sa.Integer, nullable=True),
            sa.Column('output_tokens', sa.Integer, nullable=True),
            sa.Column('total_tokens', sa.Integer, nullable=True),
            sa.Column('estimated_cost_usd', sa.Numeric(10, 6), nullable=True),
            sa.Column('estimated_cost_thb', sa.Numeric(10, 4), nullable=True),
            sa.Column('latency_ms', sa.Integer, nullable=True),
            sa.Column('success', sa.Boolean, nullable=False, server_default=sa.text('true')),
            sa.Column('error_message', sa.Text, nullable=True),
            sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=_now()),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['exam_batch_id'], ['exam_batches.id'], ondelete='SET NULL'),
        )
        op.create_index('idx_llm_usage_user', 'llm_usage_log', ['user_id'])
        op.create_index('idx_llm_usage_batch', 'llm_usage_log', ['exam_batch_id'])
        op.create_index('idx_llm_usage_created', 'llm_usage_log', ['created_at'])
        op.create_index('idx_llm_usage_task', 'llm_usage_log', ['task_type'])


def downgrade() -> None:
    op.drop_index('idx_llm_usage_task', 'llm_usage_log')
    op.drop_index('idx_llm_usage_created', 'llm_usage_log')
    op.drop_index('idx_llm_usage_batch', 'llm_usage_log')
    op.drop_index('idx_llm_usage_user', 'llm_usage_log')
    op.drop_table('llm_usage_log')

    op.drop_index('idx_taxonomy_cache_hash', 'taxonomy_cache')
    op.drop_table('taxonomy_cache')

    op.drop_index('idx_exam_batches_document', 'exam_batches')
    op.drop_index('idx_exam_batches_teacher', 'exam_batches')
    op.drop_index('idx_exam_batches_status', 'exam_batches')
    op.drop_table('exam_batches')

    op.drop_index('idx_items_bloom_level', 'assessment_items')
    op.drop_index('idx_items_question_body_hash', 'assessment_items')
    op.drop_column('assessment_items', 'associated_objects')
    op.drop_column('assessment_items', 'obec_indicators')
    op.drop_column('assessment_items', 'bloom_level')
    op.drop_column('assessment_items', 'choices_reference')
    op.drop_column('assessment_items', 'question_body_hash')
