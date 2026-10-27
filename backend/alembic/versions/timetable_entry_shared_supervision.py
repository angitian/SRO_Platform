"""timetable_entries: drop teacher-slot uniques, add block-slot unique

The teacher/secondary-teacher slot uniques encode "one teacher can only
appear in one classroom per slot" — wrong for joint band activities
(ลูกเสือ/บูรณาการ/…) where a supervisor legitimately oversees N classrooms
in the SAME slot (POC counts the workload once via per-slot busy[]).
Teacher double-booking stays enforced by solver + preflight; row-level
integrity moves to (lesson_block_id, slot) so re-publish is idempotent.

Non-destructive: drops two unique constraints, adds one new unique.
Existing rows satisfy the new key (block+slot pairs are already unique —
publish writes at most one entry per block/slot).

Revision ID: timetable_entry_supervision
Revises: timetable_poc_parity
"""
from typing import Union

from alembic import op


revision: str = "timetable_entry_supervision"
down_revision: Union[str, None] = "timetable_poc_parity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("timetable_entries") as batch_op:
        batch_op.drop_constraint("uq_timetable_entry_teacher_slot", type_="unique")
        batch_op.drop_constraint("uq_timetable_entry_secondary_slot", type_="unique")
        batch_op.create_unique_constraint(
            "uq_timetable_entry_block_slot",
            [
                "lesson_block_id",
                "day_of_week",
                "period_number",
                "academic_year",
                "semester",
                "schedule_id",
            ],
        )


def downgrade() -> None:
    with op.batch_alter_table("timetable_entries") as batch_op:
        batch_op.drop_constraint("uq_timetable_entry_block_slot", type_="unique")
        batch_op.create_unique_constraint(
            "uq_timetable_entry_teacher_slot",
            ["teacher_id", "day_of_week", "period_number", "academic_year", "semester", "schedule_id"],
        )
        batch_op.create_unique_constraint(
            "uq_timetable_entry_secondary_slot",
            ["secondary_teacher_id", "day_of_week", "period_number", "academic_year", "semester", "schedule_id"],
        )
