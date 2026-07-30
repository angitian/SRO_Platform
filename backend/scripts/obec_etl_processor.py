"""
OBEC ETL Processor  v1.0
========================
กวาดไฟล์ Excel ทั้ง 10 เล่มลงตาราง SQLite  obec_curriculum.db

Logic หลัก:
  1. normalize_std_code()  – แปลง standard_code เช่น "ค 1.1" → "ค1.1"
  2. expand_comma_gids()   – แตก indicator_group_id แบบ comma-separated (ภาษาไทย)
  3. bundle_science_cols() – มัดรวม project_examples + data_sources + use_cases ของวิทย์
  4. SKIP Sheet9 ของคณิตศาสตร์
  5. สร้าง View  v_indicator_full  (Aggregated JOIN ไม่ให้ row explosion)

Usage:
  python backend/scripts/obec_etl_processor.py
  python backend/scripts/obec_etl_processor.py --obec-dir ./obec --db ./obec/obec_curriculum.db
"""

import argparse
import logging
import os
import re
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openpyxl

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("obec_etl")

DEFAULT_OBEC_DIR = Path(__file__).resolve().parent.parent.parent / "obec"
DEFAULT_DB_PATH  = DEFAULT_OBEC_DIR / "obec_curriculum.db"

SKIP_SHEETS = {"Sheet9"}  # Math 2560 – ข้อมูลรูปแบบพิเศษ ไม่ import

# ไฟล์หลัก → metadata
FILE_REGISTRY = {
    "Core Curriculum Master Book_cleaned.xlsx": {
        "subject_area": "__master__",
        "curriculum_year": None,
    },
    "math 2560_cleaned.xlsx":    {"subject_area": "คณิตศาสตร์",      "curriculum_year": 2560},
    "science 2560_cleaned.xlsx": {"subject_area": "วิทยาศาสตร์",      "curriculum_year": 2560},
    "geo 2560_cleaned.xlsx":     {"subject_area": "ภูมิศาสตร์",        "curriculum_year": 2560},
    "thai 2551_cleaned.xlsx":    {"subject_area": "ภาษาไทย",           "curriculum_year": 2551},
    "eng 2551_cleaned.xlsx":     {"subject_area": "ภาษาต่างประเทศ",    "curriculum_year": 2551},
    "art 2551_cleaned.xlsx":     {"subject_area": "ศิลปะ",             "curriculum_year": 2551},
    "sport 2551_cleaned.xlsx":   {"subject_area": "สุขศึกษาและพลศึกษา","curriculum_year": 2551},
    "stem 2551_cleaned.xlsx":    {"subject_area": "การงานอาชีพ",        "curriculum_year": 2551},
    "legion 2551_cleaned.xlsx":  {"subject_area": "ศาสนาและวัฒนธรรม",  "curriculum_year": 2551},
}

# ---------------------------------------------------------------------------
# Cleaning Utilities
# ---------------------------------------------------------------------------

_THAI_DIGIT_MAP = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")


def normalize_std_code(code: Optional[str]) -> Optional[str]:
    """
    แปลง standard_code ให้ไม่มีช่องว่าง + เลขฮินดูอารบิก
      "ค 1.1"  → "ค1.1"
      "ว ๒.๑"  → "ว2.1"
    """
    if not code:
        return code
    code = str(code).strip()
    code = code.translate(_THAI_DIGIT_MAP)           # Thai → Arabic digits
    code = re.sub(r"\s+", "", code)                  # strip all whitespace
    return code


def normalize_gid(gid: Optional[str]) -> Optional[str]:
    """Normalize indicator_group_id: strip whitespace + Thai digits."""
    if not gid:
        return gid
    gid = str(gid).strip().translate(_THAI_DIGIT_MAP)
    return gid


