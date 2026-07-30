"""Add ai_diagnostic_json column to score_analysis_reports.

Revision ID: add_ai_diagnostic_json
Revises: add_ctx_to_score_reports
Create Date: 2025-07-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "add_ai_diagnostic_json"
down_revision: Union[str, None] = "add_ctx_to_score_reports"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    table_names = inspector.get_table_names()

    if "score_analysis_reports" in table_names:
        columns = [c["name"] for c in inspector.get_columns("score_analysis_reports")]
        if "ai_diagnostic_json" not in columns:
            op.add_column(
                "score_analysis_reports",
                sa.Column("ai_diagnostic_json", sa.JSON(), nullable=True),
            )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    table_names = inspector.get_table_names()

    if "score_analysis_reports" in table_names:
        columns = [c["name"] for c in inspector.get_columns("score_analysis_reports")]
        if "ai_diagnostic_json" in columns:
            op.drop_column("score_analysis_reports", "ai_diagnostic_json")
