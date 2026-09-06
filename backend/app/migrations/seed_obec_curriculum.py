#!/usr/bin/env python
"""
Migration script to seed OBEC Curriculum from SQLite to PostgreSQL
Supports argparse for dry-run mode and limit scoping.

Uses asyncpg directly to avoid circular import issues with SQLAlchemy models.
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

import asyncpg
from app.config.settings import settings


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
        "วิทยาศาสตร์และเทคโนโลยี": "science",
        "วิทยาศาสตร์เพิ่มเติม": "science",
        "ภาษาไทย": "language_arts",
        "สังคมศึกษา": "social_studies",
        "สังคมศึกษา ศาสนา และวัฒนธรรม": "social_studies",
        "ภูมิศาสตร์": "geography",
        "สุขศึกษาและพลศึกษา": "physical_education",
        "พลศึกษา": "physical_education",
        "ศิลปะ": "arts",
        "ดนตรี": "music",
        "การงานอาชีพ": "career",
        "การงานอาชีพและเทคโนโลยี": "career",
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

    # Convert DATABASE_URL for asyncpg (sqlalchemy format → asyncpg format)
    db_url = settings.database_url
    if db_url.startswith("postgresql+asyncpg://"):
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    elif db_url.startswith("postgresql://"):
        pass
    else:
        print(f"Error: unexpected database_url format: {db_url}")
        return

    # Parse connection params from URL
    import urllib.parse as up
    parsed = up.urlparse(db_url)
    pg_host = parsed.hostname or "localhost"
    pg_port = parsed.port or 5432
    pg_user = parsed.username
    pg_password = parsed.password
    pg_database = parsed.path.lstrip("/")

    pg_conn = await asyncpg.connect(
        host=pg_host, port=pg_port,
        user=pg_user, password=pg_password,
        database=pg_database,
    )

    try:
        for idx, row in enumerate(standards_rows):
            std_code = row["standard_code"]
            subject_th = row["subject_area"]
            subject_en = map_subject_area(subject_th)
            strand = row["strand_name"]
            desc = row["description"]
            year = row["curriculum_year"]

            # Query all indicators linked to this standard code
            # Filter by subject_area and curriculum_year to avoid mixing indicators
            # from different subjects/years that share the same standard_code
            indicator_rows = cursor.execute(
                """
                SELECT grade_level, indicator_number, indicator_description, indicator_group_id
                FROM indicators
                WHERE standard_code = ?
                  AND subject_area = ?
                  AND curriculum_year = ?
                """,
                (std_code, subject_th, year)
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
            standard_name = f"มาตรฐาน {std_code}"
            academic_level = "primary" if primary_grade_level and primary_grade_level <= 6 else "secondary"
            now = datetime.now(timezone.utc)

            # Check if standard exists in Postgres
            existing = await pg_conn.fetchval(
                "SELECT id FROM curriculum_standards WHERE standard_code = $1 AND standard_body = $2",
                std_code, "OBEC"
            )

            if existing:
                updated_count += 1
                if not dry_run:
                    await pg_conn.execute(
                        """
                        UPDATE curriculum_standards SET
                            standard_name = $1, description = $2, subject_area = $3,
                            academic_level = $4, grade_level = $5, strand = $6,
                            performance_indicators = $7, learning_expectations = $8,
                            assessment_criteria = $9, is_active = $10, updated_at = $11
                        WHERE id = $12
                        """,
                        standard_name, desc, subject_en, academic_level,
                        primary_grade_level, strand,
                        __import__("json").dumps(performance_indicators),
                        __import__("json").dumps([]),
                        __import__("json").dumps([]),
                        True, now, existing
                    )
            else:
                inserted_count += 1
                if not dry_run:
                    new_id = str(uuid.uuid4())
                    import json
                    await pg_conn.execute(
                        """
                        INSERT INTO curriculum_standards
                            (id, standard_code, standard_name, description, standard_body,
                             subject_area, academic_level, grade_level, strand,
                             learning_expectations, performance_indicators, assessment_criteria,
                             is_active, created_at, updated_at)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                        """,
                        uuid.UUID(new_id), std_code, standard_name, desc, "OBEC",
                        subject_en, academic_level, primary_grade_level, strand,
                        json.dumps([]), json.dumps(performance_indicators), json.dumps([]),
                        True, now, now
                    )

            if (idx + 1) % 50 == 0 or (idx + 1) == len(standards_rows):
                print(f"Processed {idx + 1}/{len(standards_rows)} standards...")

        if not dry_run:
            print("PostgreSQL transaction committed.")
        else:
            print("Dry-run mode: no writes occurred.")

    finally:
        await pg_conn.close()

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
