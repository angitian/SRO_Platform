#!/usr/bin/env python3
"""
Check STEM data in OBEC database
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"

def check_stem_data():
    """Check STEM data in database"""
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("="*60)
    print("CHECKING STEM DATA IN DATABASE")
    print("="*60)
    
    # Check for STEM subject_area
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area LIKE '%STEM%'")
    stem_count = cursor.fetchone()[0]
    print(f"Indicators with 'STEM' in subject_area: {stem_count}")
    
    # Check for การงานอาชีพและเทคโนโลยี
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'การงานอาชีพและเทคโนโลยี'")
    career_count = cursor.fetchone()[0]
    print(f"Indicators with 'การงานอาชีพและเทคโนโลยี': {career_count}")
    
    # Check for การงานอาชีพ (old name)
    cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'การงานอาชีพ'")
    career_old_count = cursor.fetchone()[0]
    print(f"Indicators with 'การงานอาชีพ' (old name): {career_old_count}")
    
    # List all subject areas
    cursor.execute("SELECT DISTINCT subject_area FROM indicators ORDER BY subject_area")
    subjects = [row[0] for row in cursor.fetchall()]
    print("\nAll subject areas in database:")
    for subject in subjects:
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = ?", (subject,))
        count = cursor.fetchone()[0]
        print(f"  {subject}: {count} indicators")
    
    conn.close()

if __name__ == "__main__":
    check_stem_data()
