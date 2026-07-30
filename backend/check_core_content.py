#!/usr/bin/env python3
"""
Check core content completeness in OBEC database
Investigate why some indicators don't have core_content data
"""

import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "obec" / "obec_curriculum.db"

def check_core_content():
    """Check core content completeness for foreign language ม.1"""
    
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH}")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # First check what views exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='view'")
        views = cursor.fetchall()
        print("Views in database:")
        for v in views:
            print(f"  - {v[0]}")
        print()
        
        # Join tables manually to avoid view issues
        print("Joining indicators and core_content tables manually")
        cursor.execute("""
            SELECT 
                i.indicator_number, 
                i.indicator_description, 
                c.core_content,
                c.main_topic,
                c.technical_keywords
            FROM indicators i
            LEFT JOIN core_content c ON i.indicator_group_id = c.indicator_group_id
            WHERE i.subject_area = 'ภาษาต่างประเทศ' 
            AND i.grade_level = 'ม.1'
            ORDER BY i.indicator_number
        """)
        
        rows = cursor.fetchall()
        
        print(f"Total indicators for ภาษาต่างประเทศ ม.1: {len(rows)}")
        print()
        
        with_content = 0
        without_content = 0
        
        for row in rows:
            indicator_num, description, core_content, main_topics, keywords = row
            
            has_core = bool(core_content and core_content.strip())
            has_topics = bool(main_topics and main_topics.strip())
            has_keywords = bool(keywords and keywords.strip())
            
            if has_core:
                with_content += 1
                status = "✅"
            else:
                without_content += 1
                status = "❌"
            
            print(f"{status} {indicator_num}: {description[:60]}...")
            if has_core:
                print(f"   Core content: {core_content[:50]}...")
            if has_topics:
                print(f"   Main topics: {main_topics[:50]}...")
            if has_keywords:
                print(f"   Keywords: {keywords[:50]}...")
            print()
        
        print(f"Summary:")
        print(f"  With core content: {with_content}")
        print(f"  Without core content: {without_content}")
        if len(rows) > 0:
            print(f"  Completeness: {with_content/len(rows)*100:.1f}%")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    check_core_content()
