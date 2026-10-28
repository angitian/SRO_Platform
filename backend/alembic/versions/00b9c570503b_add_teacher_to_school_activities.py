"""add_teacher_to_school_activities

Revision ID: 00b9c570503b
Revises: rooms_room_type_backfill
Create Date: 2026-10-28 21:12:34.174531

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '00b9c570503b'
down_revision: Union[str, None] = 'rooms_room_type_backfill'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('school_activities', sa.Column('teacher_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        'fk_school_activities_teacher_id',
        'school_activities', 'teachers',
        ['teacher_id'], ['id'],
    )


def downgrade() -> None:
    op.drop_constraint('fk_school_activities_teacher_id', 'school_activities', type_='foreignkey')
    op.drop_column('school_activities', 'teacher_id')
