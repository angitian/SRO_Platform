"""merge profile branch with core branch

Revision ID: db548f4b6a68
Revises: 5886eef233dd, add_teacher_profiles
Create Date: 2026-06-01 12:14:25.781523

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'db548f4b6a68'
down_revision: Union[str, None] = ('5886eef233dd', 'add_teacher_profiles')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
