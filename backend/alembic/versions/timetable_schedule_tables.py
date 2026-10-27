"""Timetable schedules — multiple named timetables per term with configurable
periods-per-day and optional solver constraints (SRO_Timetable ScheduleTemplate).

Adds three tables:

* ``timetable_schedules``          — one row = one named timetable ("ตารางหลัก
  2568/1 ร่าง A") scoped to (school, academic_year, semester). Carries the
  schedule shape (days_per_week, periods_per_day, lunch/assembly/PE-hot slots)
  and the OPTIONAL solver constraints (max_consecutive / heavy-morning) that
  can be toggled off/soft/hard per schedule.
* ``timetable_schedule_periods``   — per-schedule period definitions
  (period_num → start/end time + type class/break/lunch/assembly).
* ``timetable_schedule_classrooms``— classroom snapshot per schedule so a
  schedule can reuse central classrooms or add term-specific extras.

Existing data is untouched — timetables created before this migration keep
working through the legacy (school, year, semester) path.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "timetable_schedule_tables"
down_revision = "timetable_share_links"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── timetable_schedules ──────────────────────────────────────────────
    op.create_table(
        "timetable_schedules",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("school_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("schools.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("academic_year", sa.String(10), nullable=False),
        sa.Column("semester", sa.String(10), nullable=False),
        # ── schedule shape ──
        sa.Column("days_per_week", sa.Integer, nullable=False, server_default="5"),
        sa.Column("periods_per_day", sa.Integer, nullable=False, server_default="8"),
        sa.Column("lunch_periods", sa.JSON, nullable=True),       # e.g. [5]
        sa.Column("assembly_slots", sa.JSON, nullable=True),      # e.g. [{"day":1,"period":1}]
        sa.Column("pe_hot_periods", sa.JSON, nullable=True),      # e.g. [4,5,6]
        # ── optional solver constraints (off | soft | hard) ──
        sa.Column("max_consecutive_mode", sa.String(10), nullable=False, server_default="soft"),
        sa.Column("max_consecutive_limit", sa.Integer, nullable=False, server_default="4"),
        sa.Column("heavy_morning_mode", sa.String(10), nullable=False, server_default="soft"),
        # ── provenance ──
        sa.Column("source", sa.String(20), nullable=False, server_default="manual"),
        sa.Column("source_schedule_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("timetable_schedules.id"), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_timetable_schedules_term",
        "timetable_schedules",
        ["school_id", "academic_year", "semester"],
    )

    # ── timetable_schedule_periods ───────────────────────────────────────
    op.create_table(
        "timetable_schedule_periods",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "schedule_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("timetable_schedules.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("period_num", sa.Integer, nullable=False),
        sa.Column("start_time", sa.String(5), nullable=True),  # "08:30"
        sa.Column("end_time", sa.String(5), nullable=True),    # "09:20"
        sa.Column("period_type", sa.String(20), nullable=False, server_default="class"),
        sa.Column("label", sa.String(100), nullable=True),
        sa.UniqueConstraint("schedule_id", "period_num", name="uq_schedule_period_num"),
    )
    op.create_index(
        "ix_schedule_periods_schedule",
        "timetable_schedule_periods",
        ["schedule_id"],
    )

    # ── timetable_schedule_classrooms ────────────────────────────────────
    op.create_table(
        "timetable_schedule_classrooms",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "schedule_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("timetable_schedules.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("classroom_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("classrooms.id"), nullable=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("grade_level", sa.Integer, nullable=True),
        sa.Column("is_extra", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("schedule_id", "classroom_id", name="uq_schedule_classroom"),
    )
    op.create_index(
        "ix_schedule_classrooms_schedule",
        "timetable_schedule_classrooms",
        ["schedule_id"],
    )

    # ── link blocks & entries to a schedule (nullable = legacy term scope) ──
    # SQLite cannot ADD COLUMN a plain FK — use batch mode which recreates the
    # table with the constraint embedded.
    with op.batch_alter_table("timetable_lesson_blocks") as batch_op:
        batch_op.add_column(sa.Column("schedule_id", postgresql.UUID(as_uuid=True), nullable=True))
        batch_op.create_foreign_key(
            "fk_lesson_blocks_schedule", "timetable_schedules", ["schedule_id"], ["id"]
        )
        batch_op.create_index("ix_lesson_blocks_schedule", ["schedule_id"])

    with op.batch_alter_table("timetable_entries") as batch_op:
        batch_op.add_column(sa.Column("schedule_id", postgresql.UUID(as_uuid=True), nullable=True))
        batch_op.create_foreign_key(
            "fk_timetable_entries_schedule", "timetable_schedules", ["schedule_id"], ["id"]
        )
        batch_op.create_index("ix_timetable_entries_schedule", ["schedule_id"])
        # Multiple timetables per term → slot uniqueness must include
        # schedule_id. NULL schedule_id (legacy rows) stays distinct, which is
        # fine: legacy rows were unique under the old constraint already.
        batch_op.drop_constraint("uq_timetable_entry_classroom_slot", type_="unique")
        batch_op.drop_constraint("uq_timetable_entry_teacher_slot", type_="unique")
        batch_op.drop_constraint("uq_timetable_entry_secondary_slot", type_="unique")
        batch_op.create_unique_constraint(
            "uq_timetable_entry_classroom_slot",
            ["classroom_id", "day_of_week", "period_number", "academic_year", "semester", "schedule_id"],
        )
        batch_op.create_unique_constraint(
            "uq_timetable_entry_teacher_slot",
            ["teacher_id", "day_of_week", "period_number", "academic_year", "semester", "schedule_id"],
        )
        batch_op.create_unique_constraint(
            "uq_timetable_entry_secondary_slot",
            ["secondary_teacher_id", "day_of_week", "period_number", "academic_year", "semester", "schedule_id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("timetable_entries") as batch_op:
        batch_op.drop_constraint("uq_timetable_entry_classroom_slot", type_="unique")
        batch_op.drop_constraint("uq_timetable_entry_teacher_slot", type_="unique")
        batch_op.drop_constraint("uq_timetable_entry_secondary_slot", type_="unique")
        batch_op.create_unique_constraint(
            "uq_timetable_entry_classroom_slot",
            ["classroom_id", "day_of_week", "period_number", "academic_year", "semester"],
        )
        batch_op.create_unique_constraint(
            "uq_timetable_entry_teacher_slot",
            ["teacher_id", "day_of_week", "period_number", "academic_year", "semester"],
        )
        batch_op.create_unique_constraint(
            "uq_timetable_entry_secondary_slot",
            ["secondary_teacher_id", "day_of_week", "period_number", "academic_year", "semester"],
        )
        batch_op.drop_index("ix_timetable_entries_schedule")
        batch_op.drop_column("schedule_id")
    with op.batch_alter_table("timetable_lesson_blocks") as batch_op:
        batch_op.drop_index("ix_lesson_blocks_schedule")
        batch_op.drop_column("schedule_id")
    op.drop_index("ix_schedule_classrooms_schedule", table_name="timetable_schedule_classrooms")
    op.drop_table("timetable_schedule_classrooms")
    op.drop_index("ix_schedule_periods_schedule", table_name="timetable_schedule_periods")
    op.drop_table("timetable_schedule_periods")
    op.drop_index("ix_timetable_schedules_term", table_name="timetable_schedules")
    op.drop_table("timetable_schedules")
