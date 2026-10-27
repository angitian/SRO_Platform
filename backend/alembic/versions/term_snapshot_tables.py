"""Term snapshot revisions + audit (ADR-0020 v4 — ประวัติเทอม)

Revision ID: term_snapshot_tables
Revises: feature_permission_tables
Create Date: 2026-10-15

- term_snapshots: one row per saved version of a term workload
  (revision_no 1,2,3… per school/year/term) with audit
  (created_by + created_by_name + created_at).
- teacher_term_assignments.snapshot_id: which version a term assignment
  belongs to (nullable — backfilled below).
- Backfill: every existing (school, year, term) group gets revision 1
  (created_by NULL = legacy data) and its assignments are attached.
- Unique constraint relaxed to (school, teacher, year, term, snapshot_id) —
  each revision keeps its own ta rows. SQLite needs batch mode (copy-and-move)
  for the constraint swap; guarded creates make this re-runnable after a
  partial failure.
"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision: str = 'term_snapshot_tables'
down_revision: Union[str, None] = 'feature_permission_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = inspect(conn)

    # 1. term_snapshots (guarded — may exist from a partial run)
    if "term_snapshots" not in inspector.get_table_names():
        op.create_table(
            'term_snapshots',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column('school_id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('academic_year', sa.String(10), nullable=False),
            sa.Column('term', sa.String(10), nullable=False),
            sa.Column('revision_no', sa.Integer, nullable=False),
            sa.Column('note', sa.String(200), nullable=True),
            sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column('created_by_name', sa.String(100), nullable=True),
            sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
            sa.ForeignKeyConstraint(['school_id'], ['schools.id']),
            sa.UniqueConstraint('school_id', 'academic_year', 'term', 'revision_no', name='uq_term_snapshot_revision'),
        )
        op.create_index('ix_term_snapshot_school_id', 'term_snapshots', ['school_id'])
        op.create_index('ix_term_snapshot_term', 'term_snapshots', ['school_id', 'academic_year', 'term'])

    # 2. snapshot_id column (guarded)
    ta_cols = {c['name'] for c in inspector.get_columns('teacher_term_assignments')}
    if "snapshot_id" not in ta_cols:
        op.add_column(
            'teacher_term_assignments',
            sa.Column('snapshot_id', postgresql.UUID(as_uuid=True), nullable=True),
        )
        op.create_index('ix_teacher_term_assignments_snapshot_id', 'teacher_term_assignments', ['snapshot_id'])
        op.create_foreign_key(
            'fk_teacher_term_assignments_snapshot',
            'teacher_term_assignments', 'term_snapshots',
            ['snapshot_id'], ['id'],
        )

    # 3. Backfill — one revision 1 per existing (school, year, term) group.
    groups = conn.execute(
        sa.text(
            "SELECT DISTINCT school_id, academic_year, term FROM teacher_term_assignments "
            "WHERE snapshot_id IS NULL"
        )
    ).fetchall()
    for school_id, academic_year, term in groups:
        # 32-char hex (no hyphens) — matches the ORM's SQLite UUID storage
        # (AGENTS 9); PostgreSQL accepts both forms.
        snap_id = uuid.uuid4().hex
        conn.execute(
            sa.text(
                "INSERT INTO term_snapshots (id, school_id, academic_year, term, revision_no, created_at) "
                "VALUES (:id, :school, :year, :term, 1, CURRENT_TIMESTAMP)"
            ),
            {"id": snap_id, "school": school_id, "year": academic_year, "term": term},
        )
        conn.execute(
            sa.text(
                "UPDATE teacher_term_assignments SET snapshot_id = :snap "
                "WHERE school_id = :school AND academic_year = :year AND term = :term AND snapshot_id IS NULL"
            ),
            {"snap": snap_id, "school": school_id, "year": academic_year, "term": term},
        )

    # 4. Unique constraint: (school, teacher, year, term) → + snapshot_id.
    #    SQLite requires batch mode (copy-and-move) for ALTER of constraints.
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table('teacher_term_assignments') as batch_op:
            try:
                batch_op.drop_constraint('uq_teacher_term', type_='unique')
            except Exception:
                pass  # may have been unnamed/autoindexed on partial runs
            batch_op.create_unique_constraint(
                'uq_teacher_term_snapshot',
                ['school_id', 'teacher_id', 'academic_year', 'term', 'snapshot_id'],
            )
    else:
        op.drop_constraint('uq_teacher_term', 'teacher_term_assignments', type_='unique')
        op.create_unique_constraint(
            'uq_teacher_term_snapshot',
            'teacher_term_assignments',
            ['school_id', 'teacher_id', 'academic_year', 'term', 'snapshot_id'],
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table('teacher_term_assignments') as batch_op:
            try:
                batch_op.drop_constraint('uq_teacher_term_snapshot', type_='unique')
            except Exception:
                pass
            batch_op.create_unique_constraint(
                'uq_teacher_term', ['school_id', 'teacher_id', 'academic_year', 'term']
            )
    else:
        op.drop_constraint('uq_teacher_term_snapshot', 'teacher_term_assignments', type_='unique')
        op.create_unique_constraint(
            'uq_teacher_term', 'teacher_term_assignments',
            ['school_id', 'teacher_id', 'academic_year', 'term'],
        )
    try:
        op.drop_constraint('fk_teacher_term_assignments_snapshot', 'teacher_term_assignments', type_='foreignkey')
    except Exception:
        pass
    try:
        op.drop_index('ix_teacher_term_assignments_snapshot_id', table_name='teacher_term_assignments')
    except Exception:
        pass
    op.drop_column('teacher_term_assignments', 'snapshot_id')
    op.drop_index('ix_term_snapshot_term', table_name='term_snapshots')
    op.drop_index('ix_term_snapshot_school_id', table_name='term_snapshots')
    op.drop_table('term_snapshots')
