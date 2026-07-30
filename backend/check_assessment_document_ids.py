"""
Script to check AssessmentItem document_id distribution using direct database connection
"""
import os
import sys
import sqlite3

# Default to SQLite
db_path = os.path.join(os.path.dirname(__file__), "sro.db")
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
else:
    # Try common locations
    possible_paths = [
        "sro.db",
        "../sro.db",
        "backend/sro.db",
        "data/sro.db",
    ]
    for path in possible_paths:
        if os.path.exists(path):
            db_path = path
            break
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

print("=== AssessmentItem with document_id ===")
cursor.execute("""
    SELECT document_id, COUNT(*) as count
    FROM assessment_items
    WHERE is_active = 1 AND document_id IS NOT NULL
    GROUP BY document_id
""")
items = cursor.fetchall()
print(f"Total distinct documents: {len(items)}")
print(f"Total items: {sum(item[1] for item in items)}")
print()
for item in items:
    print(f"document_id: {item[0]} -> {item[1]} items")

print()
print("=== AssessmentItem without document_id ===")
cursor.execute("""
    SELECT COUNT(*)
    FROM assessment_items
    WHERE is_active = 1 AND document_id IS NULL
""")
no_doc_count = cursor.fetchone()[0]
print(f"Total items without document_id: {no_doc_count}")

print()
print("=== Documents in workspace context ===")
context_id = "fae0cc69-f301-4b41-acbd-3544f444f672"

cursor.execute("""
    SELECT lp.id
    FROM lesson_plans lp
    WHERE lp.academic_context_id = ? AND lp.is_active = 1
""", (context_id,))
lp_ids = [row[0] for row in cursor.fetchall()]
print(f"Lesson plans in context: {len(lp_ids)}")

if lp_ids:
    placeholders = ",".join(["?"] * len(lp_ids))
    cursor.execute(f"""
        SELECT document_id, COUNT(*) as count
        FROM assessment_items
        WHERE lesson_plan_id IN ({placeholders}) AND is_active = 1
        GROUP BY document_id
    """, lp_ids)
    ai_items = cursor.fetchall()
    print(f"Assessment items in context (by document_id):")
    for item in ai_items:
        print(f"  document_id: {item[0]} -> {item[1]} items")

conn.close()
