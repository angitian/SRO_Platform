"""Drop plaintext student name constraints

Revision ID: drop_student_plaintext_names
Revises: merge_teacher_profile_into_teachers
Create Date: 2026-07-24

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'drop_student_plaintext_names'
down_revision = 'merge_teacher_profile_into_teachers'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Make first_name, last_name, and student_id nullable in students table (Zero-Knowledge rule)
    # On a fresh volume `students` is created from the CURRENT (zero-knowledge)
    # model, which has no plaintext columns — skip them instead of failing.
    insp = sa.inspect(op.get_bind())
    existing_cols = {c["name"] for c in insp.get_columns("students")}
    with op.batch_alter_table('students', schema=None) as batch_op:
        if 'first_name' in existing_cols:
            batch_op.alter_column('first_name', existing_type=sa.String(length=100), nullable=True)
        if 'last_name' in existing_cols:
            batch_op.alter_column('last_name', existing_type=sa.String(length=100), nullable=True)
        if 'student_id' in existing_cols:
            batch_op.alter_column('student_id', existing_type=sa.String(length=50), nullable=True)


def downgrade() -> None:
    with op.batch_alter_table('students', schema=None) as batch_op:
        batch_op.alter_column('student_id', existing_type=sa.String(length=50), nullable=False)
        batch_op.alter_column('last_name', existing_type=sa.String(length=100), nullable=False)
        batch_op.alter_column('first_name', existing_type=sa.String(length=100), nullable=False)
