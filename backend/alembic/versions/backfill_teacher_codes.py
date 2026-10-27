"""backfill teacher_code for teachers imported without one

Excel imports (timetable workbook + staff batch) created teachers by name
only — teacher_code stayed NULL, so co-teaching/คาบคู่ had no code to
reference. Every NULL/empty code gets a per-school ``T###`` (max existing
T-suffix + 1); existing codes are kept verbatim and never renumbered.

Idempotent: re-running only touches rows still missing a code.

Revision ID: backfill_teacher_codes
Revises: teacher_profile_fields
Create Date: 2026-10-23

"""
from typing import Sequence, Union
import re

from alembic import op
import sqlalchemy as sa


revision: str = 'backfill_teacher_codes'
down_revision: Union[str, None] = 'teacher_profile_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CODE_RE = re.compile(r"^T(\d+)$")


def upgrade() -> None:
    bind = op.get_bind()
    teachers = sa.table(
        "teachers",
        sa.column("id", sa.Uuid),
        sa.column("school_id", sa.Uuid),
        sa.column("teacher_code", sa.String),
        sa.column("created_at", sa.DateTime),
    )
    rows = (
        bind.execute(
            sa.select(
                teachers.c.id, teachers.c.school_id, teachers.c.teacher_code
            ).order_by(teachers.c.school_id, teachers.c.created_at, teachers.c.id)
        )
        .mappings()
        .all()
    )
    next_n: dict = {}
    for r in rows:
        code = (r["teacher_code"] or "").strip()
        m = _CODE_RE.fullmatch(code)
        if m:
            sid = str(r["school_id"])
            next_n[sid] = max(next_n.get(sid, 0), int(m.group(1)))
    for r in rows:
        if (r["teacher_code"] or "").strip():
            continue
        sid = str(r["school_id"])
        next_n[sid] = next_n.get(sid, 0) + 1
        bind.execute(
            sa.update(teachers)
            .where(teachers.c.id == r["id"])
            .values(teacher_code=f"T{next_n[sid]:03d}")
        )


def downgrade() -> None:
    # Generated codes may already be referenced elsewhere — leaving them is
    # safe; a rollback keeps the data intact.
    pass
