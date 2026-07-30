"""Check document metadata and assessment items in SQLite database"""
import sqlite3
import json
import sys
import os

# Path to SQLite database
db_path = os.path.join(os.path.dirname(__file__), '..', 'backend', 'test.db')

def check_metadata():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get recent documents with metadata
        cursor.execute("""
            SELECT id, filename, doc_metadata, processing_status
            FROM documents 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        docs = cursor.fetchall()
        
        if not docs:
            print("No documents found in database")
            return
        
        print(f"Found {len(docs)} recent documents:\n")
        print("=" * 100)
        
        for doc in docs:
            (id, filename, doc_metadata, processing_status) = doc
            print(f"ID: {id}")
            print(f"Filename: {filename}")
            print(f"Processing Status: {processing_status}")
            
            if doc_metadata:
                try:
                    metadata = json.loads(doc_metadata) if isinstance(doc_metadata, str) else doc_metadata
                    print(f"Metadata:")
                    print(f"  - exam_name: {metadata.get('exam_name', 'N/A')}")
                    print(f"  - exam_type: {metadata.get('exam_type', 'N/A')}")
                    print(f"  - total_items: {metadata.get('total_items', 'N/A')}")
                    print(f"  - linked_plan_id: {metadata.get('linked_plan_id', 'N/A')}")
                    print(f"  - subject_area: {metadata.get('subject_area', 'N/A')}")
                    print(f"  - grade_label: {metadata.get('grade_label', 'N/A')}")
                    print(f"  - exam_title: {metadata.get('exam_title', 'N/A')}")
                    print(f"  - academic_year: {metadata.get('academic_year', 'N/A')}")
                    print(f"  - semester: {metadata.get('semester', 'N/A')}")
                except Exception as e:
                    print(f"Error parsing metadata: {e}")
                    print(f"Raw metadata: {doc_metadata}")
            else:
                print("Metadata: NULL")
            
            print("-" * 100)
        
        # Get assessment items with curriculum_standards
        cursor.execute("""
            SELECT id, title, curriculum_standards, assessed_skills, document_id
            FROM assessment_items 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        items = cursor.fetchall()
        
        print(f"\nFound {len(items)} recent assessment items:\n")
        print("=" * 100)
        
        for item in items:
            (id, title, curriculum_standards, assessed_skills, document_id) = item
            print(f"ID: {id}")
            print(f"Title: {title}")
            print(f"Document ID: {document_id}")
            print(f"Curriculum Standards: {curriculum_standards}")
            print(f"Assessed Skills: {assessed_skills}")
            print("-" * 100)
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    check_metadata()
