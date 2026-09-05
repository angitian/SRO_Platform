"""add_high_scale_performance_indexes_v2

Revision ID: 6c76160664c4
Revises: 7a2775d36e8d
Create Date: 2026-07-27 14:22:59.998218

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6c76160664c4'
down_revision: Union[str, None] = '7a2775d36e8d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add High-Scale Performance Indexes with PostgreSQL/SQLite Dialect Guard Check."""
    bind = op.get_bind()
    is_postgres = (bind.dialect.name == 'postgresql')

    # Helper for safe index creation.
    #
    # IMPORTANT (production bug fix): on PostgreSQL a failed DDL statement
    # aborts the ENTIRE transaction — swallowing the exception with `pass`
    # left the transaction poisoned and the subsequent `UPDATE alembic_version`
    # failed with `InFailedSQLTransactionError`, crash-looping the backend.
    # Each index is now created inside its own savepoint so a failure rolls
    # back only that statement.
    def safe_create_index(index_name, table_name, columns, **kwargs):
        try:
            with bind.begin_nested():
                op.create_index(index_name, table_name, columns, **kwargs)
        except Exception:
            # Index might already exist or column missing in test env
            pass

    # 1. Composite B-Tree Indexes for High-Volume Queries
    safe_create_index(
        'idx_student_perf_analytics_composite',
        'student_performances',
        ['academic_year', 'subject_code', 'grade_level', 'classroom_token']
    )

    safe_create_index(
        'idx_assessment_items_teacher_scope',
        'assessment_items',
        ['teacher_id', 'review_status', 'is_active']
    )

    safe_create_index(
        'idx_assessment_items_taxonomy_search',
        'assessment_items',
        ['subject_area_code', 'grade_level', 'bloom_level']
    )

    safe_create_index(
        'idx_classrooms_school_teacher_context',
        'classrooms',
        ['school_id', 'teacher_id', 'academic_year', 'semester']
    )

    # 2. Partial Indexes for Soft Delete & Active Scope Filtering
    if is_postgres:
        safe_create_index(
            'idx_student_perf_active',
            'student_performances',
            ['student_id', 'is_active'],
            postgresql_where=sa.text("is_active = true")
        )
        safe_create_index(
            'idx_assessment_items_active',
            'assessment_items',
            ['teacher_id', 'is_active'],
            postgresql_where=sa.text("is_active = true")
        )
        safe_create_index(
            'idx_lesson_plans_active',
            'lesson_plans',
            ['teacher_id', 'is_active'],
            postgresql_where=sa.text("is_active = true")
        )
    else:
        # SQLite partial index syntax
        safe_create_index(
            'idx_student_perf_active',
            'student_performances',
            ['student_id', 'is_active'],
            sqlite_where=sa.text("is_active = 1")
        )
        safe_create_index(
            'idx_assessment_items_active',
            'assessment_items',
            ['teacher_id', 'is_active'],
            sqlite_where=sa.text("is_active = 1")
        )
        safe_create_index(
            'idx_lesson_plans_active',
            'lesson_plans',
            ['teacher_id', 'is_active'],
            sqlite_where=sa.text("is_active = 1")
        )

    # 3. Foreign Key B-Tree Indexes
    safe_create_index('idx_students_school_id', 'students', ['school_id'])
    safe_create_index('idx_students_teacher_id', 'students', ['teacher_id'])
    safe_create_index('idx_lesson_plans_school_id', 'lesson_plans', ['school_id'])
    safe_create_index('idx_lesson_plans_academic_context_id', 'lesson_plans', ['academic_context_id'])
    safe_create_index('idx_score_analysis_reports_teacher_id', 'score_analysis_reports', ['teacher_id'])
    safe_create_index('idx_score_analysis_reports_academic_context_id', 'score_analysis_reports', ['academic_context_id'])

    # 4. PostgreSQL GIN Indexes for JSONB Columns (Dialect Guarded)
    if is_postgres:
        # lesson_plans.obec_indicator_ids is `json` (not jsonb) — GIN has no
        # operator class for `json`, so index the cast expression instead.
        try:
            with bind.begin_nested():
                op.execute(
                    "CREATE INDEX IF NOT EXISTS idx_lesson_plans_obec_indicators_gin "
                    "ON lesson_plans USING gin ((obec_indicator_ids::jsonb));"
                )
        except Exception:
            pass

        try:
            with bind.begin_nested():
                op.execute("CREATE INDEX IF NOT EXISTS idx_assessment_items_obec_indicators_gin ON assessment_items USING gin (obec_indicators);")
        except Exception:
            pass


def downgrade() -> None:
    """Drop high-scale performance indexes."""
    bind = op.get_bind()
    is_postgres = (bind.dialect.name == 'postgresql')

    def safe_drop_index(index_name, table_name):
        try:
            op.drop_index(index_name, table_name=table_name)
        except Exception:
            pass

    if is_postgres:
        try:
            op.execute("DROP INDEX IF EXISTS idx_assessment_items_obec_indicators_gin;")
            op.execute("DROP INDEX IF EXISTS idx_lesson_plans_obec_indicators_gin;")
        except Exception:
            pass

    safe_drop_index('idx_score_analysis_reports_academic_context_id', 'score_analysis_reports')
    safe_drop_index('idx_score_analysis_reports_teacher_id', 'score_analysis_reports')
    safe_drop_index('idx_lesson_plans_academic_context_id', 'lesson_plans')
    safe_drop_index('idx_lesson_plans_school_id', 'lesson_plans')
    safe_drop_index('idx_students_teacher_id', 'students')
    safe_drop_index('idx_students_school_id', 'students')

    safe_drop_index('idx_lesson_plans_active', 'lesson_plans')
    safe_drop_index('idx_assessment_items_active', 'assessment_items')
    safe_drop_index('idx_student_perf_active', 'student_performances')

    safe_drop_index('idx_classrooms_school_teacher_context', 'classrooms')
    safe_drop_index('idx_assessment_items_taxonomy_search', 'assessment_items')
    safe_drop_index('idx_assessment_items_teacher_scope', 'assessment_items')
    safe_drop_index('idx_student_perf_analytics_composite', 'student_performances')

