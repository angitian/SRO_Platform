"""add_universal_exam_fields

Revision ID: add_universal_exam_fields
Revises: db1486f1850e
Create Date: 2026-07-07 21:00:00.000000

Add Universal Academic & Atomic fields to assessment_items.
Make teacher_id and lesson_plan_id truly nullable (SET NULL on delete).
Create composite indexes for Open API queries.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def _is_postgresql() -> bool:
    """Return True if the current migration dialect is PostgreSQL."""
    return op.get_bind().dialect.name == "postgresql"


def _json_type():
    """Return JSONB for PostgreSQL, JSON for SQLite/other."""
    return postgresql.JSONB(astext_type=sa.Text()) if _is_postgresql() else sa.JSON()


def _uuid_type():
    """Return PostgreSQL UUID type or SQLite String(36)."""
    return postgresql.UUID(as_uuid=True) if _is_postgresql() else sa.String(36)


# revision identifiers
revision: str = 'add_universal_exam_fields'
down_revision: Union[str, None] = 'e2a3b4c5d6e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ══════════════════════════════════════════════════════════════
    # STEP 1: Make FK columns truly nullable + ON DELETE SET NULL
    # ══════════════════════════════════════════════════════════════
    if _is_postgresql():
        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items ALTER COLUMN teacher_id DROP NOT NULL;
            EXCEPTION WHEN others THEN
                RAISE NOTICE 'teacher_id already nullable or not found: %', SQLERRM;
            END;
            $$;
        """)
        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items ALTER COLUMN lesson_plan_id DROP NOT NULL;
            EXCEPTION WHEN others THEN
                RAISE NOTICE 'lesson_plan_id already nullable or not found: %', SQLERRM;
            END;
            $$;
        """)

        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items
                    DROP CONSTRAINT IF EXISTS assessment_items_teacher_id_fkey;
                ALTER TABLE assessment_items
                    ADD CONSTRAINT assessment_items_teacher_id_fkey
                    FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE SET NULL;
            EXCEPTION WHEN others THEN
                RAISE NOTICE 'FK teacher_id update skipped: %', SQLERRM;
            END;
            $$;
        """)
        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items
                    DROP CONSTRAINT IF EXISTS assessment_items_lesson_plan_id_fkey;
                ALTER TABLE assessment_items
                    ADD CONSTRAINT assessment_items_lesson_plan_id_fkey
                    FOREIGN KEY (lesson_plan_id) REFERENCES lesson_plans(id) ON DELETE SET NULL;
            EXCEPTION WHEN others THEN
                RAISE NOTICE 'FK lesson_plan_id update skipped: %', SQLERRM;
            END;
            $$;
        """)
    else:
        # SQLite: ALTER TABLE supports DROP NOT NULL but not FK constraint recreation.
        # Best-effort: just ensure columns are nullable at the SQLAlchemy level.
        op.execute("ALTER TABLE assessment_items ALTER COLUMN teacher_id DROP NOT NULL")
        op.execute("ALTER TABLE assessment_items ALTER COLUMN lesson_plan_id DROP NOT NULL")

    # ══════════════════════════════════════════════════════════════
    # STEP 2: Universal Academic Dimensions (Open API Filter Keys)
    # ══════════════════════════════════════════════════════════════
    op.add_column('assessment_items', sa.Column('subject_area_code', sa.String(10), nullable=True))
    op.add_column('assessment_items', sa.Column('subject_area_name_th', sa.String(100), nullable=True))
    op.add_column('assessment_items', sa.Column('grade_level', sa.String(5), nullable=True))
    op.add_column('assessment_items', sa.Column('obec_indicator_code', sa.String(30), nullable=True))
    op.add_column('assessment_items', sa.Column('obec_indicator_text', sa.Text, nullable=True))
    op.add_column('assessment_items', sa.Column('difficulty_label', sa.String(20), nullable=True))

    # ══════════════════════════════════════════════════════════════
    # STEP 3: Atomic Question Content
    # ══════════════════════════════════════════════════════════════
    op.add_column('assessment_items', sa.Column('question_no', sa.Integer, nullable=True))
    op.add_column('assessment_items', sa.Column('question_body', sa.Text, nullable=True))
    op.add_column('assessment_items', sa.Column('question_type_v2', sa.String(30), nullable=True))
    op.add_column('assessment_items', sa.Column('choices', _json_type(), nullable=True))
    op.add_column('assessment_items', sa.Column('correct_answer_explain', sa.Text, nullable=True))

    # ══════════════════════════════════════════════════════════════
    # STEP 4: Context Flattening Fields
    # ══════════════════════════════════════════════════════════════
    op.add_column('assessment_items', sa.Column('has_parent_context', sa.Boolean, nullable=False, server_default=sa.text('false')))
    op.add_column('assessment_items', sa.Column('parent_context_type', sa.String(20), nullable=True))
    op.add_column('assessment_items', sa.Column('parent_context_markdown', sa.Text, nullable=True))
    op.add_column('assessment_items', sa.Column('parent_image_b64', sa.Text, nullable=True))
    op.add_column('assessment_items', sa.Column('parent_image_url', sa.Text, nullable=True))

    # ══════════════════════════════════════════════════════════════
    # STEP 5: Pipeline Audit Fields
    # ══════════════════════════════════════════════════════════════
    op.add_column('assessment_items', sa.Column('parser_pipeline_version', sa.String(30), nullable=True, server_default='atomic-v1.0.0'))
    op.add_column('assessment_items', sa.Column('extraction_batch_id', _uuid_type(), nullable=True))
    op.add_column('assessment_items', sa.Column('ai_confidence_score', sa.Numeric(4, 3), nullable=True))
    op.add_column('assessment_items', sa.Column('raw_extracted_json', _json_type(), nullable=True))
    op.add_column('assessment_items', sa.Column('review_status', sa.String(20), nullable=False, server_default='pending_review'))

    # ══════════════════════════════════════════════════════════════
    # STEP 6: Composite Indexes (High-Speed Query)
    # ══════════════════════════════════════════════════════════════
    if _is_postgresql():
        # PostgreSQL: partial indexes for Open API query paths
        op.create_index(
            'idx_items_api_filter',
            'assessment_items',
            ['subject_area_code', 'grade_level', 'review_status'],
            postgresql_where=sa.text("is_active = true AND review_status = 'approved'")
        )
        op.create_index(
            'idx_items_obec',
            'assessment_items',
            ['obec_indicator_code'],
            postgresql_where=sa.text("is_active = true AND review_status = 'approved'")
        )
        op.create_index(
            'idx_items_review',
            'assessment_items',
            ['review_status', 'created_at'],
            postgresql_where=sa.text("review_status = 'pending_review'")
        )
        op.create_index(
            'idx_items_difficulty',
            'assessment_items',
            ['difficulty_label'],
            postgresql_where=sa.text("is_active = true")
        )
        op.create_index(
            'idx_items_question_type_v2',
            'assessment_items',
            ['question_type_v2'],
            postgresql_where=sa.text("is_active = true")
        )
    else:
        # SQLite/other: regular B-tree indexes (no partial index support via op.create_index)
        op.create_index('idx_items_api_filter', 'assessment_items', ['subject_area_code', 'grade_level', 'review_status'])
        op.create_index('idx_items_obec', 'assessment_items', ['obec_indicator_code'])
        op.create_index('idx_items_review', 'assessment_items', ['review_status', 'created_at'])
        op.create_index('idx_items_difficulty', 'assessment_items', ['difficulty_label'])
        op.create_index('idx_items_question_type_v2', 'assessment_items', ['question_type_v2'])

    op.create_index(
        'idx_items_extraction_batch',
        'assessment_items',
        ['extraction_batch_id']
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('idx_items_question_type_v2', 'assessment_items')
    op.drop_index('idx_items_extraction_batch', 'assessment_items')
    op.drop_index('idx_items_difficulty', 'assessment_items')
    op.drop_index('idx_items_review', 'assessment_items')
    op.drop_index('idx_items_obec', 'assessment_items')
    op.drop_index('idx_items_api_filter', 'assessment_items')

    # Drop Pipeline Audit Fields
    op.drop_column('assessment_items', 'review_status')
    op.drop_column('assessment_items', 'raw_extracted_json')
    op.drop_column('assessment_items', 'ai_confidence_score')
    op.drop_column('assessment_items', 'extraction_batch_id')
    op.drop_column('assessment_items', 'parser_pipeline_version')

    # Drop Context Flattening Fields
    op.drop_column('assessment_items', 'parent_image_url')
    op.drop_column('assessment_items', 'parent_image_b64')
    op.drop_column('assessment_items', 'parent_context_markdown')
    op.drop_column('assessment_items', 'parent_context_type')
    op.drop_column('assessment_items', 'has_parent_context')

    # Drop Atomic Question Content
    op.drop_column('assessment_items', 'correct_answer_explain')
    op.drop_column('assessment_items', 'choices')
    op.drop_column('assessment_items', 'question_type_v2')
    op.drop_column('assessment_items', 'question_body')
    op.drop_column('assessment_items', 'question_no')

    # Drop Academic Dimensions
    op.drop_column('assessment_items', 'difficulty_label')
    op.drop_column('assessment_items', 'obec_indicator_text')
    op.drop_column('assessment_items', 'obec_indicator_code')
    op.drop_column('assessment_items', 'grade_level')
    op.drop_column('assessment_items', 'subject_area_name_th')
    op.drop_column('assessment_items', 'subject_area_code')

    # Revert FK constraints (best-effort)
    if _is_postgresql():
        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items
                    DROP CONSTRAINT IF EXISTS assessment_items_teacher_id_fkey;
                ALTER TABLE assessment_items
                    ADD CONSTRAINT assessment_items_teacher_id_fkey
                    FOREIGN KEY (teacher_id) REFERENCES teachers(id);
            EXCEPTION WHEN others THEN NULL;
            END; $$;
        """)
        op.execute("""
            DO $$
            BEGIN
                ALTER TABLE assessment_items
                    DROP CONSTRAINT IF EXISTS assessment_items_lesson_plan_id_fkey;
                ALTER TABLE assessment_items
                    ADD CONSTRAINT assessment_items_lesson_plan_id_fkey
                    FOREIGN KEY (lesson_plan_id) REFERENCES lesson_plans(id);
            EXCEPTION WHEN others THEN NULL;
            END; $$;
        """)