def expand_comma_gids(rows: List[Dict], gid_col: str = "indicator_group_id") -> List[Dict]:
    """
    แตก row ที่ indicator_group_id เป็น comma-separated ออกเป็นหลาย row
    เช่น  "ป1_ไทย_ท2.1_G01,ป1_ไทย_ท2.1_G02"  → 2 rows
    """
    expanded: List[Dict] = []
    for row in rows:
        raw_gid = row.get(gid_col) or ""
        parts = [normalize_gid(p) for p in str(raw_gid).split(",") if p.strip()]
        if len(parts) <= 1:
            row[gid_col] = parts[0] if parts else None
            expanded.append(row)
        else:
            for part in parts:
                new_row = dict(row)
                new_row[gid_col] = part
                expanded.append(new_row)
    return expanded


def build_gid_mapping(records: List[Dict]) -> Dict[str, List[str]]:
    """
    Build a mapping from old (possibly duplicated) indicator_group_id to a list of
    unique new ids. New ids are assigned sequentially within the whole standard
    (subject_area, grade_level, standard_code) so that ids never collide across old GIDs.
    """
    # Group by grade + standard only; ignore subject_area variations in the source
    # (e.g., typos like 'วิน์สารสนเทศ' vs 'วิทยาศาสตร์' for the same standard).
    standards: Dict[Tuple[str, str], List[Dict]] = defaultdict(list)
    for r in records:
        key = (
            _safe_str(r.get("grade_level")) or "",
            normalize_std_code(_safe_str(r.get("standard_code"))) or "",
        )
        standards[key].append(r)

    mapping: Dict[str, List[str]] = defaultdict(list)
    for (_grade, _std), group_records in standards.items():
        # Determine common prefix from the first record with a valid old gid
        prefix = None
        for r in group_records:
            old_gid = normalize_gid(_safe_str(r.get("indicator_group_id")))
            if old_gid:
                prefix = re.sub(r"_G\d+$", "", old_gid)
                break
        if not prefix:
            prefix = "GID"

        for idx, r in enumerate(group_records, start=1):
            old_gid = normalize_gid(_safe_str(r.get("indicator_group_id")))
            new_gid = f"{prefix}_G{idx:02d}"
            if old_gid:
                mapping[old_gid].append(new_gid)
    return mapping


def remap_indicators(records: List[Dict], gid_mapping: Dict[str, List[str]]) -> None:
    """In-place update indicator_group_id to the corresponding unique new id."""
    # Track usage index per old_gid to assign new ids in order
    counters: Dict[str, int] = defaultdict(int)
    for r in records:
        old_gid = normalize_gid(_safe_str(r.get("indicator_group_id")))
        if old_gid and old_gid in gid_mapping:
            idx = counters[old_gid]
            r["indicator_group_id"] = gid_mapping[old_gid][idx]
            counters[old_gid] = idx + 1


def expand_and_remap_core_content(records: List[Dict], gid_mapping: Dict[str, List[str]]) -> List[Dict]:
    """
    Expand comma-separated indicator_group_ids and remap each old id to its unique new ids.
    This ensures that core_content rows with comma-separated GIDs are properly expanded
    so each indicator gets its core_content.
    """
    expanded: List[Dict] = []
    expanded_count = 0
    original_count = len(records)
    
    for r in records:
        raw_gid = r.get("indicator_group_id")
        if not raw_gid:
            # Keep row without GID as-is
            expanded.append(r)
            continue
            
        # Split comma-separated GIDs
        raw_gids = str(raw_gid).split(",")
        new_gids: set = set()
        
        for gid in raw_gids:
            gid = normalize_gid(gid)
            if not gid:
                continue
            if gid in gid_mapping:
                new_gids.update(gid_mapping[gid])
            else:
                new_gids.add(gid)
        
        if not new_gids:
            # Keep original row if no valid GID found
            expanded.append(r)
            continue
            
        # Expand row for each new GID
        for new_gid in sorted(new_gids):
            new_row = dict(r)
            new_row["indicator_group_id"] = new_gid
            expanded.append(new_row)
            expanded_count += 1
    
    log.info("    Core content expansion: %d → %d rows (expanded %d times)", 
             original_count, len(expanded), expanded_count)
    return expanded


