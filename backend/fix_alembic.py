import os
import psycopg2

db_pass = os.getenv('DATABASE_PASSWORD', '')
conn = psycopg2.connect(host='localhost', dbname='sro_app', user='postgres', password=db_pass)
cur = conn.cursor()

# Drop existing alembic_version table and recreate with wider column
cur.execute("DROP TABLE IF EXISTS alembic_version")
cur.execute("""
    CREATE TABLE alembic_version (
        version_num VARCHAR(64) NOT NULL,
        CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
    )
""")

# Insert all head versions (multiple heads)
heads = [
    'enable_comprehensive_rls_policies',
    'add_curriculum_standards_schema',
    '20240422_add_postgresql_indexes'
]

for version in heads:
    cur.execute("INSERT INTO alembic_version (version_num) VALUES (%s)", (version,))

conn.commit()
print("Stamped alembic_version with heads:", heads)

cur.close()
conn.close()
