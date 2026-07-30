import sqlite3

conn = sqlite3.connect('test.db')
cursor = conn.cursor()

# Check academic_context_id format
cursor.execute('SELECT academic_context_id FROM kru_sro_relationships LIMIT 5')
rows = cursor.fetchall()
print('academic_context_id samples:')
for row in rows:
    print(f'  {row[0]} (type: {type(row[0])})')

# Check if it's stored as string or UUID
cursor.execute('PRAGMA table_info(kru_sro_relationships)')
columns = cursor.fetchall()
print('\nColumn types:')
for col in columns:
    if 'academic_context_id' in col[1]:
        print(f'  {col[1]}: {col[2]}')

conn.close()
