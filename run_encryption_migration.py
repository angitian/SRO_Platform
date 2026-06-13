#!/usr/bin/env python3
"""
Apply encryption tables migration to database
"""

import sys
import os
from pathlib import Path

def run_encryption_migration():
    """Run encryption tables migration using direct SQL"""
    
    print("🔧 Running encryption tables migration: add_encryption_tables")
    
    # Try psycopg2 first (synchronous, simpler)
    try:
        import psycopg2
        print("✅ Using psycopg2 for migration")
    except ImportError:
        print("❌ psycopg2 not found, installing...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psycopg2-binary", "--user"])
        import psycopg2
    
    # Get database credentials from environment or defaults
    db_host = os.getenv("DATABASE_HOST", "localhost")
    db_port = os.getenv("DATABASE_PORT", "5432")
    db_user = os.getenv("DATABASE_USER", "postgres")
    db_password = os.getenv("DATABASE_PASSWORD", "pump1979")
    db_name = os.getenv("DATABASE_NAME", "sro_app")
    
    print(f"📋 Connecting to PostgreSQL at {db_host}:{db_port}...")
    print(f"   Database: {db_name}")
    print(f"   User: {db_user}")
    
    try:
        # Connect to database
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            user=db_user,
            password=db_password,
            database=db_name
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        print("✅ Connected to PostgreSQL")
        
        # Add columns to students table
        print("📝 Adding encryption columns to students table...")
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS anonymized_id VARCHAR(50)
            """)
            print("✅ anonymized_id column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  anonymized_id column already exists")
        
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS encrypted_name TEXT
            """)
            print("✅ encrypted_name column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  encrypted_name column already exists")
        
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS encrypted_student_id TEXT
            """)
            print("✅ encrypted_student_id column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  encrypted_student_id column already exists")
        
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS encryption_key_version INTEGER DEFAULT 1
            """)
            print("✅ encryption_key_version column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  encryption_key_version column already exists")
        
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS teacher_id UUID REFERENCES teachers(id)
            """)
            print("✅ teacher_id column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  teacher_id column already exists")
        
        try:
            cursor.execute("""
                ALTER TABLE students 
                ADD COLUMN IF NOT EXISTS school_encryption_key_version INTEGER
            """)
            print("✅ school_encryption_key_version column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  school_encryption_key_version column already exists")
        
        # Create indexes on students
        print("📝 Creating indexes on students table...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_anonymized_id ON students(anonymized_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_teacher_id ON students(teacher_id)")
        print("✅ Indexes created")
        
        # Create teacher_encryption_keys table
        print("📝 Creating teacher_encryption_keys table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teacher_encryption_keys (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                teacher_id UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
                key_hash VARCHAR(64) NOT NULL,
                key_version INTEGER NOT NULL DEFAULT 1,
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                expires_at TIMESTAMP WITH TIME ZONE,
                created_by UUID REFERENCES users(id),
                UNIQUE(teacher_id, key_version)
            )
        """)
        print("✅ Table created")
        
        # Create indexes on teacher_encryption_keys
        print("📝 Creating indexes on teacher_encryption_keys...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_teacher_encryption_keys_teacher ON teacher_encryption_keys(teacher_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_teacher_encryption_keys_active ON teacher_encryption_keys(teacher_id, is_active)")
        print("✅ Indexes created")
        
        # Create school_encryption_keys table
        print("📝 Creating school_encryption_keys table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS school_encryption_keys (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
                key_hash VARCHAR(64) NOT NULL,
                key_version INTEGER NOT NULL DEFAULT 1,
                is_active BOOLEAN NOT NULL DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                expires_at TIMESTAMP WITH TIME ZONE,
                created_by UUID REFERENCES users(id),
                UNIQUE(school_id, key_version)
            )
        """)
        print("✅ Table created")
        
        # Create indexes on school_encryption_keys
        print("📝 Creating indexes on school_encryption_keys...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_encryption_keys_school ON school_encryption_keys(school_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_encryption_keys_active ON school_encryption_keys(school_id, is_active)")
        print("✅ Indexes created")
        
        # Create key_migration_logs table
        print("📝 Creating key_migration_logs table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS key_migration_logs (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                school_id UUID NOT NULL REFERENCES schools(id),
                migration_type VARCHAR(20),
                from_key_type VARCHAR(20),
                to_key_type VARCHAR(20),
                students_migrated INTEGER,
                migrated_by UUID REFERENCES users(id),
                reason TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        print("✅ Table created")
        
        # Verify
        print("🔍 Verifying migration...")
        
        # Check students columns
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.columns 
            WHERE table_name = 'students' AND column_name IN ('anonymized_id', 'encrypted_name', 'encrypted_student_id', 'encryption_key_version', 'teacher_id', 'school_encryption_key_version')
        """)
        students_cols = cursor.fetchone()[0]
        
        # Check teacher_encryption_keys table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'teacher_encryption_keys'
            )
        """)
        tek_exists = cursor.fetchone()[0]
        
        # Check school_encryption_keys table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'school_encryption_keys'
            )
        """)
        sek_exists = cursor.fetchone()[0]
        
        # Check key_migration_logs table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'key_migration_logs'
            )
        """)
        kml_exists = cursor.fetchone()[0]
        
        print("✅ Migration verified:")
        print(f"   Students encryption columns: {students_cols}/6")
        print(f"   Teacher encryption keys table: {tek_exists}")
        print(f"   School encryption keys table: {sek_exists}")
        print(f"   Key migration logs table: {kml_exists}")
        
        if not (students_cols >= 6 and tek_exists and sek_exists and kml_exists):
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ Encryption tables migration completed successfully!")
        print("=" * 60)
        
        return True
        
    except psycopg2.OperationalError as e:
        print("❌ PostgreSQL connection failed")
        print(f"   Error: {e}")
        print("💡 Please check:")
        print("   1. PostgreSQL service is running")
        print("   2. Database credentials are correct")
        print("   3. Database exists")
        return False
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    
    print("=" * 60)
    print("🚀 Encryption Tables Migration")
    print("=" * 60)
    print()
    
    success = run_encryption_migration()
    
    if not success:
        print("\n💡 Troubleshooting:")
        print("   1. Install PostgreSQL: https://www.postgresql.org/download/windows/")
        print("   2. Start PostgreSQL service")
        print("   3. Check if port 5432 is available")
        print("   4. Verify credentials in .env file")
        print("   5. Install required packages: pip install psycopg2-binary")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
