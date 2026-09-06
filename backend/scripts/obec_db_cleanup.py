"""OBEC Curriculum DB Cleanup Script

Cleans obec_curriculum.db in-place:
  1. Dedup all tables (root cause: ETL was run multiple times without clearing)
  2. Delete geography duplicates from สังคมศึกษา 2560 (keep ภูมิศาสตร์)
  3. Rename วิทยาศาสตร์ → วิทยาศาสตร์และเทคโนโลยี
  4. Rename learner_quality old subject names
  5. Fix math strand typo (การวัด and เรขาคณิต → การวัดและเรขาคณิต)
  6. Fix additional science strand_number (5-8) + standard_code (X_ข้อN → X-N)
  7. Re-import Master Book tables with correct column mapping
  8. Rebuild view v_indicator_full

Prerequisite: backup must exist (run obec_db_backup.py first).
Usage:
  python backend/scripts/obec_db_cleanup.py [--db PATH] [--backup PATH] [--dry-run]
"""
from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# Fix Windows console encoding for Thai text + arrow characters
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

try:
    import openpyxl
except ImportError:
    openpyxl = None

DEFAULT_DB = Path(__file__).resolve().parent.parent.parent / "obec" / "obec_curriculum.db"
DEFAULT_OBEC_DIR = Path(__file__).resolve().parent.parent.parent / "obec"

# ---------------------------------------------------------------------------
# Canonical mappings
# ---------------------------------------------------------------------------

# Additional science: strand_name → (new strand_number, code prefix)
ADDITIONAL_SCIENCE_STRANDS = {
    "สาระฟิสิกส์": ("5", "ฟิสิกส์"),
    "สาระเคมี": ("6", "เคมี"),
    "สาระชีววิทยา": ("7", "ชีววิทยา"),
    "สาระโลก ดาราศาสตร์ และอวกาศ": ("8", "โลกฯ"),
}

# learner_quality subject renames
LEARNER_QUALITY_RENAMES = {
    ("การงานอาชีพและเทคโนโลยี", 2551): "การงานอาชีพ",
    ("สังคมศึกษา", 2560): "ภูมิศาสตร์",
}


def log(msg: str) -> None:
    print(f"[CLEANUP] {msg}", flush=True)


def fix_additional_science_code(code: str) -> str:
    """Convert 'X_ข้อN' → 'X-N' for additional science codes."""
    if not code:
        return code
    # ชีววิทยา_ข้อ1 → ชีววิทยา-1, เคมี_ข้อ1 → เคมี-1, etc.
    m = re.match(r"^(.+?)_ข้อ(\d+)$", code)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    return code


# ---------------------------------------------------------------------------
# Step 1: Verify backup exists
# ---------------------------------------------------------------------------

def verify_backup(db_path: Path) -> Optional[Path]:
    """Find the most recent backup file and verify it exists."""
    parent = db_path.parent
    # Match only .bak.<timestamp> files, not -wal or -shm sidecars
    backups = sorted(
        p for p in parent.glob(f"{db_path.name}.bak.*")
        if not p.name.endswith(("-wal", "-shm"))
    )
    if not backups:
        return None
    return backups[-1]


# ---------------------------------------------------------------------------
# Step 2: Dedup all tables
# ---------------------------------------------------------------------------

DEDUP_PLANS = {
    # table: (dedup_cols, order_col)
    "indicators": (
        ["subject_area", "strand_number", "strand_name", "standard_code",
         "grade_level", "indicator_number", "indicator_description",
         "indicator_group_id", "source_file", "curriculum_year"],
        "id",
    ),
    "core_content": (
        ["subject_area", "strand_number", "strand_name", "standard_code",
         "grade_level", "main_topic", "core_content", "technical_keywords",
         "math_equations", "project_examples", "indicator_group_id",
         "source_file", "curriculum_year"],
        "id",
    ),
    "learner_quality": (
        ["subject_area", "learner_quality_detail", "source_file", "curriculum_year"],
        "id",
    ),
    # Master Book tables: use new schema columns (after reimport).
    # If old schema is detected, dedup is skipped (reimport will replace anyway).
    "curriculum_structure": (
        ["academic_level", "grade_level", "structure_type", "subject_area",
         "hours_per_year", "governance_condition", "source_file"],
        "id",
    ),
    "assessment_governance": (
        ["governance_category", "target_level", "rule_code", "rule_name",
         "constraint_threshold", "governance_description", "source_file"],
        "id",
    ),
    "governance_glossary": (
        ["governance_category", "term_code", "term_name_th",
         "term_name_en", "term_description", "source_file"],
        "id",
    ),
}


