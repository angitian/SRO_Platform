#!/usr/bin/env python3
"""
Check Geography data in OBEC database and Excel
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"
EXCEL_PATH = Path(__file__).parent.parent / "obec" / "geo 2560_cleaned.xlsx"

def check_geo_data():
    """Check Geography data in database and Excel"""
    
    print("="*60)
    print("CHECKING GEOGRAPHY DATA")
    print("="*60)
    
    # Check database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area LIKE '%ภูมิศาสตร์%'")
    geo_count = cursor.fetchone()[0]
    print(f"Indicators with 'ภูมิศาสตร์' in subject_area: {geo_count}")
    
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'สังคมศึกษา'")
    social_count = cursor.fetchone()[0]
    print(f"Indicators with 'สังคมศึกษa': {social_count}")
    
    # Check Excel file
    print(f"\nExcel file: {EXCEL_PATH}")
    print(f"Exists: {EXCEL_PATH.exists()}")
    
    if EXCEL_PATH.exists():
        import openpyxl
        wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True)
        print(f"Sheet names: {wb.sheetnames}")
        wb.close()
    
    conn.close()

if __name__ == "__main__":
    check_geo_data()
