"""enable_rls_policies

Revision ID: enable_rls_policies
Revises: add_user_id_to_teachers
Create Date: 2026-05-24 14:52:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'enable_rls_policies'
down_revision: Union[str, None] = 'add_user_id_to_teachers'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if not _is_postgresql():
        return  # RLS is PostgreSQL-only; dev SQLite skips
    # Create function to get current user ID from session variable
    op.execute("""
        CREATE OR REPLACE FUNCTION current_app_user_id() RETURNS UUID AS $$
          SELECT NULLIF(current_setting('app.current_user_id', true), '')::UUID;
        $$ LANGUAGE SQL STABLE;
    """)
    
    # Enable RLS on student_performances table
    op.execute("""
        ALTER TABLE student_performances ENABLE ROW LEVEL SECURITY;
    """)
    
    # Create RLS policy for teachers to see their school's student performances
    op.execute("""
        CREATE POLICY students_teacher_policy ON student_performances
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1 FROM teachers t
                WHERE t.user_id = current_app_user_id()
                AND t.school_id = (
                    SELECT s.school_id FROM students s
                    WHERE s.id = student_performances.student_id
                )
            )
        );
    """)


def downgrade() -> None:
    if not _is_postgresql():
        return  # RLS is PostgreSQL-only; dev SQLite skips
    # Drop the policy
    op.execute("""
        DROP POLICY IF EXISTS students_teacher_policy ON student_performances;
    """)
    
    # Disable RLS
    op.execute("""
        ALTER TABLE student_performances DISABLE ROW LEVEL SECURITY;
    """)
    
    # Drop the function
    op.execute("""
        DROP FUNCTION IF EXISTS current_app_user_id();
    """)
