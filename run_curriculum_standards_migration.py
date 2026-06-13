#!/usr/bin/env python3
"""
Apply curriculum standards migrations to database
"""

import sys
import os
from pathlib import Path

def run_curriculum_standards_migration():
    """Run curriculum standards migrations using direct SQL"""
    
    print("🔧 Running curriculum standards migrations")
    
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
        
        # Migration 1: Create curriculum_standards table
        print("📝 Creating curriculum_standards table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS curriculum_standards (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                standard_code VARCHAR(50) NOT NULL,
                standard_name VARCHAR(500) NOT NULL,
                standard_body VARCHAR(50) NOT NULL,
                subject_area VARCHAR(100),
                grade_level INTEGER,
                strand VARCHAR(200),
                substrand VARCHAR(200),
                description TEXT,
                learning_expectations JSON DEFAULT '[]',
                performance_indicators JSON DEFAULT '[]',
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                CONSTRAINT uq_curriculum_standard UNIQUE (standard_code, standard_body)
            )
        """)
        print("✅ Table created")
        
        # Create indexes on curriculum_standards
        print("📝 Creating indexes on curriculum_standards...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_curriculum_standards_body ON curriculum_standards(standard_body)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_curriculum_standards_subject ON curriculum_standards(subject_area, grade_level)")
        print("✅ Indexes created")
        
        # Migration 2: Create school_curriculum_standards junction table
        print("📝 Creating school_curriculum_standards junction table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS school_curriculum_standards (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                school_id UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
                standard_id UUID NOT NULL REFERENCES curriculum_standards(id) ON DELETE CASCADE,
                is_active BOOLEAN NOT NULL DEFAULT true,
                effective_date DATE NOT NULL DEFAULT CURRENT_DATE,
                expiry_date DATE,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                UNIQUE(school_id, standard_id)
            )
        """)
        print("✅ Table created")
        
        # Create indexes on school_curriculum_standards
        print("📝 Creating indexes on school_curriculum_standards...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_curriculum_standards_school ON school_curriculum_standards(school_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_curriculum_standards_standard ON school_curriculum_standards(standard_id)")
        print("✅ Indexes created")
        
        # Add preferred_standards column to teachers
        print("📝 Adding preferred_standards column to teachers...")
        try:
            cursor.execute("""
                ALTER TABLE teachers 
                ADD COLUMN IF NOT EXISTS preferred_standards JSON DEFAULT '[]'
            """)
            print("✅ Column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  Column already exists")
        
        # Add default_standards column to schools
        print("📝 Adding default_standards column to schools...")
        try:
            cursor.execute("""
                ALTER TABLE schools 
                ADD COLUMN IF NOT EXISTS default_standards JSON DEFAULT '["OBEC", "MOE"]'
            """)
            print("✅ Column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  Column already exists")
        
        # Verify
        print("🔍 Verifying migration...")
        
        # Check curriculum_standards table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'curriculum_standards'
            )
        """)
        cs_exists = cursor.fetchone()[0]
        
        # Check school_curriculum_standards table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'school_curriculum_standards'
            )
        """)
        scs_exists = cursor.fetchone()[0]
        
        # Check teachers column
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'teachers' AND column_name = 'preferred_standards'
            )
        """)
        teachers_col = cursor.fetchone()[0]
        
        # Check schools column
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'schools' AND column_name = 'default_standards'
            )
        """)
        schools_col = cursor.fetchone()[0]
        
        print("✅ Migration verified:")
        print(f"   Curriculum standards table: {cs_exists}")
        print(f"   School curriculum standards table: {scs_exists}")
        print(f"   Teachers preferred_standards column: {teachers_col}")
        print(f"   Schools default_standards column: {schools_col}")
        
        if not (cs_exists and scs_exists and teachers_col and schools_col):
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ Curriculum standards migration completed successfully!")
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
    print("🚀 Curriculum Standards Migration")
    print("=" * 60)
    print()
    
    success = run_curriculum_standards_migration()
    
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
