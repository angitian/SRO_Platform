"""add_teacher_names_to_school_activities

Revision ID: f7e8d9c0b1a2
Revises: 00b9c570503b
Create Date: 2026-10-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "f7e8d9c0b1a2"
down_revision: Union[str, None] = "00b9c570503b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("school_activities", sa.Column("teacher_names", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("school_activities", "teacher_names")
