#!/usr/bin/env python3
"""
Direct SQL migration for adding user_id to teachers table
"""

import sys
import os
from pathlib import Path

def run_migration():
    """Run migration using direct SQL"""
    
    print("🔧 Running migration: add_user_id_to_teachers")
    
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
        
        # Check if column already exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'teachers' 
                AND column_name = 'user_id'
            )
        """)
        column_exists = cursor.fetchone()[0]
        
        if column_exists:
            print("⚠️  Column 'user_id' already exists in teachers table")
            print("✅ Migration already applied")
            cursor.close()
            conn.close()
            return True
        
        # Add column
        print("📝 Adding user_id column to teachers table...")
        cursor.execute("""
            ALTER TABLE teachers 
            ADD COLUMN user_id UUID REFERENCES users(id) ON DELETE SET NULL
        """)
        print("✅ Column added")
        
        # Add unique constraint
        print("📝 Adding unique constraint...")
        cursor.execute("""
            ALTER TABLE teachers 
            ADD CONSTRAINT teachers_user_id_key UNIQUE (user_id)
        """)
        print("✅ Unique constraint added")
        
        # Create index
        print("📝 Creating index...")
        cursor.execute("""
            CREATE INDEX idx_teachers_user_id ON teachers(user_id)
        """)
        print("✅ Index created")
        
        # Verify
        print("🔍 Verifying migration...")
        cursor.execute("""
            SELECT 
                column_name, 
                data_type, 
                is_nullable,
                column_default
            FROM information_schema.columns 
            WHERE table_name = 'teachers' 
            AND column_name = 'user_id'
        """)
        result = cursor.fetchone()
        
        if result:
            print("✅ Migration verified:")
            print(f"   Column: {result[0]}")
            print(f"   Type: {result[1]}")
            print(f"   Nullable: {result[2]}")
        else:
            print("❌ Verification failed")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ Migration completed successfully!")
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
    print("🚀 Direct SQL Migration")
    print("=" * 60)
    print()
    
    success = run_migration()
    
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
