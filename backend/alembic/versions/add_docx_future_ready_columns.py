"""Add DOCX extraction + HITL + future-ready columns.

Revision ID: add_docx_future_ready_columns
Revises: add_term_summary_json
Create Date: 2026-08-24

Adds the columns designed in plan-92aded7d932311d8 (Decisions A1, B1, B2, C1,
C2) so the DOCX extraction pipeline, section-level HITL editing, and future
item-bank / plan-generation features have their storage ready:

- exam_batches.structured_json            (A1) deterministic exam structure
- lesson_plans.sections                   (B1) structured sections
- lesson_plans.version                    (B2) plan versioning
- lesson_plans.derived_from_plan_id       (B2) lineage to the source plan
- lesson_plans.review_status              (C1) HITL review workflow
- lesson_plans.verified_at                (C1) audit timestamp
- lesson_plans.reviewed_by                (C1) audit user id
- assessment_items.verification_report    (C2) deterministic/LLM verifier result
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "add_docx_future_ready_columns"
down_revision: Union[str, None] = "add_term_summary_json"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_if_missing(table: str, column: sa.Column) -> None:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return
    columns = [c["name"] for c in inspector.get_columns(table)]
    if column.name not in columns:
        op.add_column(table, column)


def _drop_if_exists(table: str, column_name: str) -> None:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return
    columns = [c["name"] for c in inspector.get_columns(table)]
    if column_name in columns:
        op.drop_column(table, column_name)


def upgrade() -> None:
    # A1 — deterministic structured exam JSON on exam batches
    _add_if_missing("exam_batches", sa.Column("structured_json", sa.JSON(), nullable=True))

    # B1/B2/C1 — lesson plan sections, versioning, and HITL review
    _add_if_missing("lesson_plans", sa.Column("sections", sa.JSON(), nullable=True))
    _add_if_missing(
        "lesson_plans",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    _add_if_missing(
        "lesson_plans",
        sa.Column("derived_from_plan_id", sa.UUID(as_uuid=True), nullable=True),
    )
    _add_if_missing(
        "lesson_plans",
        sa.Column("review_status", sa.String(20), nullable=False, server_default="pending_review"),
    )
    _add_if_missing("lesson_plans", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    _add_if_missing("lesson_plans", sa.Column("reviewed_by", sa.UUID(as_uuid=True), nullable=True))

    # C2 — verification report on assessment items
    _add_if_missing("assessment_items", sa.Column("verification_report", sa.JSON(), nullable=True))


def downgrade() -> None:
    _drop_if_exists("exam_batches", "structured_json")
    _drop_if_exists("lesson_plans", "sections")
    _drop_if_exists("lesson_plans", "version")
    _drop_if_exists("lesson_plans", "derived_from_plan_id")
    _drop_if_exists("lesson_plans", "review_status")
    _drop_if_exists("lesson_plans", "verified_at")
    _drop_if_exists("lesson_plans", "reviewed_by")
    _drop_if_exists("assessment_items", "verification_report")
