#!/usr/bin/env python3
"""
Apply RLS migration to database
"""

import sys
import os
from pathlib import Path

def run_rls_migration():
    """Run RLS migration using direct SQL"""
    
    print("🔧 Running RLS migration: enable_rls_policies")
    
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
        
        # Create function to get current user ID from session variable
        print("📝 Creating current_app_user_id() function...")
        cursor.execute("""
            CREATE OR REPLACE FUNCTION current_app_user_id() RETURNS UUID AS $$
              SELECT NULLIF(current_setting('app.current_user_id', true), '')::UUID;
            $$ LANGUAGE SQL STABLE;
        """)
        print("✅ Function created")
        
        # Enable RLS on student_performances table
        print("📝 Enabling RLS on student_performances table...")
        cursor.execute("""
            ALTER TABLE student_performances ENABLE ROW LEVEL SECURITY;
        """)
        print("✅ RLS enabled")
        
        # Create RLS policy for teachers
        print("📝 Creating RLS policy for teachers...")
        cursor.execute("""
            CREATE POLICY students_teacher_policy ON student_performances
            FOR SELECT
            USING (
                EXISTS (
                    SELECT 1 FROM teachers t
                    WHERE t.user_id = current_app_user_id()
                    AND t.school_id = (
                        SELECT s.school_id FROM students s
                        WHERE s.id = student_performances.student_id
                    )
                )
            );
        """)
        print("✅ RLS policy created")
        
        # Verify
        print("🔍 Verifying migration...")
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM pg_proc 
                WHERE proname = 'current_app_user_id'
            )
        """)
        func_exists = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT relrowsecurity FROM pg_class 
            WHERE relname = 'student_performances'
        """)
        rls_enabled = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM pg_policy 
                WHERE polname = 'students_teacher_policy'
            )
        """)
        policy_exists = cursor.fetchone()[0]
        
        print("✅ Migration verified:")
        print(f"   Function exists: {func_exists}")
        print(f"   RLS enabled: {rls_enabled}")
        print(f"   Policy exists: {policy_exists}")
        
        if not (func_exists and rls_enabled and policy_exists):
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ RLS migration completed successfully!")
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
    print("🚀 RLS Migration")
    print("=" * 60)
    print()
    
    success = run_rls_migration()
    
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
