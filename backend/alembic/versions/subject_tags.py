"""school_subjects.tags — แท็กโครงการพิเศษ (กลุ่มขยะข้าว/โครงการพัฒนาผู้เรียน/...)

Additive only: nullable JSON list, ไม่แตะ UniqueConstraint เดิม.
ตาม staff-rooms-activities pattern — ใช้ร่วมกับทุกฟีเจอร์ที่อ่าน school_subjects.

Revision ID: subject_tags
Revises: staff_rooms_activities
"""
from alembic import op
import sqlalchemy as sa


revision = "subject_tags"
down_revision = "staff_rooms_activities"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "school_subjects",
        sa.Column("tags", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("school_subjects", "tags")
