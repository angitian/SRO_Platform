import sqlite3
conn = sqlite3.connect('test.db')
cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cursor.fetchall()]
print("Tables:", tables)
for t in tables:
    try:
        cursor = conn.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"  {t}: {cursor.fetchone()[0]} rows")
    except:
        pass
conn.close()