def bundle_science_cols(row: Dict) -> Dict:
    """
    วิทย์มีคอลัมน์แยก: project_examples, data_sources, use_cases
    มัดรวมเข้า project_examples เดียว ด้วย  " | "
    """
    parts = []
    for col in ("project_examples", "data_sources", "use_cases"):
        val = row.pop(col, None)
        if val and str(val).strip():
            parts.append(str(val).strip())
    combined = " | ".join(parts) if parts else None
    row["project_examples"] = combined
    return row


# ---------------------------------------------------------------------------
# Sheet Readers
# ---------------------------------------------------------------------------

def read_sheet(ws: Any, skip_sheets: set = SKIP_SHEETS) -> Tuple[List[str], List[Dict]]:
    """อ่าน openpyxl worksheet → (headers, list of dicts)."""
    rows_iter = ws.iter_rows(values_only=True)
    headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(next(rows_iter))]
    records: List[Dict] = []
    for row in rows_iter:
        d = dict(zip(headers, row))
        # skip fully-empty rows
        if all(v is None for v in d.values()):
            continue
        records.append(d)
    return headers, records


# ---------------------------------------------------------------------------
# DDL  (SQLite schema)
# ---------------------------------------------------------------------------

DDL_TABLES = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS indicators (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_area        TEXT    NOT NULL,
    strand_number       TEXT,
    strand_name         TEXT,
    standard_code       TEXT    NOT NULL,
    grade_level         TEXT    NOT NULL,
    indicator_number    TEXT,
    indicator_description TEXT,
    indicator_group_id  TEXT,
    source_file         TEXT,
    curriculum_year     INTEGER
);

CREATE INDEX IF NOT EXISTS idx_ind_gid   ON indicators (indicator_group_id);
CREATE INDEX IF NOT EXISTS idx_ind_sub   ON indicators (subject_area, grade_level);
CREATE INDEX IF NOT EXISTS idx_ind_std   ON indicators (standard_code);

CREATE TABLE IF NOT EXISTS core_content (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_area            TEXT    NOT NULL,
    strand_number           TEXT,
    strand_name             TEXT,
    standard_code           TEXT,
    grade_level             TEXT,
    main_topic              TEXT,
    core_content            TEXT,
    technical_keywords      TEXT,
    math_equations          TEXT,
    project_examples        TEXT,
    indicator_group_id      TEXT,
    source_file             TEXT,
    curriculum_year         INTEGER
);

CREATE INDEX IF NOT EXISTS idx_cc_gid    ON core_content (indicator_group_id);
CREATE INDEX IF NOT EXISTS idx_cc_sub    ON core_content (subject_area, grade_level);

CREATE TABLE IF NOT EXISTS standards (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_area    TEXT    NOT NULL,
    strand_number   TEXT,
    strand_name     TEXT,
    standard_code   TEXT    NOT NULL UNIQUE,
    description     TEXT,
    source_file     TEXT,
    curriculum_year INTEGER
);

CREATE TABLE IF NOT EXISTS learner_quality (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_area            TEXT,
    learner_quality_detail  TEXT,
    source_file             TEXT,
    curriculum_year         INTEGER
);

CREATE TABLE IF NOT EXISTS skills_glossary (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_area    TEXT,
    term            TEXT,
    definition      TEXT,
    source_file     TEXT,
    curriculum_year INTEGER
);

CREATE TABLE IF NOT EXISTS curriculum_structure (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_level  TEXT,
    subject_area    TEXT,
    hours_per_year  REAL,
    notes           TEXT,
    source_file     TEXT
);

CREATE TABLE IF NOT EXISTS assessment_governance (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    topic       TEXT,
    detail      TEXT,
    source_file TEXT
);

