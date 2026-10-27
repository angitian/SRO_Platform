"""Staff rooms registry columns on classrooms + school_activities table

Revision ID: staff_rooms_activities
Revises: staff_lab_coteacher_duty
Create Date: 2026-10-25

Additive-only changes (zero data loss):
- classrooms += room_type / building / floor / tags  (all nullable — timetable,
  staff, students read the same table; nothing existing is touched)
- school_activities (NEW) — กิจกรรมพิเศษ & คาบล็อก registry; `band` follows the
  GradeGroup convention used by timetable_lesson_blocks.grade_group so the
  solver can consume it in a later phase.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "staff_rooms_activities"
down_revision = "staff_lab_coteacher_duty"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── classrooms registry columns (nullable — additive) ──────────────────
    op.add_column("classrooms", sa.Column("room_type", sa.String(30), nullable=True))
    op.add_column("classrooms", sa.Column("building", sa.String(50), nullable=True))
    op.add_column("classrooms", sa.Column("floor", sa.String(20), nullable=True))
    op.add_column("classrooms", sa.Column("tags", postgresql.JSON(), nullable=True))

    # ── school_activities — กิจกรรมพิเศษ & คาบล็อก (prototype contract v2) ──
    op.create_table(
        "school_activities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("school_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("schools.id"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("band", sa.String(30), nullable=True),
        sa.Column("day", sa.Integer(), nullable=True),
        sa.Column("periods", postgresql.JSON(), nullable=True),
        sa.Column("tags", postgresql.JSON(), nullable=True),
        sa.Column("academic_year", sa.String(10), nullable=True),
        sa.Column("term", sa.String(10), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_school_activities_school", "school_activities", ["school_id", "is_active"])


def downgrade() -> None:
    op.drop_index("ix_school_activities_school", table_name="school_activities")
    op.drop_table("school_activities")
    op.drop_column("classrooms", "tags")
    op.drop_column("classrooms", "floor")
    op.drop_column("classrooms", "building")
    op.drop_column("classrooms", "room_type")
