"""Timetable POC parity — multi-slot fixed activities + solver rule packs

Revision ID: timetable_poc_parity
Revises: timetable_schedule_tables
Create Date: 2026-10-22

Non-destructive, backward-compatible additions (all new columns nullable or
server-defaulted; existing rows are untouched):

- timetable_lesson_blocks
    + fixed_slots JSON   — multi-period pins [{"day":5,"period":6},…] for the
      POC Fixed_Slots format (คาบ.xlsx: "6,7" / "5,6,7")
    + activity_group     — shared-activity key; expanded per-classroom blocks
      of one activity lock to identical slots and count shared supervisors once
    + lab_periods        — periods/week that must land in room_id (คาบแล็บ)

- timetable_schedules
    + optimization_mode        — fast | balanced | deep (POC solver modes)
    + workload_balance_mode    — off | soft | hard
    + subject_day_spacing_mode — off | soft | hard
    + gap_clustering_mode      — off | soft | hard (DEEP mode default)
    + am_pm_free_mode          — off | soft | hard
    + subject_time_rules JSON  — subject day/time preference rules
    + teacher_constraints JSON — POC Teacher_Constraints (unavailable slots,
      admin roles, workload bounds, no first/last period, …)

Legacy blocks keep schedule_id = NULL behaviour; fixed_day/fixed_period stay
readable alongside fixed_slots.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "timetable_poc_parity"
down_revision: Union[str, None] = "timetable_schedule_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("timetable_lesson_blocks") as batch:
        batch.add_column(sa.Column("fixed_slots", sa.JSON(), nullable=True))
        batch.add_column(sa.Column("activity_group", sa.String(50), nullable=True))
        batch.add_column(sa.Column("lab_periods", sa.Integer(), nullable=True))

    with op.batch_alter_table("timetable_schedules") as batch:
        batch.add_column(
            sa.Column("optimization_mode", sa.String(20),
                      server_default=sa.text("'balanced'"), nullable=False)
        )
        batch.add_column(
            sa.Column("workload_balance_mode", sa.String(10),
                      server_default=sa.text("'soft'"), nullable=False)
        )
        batch.add_column(
            sa.Column("subject_day_spacing_mode", sa.String(10),
                      server_default=sa.text("'soft'"), nullable=False)
        )
        batch.add_column(
            sa.Column("gap_clustering_mode", sa.String(10),
                      server_default=sa.text("'off'"), nullable=False)
        )
        batch.add_column(
            sa.Column("am_pm_free_mode", sa.String(10),
                      server_default=sa.text("'off'"), nullable=False)
        )
        batch.add_column(sa.Column("subject_time_rules", sa.JSON(), nullable=True))
        batch.add_column(sa.Column("teacher_constraints", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("timetable_schedules") as batch:
        batch.drop_column("teacher_constraints")
        batch.drop_column("subject_time_rules")
        batch.drop_column("am_pm_free_mode")
        batch.drop_column("gap_clustering_mode")
        batch.drop_column("subject_day_spacing_mode")
        batch.drop_column("workload_balance_mode")
        batch.drop_column("optimization_mode")

    with op.batch_alter_table("timetable_lesson_blocks") as batch:
        batch.drop_column("lab_periods")
        batch.drop_column("activity_group")
        batch.drop_column("fixed_slots")
