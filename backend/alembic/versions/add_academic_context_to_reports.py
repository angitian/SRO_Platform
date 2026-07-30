"""Add academic_context_id to score_analysis_reports for course-level filtering.

Revision ID: add_ctx_to_score_reports
Revises: add_score_analysis_reports
Create Date: 2025-07-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "add_ctx_to_score_reports"
down_revision: Union[str, None] = "add_score_analysis_reports"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    table_names = inspector.get_table_names()

    if "score_analysis_reports" in table_names:
        columns = [c["name"] for c in inspector.get_columns("score_analysis_reports")]
        if "academic_context_id" not in columns:
            op.add_column(
                "score_analysis_reports",
                sa.Column("academic_context_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True),
            )
            op.create_index(
                "idx_score_reports_ctx",
                "score_analysis_reports",
                ["academic_context_id"],
            )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    table_names = inspector.get_table_names()

    if "score_analysis_reports" in table_names:
        op.drop_index("idx_score_reports_ctx", "score_analysis_reports")
        op.drop_column("score_analysis_reports", "academic_context_id")
