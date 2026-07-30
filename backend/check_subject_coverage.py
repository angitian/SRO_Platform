#!/usr/bin/env python3
"""
Check subject coverage in Excel files vs Database vs Frontend
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"
OBEC_DIR = Path(__file__).parent.parent / "obec"

def check_subject_coverage():
    """Check which subjects are in Excel files, database, and frontend"""
    
    # Excel files in obec directory
    excel_files = {
        'math': 'math 2560_cleaned.xlsx',
        'science': 'science 2560_cleaned.xlsx',
        'thai': 'thai 2551_cleaned.xlsx',
        'legion': 'legion 2551_cleaned.xlsx',
        'eng': 'eng 2551_cleaned.xlsx',
        'art': 'art 2551_cleaned.xlsx',
        'sport': 'sport 2551_cleaned.xlsx',
        'stem': 'stem 2551_cleaned.xlsx',
        'geo': 'geo 2560_cleaned.xlsx',
    }
    
    print("="*60)
    print("EXCEL FILES IN OBEC DIRECTORY:")
    print("="*60)
    for key, filename in excel_files.items():
        full_path = OBEC_DIR / filename
        exists = "✅" if full_path.exists() else "❌"
        print(f"{exists} {key}: {filename}")
    print()
    
    # Check database for subject areas
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT subject_area FROM indicators ORDER BY subject_area")
    db_subjects = [row[0] for row in cursor.fetchall()]
    
    print("="*60)
    print("SUBJECTS IN DATABASE:")
    print("="*60)
    for subject in db_subjects:
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = ?", (subject,))
        count = cursor.fetchone()[0]
        print(f"  {subject}: {count} indicators")
    print()
    
    # Frontend subject options (from code we saw earlier)
    frontend_subjects = ["คณิตศาสตร์", "วิทยาศาสตร์", "ภาษาไทย", "สังคมศึกษา", "ภาษาต่างประเทศ", "ศิลปะ", "สุขศึกษาและพลศึกษา"]
    
    print("="*60)
    print("FRONTEND SUBJECT OPTIONS:")
    print("="*60)
    for subject in frontend_subjects:
        print(f"  {subject}")
    print()
    
    # Compare
    print("="*60)
    print("COMPARISON:")
    print("="*60)
    
    # Map Excel keys to Thai names
    excel_to_thai = {
        'math': 'คณิตศาสตร์',
        'science': 'วิทยาศาสตร์',
        'thai': 'ภาษาไทย',
        'legion': 'สังคมศึกษา ศาสนา และวัฒนธรรม',
        'eng': 'ภาษาต่างประเทศ',
        'art': 'ศิลปะ',
        'sport': 'สุขศึกษาและพลศึกษา',
        'stem': 'STEM',
        'geo': 'ภูมิศาสตร์',
    }
    
    excel_thai = set(excel_to_thai.values())
    db_set = set(db_subjects)
    frontend_set = set(frontend_subjects)
    
    print(f"Excel files (Thai names): {len(excel_thai)} subjects")
    print(f"Database: {len(db_set)} subjects")
    print(f"Frontend: {len(frontend_set)} subjects")
    print()
    
    print("In Excel but NOT in Frontend:")
    for subject in excel_thai - frontend_set:
        print(f"  ❌ {subject}")
    print()
    
    print("In Database but NOT in Frontend:")
    for subject in db_set - frontend_set:
        print(f"  ❌ {subject}")
    print()
    
    print("In Frontend but NOT in Database:")
    for subject in frontend_set - db_set:
        print(f"  ❌ {subject}")
    print()
    
    conn.close()

if __name__ == "__main__":
    check_subject_coverage()
