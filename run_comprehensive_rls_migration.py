#!/usr/bin/env python3
"""
Apply comprehensive RLS policies migration to database
"""

import sys
import os
from pathlib import Path

def run_comprehensive_rls_migration():
    """Run comprehensive RLS migration using direct SQL"""
    
    print("🔧 Running comprehensive RLS migration")
    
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
        
        # Drop existing RLS policy from Phase 0
        print("📝 Dropping existing RLS policy from Phase 0...")
        cursor.execute("DROP POLICY IF EXISTS students_teacher_policy ON student_performances")
        print("✅ Old policy dropped")
        
        # Policy 1: Admin full access on student_performances
        print("📝 Creating admin_full_access policy...")
        cursor.execute("""
            CREATE POLICY admin_full_access ON student_performances
            FOR ALL
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    WHERE u.id = current_app_user_id() AND u.role = 'admin'
                )
            )
        """)
        print("✅ Policy created")
        
        # Policy 2: School Admin full access in their school
        print("📝 Creating school_admin_full_access policy...")
        cursor.execute("""
            CREATE POLICY school_admin_full_access ON student_performances
            FOR ALL
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    JOIN teachers t ON u.id = t.user_id
                    JOIN students s ON s.school_id = t.school_id
                    WHERE u.id = current_app_user_id()
                      AND u.role = 'school_admin'
                      AND s.id = student_performances.student_id
                )
            )
        """)
        print("✅ Policy created")
        
        # Policy 3: Teacher classroom access (default mode)
        print("📝 Creating teacher_classroom_access policy...")
        cursor.execute("""
            CREATE POLICY teacher_classroom_access ON student_performances
            FOR ALL
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    JOIN teachers t ON u.id = t.user_id
                    JOIN teacher_classroom_assignments tca ON t.id = tca.teacher_id
                    JOIN students s ON s.classroom = tca.classroom
                    WHERE u.id = current_app_user_id()
                      AND u.role = 'teacher'
                      AND s.id = student_performances.student_id
                )
            )
        """)
        print("✅ Policy created")
        
        # Policy 4: Teacher school mode access
        print("📝 Creating teacher_school_mode_access policy...")
        cursor.execute("""
            CREATE POLICY teacher_school_mode_access ON student_performances
            FOR ALL
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    JOIN teachers t ON u.id = t.user_id
                    JOIN schools sch ON t.school_id = sch.id
                    JOIN students s ON s.school_id = sch.id
                    WHERE u.id = current_app_user_id()
                      AND u.role = 'teacher'
                      AND sch.school_mode_enabled = TRUE
                      AND s.id = student_performances.student_id
                )
            )
        """)
        print("✅ Policy created")
        
        # Policy 5: Viewer read-only access
        print("📝 Creating viewer_read_access policy...")
        cursor.execute("""
            CREATE POLICY viewer_read_access ON student_performances
            FOR SELECT
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    WHERE u.id = current_app_user_id() AND u.role = 'viewer'
                )
            )
        """)
        print("✅ Policy created")
        
        # Enable RLS on lesson_plans
        print("📝 Enabling RLS on lesson_plans...")
        cursor.execute("ALTER TABLE lesson_plans ENABLE ROW LEVEL SECURITY")
        print("✅ RLS enabled")
        
        # Policy for teacher's own lessons
        print("📝 Creating teacher_own_lessons policy...")
        cursor.execute("""
            CREATE POLICY teacher_own_lessons ON lesson_plans
            FOR ALL
            USING (teacher_id = (SELECT id FROM teachers WHERE user_id = current_app_user_id()))
        """)
        print("✅ Policy created")
        
        # Policy for school admin lessons
        print("📝 Creating school_admin_lessons policy...")
        cursor.execute("""
            CREATE POLICY school_admin_lessons ON lesson_plans
            FOR ALL
            USING (
                EXISTS (
                    SELECT 1 FROM users u
                    JOIN teachers t ON u.id = t.user_id
                    JOIN schools sch ON t.school_id = sch.id
                    WHERE u.id = current_app_user_id()
                      AND u.role = 'school_admin'
                      AND sch.id = lesson_plans.school_id
                )
            )
        """)
        print("✅ Policy created")
        
        # Policy for admin lessons
        print("📝 Creating admin_lessons policy...")
        cursor.execute("""
            CREATE POLICY admin_lessons ON lesson_plans
            FOR ALL
            USING (
                EXISTS (SELECT 1 FROM users WHERE id = current_app_user_id() AND role = 'admin')
            )
        """)
        print("✅ Policy created")
        
        # Verify
        print("🔍 Verifying migration...")
        
        # Check student_performances policies
        cursor.execute("""
            SELECT COUNT(*) FROM pg_policies 
            WHERE tablename = 'student_performances'
        """)
        sp_policies = cursor.fetchone()[0]
        
        # Check lesson_plans policies
        cursor.execute("""
            SELECT COUNT(*) FROM pg_policies 
            WHERE tablename = 'lesson_plans'
        """)
        lp_policies = cursor.fetchone()[0]
        
        # Check RLS status
        cursor.execute("""
            SELECT relrowsecurity FROM pg_class 
            WHERE relname = 'student_performances'
        """)
        sp_rls = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT relrowsecurity FROM pg_class 
            WHERE relname = 'lesson_plans'
        """)
        lp_rls = cursor.fetchone()[0]
        
        print("✅ Migration verified:")
        print(f"   Student performances policies: {sp_policies}")
        print(f"   Lesson plans policies: {lp_policies}")
        print(f"   Student performances RLS enabled: {sp_rls}")
        print(f"   Lesson plans RLS enabled: {lp_rls}")
        
        if not (sp_policies >= 5 and lp_policies >= 3 and sp_rls and lp_rls):
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ Comprehensive RLS migration completed successfully!")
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
    print("🚀 Comprehensive RLS Migration")
    print("=" * 60)
    print()
    
    success = run_comprehensive_rls_migration()
    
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
