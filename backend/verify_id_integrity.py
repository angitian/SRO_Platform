"""Verify ID creation and filtering across all main tables."""
import sqlite3

output = []
conn = sqlite3.connect('test.db')
cursor = conn.cursor()

# 1. Academic contexts
output.append("=== Academic Contexts ===")
cursor.execute("SELECT id, name, project_id FROM academic_contexts WHERE is_active = 1")
ctx_rows = cursor.fetchall()
missing_ctx_project = [row for row in ctx_rows if not row[2]]
output.append(f"Total: {len(ctx_rows)} | Missing project_id: {len(missing_ctx_project)}")
for row in ctx_rows:
    output.append(f"  {row[0]}: name={row[1]} project_id={row[2]}")

# 2. Projects
output.append("\n=== Projects ===")
cursor.execute("SELECT id, name, owner_id FROM projects")
proj_rows = cursor.fetchall()
output.append(f"Total: {len(proj_rows)}")
for row in proj_rows:
    output.append(f"  {row[0]}: name={row[1]} owner_id={row[2]}")

# 3. Documents
output.append("\n=== Documents ===")
cursor.execute("SELECT id, filename, project_id, processing_status FROM documents")
doc_rows = cursor.fetchall()
missing_doc_project = [row for row in doc_rows if not row[2]]
output.append(f"Total: {len(doc_rows)} | Missing project_id: {len(missing_doc_project)}")
for row in doc_rows:
    output.append(f"  {row[0]}: project_id={row[2]} status={row[3]} file={row[1][:40]}")

# 4. Lesson Plans
output.append("\n=== Lesson Plans ===")
cursor.execute("SELECT id, title, academic_context_id, processing_status FROM lesson_plans WHERE is_active = 1")
lp_rows = cursor.fetchall()
missing_lp_ctx = [row for row in lp_rows if not row[2]]
output.append(f"Total: {len(lp_rows)} | Missing academic_context_id: {len(missing_lp_ctx)}")
for row in lp_rows:
    output.append(f"  {row[0]}: ctx_id={row[2]} status={row[3]} title={row[1][:40]}")

# 5. Assessment Items
output.append("\n=== Assessment Items ===")
cursor.execute("SELECT id, lesson_plan_id, document_id, title FROM assessment_items WHERE is_active = 1")
item_rows = cursor.fetchall()
missing_item_links = [row for row in item_rows if not row[1] or not row[2]]
output.append(f"Total: {len(item_rows)} | Missing lesson_plan_id or document_id: {len(missing_item_links)}")
for row in item_rows:
    output.append(f"  {row[0]}: lp_id={row[1]} doc_id={row[2]} title={row[3][:40]}")

# 6. Cross-check: documents per project grouped by project
output.append("\n=== Documents per project ===")
cursor.execute("SELECT project_id, COUNT(*) FROM documents GROUP BY project_id")
for row in cursor.fetchall():
    output.append(f"  project_id={row[0]}: {row[1]} documents")

conn.close()

with open('id_integrity_report.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print("\n".join(output))