CREATE TABLE IF NOT EXISTS governance_glossary (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    term        TEXT,
    definition  TEXT,
    source_file TEXT
);
"""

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

# ---------------------------------------------------------------------------
# Inserter helpers
# ---------------------------------------------------------------------------

def _safe_str(v: Any) -> Optional[str]:
    """Convert value to string, handling 'nan', '-', and empty values as None."""
    if v is None:
        return None
    s = str(v).strip()
    # Handle 'nan', '-', and empty strings as None
    if not s or s.lower() in ('nan', '-', 'none', 'null'):
        return None
    return s


def insert_indicators(cur: sqlite3.Cursor, records: List[Dict], meta: Dict) -> int:
    inserted = 0
    for r in records:
        cur.execute("""
            INSERT INTO indicators
              (subject_area, strand_number, strand_name, standard_code,
               grade_level, indicator_number, indicator_description,
               indicator_group_id, source_file, curriculum_year)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (
            _safe_str(r.get("subject_area")) or meta["subject_area"],
            _safe_str(r.get("strand_number")),
            _safe_str(r.get("strand_name")),
            normalize_std_code(_safe_str(r.get("standard_code"))),
            _safe_str(r.get("grade_level")),
            _safe_str(r.get("indicator_number")),
            _safe_str(r.get("indicator_description")),
            normalize_gid(_safe_str(r.get("indicator_group_id"))),
            meta["source_file"],
            meta["curriculum_year"],
        ))
        inserted += 1
    return inserted


