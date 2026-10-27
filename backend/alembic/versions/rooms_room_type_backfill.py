"""Backfill classrooms.room_type null → homeroom

Revision ID: rooms_room_type_backfill
Revises: staff_rooms_activities
Create Date: 2026-11-02

Additive-only (zero data loss): the room-type lens/filter on the staff rooms
registry treats a missing room_type as "homeroom" (display already used
`room_type ?? homeroom`); this backfills the rows that were created by
batch-save before resolve_or_create_classroom set room_type, so filtering by
ประเภท ห้องเรียน works on existing data too. No room_type values are
overwritten — only NULL is filled.
"""

import sqlalchemy as sa
from alembic import op

revision = "rooms_room_type_backfill"
down_revision = "subject_tags"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE classrooms SET room_type = 'homeroom' WHERE room_type IS NULL"
    )


def downgrade() -> None:
    # Additive backfill — nothing to undo beyond re-setting NULL (not done, to
    # avoid destroying values written after this migration ran).
    pass