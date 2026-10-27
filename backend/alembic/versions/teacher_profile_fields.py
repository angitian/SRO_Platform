"""Teacher profile fields: title, academic_roles, status

Revision ID: teacher_profile_fields
Revises: timetable_entry_supervision
Create Date: 2026-10-21

Two-tier staff refactor (Step 1 — TeacherProfileModal):
- teachers.title: คำนำหน้า (นาย | นาง | นางสาว | อื่นๆ) — free String(20) so
  schools may type custom titles (พระครู..., ดร., ...)
- teachers.academic_roles: JSON list of extra duties
  (หัวหน้ากลุ่มสาระ / เจ้าหน้าที่พัสดุ / วิชาการ / ...)
- teachers.status: สถานะปฏิบัติงาน — active (ปกติ) | on_leave (ลาศึกษาต่อ) |
  seconded (ช่วยราชการ); default "active" keeps existing rows valid.

Position (วิทยฐานะ: ครูผู้ช่วย/คศ.1-3) reuses the existing
teachers.academic_rank column — no new column needed.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'teacher_profile_fields'
down_revision: Union[str, None] = 'timetable_entry_supervision'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("teachers", sa.Column("title", sa.String(20), nullable=True))
    op.add_column("teachers", sa.Column("academic_roles", sa.JSON(), nullable=True))
    op.add_column(
        "teachers",
        sa.Column("status", sa.String(20), nullable=True, server_default="active"),
    )


def downgrade() -> None:
    op.drop_column("teachers", "status")
    op.drop_column("teachers", "academic_roles")
    op.drop_column("teachers", "title")
