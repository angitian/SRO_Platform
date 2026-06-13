import sqlite3

conn = sqlite3.connect('obec/obec_curriculum.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Tables:', [t[0] for t in tables])

# Get indicators table schema
if 'indicators' in [t[0] for t in tables]:
    cursor.execute('PRAGMA table_info(indicators)')
    columns = cursor.fetchall()
    print('indicators columns:', [c[1] for c in columns])

# Get core_content table schema
if 'core_content' in [t[0] for t in tables]:
    cursor.execute('PRAGMA table_info(core_content)')
    columns = cursor.fetchall()
    print('core_content columns:', [c[1] for c in columns])

conn.close()
