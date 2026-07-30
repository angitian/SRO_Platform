#!/usr/bin/env python3
"""
Import STEM data from stem 2551_cleaned.xlsx only
Appends to existing database without recreating tables
"""

import openpyxl
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"
EXCEL_PATH = Path(__file__).parent.parent / "obec" / "stem 2551_cleaned.xlsx"

# Thai digit map
_THAI_DIGIT_MAP = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

def normalize_std_code(code: Optional[str]) -> Optional[str]:
    """Normalize standard_code"""
    if not code:
        return code
    code = str(code).strip()
    code = code.translate(_THAI_DIGIT_MAP)
    import re
    code = re.sub(r"\s+", "", code)
    return code

def normalize_gid(gid: Optional[str]) -> Optional[str]:
    """Normalize indicator_group_id"""
    if not gid:
        return gid
    gid = str(gid).strip().translate(_THAI_DIGIT_MAP)
    return gid

def _safe_str(v: Any) -> Optional[str]:
    """Convert value to string, handling 'nan', '-', and empty values as None."""
    if v is None:
        return None
    s = str(v).strip()
    if not s or s.lower() in ('nan', '-', 'none', 'null'):
        return None
    return s

def read_sheet(ws: Any) -> tuple:
    """Read openpyxl worksheet → (headers, list of dicts)."""
    rows_iter = ws.iter_rows(values_only=True)
    headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(next(rows_iter))]
    records: List[Dict] = []
    for row in rows_iter:
        d = dict(zip(headers, row))
        if all(v is None for v in d.values()):
            continue
        records.append(d)
    return headers, records

def import_stem_data():
    """Import STEM data from Excel to database"""
    
    if not EXCEL_PATH.exists():
        print(f"Error: Excel file not found at {EXCEL_PATH}")
        return
    
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH}")
        return
    
    print("="*60)
    print("IMPORTING STEM DATA")
    print("="*60)
    print(f"Excel: {EXCEL_PATH}")
    print(f"Database: {DB_PATH}")
    
    # First, delete existing STEM data with old subject_area names
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Delete old STEM data
    cursor.execute("DELETE FROM indicators WHERE subject_area = 'การงานอาชีพ'")
    deleted_indicators = cursor.rowcount
    cursor.execute("DELETE FROM core_content WHERE subject_area = 'การงานอาชีพ'")
    deleted_core = cursor.rowcount
    print(f"Deleted old STEM data: {deleted_indicators} indicators, {deleted_core} core_content")
    
    # Load Excel file
    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True)
    
    subject_area = "การงานอาชีพและเทคโนโลยี"
    curriculum_year = 2551
    source_file = "stem 2551_cleaned.xlsx"
    
    # Read all sheets
    sheet_data: Dict[str, List[Dict]] = {}
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        _, records = read_sheet(ws)
        if records:
            sheet_data[sheet_name] = records
            print(f"  Read {sheet_name}: {len(records)} rows")
    
    # Process indicators
    if "indicators" in sheet_data:
        records = sheet_data["indicators"]
        inserted = 0
        for r in records:
            cursor.execute("""
                INSERT INTO indicators
                  (subject_area, strand_number, strand_name, standard_code,
                   grade_level, indicator_number, indicator_description,
                   indicator_group_id, source_file, curriculum_year)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                subject_area,
                _safe_str(r.get("strand_number")),
                _safe_str(r.get("strand_name")),
                normalize_std_code(_safe_str(r.get("standard_code"))),
                _safe_str(r.get("grade_level")),
                _safe_str(r.get("indicator_number")),
                _safe_str(r.get("indicator_description")),
                normalize_gid(_safe_str(r.get("indicator_group_id"))),
                source_file,
                curriculum_year,
            ))
            inserted += 1
        print(f"  Inserted {inserted} indicators")
    
    # Process core_content
    if "core_content" in sheet_data:
        records = sheet_data["core_content"]
        inserted = 0
        for r in records:
            cursor.execute("""
                INSERT INTO core_content
                  (subject_area, strand_number, strand_name, standard_code,
                   grade_level, main_topic, core_content, technical_keywords,
                   math_equations, project_examples,
                   indicator_group_id, source_file, curriculum_year)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                subject_area,
                _safe_str(r.get("strand_number")),
                _safe_str(r.get("strand_name")),
                normalize_std_code(_safe_str(r.get("standard_code"))),
                _safe_str(r.get("grade_level")),
                _safe_str(r.get("main_topic")),
                _safe_str(r.get("core_content")),
                _safe_str(r.get("technical_keywords")),
                _safe_str(r.get("math_equations")),
                _safe_str(r.get("project_examples")),
                normalize_gid(_safe_str(r.get("indicator_group_id"))),
                source_file,
                curriculum_year,
            ))
            inserted += 1
        print(f"  Inserted {inserted} core_content rows")
    
    # Process standards
    if "standards" in sheet_data:
        records = sheet_data["standards"]
        inserted = 0
        for r in records:
            std_code = normalize_std_code(_safe_str(r.get("standard_code")))
            if not std_code:
                continue
            cursor.execute("""
                INSERT OR REPLACE INTO standards
                  (subject_area, strand_number, strand_name, standard_code,
                   description, source_file, curriculum_year)
                VALUES (?,?,?,?,?,?,?)
            """, (
                subject_area,
                _safe_str(r.get("strand_number")),
                _safe_str(r.get("strand_name")),
                std_code,
                _safe_str(r.get("description") or r.get("standard_description")),
                source_file,
                curriculum_year,
            ))
            inserted += 1
        print(f"  Inserted {inserted} standards")
    
    wb.close()
    conn.commit()
    
    # Verification
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = ?", (subject_area,))
    indicators_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = ?", (subject_area,))
    core_count = cursor.fetchone()[0]
    
    print(f"\n✅ Import completed successfully!")
    print(f"  Indicators: {indicators_count} rows")
    print(f"  Core content: {core_count} rows")
    
    conn.close()

if __name__ == "__main__":
    import_stem_data()
