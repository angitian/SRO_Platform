"""merge teacher_profile into teachers

Revision ID: merge_teacher_profile_into_teachers
Revises: db548f4b6a68
Create Date: 2026-07-24 13:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'merge_teacher_profile_into_teachers'
down_revision: Union[str, None] = 'db548f4b6a68'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add teacher_code and academic_rank to teachers if not existing
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_cols = [c['name'] for c in inspector.get_columns('teachers')]

    if 'teacher_code' not in existing_cols:
        op.add_column('teachers', sa.Column('teacher_code', sa.String(length=50), nullable=True))
        op.create_index('idx_teachers_teacher_code', 'teachers', ['teacher_code'])

    if 'academic_rank' not in existing_cols:
        op.add_column('teachers', sa.Column('academic_rank', sa.String(length=100), nullable=True))

    # 2. Migrate data from teacher_profiles to teachers if teacher_profiles exists
    tables = inspector.get_table_names()
    if 'teacher_profiles' in tables:
        # Transfer records
        op.execute("""
            UPDATE teachers
            SET teacher_code = tp.teacher_code,
                academic_rank = tp.academic_rank,
                department = COALESCE(teachers.department, tp.department)
            FROM teacher_profiles tp
            WHERE teachers.user_id = tp.user_id
        """)

        # Drop teacher_profiles table
        op.drop_table('teacher_profiles')


def downgrade() -> None:
    pass
