"""add_encryption_tables

Revision ID: add_encryption_tables
Revises: enable_comprehensive_rls_policies
Create Date: 2026-05-24 15:08:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_encryption_tables'
down_revision: Union[str, None] = 'enable_comprehensive_rls_policies'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # เพิ่ม columns ใน students table
    op.add_column('students', sa.Column('anonymized_id', sa.String(50), nullable=True))
    op.add_column('students', sa.Column('encrypted_name', sa.Text(), nullable=True))
    op.add_column('students', sa.Column('encrypted_student_id', sa.Text(), nullable=True))
    op.add_column('students', sa.Column('encryption_key_version', sa.Integer(), nullable=True, server_default='1'))
    op.add_column('students', sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('students', sa.Column('school_encryption_key_version', sa.Integer(), nullable=True))
    
    # สร้าง indexes
    op.create_index('idx_students_anonymized_id', 'students', ['anonymized_id'])
    op.create_index('idx_students_teacher_id', 'students', ['teacher_id'])
    
    # สร้าง teacher_encryption_keys table
    op.create_table(
        'teacher_encryption_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False),
        sa.Column('key_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('teacher_id', 'key_version')
    )
    
    op.create_index('idx_teacher_encryption_keys_teacher', 'teacher_encryption_keys', ['teacher_id'])
    op.create_index('idx_teacher_encryption_keys_active', 'teacher_encryption_keys', ['teacher_id', 'is_active'])
    
    # สร้าง school_encryption_keys table
    op.create_table(
        'school_encryption_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False),
        sa.Column('key_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        sa.UniqueConstraint('school_id', 'key_version')
    )
    
    op.create_index('idx_school_encryption_keys_school', 'school_encryption_keys', ['school_id'])
    op.create_index('idx_school_encryption_keys_active', 'school_encryption_keys', ['school_id', 'is_active'])
    
    # สร้าง key_migration_logs table
    op.create_table(
        'key_migration_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('migration_type', sa.String(20)),
        sa.Column('from_key_type', sa.String(20)),
        sa.Column('to_key_type', sa.String(20)),
        sa.Column('students_migrated', sa.Integer()),
        sa.Column('migrated_by', postgresql.UUID(as_uuid=True)),
        sa.Column('reason', sa.Text()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['migrated_by'], ['users.id'])
    )


def downgrade() -> None:
    op.drop_table('key_migration_logs')
    
    op.drop_index('idx_school_encryption_keys_active', 'school_encryption_keys')
    op.drop_index('idx_school_encryption_keys_school', 'school_encryption_keys')
    op.drop_table('school_encryption_keys')
    
    op.drop_index('idx_teacher_encryption_keys_active', 'teacher_encryption_keys')
    op.drop_index('idx_teacher_encryption_keys_teacher', 'teacher_encryption_keys')
    op.drop_table('teacher_encryption_keys')
    
    op.drop_index('idx_students_teacher_id', 'students')
    op.drop_index('idx_students_anonymized_id', 'students')
    op.drop_column('students', 'school_encryption_key_version')
    op.drop_column('students', 'teacher_id')
    op.drop_column('students', 'encryption_key_version')
    op.drop_column('students', 'encrypted_student_id')
    op.drop_column('students', 'encrypted_name')
    op.drop_column('students', 'anonymized_id')
