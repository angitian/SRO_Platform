"""add_rbac_school_mode

Revision ID: add_rbac_school_mode
Revises: enable_rls_policies
Create Date: 2026-05-24 14:57:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_rbac_school_mode'
down_revision: Union[str, None] = 'enable_rls_policies'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # เพิ่ม role column ใน users
    op.add_column('users', sa.Column('role', sa.String(20), nullable=False, server_default='teacher'))
    op.create_check_constraint(
        'chk_role',
        'users',
        "role IN ('admin', 'school_admin', 'teacher', 'viewer')"
    )
    
    # Update existing superusers to admin role
    op.execute("UPDATE users SET role = 'admin' WHERE is_superuser = TRUE")
    
    # สร้าง teacher_classroom_assignments table
    op.create_table(
        'teacher_classroom_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('classroom', sa.String(20), nullable=False),
        sa.Column('grade_level', sa.Integer(), nullable=False),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('semester', sa.String(10)),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('teacher_id', 'classroom', 'academic_year', 'semester')
    )
    
    # สร้าง indexes
    op.create_index('idx_teacher_classroom_teacher', 'teacher_classroom_assignments', ['teacher_id'])
    op.create_index('idx_teacher_classroom_classroom', 'teacher_classroom_assignments', ['classroom'])
    op.create_index('idx_teacher_classroom_school', 'teacher_classroom_assignments', ['teacher_id', 'classroom'])
    
    # เพิ่ม school_mode_enabled column ใน schools
    op.add_column('schools', sa.Column('school_mode_enabled', sa.Boolean(), nullable=False, server_default='false'))
    
    # สร้าง access_audit_logs table
    op.create_table(
        'access_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(20)),
        sa.Column('action', sa.String(50)),
        sa.Column('resource_type', sa.String(50)),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True)),
        sa.Column('school_id', postgresql.UUID(as_uuid=True)),
        sa.Column('classroom', sa.String(20)),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('user_agent', sa.Text()),
        sa.Column('access_granted', sa.Boolean()),
        sa.Column('denial_reason', sa.Text()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'])
    )
    
    op.create_index('idx_access_audit_user', 'access_audit_logs', ['user_id'])
    op.create_index('idx_access_audit_school', 'access_audit_logs', ['school_id'])
    op.create_index('idx_access_audit_created', 'access_audit_logs', ['created_at'])


def downgrade() -> None:
    op.drop_index('idx_access_audit_created', 'access_audit_logs')
    op.drop_index('idx_access_audit_school', 'access_audit_logs')
    op.drop_index('idx_access_audit_user', 'access_audit_logs')
    op.drop_table('access_audit_logs')
    
    op.drop_column('schools', 'school_mode_enabled')
    
    op.drop_index('idx_teacher_classroom_school', 'teacher_classroom_assignments')
    op.drop_index('idx_teacher_classroom_classroom', 'teacher_classroom_assignments')
    op.drop_index('idx_teacher_classroom_teacher', 'teacher_classroom_assignments')
    op.drop_table('teacher_classroom_assignments')
    
    op.drop_constraint('chk_role', 'users')
    op.drop_column('users', 'role')
