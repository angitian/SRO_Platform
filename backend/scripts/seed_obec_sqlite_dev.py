#!/usr/bin/env python
"""
SQLite variant of app/migrations/seed_obec_curriculum.py.

Seeds OBEC standards from obec/obec_curriculum.db into a SQLite
curriculum_standards table (e.g. backend/staff_dev.db — the local dev DB).
Same row mapping as the PostgreSQL seed so dev/test data matches production.

Usage:
    python backend/scripts/seed_obec_sqlite_dev.py --target backend/staff_dev.db
    python backend/scripts/seed_obec_sqlite_dev.py --target backend/staff_dev.db --dry-run
"""

import argparse
import json
import os
import sqlite3
import sys
import uuid
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "backend")
sys.path.insert(0, BACKEND_ROOT)

from app.migrations.seed_obec_curriculum import map_grade_to_int, map_subject_area


def run(target: str, dry_run: bool, limit: int | None):
    obec_path = os.path.join(PROJECT_ROOT, "obec", "obec_curriculum.db")
    if not os.path.exists(obec_path):
        print(f"Error: OBEC SQLite DB not found at {obec_path}")
        return
    if not os.path.exists(target):
        print(f"Error: target DB not found at {target}")
        return

    src = sqlite3.connect(obec_path)
    src.row_factory = sqlite3.Row

    query = """
        SELECT subject_area, strand_number, strand_name, standard_code, description, curriculum_year
        FROM standards
    """
    if limit:
        query += f" LIMIT {limit}"
    standards_rows = src.execute(query).fetchall()
    print(f"Found {len(standards_rows)} standards in OBEC SQLite DB.")

    dst = sqlite3.connect(target, timeout=10)
    dst.row_factory = sqlite3.Row
    dst.execute("PRAGMA busy_timeout=10000")

    inserted = updated = skipped = 0
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

    for idx, row in enumerate(standards_rows):
        std_code = row["standard_code"]
        subject_th = row["subject_area"]
        subject_en = map_subject_area(subject_th)
        strand = row["strand_name"]
        desc = row["description"]
        year = row["curriculum_year"]

        indicator_rows = src.execute(
            """
            SELECT grade_level, indicator_number, indicator_description, indicator_group_id
            FROM indicators
            WHERE standard_code = ? AND subject_area = ? AND curriculum_year = ?
            """,
            (std_code, subject_th, year),
        ).fetchall()

        performance_indicators = []
        grade_level_ints = set()
        for ind in indicator_rows:
            grade_level_ints.add(map_grade_to_int(ind["grade_level"]))
            performance_indicators.append({
                "indicator_id": ind["indicator_group_id"],
                "indicator_number": ind["indicator_number"],
                "description": ind["indicator_description"],
                "grade_level": ind["grade_level"],
            })

        primary_grade = min(grade_level_ints) if grade_level_ints else None
        standard_name = f"มาตรฐาน {std_code}"
        academic_level = "primary" if primary_grade and primary_grade <= 6 else "secondary"

        existing = dst.execute(
            "SELECT id FROM curriculum_standards WHERE standard_code = ? AND standard_body = ?",
            (std_code, "OBEC"),
        ).fetchone()

        if dry_run:
            if existing:
                updated += 1
            else:
                inserted += 1
            continue

        if existing:
            updated += 1
            dst.execute(
                """
                UPDATE curriculum_standards SET
                    standard_name = ?, description = ?, subject_area = ?,
                    academic_level = ?, grade_level = ?, strand = ?,
                    performance_indicators = ?, learning_expectations = ?,
                    assessment_criteria = ?, is_active = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    standard_name, desc, subject_en, academic_level, primary_grade,
                    strand, json.dumps(performance_indicators), "[]", "[]", 1,
                    now, existing["id"],
                ),
            )
        else:
            inserted += 1
            dst.execute(
                """
                INSERT INTO curriculum_standards
                    (id, standard_code, standard_name, description, standard_body,
                     subject_area, academic_level, grade_level, strand,
                     learning_expectations, performance_indicators, assessment_criteria,
                     is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uuid.uuid4().hex, std_code, standard_name, desc, "OBEC",
                    subject_en, academic_level, primary_grade, strand,
                    "[]", json.dumps(performance_indicators), "[]", 1, now, now,
                ),
            )

        if (idx + 1) % 50 == 0 or (idx + 1) == len(standards_rows):
            print(f"Processed {idx + 1}/{len(standards_rows)} standards...")

    if dry_run:
        print("\nDry-run mode: no writes occurred.")
    else:
        dst.commit()
        print("SQLite transaction committed.")

    dst.close()
    src.close()

    print("\nMigration Summary:")
    print(f"  Inserted: {inserted}")
    print(f"  Updated:  {updated}")
    print(f"  Total:    {inserted + updated}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed OBEC standards into a SQLite curriculum DB")
    parser.add_argument("--target", required=True, help="Path to target SQLite DB (e.g. backend/staff_dev.db)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    run(target=args.target, dry_run=args.dry_run, limit=args.limit)
