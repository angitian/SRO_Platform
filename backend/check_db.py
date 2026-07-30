import os
import psycopg2

db_pass = os.getenv('DATABASE_PASSWORD', '')
conn = psycopg2.connect(host='localhost', dbname='sro_app', user='postgres', password=db_pass)
cur = conn.cursor()

cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
tables = [r[0] for r in cur.fetchall()]
print("Tables:", tables)

cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='users'")
user_cols = [r[0] for r in cur.fetchall()]
print("Users columns:", user_cols)

cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='schools'")
school_cols = [r[0] for r in cur.fetchall()]
print("Schools columns:", school_cols)

cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='teacher_classroom_assignments'")
print("Has teacher_classroom_assignments:", cur.fetchone() is not None)

cur.execute("SELECT version_num FROM alembic_version")
versions = [r[0] for r in cur.fetchall()]
print("Alembic versions:", versions)

cur.close()
conn.close()
