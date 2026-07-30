"""add_source_type_to_assessment_items

Revision ID: add_source_type_to_assessment_items
Revises: add_exam_ingestion_v12
Create Date: 2026-07-11 00:00:00.000000

Add source_type column to assessment_items to distinguish between lesson_plan, exam, and manual sources.
Perform data migration to set source_type based on extraction_batch_id.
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


revision: str = 'add_source_type_to_assessment_items'
down_revision: Union[str, None] = 'add_exam_ingestion_v12'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ══════════════════════════════════════════════════════════════
    # STEP 1: Add source_type column to assessment_items (if not exists)
    # ══════════════════════════════════════════════════════════════
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('assessment_items')]

    if 'source_type' not in columns:
        op.add_column('assessment_items', sa.Column('source_type', sa.String(30), nullable=False, server_default='manual'))
        
        # Create index if not exist
        indexes = [idx['name'] for idx in inspector.get_indexes('assessment_items')]
        if 'idx_items_source_type' not in indexes:
            op.create_index('idx_items_source_type', 'assessment_items', ['source_type'])

    # ══════════════════════════════════════════════════════════════
    # STEP 2: Data migration - set source_type based on extraction_batch_id
    # ══════════════════════════════════════════════════════════════
    # Items with extraction_batch_id are from exam extraction
    # Items without extraction_batch_id are from lesson plan extraction
    op.execute("""
        UPDATE assessment_items
        SET source_type = 'exam'
        WHERE extraction_batch_id IS NOT NULL
    """)
    
    op.execute("""
        UPDATE assessment_items
        SET source_type = 'lesson_plan'
        WHERE extraction_batch_id IS NULL AND source_type = 'manual'
    """)


def downgrade() -> None:
    # Remove the index
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    indexes = [idx['name'] for idx in inspector.get_indexes('assessment_items')]
    
    if 'idx_items_source_type' in indexes:
        op.drop_index('idx_items_source_type', 'assessment_items')
    
    # Remove the column
    columns = [col['name'] for col in inspector.get_columns('assessment_items')]
    if 'source_type' in columns:
        op.drop_column('assessment_items', 'source_type')
