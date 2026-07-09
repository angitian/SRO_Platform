"""merge_classroom_obec_branches

Revision ID: db1486f1850e
Revises: add_classrooms_v2_8, add_obec_columns_to_lesson_plans
Create Date: 2026-07-05 12:26:49.192653

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'db1486f1850e'
down_revision: Union[str, None] = ('add_classrooms_v2_8', 'add_obec_columns_to_lesson_plans')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
