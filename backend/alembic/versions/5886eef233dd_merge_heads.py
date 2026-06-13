"""merge_heads

Revision ID: 5886eef233dd
Revises: 20240422_add_postgresql_indexes, add_curriculum_standards_schema, kru_enum_to_string
Create Date: 2026-05-30 15:39:52.839957

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5886eef233dd'
down_revision: Union[str, None] = ('20240422_add_postgresql_indexes', 'add_curriculum_standards_schema', 'kru_enum_to_string')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
