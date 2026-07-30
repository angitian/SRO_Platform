"""merge_heads_for_high_scale_indexes

Revision ID: 7a2775d36e8d
Revises: add_ai_diagnostic_json, f3b4c5d6e7f8, drop_student_plaintext_names
Create Date: 2026-07-27 14:22:56.940766

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a2775d36e8d'
down_revision: Union[str, None] = ('add_ai_diagnostic_json', 'f3b4c5d6e7f8', 'drop_student_plaintext_names')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
