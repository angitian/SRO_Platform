"""RBAC v2: roles CHECK constraint + Teacher program_type

Revision ID: rbac_v2_roles_and_teacher_fields
Revises: add_unique_active_academic_contexts
Create Date: 2026-10-13

M1 (PLAN_V2_MVP_BUILD.md): RBAC v2 foundation.
- users.role: DB CHECK constraint for the 7 roles
  (admin/school_admin/teacher/viewer/mep_head/academic_head/director).
  Kept as String(20) + CHECK (not a Python Enum) for backward compatibility
  with existing rows and auth code (decision: "String + CHECK constraint").
- teachers.program_type: regular | mep | ep — MEP head scope isolation.
  (teachers.department already exists — no change needed.)

SQLite compatibility (engineering checkpoint #3): SQLite does not support
ALTER TABLE ... ADD CONSTRAINT, so the CHECK is added through
op.batch_alter_table (table-recreate). PostgreSQL applies it directly.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'rbac_v2_roles_and_teacher_fields'
down_revision: Union[str, None] = 'add_unique_active_academic_contexts'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ROLE_CHECK = (
    "role IN ('admin','school_admin','teacher','viewer',"
    "'mep_head','academic_head','director')"
)


def upgrade() -> None:
    bind = op.get_bind()
    # ── users.role CHECK constraint ──────────────────────────────────────────
    if bind.dialect.name == "postgresql":
        op.execute(sa.text(
            f"ALTER TABLE users ADD CONSTRAINT ck_users_role CHECK ({ROLE_CHECK})"
        ))
    else:
        with op.batch_alter_table("users") as batch:
            batch.create_check_constraint("ck_users_role", ROLE_CHECK)

    # ── teachers.program_type (regular/mep/ep) ───────────────────────────────
    op.add_column("teachers", sa.Column("program_type", sa.String(20), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    op.drop_column("teachers", "program_type")
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_role"))
    else:
        with op.batch_alter_table("users") as batch:
            batch.drop_constraint("ck_users_role", type_="check")