def dedup_table(cur: sqlite3.Cursor, table: str, cols: List[str], order_col: str) -> int:
    """Remove duplicate rows, keeping the one with MIN(order_col)."""
    # Check which columns actually exist in the table
    existing_cols = {r[1] for r in cur.execute(f"PRAGMA table_info({table})")}
    missing = [c for c in cols if c not in existing_cols]
    if missing:
        log(f"  dedup {table}: SKIP (columns not found: {missing}) — will be handled by reimport")
        return 0

    col_list = ", ".join(cols)
    sql = f"""
        DELETE FROM {table}
        WHERE {order_col} NOT IN (
            SELECT MIN({order_col})
            FROM {table}
            GROUP BY {col_list}
        )
    """
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    before = cur.fetchone()[0]
    cur.execute(sql)
    deleted = cur.rowcount
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    after = cur.fetchone()[0]
    log(f"  dedup {table}: {before} → {after} (deleted {deleted})")
    return deleted


def dedup_all_tables(cur: sqlite3.Cursor) -> None:
    log("Step 2: Dedup all tables")
    for table, (cols, order_col) in DEDUP_PLANS.items():
        dedup_table(cur, table, cols, order_col)


# ---------------------------------------------------------------------------
# Step 3: Delete geo from สังคมศึกษา 2560
# ---------------------------------------------------------------------------

