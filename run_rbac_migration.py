#!/usr/bin/env python3
"""
Apply RBAC migration to database
"""

import sys
import os
from pathlib import Path

def run_rbac_migration():
    """Run RBAC migration using direct SQL"""
    
    print("🔧 Running RBAC migration: add_rbac_school_mode")
    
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
        
        # Add role column to users
        print("📝 Adding role column to users table...")
        try:
            cursor.execute("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS role VARCHAR(20) NOT NULL DEFAULT 'teacher'
            """)
            print("✅ Role column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  Role column already exists")
        
        # Add check constraint
        print("📝 Adding role check constraint...")
        try:
            cursor.execute("""
                ALTER TABLE users 
                ADD CONSTRAINT chk_role 
                CHECK (role IN ('admin', 'school_admin', 'teacher', 'viewer'))
            """)
            print("✅ Check constraint added")
        except psycopg2.errors.DuplicateObject:
            print("⚠️  Check constraint already exists")
        
        # Update existing superusers to admin role
        print("📝 Updating superusers to admin role...")
        cursor.execute("UPDATE users SET role = 'admin' WHERE is_superuser = TRUE")
        print("✅ Superusers updated")
        
        # Create teacher_classroom_assignments table
        print("📝 Creating teacher_classroom_assignments table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teacher_classroom_assignments (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                teacher_id UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
                classroom VARCHAR(20) NOT NULL,
                grade_level INTEGER NOT NULL,
                academic_year VARCHAR(10) NOT NULL,
                semester VARCHAR(10),
                is_primary BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                UNIQUE(teacher_id, classroom, academic_year, semester)
            )
        """)
        print("✅ Table created")
        
        # Create indexes
        print("📝 Creating indexes for teacher_classroom_assignments...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_teacher_classroom_teacher ON teacher_classroom_assignments(teacher_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_teacher_classroom_classroom ON teacher_classroom_assignments(classroom)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_teacher_classroom_school ON teacher_classroom_assignments(teacher_id, classroom)")
        print("✅ Indexes created")
        
        # Add school_mode_enabled column to schools
        print("📝 Adding school_mode_enabled column to schools table...")
        try:
            cursor.execute("""
                ALTER TABLE schools 
                ADD COLUMN IF NOT EXISTS school_mode_enabled BOOLEAN NOT NULL DEFAULT false
            """)
            print("✅ Column added")
        except psycopg2.errors.DuplicateColumn:
            print("⚠️  Column already exists")
        
        # Create access_audit_logs table
        print("📝 Creating access_audit_logs table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS access_audit_logs (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id),
                role VARCHAR(20),
                action VARCHAR(50),
                resource_type VARCHAR(50),
                resource_id UUID,
                school_id UUID REFERENCES schools(id),
                classroom VARCHAR(20),
                ip_address VARCHAR(45),
                user_agent TEXT,
                access_granted BOOLEAN,
                denial_reason TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        print("✅ Table created")
        
        # Create indexes for access_audit_logs
        print("📝 Creating indexes for access_audit_logs...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_access_audit_user ON access_audit_logs(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_access_audit_school ON access_audit_logs(school_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_access_audit_created ON access_audit_logs(created_at)")
        print("✅ Indexes created")
        
        # Verify
        print("🔍 Verifying migration...")
        
        # Check role column
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'users' AND column_name = 'role'
            )
        """)
        role_exists = cursor.fetchone()[0]
        
        # Check teacher_classroom_assignments table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'teacher_classroom_assignments'
            )
        """)
        tca_exists = cursor.fetchone()[0]
        
        # Check school_mode_enabled column
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'schools' AND column_name = 'school_mode_enabled'
            )
        """)
        school_mode_exists = cursor.fetchone()[0]
        
        # Check access_audit_logs table
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'access_audit_logs'
            )
        """)
        audit_exists = cursor.fetchone()[0]
        
        print("✅ Migration verified:")
        print(f"   Role column: {role_exists}")
        print(f"   Teacher classroom assignments table: {tca_exists}")
        print(f"   School mode enabled column: {school_mode_exists}")
        print(f"   Access audit logs table: {audit_exists}")
        
        if not (role_exists and tca_exists and school_mode_exists and audit_exists):
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ RBAC migration completed successfully!")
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
    print("🚀 RBAC Migration")
    print("=" * 60)
    print()
    
    success = run_rbac_migration()
    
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
