"""add_data_identity_decoupling_v2.8

Revision ID: add_data_identity_decoupling_v2_8
Revises: enable_comprehensive_rls_policies
Create Date: 2026-05-30 15:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'add_data_identity_decoupling_v2_8'
down_revision: Union[str, None] = 'enable_comprehensive_rls_policies'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. เพิ่ม Plaintext Metadata Columns ใน student_performances
    op.add_column('student_performances', sa.Column('composite_token', sa.String(50), nullable=False, server_default=''))
    op.add_column('student_performances', sa.Column('grade_level', sa.Integer, nullable=True))
    op.add_column('student_performances', sa.Column('classroom_token', sa.String(20), nullable=True))
    op.add_column('student_performances', sa.Column('academic_year', sa.String(10), nullable=True))
    op.add_column('student_performances', sa.Column('subject_code', sa.String(20), nullable=True))
    
    # สร้าง indexes สำหรับ plaintext metadata columns
    op.create_index('idx_sp_composite_token', 'student_performances', ['composite_token'])
    op.create_index('idx_sp_grade_level', 'student_performances', ['grade_level'])
    op.create_index('idx_sp_classroom_token', 'student_performances', ['classroom_token'])
    op.create_index('idx_sp_academic_year', 'student_performances', ['academic_year'])
    op.create_index('idx_sp_subject_code', 'student_performances', ['subject_code'])
    
    # 2. สร้าง teacher_consents table (PDPA Audit Trail)
    op.create_table(
        'teacher_consents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('classroom_token', sa.String(20)),
        sa.Column('academic_year', sa.String(10)),
        sa.Column('ip_address', sa.String(45)),
        sa.Column('user_agent', sa.Text()),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['teacher_id'], ['users.id']),
        sa.UniqueConstraint('teacher_id', 'action_type', 'classroom_token', 'academic_year', name='uix_teacher_consent')
    )
    
    # สร้าง indexes สำหรับ teacher_consents
    op.create_index('idx_teacher_consents_teacher', 'teacher_consents', ['teacher_id'])
    op.create_index('idx_teacher_consents_action', 'teacher_consents', ['action_type'])
    op.create_index('idx_teacher_consents_timestamp', 'teacher_consents', ['timestamp'])
    
    # 3. สร้าง ai_narrative_dataset table (ThaiLLM Bulk Export)
    op.create_table(
        'ai_narrative_dataset',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('composite_token', sa.String(50), nullable=False),
        sa.Column('narrative_text', sa.Text, nullable=False),
        sa.Column('extra_metadata', sa.JSON),
        sa.Column('export_status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('anonymization_status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('exported_at', sa.TIMESTAMP(timezone=True))
    )
    
    # สร้าง indexes สำหรับ ai_narrative_dataset
    op.create_index('idx_ai_narrative_composite', 'ai_narrative_dataset', ['composite_token'])
    op.create_index('idx_ai_narrative_export', 'ai_narrative_dataset', ['export_status'])
    op.create_index('idx_ai_narrative_created', 'ai_narrative_dataset', ['created_at'])


def downgrade() -> None:
    # ลบ ai_narrative_dataset table
    op.drop_index('idx_ai_narrative_created', 'ai_narrative_dataset')
    op.drop_index('idx_ai_narrative_export', 'ai_narrative_dataset')
    op.drop_index('idx_ai_narrative_composite', 'ai_narrative_dataset')
    op.drop_table('ai_narrative_dataset')
    
    # ลบ teacher_consents table
    op.drop_index('idx_teacher_consents_timestamp', 'teacher_consents')
    op.drop_index('idx_teacher_consents_action', 'teacher_consents')
    op.drop_index('idx_teacher_consents_teacher', 'teacher_consents')
    op.drop_table('teacher_consents')
    
    # ลบ indexes จาก student_performances
    op.drop_index('idx_sp_subject_code', 'student_performances')
    op.drop_index('idx_sp_academic_year', 'student_performances')
    op.drop_index('idx_sp_classroom_token', 'student_performances')
    op.drop_index('idx_sp_grade_level', 'student_performances')
    op.drop_index('idx_sp_composite_token', 'student_performances')
    
    # ลบ columns จาก student_performances
    op.drop_column('student_performances', 'subject_code')
    op.drop_column('student_performances', 'academic_year')
    op.drop_column('student_performances', 'classroom_token')
    op.drop_column('student_performances', 'grade_level')
    op.drop_column('student_performances', 'composite_token')