def delete_geo_from_social_studies(cur: sqlite3.Cursor) -> None:
    log("Step 3: Delete geography duplicates from สังคมศึกษา 2560")

    # Count before
    cur.execute("""
        SELECT COUNT(*) FROM indicators
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    ind_before = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*) FROM core_content
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    cc_before = cur.fetchone()[0]

    # Delete indicators
    cur.execute("""
        DELETE FROM indicators
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    ind_deleted = cur.rowcount

    # Delete core_content
    cur.execute("""
        DELETE FROM core_content
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    cc_deleted = cur.rowcount

    # Delete standards (if any exist for 2560 under social studies)
    cur.execute("""
        DELETE FROM standards
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    std_deleted = cur.rowcount

    # Delete learner_quality
    cur.execute("""
        DELETE FROM learner_quality
        WHERE subject_area='สังคมศึกษา ศาสนา และวัฒนธรรม' AND curriculum_year=2560
    """)
    lq_deleted = cur.rowcount

    log(f"  deleted: indicators={ind_deleted} (was {ind_before}), "
        f"core_content={cc_deleted} (was {cc_before}), "
        f"standards={std_deleted}, learner_quality={lq_deleted}")


# ---------------------------------------------------------------------------
# Step 4: Rename วิทยาศาสตร์ → วิทยาศาสตร์และเทคโนโลยี
# ---------------------------------------------------------------------------

def rename_science_subject(cur: sqlite3.Cursor) -> None:
    log("Step 4: Rename วิทยาศาสตร์ → วิทยาศาสตร์และเทคโนโลยี")
    old = "วิทยาศาสตร์"
    new = "วิทยาศาสตร์และเทคโนโลยี"

    for table in ("indicators", "core_content", "standards", "learner_quality"):
        cur.execute(f"UPDATE {table} SET subject_area=? WHERE subject_area=?", (new, old))
        n = cur.rowcount
        if n:
            log(f"  {table}: renamed {n} rows")


# ---------------------------------------------------------------------------
# Step 5: Rename learner_quality old subject names
# ---------------------------------------------------------------------------

def rename_learner_quality_subjects(cur: sqlite3.Cursor) -> None:
    log("Step 5: Rename learner_quality old subject names")
    for (old, year), new in LEARNER_QUALITY_RENAMES.items():
        cur.execute(
            "UPDATE learner_quality SET subject_area=? WHERE subject_area=? AND curriculum_year=?",
            (new, old, year),
        )
        n = cur.rowcount
        if n:
            log(f"  '{old}' ({year}) → '{new}': {n} rows")


# ---------------------------------------------------------------------------
# Step 6: Fix math strand typo
# ---------------------------------------------------------------------------

def fix_math_strand_typo(cur: sqlite3.Cursor) -> None:
    log("Step 6: Fix math strand typo (การวัด and เรขาคณิต → การวัดและเรขาคณิต)")
    old = "การวัด and เรขาคณิต"
    new = "การวัดและเรขาคณิต"

    for table in ("indicators", "core_content", "standards"):
        cur.execute(f"UPDATE {table} SET strand_name=? WHERE strand_name=?", (new, old))
        n = cur.rowcount
        if n:
            log(f"  {table}: fixed {n} rows")


# ---------------------------------------------------------------------------
# Step 7: Fix additional science strand_number + standard_code
# ---------------------------------------------------------------------------

def fix_additional_science(cur: sqlite3.Cursor) -> None:
    log("Step 7: Fix additional science strand_number (5-8) + standard_code (X-N)")

    for table in ("indicators", "core_content", "standards"):
        # Fix strand_number
        for strand_name, (new_num, _prefix) in ADDITIONAL_SCIENCE_STRANDS.items():
            cur.execute(
                f"UPDATE {table} SET strand_number=? "
                f"WHERE subject_area='วิทยาศาสตร์เพิ่มเติม' AND strand_name=?",
                (new_num, strand_name),
            )
            n = cur.rowcount
            if n:
                log(f"  {table} strand_number '{strand_name}' → {new_num}: {n} rows")

        # Fix standard_code: X_ข้อN → X-N
        cur.execute(
            f"SELECT DISTINCT standard_code FROM {table} "
            f"WHERE subject_area='วิทยาศาสตร์เพิ่มเติม' AND standard_code LIKE '%_ข้อ%'"
        )
        old_codes = [r[0] for r in cur.fetchall()]
        for old_code in old_codes:
            new_code = fix_additional_science_code(old_code)
            if new_code != old_code:
                cur.execute(
                    f"UPDATE {table} SET standard_code=? WHERE standard_code=? "
                    f"AND subject_area='วิทยาศาสตร์เพิ่มเติม'",
                    (new_code, old_code),
                )
                n = cur.rowcount
                if n:
                    log(f"  {table} code '{old_code}' → '{new_code}': {n} rows")


# ---------------------------------------------------------------------------
# Step 8: Re-import Master Book tables
# ---------------------------------------------------------------------------

MASTER_BOOK_DDL = """
DROP TABLE IF EXISTS assessment_governance;
CREATE TABLE assessment_governance (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    governance_category     TEXT,
    target_level            TEXT,
    rule_code               TEXT,
    rule_name               TEXT,
    constraint_threshold    TEXT,
    governance_description  TEXT,
    source_file             TEXT
);

DROP TABLE IF EXISTS governance_glossary;
CREATE TABLE governance_glossary (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    governance_category TEXT,
    term_code           TEXT,
    term_name_th        TEXT,
    term_name_en        TEXT,
    term_description    TEXT,
    source_file         TEXT
);

DROP TABLE IF EXISTS curriculum_structure;
CREATE TABLE curriculum_structure (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_level      TEXT,
    grade_level         TEXT,
    structure_type      TEXT,
    subject_area        TEXT,
    hours_per_year      TEXT,
    hours_per_term      TEXT,
    credits_per_term    TEXT,
    governance_condition TEXT,
    source_file         TEXT
);
"""


def _safe(v) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip()
    if not s or s.lower() in ("nan", "-", "none", "null"):
        return None
    return s


def reimport_master_book(cur: sqlite3.Cursor, obec_dir: Path) -> None:
    log("Step 8: Re-import Master Book tables with correct column mapping")
    if openpyxl is None:
        log("  SKIP: openpyxl not installed")
        return

    master_path = obec_dir / "Core Curriculum Master Book_cleaned.xlsx"
    if not master_path.exists():
        log(f"  SKIP: master book not found at {master_path}")
        return

    # Drop and recreate tables with new schemas
    cur.executescript(MASTER_BOOK_DDL)

    wb = openpyxl.load_workbook(master_path, read_only=True)
    source_file = master_path.name

    # curriculum_structure
    if "curriculum_structure" in wb.sheetnames:
        ws = wb["curriculum_structure"]
        rows = list(ws.iter_rows(values_only=True))
        if rows:
            headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
            inserted = 0
            for row in rows[1:]:
                d = dict(zip(headers, row))
                if all(v is None for v in d.values()):
                    continue
                cur.execute("""
                    INSERT INTO curriculum_structure
                      (academic_level, grade_level, structure_type, subject_area,
                       hours_per_year, hours_per_term, credits_per_term,
                       governance_condition, source_file)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (
                    _safe(d.get("level_group")),
                    _safe(d.get("grade_level")),
                    _safe(d.get("structure_type")),
                    _safe(d.get("subject_area")),
                    _safe(d.get("hours_per_year")),
                    _safe(d.get("hours_per_term")),
                    _safe(d.get("credits_per_term")),
                    _safe(d.get("governance_condition")),
                    source_file,
                ))
                inserted += 1
            log(f"  curriculum_structure: imported {inserted} rows")

    # assessment_governance
    if "assessment_governance" in wb.sheetnames:
        ws = wb["assessment_governance"]
        rows = list(ws.iter_rows(values_only=True))
        if rows:
            headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
            inserted = 0
            for row in rows[1:]:
                d = dict(zip(headers, row))
                if all(v is None for v in d.values()):
                    continue
                cur.execute("""
                    INSERT INTO assessment_governance
                      (governance_category, target_level, rule_code, rule_name,
                       constraint_threshold, governance_description, source_file)
                    VALUES (?,?,?,?,?,?,?)
                """, (
                    _safe(d.get("governance_category")),
                    _safe(d.get("target_level")),
                    _safe(d.get("rule_code")),
                    _safe(d.get("rule_name")),
                    _safe(d.get("constraint_threshold")),
                    _safe(d.get("governance_description")),
                    source_file,
                ))
                inserted += 1
            log(f"  assessment_governance: imported {inserted} rows")

    # governance_glossary
    if "governance_glossary" in wb.sheetnames:
        ws = wb["governance_glossary"]
        rows = list(ws.iter_rows(values_only=True))
        if rows:
            headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
            inserted = 0
            for row in rows[1:]:
                d = dict(zip(headers, row))
                if all(v is None for v in d.values()):
                    continue
                cur.execute("""
                    INSERT INTO governance_glossary
                      (governance_category, term_code, term_name_th,
                       term_name_en, term_description, source_file)
                    VALUES (?,?,?,?,?,?)
                """, (
                    _safe(d.get("governance_category")),
                    _safe(d.get("term_code")),
                    _safe(d.get("term_name_th")),
                    _safe(d.get("term_name_en")),
                    _safe(d.get("term_description")),
                    source_file,
                ))
                inserted += 1
            log(f"  governance_glossary: imported {inserted} rows")

    wb.close()


# ---------------------------------------------------------------------------
# Step 9: Rebuild view
# ---------------------------------------------------------------------------

DDL_VIEW = """
DROP VIEW IF EXISTS v_indicator_full;
CREATE VIEW v_indicator_full AS
SELECT
    i.id                AS indicator_id,
    i.subject_area,
    i.strand_number,
    i.strand_name,
    i.standard_code,
    i.grade_level,
    i.indicator_number,
    i.indicator_description,
    i.indicator_group_id,
    i.source_file,
    i.curriculum_year,
    GROUP_CONCAT(DISTINCT c.main_topic,         ' | ') AS main_topics,
    GROUP_CONCAT(DISTINCT c.core_content,       ' | ') AS core_content_all,
    GROUP_CONCAT(DISTINCT c.technical_keywords, ' | ') AS technical_keywords,
    GROUP_CONCAT(DISTINCT c.math_equations,     ' | ') AS math_equations,
    GROUP_CONCAT(DISTINCT c.project_examples,   ' | ') AS project_examples
FROM indicators i
LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
GROUP BY
    i.id, i.subject_area, i.strand_number, i.strand_name,
    i.standard_code, i.grade_level, i.indicator_number,
    i.indicator_description, i.indicator_group_id,
    i.source_file, i.curriculum_year;
"""


def rebuild_view(cur: sqlite3.Cursor) -> None:
    log("Step 9: Rebuild view v_indicator_full")
    cur.executescript(DDL_VIEW)


# ---------------------------------------------------------------------------
# Step 10: Verification report
# ---------------------------------------------------------------------------

def verify(cur: sqlite3.Cursor) -> None:
    log("Step 10: Verification report")
    log("=" * 60)

    # Row counts
    tables = ["indicators", "core_content", "standards", "learner_quality",
              "curriculum_structure", "assessment_governance", "governance_glossary",
              "skills_glossary"]
    log("Row counts:")
    for t in tables:
        n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        log(f"  {t:30} {n:6d}")

    # Subject areas
    log("\nDistinct subject_areas in indicators:")
    for r in cur.execute("SELECT DISTINCT subject_area FROM indicators ORDER BY subject_area"):
        log(f"  {r[0]}")

    # Math strands
    log("\nMath strands:")
    for r in cur.execute("SELECT strand_name, COUNT(*) FROM indicators WHERE subject_area='คณิตศาสตร์' GROUP BY strand_name ORDER BY strand_name"):
        log(f"  {r[0]:40} {r[1]}")

    # Additional science
    log("\nAdditional science (วิทยาศาสตร์เพิ่มเติม):")
    for r in cur.execute("""
        SELECT strand_number, strand_name, COUNT(*) FROM indicators
        WHERE subject_area='วิทยาศาสตร์เพิ่มเติม'
        GROUP BY strand_number, strand_name ORDER BY CAST(strand_number AS INTEGER)
    """):
        log(f"  strand={r[0]} name={r[1]:40} count={r[2]}")

    log("\nAdditional science standard_codes:")
    for r in cur.execute("""
        SELECT DISTINCT standard_code, strand_name, strand_number FROM indicators
        WHERE subject_area='วิทยาศาสตร์เพิ่มเติม' ORDER BY standard_code
    """):
        log(f"  std={r[0]:20} strand={r[1]:30} num={r[2]}")

    # Geography
    log("\nGeography check:")
    for r in cur.execute("SELECT subject_area, COUNT(*) FROM indicators WHERE standard_code LIKE 'ส5%' GROUP BY subject_area"):
        log(f"  {r[0]:40} {r[1]}")

    # Science subject name
    log("\nScience subject name check:")
    for r in cur.execute("SELECT DISTINCT subject_area FROM indicators WHERE subject_area LIKE 'วิทยา%'"):
        log(f"  {r[0]}")

    # Master Book tables
    log("\nMaster Book tables (NULL check):")
    for t in ("assessment_governance", "governance_glossary", "curriculum_structure"):
        n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        log(f"  {t}: {n} rows")

    # Integrity check
    integrity = cur.execute("PRAGMA integrity_check").fetchone()[0]
    log(f"\nintegrity_check: {integrity}")
    log("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Clean OBEC curriculum DB in-place.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--obec-dir", type=Path, default=DEFAULT_OBEC_DIR)
    parser.add_argument("--dry-run", action="store_true", help="Report what would change without writing")
    args = parser.parse_args()

    db_path = args.db.resolve()
    if not db_path.exists():
        log(f"FAIL: DB not found: {db_path}")
        return 1

    # Verify backup exists
    backup = verify_backup(db_path)
    if not backup:
        log("FAIL: No backup found. Run obec_db_backup.py first.")
        log(f"  Expected backup pattern: {db_path.name}.bak.* in {db_path.parent}")
        return 1
    log(f"Backup found: {backup}")

    log(f"DB: {db_path}")
    if args.dry_run:
        log("DRY RUN — no changes will be written")
    log("=" * 60)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    try:
        # Phase 1: DML changes (dedup, delete, rename, fix) — these can be rolled back
        dedup_all_tables(cur)
        delete_geo_from_social_studies(cur)
        rename_science_subject(cur)
        rename_learner_quality_subjects(cur)
        fix_math_strand_typo(cur)
        fix_additional_science(cur)

        if args.dry_run:
            con.rollback()
            log("DRY RUN — Phase 1 (DML) rolled back")
            log("  (Skipping DDL phases: reimport_master_book, rebuild_view)")
            log("DRY RUN complete")
            return 0

        # Phase 2: DDL changes (drop/recreate tables, rebuild view) — auto-commit
        reimport_master_book(cur, args.obec_dir)
        rebuild_view(cur)

        con.commit()
        log("All changes committed.")

        # Verification
        verify(cur)

    except Exception as e:
        con.rollback()
        log(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        con.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
