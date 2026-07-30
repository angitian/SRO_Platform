#!/usr/bin/env python
"""
Migration script to seed OBEC Curriculum from SQLite to PostgreSQL
Supports argparse for dry-run mode and limit scoping.
"""

import os
import sys
import sqlite3
import argparse
import asyncio
import uuid
from datetime import datetime, timezone

# Add project root and backend root to sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "backend")
for path in [PROJECT_ROOT, BACKEND_ROOT]:
    if path not in sys.path:
        sys.path.insert(0, path)

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config.database import AsyncSessionLocal
from plugins.kru.models import CurriculumStandard


def map_grade_to_int(grade_str: str) -> int:
    """Maps Thai grade level string like ป.1, ม.3, ม.4-6 to integer 1-12."""
    if not grade_str:
        return 0
    s = grade_str.strip()
    if s.startswith("ป."):
        try:
            return int(s.replace("ป.", ""))
        except ValueError:
            pass
    elif s.startswith("ม."):
        try:
            # Handle "ม.4-6" format by extracting first number
            if "-" in s:
                first_grade = s.replace("ม.", "").split("-")[0]
                return int(first_grade) + 6
            return int(s.replace("ม.", "")) + 6
        except ValueError:
            pass
    return 0


def map_subject_area(subject: str) -> str:
    """Normalizes subject names to the standard English enum values."""
    mapping = {
        "คณิตศาสตร์": "mathematics",
        "วิทยาศาสตร์": "science",
        "วิทยาศาสตร์เพิ่มเติม": "science",
        "ภาษาไทย": "language_arts",
        "สังคมศึกษา": "social_studies",
        "สังคมศึกษา ศาสนา และวัฒนธรรม": "social_studies",
        "สุขศึกษาและพลศึกษา": "physical_education",
        "พลศึกษา": "physical_education",
        "ศิลปะ": "arts",
        "ดนตรี": "music",
        "การงานอาชีพและเทคโนโลยี": "technology",
        "เทคโนโลยี": "technology",
        "ภาษาต่างประเทศ": "foreign_language",
    }
    return mapping.get(subject, subject)


async def run_migration(dry_run: bool, limit: int = None):
    db_path = os.path.join(PROJECT_ROOT, "obec", "obec_curriculum.db")
    if not os.path.exists(db_path):
        print(f"Error: OBEC SQLite DB not found at {db_path}")
        return

    print(f"Reading from SQLite database: {db_path}")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Query standards
    query_standards = """
        SELECT subject_area, strand_number, strand_name, standard_code, description, curriculum_year 
        FROM standards
    """
    if limit:
        query_standards += f" LIMIT {limit}"

    standards_rows = cursor.execute(query_standards).fetchall()
    print(f"Found {len(standards_rows)} standards in SQLite DB.")

    inserted_count = 0
    updated_count = 0

    async with AsyncSessionLocal() as pg_session:
        for idx, row in enumerate(standards_rows):
            std_code = row["standard_code"]
            subject_th = row["subject_area"]
            subject_en = map_subject_area(subject_th)
            strand = row["strand_name"]
            desc = row["description"]
            year = row["curriculum_year"]

            # Query all indicators linked to this standard code
            indicator_rows = cursor.execute(
                """
                SELECT grade_level, indicator_number, indicator_description, indicator_group_id
                FROM indicators
                WHERE standard_code = ?
                """,
                (std_code,)
            ).fetchall()

            # Parse performance indicators
            performance_indicators = []
            grade_level_ints = set()
            for ind in indicator_rows:
                grade_level_ints.add(map_grade_to_int(ind["grade_level"]))
                performance_indicators.append({
                    "indicator_id": ind["indicator_group_id"],
                    "indicator_number": ind["indicator_number"],
                    "description": ind["indicator_description"],
                    "grade_level": ind["grade_level"]
                })

            primary_grade_level = min(grade_level_ints) if grade_level_ints else None

            # Check if standard exists in Postgres
            stmt = select(CurriculumStandard).where(
                CurriculumStandard.standard_code == std_code,
                CurriculumStandard.standard_body == "OBEC"
            )
            pg_res = await pg_session.execute(stmt)
            existing = pg_res.scalar_one_or_none()

            standard_name = f"มาตรฐาน {std_code}"
            
            data_dict = {
                "standard_code": std_code,
                "standard_name": standard_name,
                "description": desc,
                "standard_body": "OBEC",
                "subject_area": subject_en,
                "academic_level": "primary" if primary_grade_level and primary_grade_level <= 6 else "secondary",
                "grade_level": primary_grade_level,
                "strand": strand,
                "performance_indicators": performance_indicators,
                "learning_expectations": [],
                "assessment_criteria": [],
                "is_active": True,
            }

            if existing:
                updated_count += 1
                if not dry_run:
                    for key, val in data_dict.items():
                        setattr(existing, key, val)
                    existing.updated_at = datetime.now(timezone.utc)
            else:
                inserted_count += 1
                if not dry_run:
                    new_std = CurriculumStandard(
                        id=uuid.uuid4(),
                        **data_dict
                    )
                    pg_session.add(new_std)

            if (idx + 1) % 50 == 0 or (idx + 1) == len(standards_rows):
                print(f"Processed {idx + 1}/{len(standards_rows)} standards...")

        if not dry_run:
            await pg_session.commit()
            print("PostgreSQL transaction committed.")
        else:
            print("Dry-run mode: Transaction rollbacked (no write occurred).")

    conn.close()

    print("\nMigration Summary:")
    print(f"  Inserted: {inserted_count}")
    print(f"  Updated:  {updated_count}")
    print(f"  Total:    {inserted_count + updated_count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OBEC Curriculum ETL Standby Script")
    parser.add_argument("--dry-run", action="store_true", help="Run without writing to database")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of standards to process")
    args = parser.parse_args()

    asyncio.run(run_migration(dry_run=args.dry_run, limit=args.limit))