def insert_core_content(cur: sqlite3.Cursor, records: List[Dict], meta: Dict,
                        is_science: bool = False) -> int:
    inserted = 0
    for r in records:
        if is_science:
            r = bundle_science_cols(dict(r))

        # normalise column name variant: "project_examples / use_cases" → "project_examples"
        proj = r.get("project_examples") or r.get("project_examples / use_cases")

        cur.execute("""
            INSERT INTO core_content
              (subject_area, strand_number, strand_name, standard_code,
               grade_level, main_topic, core_content, technical_keywords,
               math_equations, project_examples,
               indicator_group_id, source_file, curriculum_year)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            _safe_str(r.get("subject_area")) or meta["subject_area"],
            _safe_str(r.get("strand_number")),
            _safe_str(r.get("strand_name")),
            normalize_std_code(_safe_str(r.get("standard_code"))),
            _safe_str(r.get("grade_level")),
            _safe_str(r.get("main_topic")),
            _safe_str(r.get("core_content")),
            _safe_str(r.get("technical_keywords")),
            _safe_str(r.get("math_equations")),
            _safe_str(proj),
            normalize_gid(_safe_str(r.get("indicator_group_id"))),
            meta["source_file"],
            meta["curriculum_year"],
        ))
        inserted += 1
    return inserted


def insert_standards(cur: sqlite3.Cursor, records: List[Dict], meta: Dict) -> int:
    inserted = 0
    for r in records:
        std_code = normalize_std_code(_safe_str(r.get("standard_code")))
        if not std_code:
            continue
        cur.execute("""
            INSERT OR REPLACE INTO standards
              (subject_area, strand_number, strand_name, standard_code,
               description, source_file, curriculum_year)
            VALUES (?,?,?,?,?,?,?)
        """, (
            _safe_str(r.get("subject_area")) or meta["subject_area"],
            _safe_str(r.get("strand_number")),
            _safe_str(r.get("strand_name")),
            std_code,
            _safe_str(r.get("description") or r.get("standard_description")),
            meta["source_file"],
            meta["curriculum_year"],
        ))
        inserted += 1
    return inserted


def insert_learner_quality(cur: sqlite3.Cursor, records: List[Dict], meta: Dict) -> int:
    inserted = 0
    for r in records:
        detail = _safe_str(r.get("learner_quality_detail") or r.get("learner_quality"))
        if not detail:
            continue
        cur.execute("""
            INSERT INTO learner_quality
              (subject_area, learner_quality_detail, source_file, curriculum_year)
            VALUES (?,?,?,?)
        """, (
            _safe_str(r.get("subject_area")) or meta["subject_area"],
            detail,
            meta["source_file"],
            meta["curriculum_year"],
        ))
        inserted += 1
    return inserted


def insert_glossary(cur: sqlite3.Cursor, records: List[Dict], meta: Dict) -> int:
    inserted = 0
    for r in records:
        term = _safe_str(r.get("term") or r.get("word") or r.get("keyword"))
        defn = _safe_str(r.get("definition") or r.get("meaning") or r.get("description"))
        if not term:
            continue
        cur.execute("""
            INSERT INTO skills_glossary
              (subject_area, term, definition, source_file, curriculum_year)
            VALUES (?,?,?,?,?)
        """, (
            _safe_str(r.get("subject_area")) or meta["subject_area"],
            term, defn,
            meta["source_file"],
            meta["curriculum_year"],
        ))
        inserted += 1
    return inserted


# ---------------------------------------------------------------------------
# Master Book processor
# ---------------------------------------------------------------------------

def process_master_book(wb: Any, cur: sqlite3.Cursor, source_file: str) -> None:
    for sheet_name in wb.sheetnames:
        if sheet_name in SKIP_SHEETS:
            continue
        ws = wb[sheet_name]
        _, records = read_sheet(ws)
        if not records:
            continue

        if sheet_name == "curriculum_structure":
            for r in records:
                cur.execute("""
                    INSERT INTO curriculum_structure
                      (academic_level, subject_area, hours_per_year, notes, source_file)
                    VALUES (?,?,?,?,?)
                """, (
                    _safe_str(r.get("academic_level")),
                    _safe_str(r.get("subject_area")),
                    r.get("hours_per_year"),
                    _safe_str(r.get("notes") or r.get("remark")),
                    source_file,
                ))

        elif sheet_name == "assessment_governance":
            for r in records:
                cur.execute("""
                    INSERT INTO assessment_governance (topic, detail, source_file)
                    VALUES (?,?,?)
                """, (
                    _safe_str(r.get("topic") or r.get("aspect")),
                    _safe_str(r.get("detail") or r.get("description")),
                    source_file,
                ))

        elif sheet_name == "governance_glossary":
            for r in records:
                cur.execute("""
                    INSERT INTO governance_glossary (term, definition, source_file)
                    VALUES (?,?,?)
                """, (
                    _safe_str(r.get("term") or r.get("word")),
                    _safe_str(r.get("definition") or r.get("meaning")),
                    source_file,
                ))

        log.info("  master/%s  → %d rows", sheet_name, len(records))


# ---------------------------------------------------------------------------
# Per-subject file processor
# ---------------------------------------------------------------------------

def process_subject_file(wb: Any, cur: sqlite3.Cursor, fname: str, meta: Dict) -> None:
    meta = {**meta, "source_file": fname}
    is_science = "science" in fname.lower()

    # Read all sheets first so we can build a GID mapping from indicators
    # before expanding/remapping core_content.
    sheet_data: Dict[str, List[Dict]] = {}
    for sheet_name in wb.sheetnames:
        if sheet_name in SKIP_SHEETS:
            log.info("  SKIP %s/%s", fname, sheet_name)
            continue
        ws = wb[sheet_name]
        _, records = read_sheet(ws)
        if records:
            sheet_data[sheet_name] = records

    # Build old_gid -> [new_gid] mapping from indicators sheet
    gid_mapping: Dict[str, List[str]] = {}
    if "indicators" in sheet_data:
        gid_mapping = build_gid_mapping(sheet_data["indicators"])

    for sheet_name, records in sheet_data.items():
        if sheet_name == "indicators":
            remap_indicators(records, gid_mapping)
            n = insert_indicators(cur, records, meta)
            log.info("  %s/indicators      → %d rows", fname, n)

        elif sheet_name == "core_content":
            records = expand_and_remap_core_content(records, gid_mapping)
            n = insert_core_content(cur, records, meta, is_science=is_science)
            log.info("  %s/core_content     → %d rows (expanded)", fname, n)

        elif sheet_name == "standards":
            n = insert_standards(cur, records, meta)
            log.info("  %s/standards        → %d rows", fname, n)

        elif sheet_name == "learner_quality":
            n = insert_learner_quality(cur, records, meta)
            log.info("  %s/learner_quality  → %d rows", fname, n)

        elif sheet_name in ("glossary", "skill", "skills"):
            n = insert_glossary(cur, records, meta)
            log.info("  %s/%s    → %d rows", fname, sheet_name, n)

        else:
            log.debug("  %s/%s   (skip: no handler)", fname, sheet_name)


# ---------------------------------------------------------------------------
# Data Quality Check
# ---------------------------------------------------------------------------

def check_data_completeness(cur: sqlite3.Cursor) -> None:
    """
    Check data completeness: ensure indicators have core_content where expected.
    Report percentage of indicators with core_content by subject and grade.
    """
    log.info("="*60)
    log.info("DATA COMPLETENESS CHECK")
    log.info("="*60)
    
    # Overall statistics
    cur.execute("""
        SELECT 
            COUNT(DISTINCT i.id) as total_indicators,
            COUNT(DISTINCT CASE WHEN c.id IS NOT NULL THEN i.id END) as with_content
        FROM indicators i
        LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
    """)
    total, with_content = cur.fetchone()
    completeness = (with_content / total * 100) if total > 0 else 0
    log.info("Overall: %d/%d indicators have core_content (%.1f%%)", 
             with_content, total, completeness)
    
    # By subject
    cur.execute("""
        SELECT 
            i.subject_area,
            COUNT(DISTINCT i.id) as total_indicators,
            COUNT(DISTINCT CASE WHEN c.id IS NOT NULL THEN i.id END) as with_content
        FROM indicators i
        LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
        GROUP BY i.subject_area
        ORDER BY i.subject_area
    """)
    
    log.info("\nBy Subject:")
    for subject, total, with_content in cur.fetchall():
        completeness = (with_content / total * 100) if total > 0 else 0
        status = "✅" if completeness >= 90 else "⚠️" if completeness >= 70 else "❌"
        log.info("  %s %s: %d/%d (%.1f%%)", status, subject, with_content, total, completeness)
    
    # By grade for foreign language (the problematic subject)
    cur.execute("""
        SELECT 
            i.grade_level,
            COUNT(DISTINCT i.id) as total_indicators,
            COUNT(DISTINCT CASE WHEN c.id IS NOT NULL THEN i.id END) as with_content
        FROM indicators i
        LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
        WHERE i.subject_area = 'ภาษาต่างประเทศ'
        GROUP BY i.grade_level
        ORDER BY i.grade_level
    """)
    
    log.info("\nForeign Language by Grade:")
    for grade, total, with_content in cur.fetchall():
        completeness = (with_content / total * 100) if total > 0 else 0
        status = "✅" if completeness >= 90 else "⚠️" if completeness >= 70 else "❌"
        log.info("  %s %s: %d/%d (%.1f%%)", status, grade, with_content, total, completeness)
    
    log.info("="*60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(obec_dir: Path, db_path: Path) -> None:
    log.info("OBEC ETL  —  dir: %s", obec_dir)
    log.info("           db:  %s", db_path)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Create schema
    cur.executescript(DDL_TABLES)
    con.commit()
    log.info("Schema ready.")

    # Process each file
    for fname, meta in FILE_REGISTRY.items():
        fpath = obec_dir / fname
        if not fpath.exists():
            log.warning("NOT FOUND — %s", fname)
            continue

        log.info("Processing: %s", fname)
        wb = openpyxl.load_workbook(fpath, read_only=True)

        if meta["subject_area"] == "__master__":
            process_master_book(wb, cur, fname)
        else:
            process_subject_file(wb, cur, fname, meta)

        wb.close()
        con.commit()

    # Create aggregated view
    cur.executescript(DDL_VIEW)
    con.commit()
    log.info("View v_indicator_full created.")

    # Check data completeness
    check_data_completeness(cur)

    # Summary
    for tbl in ("indicators", "core_content", "standards",
                "learner_quality", "skills_glossary",
                "curriculum_structure", "assessment_governance", "governance_glossary"):
        n = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        log.info("  %-30s  %6d rows", tbl, n)

    con.close()
    log.info("Done. DB saved → %s", db_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OBEC xlsx → SQLite ETL")
    parser.add_argument(
        "--obec-dir", type=Path, default=DEFAULT_OBEC_DIR,
        help="Path to directory containing *_cleaned.xlsx files",
    )
    parser.add_argument(
        "--db", type=Path, default=DEFAULT_DB_PATH,
        help="Output SQLite database path",
    )
    args = parser.parse_args()
    run(args.obec_dir, args.db)
