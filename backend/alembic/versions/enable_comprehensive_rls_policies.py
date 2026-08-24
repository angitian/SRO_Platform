"""enable_comprehensive_rls_policies

Revision ID: enable_comprehensive_rls_policies
Revises: add_rbac_school_mode
Create Date: 2026-05-24 15:01:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'enable_comprehensive_rls_policies'
down_revision: Union[str, None] = 'add_rbac_school_mode'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _is_postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if not _is_postgresql():
        return  # RLS is PostgreSQL-only; dev SQLite skips
    # Drop existing RLS policy from Phase 0
    op.execute("DROP POLICY IF EXISTS students_teacher_policy ON student_performances")
    
    # Policy 1: Admin full access on student_performances
    op.execute("""
        CREATE POLICY admin_full_access ON student_performances
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                WHERE u.id = current_app_user_id() AND u.role = 'admin'
            )
        )
    """)
    
    # Policy 2: School Admin full access in their school
    op.execute("""
        CREATE POLICY school_admin_full_access ON student_performances
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN students s ON s.school_id = t.school_id
                WHERE u.id = current_app_user_id()
                  AND u.role = 'school_admin'
                  AND s.id = student_performances.student_id
            )
        )
    """)
    
    # Policy 3: Teacher classroom access (default mode)
    op.execute("""
        CREATE POLICY teacher_classroom_access ON student_performances
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN teacher_classroom_assignments tca ON t.id = tca.teacher_id
                JOIN students s ON s.classroom = tca.classroom
                WHERE u.id = current_app_user_id()
                  AND u.role = 'teacher'
                  AND s.id = student_performances.student_id
            )
        )
    """)
    
    # Policy 4: Teacher school mode access
    op.execute("""
        CREATE POLICY teacher_school_mode_access ON student_performances
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN schools sch ON t.school_id = sch.id
                JOIN students s ON s.school_id = sch.id
                WHERE u.id = current_app_user_id()
                  AND u.role = 'teacher'
                  AND sch.school_mode_enabled = TRUE
                  AND s.id = student_performances.student_id
            )
        )
    """)
    
    # Policy 5: Viewer read-only access
    op.execute("""
        CREATE POLICY viewer_read_access ON student_performances
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1 FROM users u
                WHERE u.id = current_app_user_id() AND u.role = 'viewer'
            )
        )
    """)
    
    # Enable RLS on lesson_plans
    op.execute("ALTER TABLE lesson_plans ENABLE ROW LEVEL SECURITY")
    
    # Policy for teacher's own lessons
    op.execute("""
        CREATE POLICY teacher_own_lessons ON lesson_plans
        FOR ALL
        USING (teacher_id = (SELECT id FROM teachers WHERE user_id = current_app_user_id()))
    """)
    
    # Policy for school admin lessons
    op.execute("""
        CREATE POLICY school_admin_lessons ON lesson_plans
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM users u
                JOIN teachers t ON u.id = t.user_id
                JOIN schools sch ON t.school_id = sch.id
                WHERE u.id = current_app_user_id()
                  AND u.role = 'school_admin'
                  AND sch.id = lesson_plans.school_id
            )
        )
    """)
    
    # Policy for admin lessons
    op.execute("""
        CREATE POLICY admin_lessons ON lesson_plans
        FOR ALL
        USING (
            EXISTS (SELECT 1 FROM users WHERE id = current_app_user_id() AND role = 'admin')
        )
    """)


def downgrade() -> None:
    if not _is_postgresql():
        return  # RLS is PostgreSQL-only; dev SQLite skips
    # Drop lesson_plans policies
    op.execute("DROP POLICY IF EXISTS admin_lessons ON lesson_plans")
    op.execute("DROP POLICY IF EXISTS school_admin_lessons ON lesson_plans")
    op.execute("DROP POLICY IF EXISTS teacher_own_lessons ON lesson_plans")
    
    # Disable RLS on lesson_plans
    op.execute("ALTER TABLE lesson_plans DISABLE ROW LEVEL SECURITY")
    
    # Drop student_performances policies
    op.execute("DROP POLICY IF EXISTS viewer_read_access ON student_performances")
    op.execute("DROP POLICY IF EXISTS teacher_school_mode_access ON student_performances")
    op.execute("DROP POLICY IF EXISTS teacher_classroom_access ON student_performances")
    op.execute("DROP POLICY IF EXISTS school_admin_full_access ON student_performances")
    op.execute("DROP POLICY IF EXISTS admin_full_access ON student_performances")
