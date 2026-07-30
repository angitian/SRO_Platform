#!/usr/bin/env python3
"""
Split grade level "ม.4-6" into separate records for "ม.4", "ม.5", "ม.6"
This script updates the SQLite OBEC database to expand combined grade levels.
"""

import sqlite3
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"

def split_grade_4_6():
    """Split all records with grade_level 'ม.4-6' into 3 separate records"""
    
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH}")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # First, check what records exist with "ม.4-6"
        cursor.execute("""
            SELECT subject_area, grade_level, COUNT(*) as count 
            FROM indicators 
            WHERE grade_level = 'ม.4-6' 
            GROUP BY subject_area, grade_level
        """)
        records = cursor.fetchall()
        
        if not records:
            print("No records found with grade_level 'ม.4-6'")
            return
        
        print("Found records with grade_level 'ม.4-6':")
        for r in records:
            print(f"  {r[0]} - {r[1]}: {r[2]} records")
        
        # Get all records with grade_level 'ม.4-6'
        cursor.execute("""
            SELECT * FROM indicators WHERE grade_level = 'ม.4-6'
        """)
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        
        print(f"\nTotal records to split: {len(rows)}")
        
        # Delete old records
        cursor.execute("DELETE FROM indicators WHERE grade_level = 'ม.4-6'")
        print(f"Deleted {cursor.rowcount} old records")
        
        # Insert new records for each grade level
        inserted_count = 0
        for row in rows:
            row_dict = dict(zip(columns, row))
            
            # Create 3 separate records for ม.4, ม.5, ม.6
            for new_grade in ['ม.4', 'ม.5', 'ม.6']:
                row_dict['grade_level'] = new_grade
                row_dict['id'] = None  # Let autoincrement handle ID
                
                # Insert the new record
                placeholders = ', '.join(['?' for _ in columns])
                columns_str = ', '.join(columns)
                values = [row_dict[col] for col in columns]
                
                cursor.execute(f"""
                    INSERT INTO indicators ({columns_str}) 
                    VALUES ({placeholders})
                """, values)
                inserted_count += 1
        
        conn.commit()
        print(f"Inserted {inserted_count} new records")
        
        # Verify the results
        cursor.execute("""
            SELECT subject_area, grade_level, COUNT(*) as count 
            FROM indicators 
            WHERE grade_level IN ('ม.4', 'ม.5', 'ม.6')
            GROUP BY subject_area, grade_level
            ORDER BY subject_area, grade_level
        """)
        results = cursor.fetchall()
        
        print("\nVerification - New grade level distribution:")
        for r in results:
            print(f"  {r[0]} - {r[1]}: {r[2]} records")
        
        print("\n✅ Grade level split completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"Error: {e}")
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    split_grade_4_6()
