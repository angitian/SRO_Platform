"""Check assessment items in SQLite database"""
import sqlite3
import json
import sys
import os

# Path to SQLite database
db_path = os.path.join(os.path.dirname(__file__), '..', 'backend', 'test.db')

def check_assessment_items():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get recent assessment items
        cursor.execute("""
            SELECT id, title, question_text, question_type, options, correct_answer, 
                   difficulty_level, cognitive_demand, curriculum_standards, assessed_skills, document_id
            FROM assessment_items 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        items = cursor.fetchall()
        
        if not items:
            print("No assessment items found in database")
            return
        
        print(f"Found {len(items)} recent assessment items:\n")
        print("=" * 100)
        
        for item in items:
            (id, title, question_text, question_type, options, correct_answer, 
             difficulty_level, cognitive_demand, curriculum_standards, assessed_skills, document_id) = item
            
            print(f"ID: {id}")
            print(f"Title: {title}")
            print(f"Question Type: {question_type}")
            print(f"Document ID: {document_id}")
            print(f"Options: {options}")
            print(f"Correct Answer: {correct_answer}")
            print(f"Difficulty Level: {difficulty_level}")
            print(f"Cognitive Demand: {cognitive_demand}")
            print(f"Curriculum Standards: {curriculum_standards}")
            print(f"Assessed Skills: {assessed_skills}")
            print("-" * 100)
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    check_assessment_items()
