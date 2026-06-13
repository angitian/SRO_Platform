"""kru_change_enum_to_string

Revision ID: kru_enum_to_string
Revises: dddf743a1279
Create Date: 2026-05-22 10:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'kru_enum_to_string'
down_revision: Union[str, None] = 'dddf743a1279'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change academic_contexts.subject_area from enum to string
    op.execute("ALTER TABLE academic_contexts ALTER COLUMN subject_area TYPE VARCHAR(100)")
    op.execute("ALTER TABLE academic_contexts ALTER COLUMN academic_level TYPE VARCHAR(50)")
    
    # Change lesson_plans fields from enum to string
    op.execute("ALTER TABLE lesson_plans ALTER COLUMN subject_area TYPE VARCHAR(100)")
    op.execute("ALTER TABLE lesson_plans ALTER COLUMN academic_level TYPE VARCHAR(50)")
    
    # Change student.academic_level from enum to string
    op.execute("ALTER TABLE students ALTER COLUMN academic_level TYPE VARCHAR(50)")
    
    # Change kru_sro_relationships fields from enum to string
    op.execute("ALTER TABLE kru_sro_relationships ALTER COLUMN subject_area TYPE VARCHAR(100)")
    op.execute("ALTER TABLE kru_sro_relationships ALTER COLUMN academic_level TYPE VARCHAR(50)")
    
    # Change curriculum_standards fields from enum to string
    op.execute("ALTER TABLE curriculum_standards ALTER COLUMN subject_area TYPE VARCHAR(100)")
    op.execute("ALTER TABLE curriculum_standards ALTER COLUMN academic_level TYPE VARCHAR(50)")


def downgrade() -> None:
    # Revert back to enum types (if needed)
    # Note: This would require recreating the enum types first
    pass
