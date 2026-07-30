import sqlite3

conn = sqlite3.connect('test.db')
cursor = conn.cursor()

# Check tables
cursor.execute('SELECT name FROM sqlite_master WHERE type="table"')
tables = [row[0] for row in cursor.fetchall()]
print('Tables:', tables)

# Check kru_sro_relationships table
if 'kru_sro_relationships' in tables:
    cursor.execute('SELECT DISTINCT academic_context_id FROM kru_sro_relationships LIMIT 10')
    academic_context_ids = cursor.fetchall()
    print('academic_context_ids:', academic_context_ids)
    
    cursor.execute('SELECT COUNT(*) FROM kru_sro_relationships')
    total = cursor.fetchone()[0]
    print('Total relationships:', total)
    
    cursor.execute('SELECT COUNT(*) FROM kru_sro_relationships WHERE academic_context_id = "1549c098-1df6-4cad-941e-06cd6eb409cc"')
    filtered = cursor.fetchone()[0]
    print('Filtered by courseId:', filtered)
else:
    print('kru_sro_relationships table not found')

conn.close()
