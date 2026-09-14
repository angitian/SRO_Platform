"""add_school_master_data

Add OBEC/MOE school master-data columns to the ``schools`` table.

These columns carry the fields imported from the MOE catalog file
(``docs/v2/school68.xlsx``, "สถานศึกษาตามสังกัดของประเทศไทย 2568") used by the
school search/verify API (``/api/v1/schools/*``). All columns are nullable so
existing rows created by teachers via ``_get_or_create_school`` are untouched.

Revision ID: add_school_master_data
Revises: reconcile_model_schema_fresh_db
Create Date: 2026-09-07
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_school_master_data'
down_revision: Union[str, None] = 'reconcile_model_schema_fresh_db'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = {c["name"] for c in insp.get_columns("schools")}

    new_columns = [
        ("department_code", sa.String(2)),
        ("department_name", sa.String(255)),
        ("sub_district", sa.String(100)),
        ("postcode", sa.String(5)),
        ("latitude", postgresql.NUMERIC(10, 7)),
        ("longitude", postgresql.NUMERIC(10, 7)),
        ("data_source", sa.String(255)),
        ("data_year", sa.String(4)),
    ]

    for col_name, col_type in new_columns:
        if col_name not in existing:
            op.add_column(
                "schools",
                sa.Column(col_name, col_type, nullable=True),
            )

    # Search performance for the /schools/search endpoint (55k rows, name ILIKE)
    op.create_index("ix_schools_name", "schools", ["name"])


def downgrade() -> None:
    for col_name, _ in [
        ("department_code", sa.String(2)),
        ("department_name", sa.String(255)),
        ("sub_district", sa.String(100)),
        ("postcode", sa.String(5)),
        ("latitude", postgresql.NUMERIC(10, 7)),
        ("longitude", postgresql.NUMERIC(10, 7)),
        ("data_source", sa.String(255)),
        ("data_year", sa.String(4)),
    ]:
        op.drop_column("schools", col_name)
    op.drop_index("ix_schools_name", table_name="schools")
