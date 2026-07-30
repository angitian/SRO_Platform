#!/usr/bin/env python3
"""
Fix data discrepancy in OBEC curriculum database
1. Delete garbage data: 'วิน์สารสนเทศ'
2. Merge social studies names: 'สังคมศึกษา' → 'สังคมศึกษา ศาสนา และวัฒนธรรม'
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"

def fix_data_discrepancy():
    """Fix data discrepancy in OBEC database"""
    
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH}")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("="*60)
        print("FIXING DATA DISCREPANCY IN OBEC DATABASE")
        print("="*60)
        
        # Step 1: Delete garbage data
        print("\nStep 1: Deleting garbage data 'วิน์สารสนเทศ'")
        print("-"*60)
        
        # Check before delete
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'วิน์สารสนเทศ'")
        indicators_count = cursor.fetchone()[0]
        print(f"Indicators with 'วิน์สารสนเทศ': {indicators_count}")
        
        cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = 'วิน์สารสนเทศ'")
        core_count = cursor.fetchone()[0]
        print(f"Core content with 'วิน์สารสนเทศ': {core_count}")
        
        # Delete from indicators
        cursor.execute("DELETE FROM indicators WHERE subject_area = 'วิน์สารสนเทศ'")
        deleted_indicators = cursor.rowcount
        print(f"Deleted {deleted_indicators} rows from indicators")
        
        # Delete from core_content
        cursor.execute("DELETE FROM core_content WHERE subject_area = 'วิน์สารสนเทศ'")
        deleted_core = cursor.rowcount
        print(f"Deleted {deleted_core} rows from core_content")
        
        # Step 2: Merge social studies names
        print("\nStep 2: Merging social studies names")
        print("-"*60)
        
        # Check before update
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'สังคมศึกษา'")
        old_indicators_count = cursor.fetchone()[0]
        print(f"Indicators with 'สังคมศึกษา' (before): {old_indicators_count}")
        
        cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = 'สังคมศึกษา'")
        old_core_count = cursor.fetchone()[0]
        print(f"Core content with 'สังคมศึกษา' (before): {old_core_count}")
        
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม'")
        new_indicators_count = cursor.fetchone()[0]
        print(f"Indicators with 'สังคมศึกษา ศาสนา และวัฒนธรรม' (before): {new_indicators_count}")
        
        cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม'")
        new_core_count = cursor.fetchone()[0]
        print(f"Core content with 'สังคมศึกษา ศาสนา และวัฒนธรรม' (before): {new_core_count}")
        
        # Update indicators
        cursor.execute("UPDATE indicators SET subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม' WHERE subject_area = 'สังคมศึกษา'")
        updated_indicators = cursor.rowcount
        print(f"Updated {updated_indicators} rows in indicators")
        
        # Update core_content
        cursor.execute("UPDATE core_content SET subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม' WHERE subject_area = 'สังคมศึกษา'")
        updated_core = cursor.rowcount
        print(f"Updated {updated_core} rows in core_content")
        
        # Commit changes
        conn.commit()
        print("\n✅ Changes committed successfully")
        
        # Verification report
        print("\n" + "="*60)
        print("VERIFICATION REPORT")
        print("="*60)
        
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม'")
        final_indicators = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = 'สังคมศึกษา ศาสนา และวัฒนธรรม'")
        final_core = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'สังคมศึกษา'")
        remaining_old_indicators = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM core_content WHERE subject_area = 'สังคมศึกษา'")
        remaining_old_core = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM indicators WHERE subject_area = 'วิน์สารสนเทศ'")
        remaining_garbage = cursor.fetchone()[0]
        
        print(f"\nสังคมศึกษา ศาสนา และวัฒนธรรม:")
        print(f"  Indicators: {final_indicators} rows")
        print(f"  Core content: {final_core} rows")
        
        print(f"\nสังคมศึกษา (old name - should be 0):")
        print(f"  Indicators: {remaining_old_indicators} rows")
        print(f"  Core content: {remaining_old_core} rows")
        
        print(f"\nวิน์สารสนเทศ (garbage - should be 0):")
        print(f"  Indicators: {remaining_garbage} rows")
        
        # Overall summary
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        print(f"Deleted garbage data: {deleted_indicators + deleted_core} rows")
        print(f"Merged social studies: {updated_indicators + updated_core} rows")
        print(f"Total changes: {deleted_indicators + deleted_core + updated_indicators + updated_core} rows")
        
        if remaining_old_indicators == 0 and remaining_old_core == 0 and remaining_garbage == 0:
            print("\n✅ All data discrepancies fixed successfully!")
        else:
            print("\n⚠️ Some issues remain - please check the report above")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    fix_data_discrepancy()
