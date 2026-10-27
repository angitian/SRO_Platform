"""Staff lab + multi co-teacher + teacher duty tables

Revision ID: staff_lab_coteacher_duty
Revises: school_subjects
Create Date: 2026-10-25

ADR-0020 contract v2/v5/v6 additions for the staff-directory workspace:

1. teacher_subject_assignments.lab_classroom_id — ห้องปฏิบัติการ (nullable FK
   → classrooms; resolve name→id, auto-create classroom when unknown).
2. teacher_subject_assignments.secondary_teacher_ids — co-teacher หลายคน
   (JSON array of teacher UUIDs; legacy single secondary_teacher_id is kept
   for back-compat, first element mirrors it).
3. duty_locations — จุดเวร master registry (soft-delete, unique name/school).
4. teacher_duties — ตารางครูเวร per (academic_year, term), soft-delete.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'staff_lab_coteacher_duty'
down_revision: Union[str, None] = 'school_subjects'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. lab + multi co-teacher on teacher_subject_assignments
    op.add_column(
        'teacher_subject_assignments',
        sa.Column('lab_classroom_id', postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        'fk_subject_assign_lab_classroom',
        'teacher_subject_assignments', 'classrooms',
        ['lab_classroom_id'], ['id'],
    )
    op.add_column(
        'teacher_subject_assignments',
        sa.Column('secondary_teacher_ids', sa.JSON, nullable=True),
    )

    # 2. duty_locations — จุดเวร master registry
    op.create_table(
        'duty_locations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('code', sa.String(50), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.UniqueConstraint('school_id', 'name', name='uq_duty_location_school_name'),
    )
    op.create_index('ix_duty_locations_school_id', 'duty_locations', ['school_id'])

    # 3. teacher_duties — ตารางครูเวร per term (soft-delete)
    op.create_table(
        'teacher_duties',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('location_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('academic_year', sa.String(10), nullable=False),
        sa.Column('term', sa.String(10), nullable=False),
        sa.Column('time_slot', sa.String(50), nullable=True),   # เช้า/กลางวัน/เย็น
        sa.Column('duty_date', sa.String(30), nullable=True),   # ชื่อวัน หรือ YYYY-MM-DD
        sa.Column('day', sa.Integer, nullable=True),            # 1-7 derived
        sa.Column('notes', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
        sa.ForeignKeyConstraint(['teacher_id'], ['teachers.id']),
        sa.ForeignKeyConstraint(['location_id'], ['duty_locations.id']),
    )
    op.create_index('ix_teacher_duties_school_id', 'teacher_duties', ['school_id'])
    op.create_index('ix_teacher_duties_teacher_id', 'teacher_duties', ['teacher_id'])
    op.create_index('ix_teacher_duties_school_term', 'teacher_duties', ['school_id', 'academic_year', 'term'])


def downgrade() -> None:
    op.drop_index('ix_teacher_duties_school_term', table_name='teacher_duties')
    op.drop_index('ix_teacher_duties_teacher_id', table_name='teacher_duties')
    op.drop_index('ix_teacher_duties_school_id', table_name='teacher_duties')
    op.drop_table('teacher_duties')
    op.drop_index('ix_duty_locations_school_id', table_name='duty_locations')
    op.drop_table('duty_locations')
    op.drop_column('teacher_subject_assignments', 'secondary_teacher_ids')
    op.drop_constraint('fk_subject_assign_lab_classroom', 'teacher_subject_assignments', type_='foreignkey')
    op.drop_column('teacher_subject_assignments', 'lab_classroom_id')
