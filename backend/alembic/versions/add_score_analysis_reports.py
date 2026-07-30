"""Add score_analysis_reports table for persistent score analysis report cards.

Revision ID: add_score_analysis_reports
Revises: (latest head)
Create Date: 2025-07-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "add_score_analysis_reports"
down_revision: Union[str, None] = "add_source_type_to_assessment_items"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    table_names = inspector.get_table_names()

    if "score_analysis_reports" not in table_names:
        op.create_table(
            "score_analysis_reports",
            sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
            sa.Column("teacher_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("teachers.id"), nullable=False),
            sa.Column("exam_batch_id", sa.dialects.postgresql.UUID(as_uuid=True), sa.ForeignKey("exam_batches.id", ondelete="SET NULL"), nullable=True),
            sa.Column("classroom_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("classroom_name", sa.String(50), nullable=True),
            sa.Column("academic_year", sa.String(10), nullable=True),
            sa.Column("title", sa.String(300), nullable=False),
            sa.Column("source_filename", sa.String(500), nullable=True),
            sa.Column("saved_count", sa.Integer, default=0),
            sa.Column("statistics_json", sa.dialects.postgresql.JSONB, nullable=True),
            sa.Column("grouping_json", sa.dialects.postgresql.JSONB, nullable=True),
            sa.Column("item_analysis_json", sa.dialects.postgresql.JSONB, nullable=True),
            sa.Column("records_json", sa.dialects.postgresql.JSONB, nullable=True),
            sa.Column("is_active", sa.Boolean, default=True),
            sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        )
        op.create_index("idx_score_reports_teacher", "score_analysis_reports", ["teacher_id"])
        op.create_index("idx_score_reports_batch", "score_analysis_reports", ["exam_batch_id"])
        op.create_index("idx_score_reports_classroom", "score_analysis_reports", ["classroom_id"])


def downgrade() -> None:
    op.drop_index("idx_score_reports_classroom", "score_analysis_reports")
    op.drop_index("idx_score_reports_batch", "score_analysis_reports")
    op.drop_index("idx_score_reports_teacher", "score_analysis_reports")
    op.drop_table("score_analysis_reports")
