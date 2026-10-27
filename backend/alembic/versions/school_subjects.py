"""school subject catalog + academic_contexts.subject_id link

Adds the school-scoped subject master (ทะเบียนวิชาเรียน):

* ``school_subjects`` — unique (school_id, name, subject_code) so identical
  names across grades stay distinct rows with their own OBEC codes
  (คณิตศาสตร์ ค11101 ≠ ค12101); ``grade_levels`` JSON holds the รายชั้น list.
* ``school_subject_teachers`` — the ครูประจำวิชา pool (M2M unique pair).
* ``academic_contexts.subject_id`` — nullable FK so course cards
  (/plugins/kru/courses) link to the catalog when names resolve.

Idempotent DDL (IF NOT EXISTS) — safe to re-run.

Revision ID: school_subjects
Revises: backfill_teacher_codes
Create Date: 2026-10-24

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'school_subjects'
down_revision: Union[str, None] = 'backfill_teacher_codes'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS school_subjects (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            school_id UUID NOT NULL REFERENCES schools(id),
            name VARCHAR(200) NOT NULL,
            subject_code VARCHAR(50),
            subject_area VARCHAR(100),
            grade_levels JSON,
            auto_created BOOLEAN NOT NULL DEFAULT FALSE,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ DEFAULT now(),
            updated_at TIMESTAMPTZ DEFAULT now(),
            CONSTRAINT uq_subject_school_name_code
                UNIQUE (school_id, name, subject_code)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_subject_school_active "
        "ON school_subjects (school_id, is_active)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_school_subjects_school_id "
        "ON school_subjects (school_id)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS school_subject_teachers (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            subject_id UUID NOT NULL REFERENCES school_subjects(id) ON DELETE CASCADE,
            teacher_id UUID NOT NULL REFERENCES teachers(id),
            created_at TIMESTAMPTZ DEFAULT now(),
            CONSTRAINT uq_subject_teacher_pair UNIQUE (subject_id, teacher_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_school_subject_teachers_subject_id "
        "ON school_subject_teachers (subject_id)"
    )
    op.execute(
        "ALTER TABLE academic_contexts "
        "ADD COLUMN IF NOT EXISTS subject_id UUID "
        "REFERENCES school_subjects(id) ON DELETE SET NULL"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE academic_contexts DROP COLUMN IF EXISTS subject_id")
    op.execute("DROP TABLE IF EXISTS school_subject_teachers")
    op.execute("DROP TABLE IF EXISTS school_subjects")
