#!/usr/bin/env python3
"""
Setup PostgreSQL database for Phase 2
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

async def setup_postgresql_database():
    """Setup PostgreSQL database"""
    
    print("🔧 Setting up PostgreSQL database...")
    
    try:
        import asyncpg
        from app.config.settings import settings
        
        print(f"📋 Connecting to PostgreSQL as admin...")
        
        # Connect to postgres database (default admin database)
        conn = await asyncpg.connect(
            host=settings.database_host,
            port=settings.database_port,
            user=settings.database_user,
            password=settings.database_password,
            database="postgres",  # Default admin database
            timeout=10
        )
        
        print(f"✅ Connected to PostgreSQL admin")
        
        # Check if database exists
        db_exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1", 
            settings.database_name
        )
        
        if db_exists:
            print(f"✅ Database '{settings.database_name}' already exists")
        else:
            # Create database
            await conn.execute(f'CREATE DATABASE "{settings.database_name}"')
            print(f"✅ Created database '{settings.database_name}'")
        
        # Get database info
        db_info = await conn.fetchrow("""
            SELECT 
                current_database() as database,
                current_user as user,
                version() as version
        """)
        
        print(f"✅ Database Info:")
        print(f"   Admin Database: {db_info['database']}")
        print(f"   User: {db_info['user']}")
        
        await conn.close()
        
        # Test connection to the new database
        print(f"\n🔌 Testing connection to '{settings.database_name}'...")
        
        conn = await asyncpg.connect(
            host=settings.database_host,
            port=settings.database_port,
            user=settings.database_user,
            password=settings.database_password,
            database=settings.database_name,
            timeout=10
        )
        
        # Test basic operations
        await conn.execute("CREATE TABLE IF NOT EXISTS test_table (id SERIAL PRIMARY KEY, name TEXT)")
        await conn.execute("INSERT INTO test_table (name) VALUES ('test'), ('test2') ON CONFLICT DO NOTHING")
        result = await conn.fetchval("SELECT COUNT(*) FROM test_table")
        await conn.execute("DROP TABLE IF EXISTS test_table")
        
        print(f"✅ Database operations test passed ({result} records)")
        
        await conn.close()
        
        return True
        
    except asyncpg.exceptions.ConnectionDoesNotExistError:
        print("❌ PostgreSQL connection failed - server not running")
        print("💡 Please start PostgreSQL service")
        return False
        
    except asyncpg.exceptions.InvalidPasswordError:
        print("❌ PostgreSQL authentication failed")
        print("💡 Check password in settings")
        return False
        
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        return False

async def test_with_sqlalchemy():
    """Test with SQLAlchemy"""
    
    print("\n🔌 Testing with SQLAlchemy...")
    
    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        from sqlalchemy import text
        from app.config.settings import settings
        
        # Build PostgreSQL URL
        postgres_url = f"postgresql+asyncpg://{settings.database_user}:{settings.database_password}@{settings.database_host}:{settings.database_port}/{settings.database_name}"
        
        engine = create_async_engine(
            postgres_url,
            echo=False,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle
        )
        
        # Test connection
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ SQLAlchemy connection successful")
            print(f"   Version: {version[:50]}...")
        
        await engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ SQLAlchemy test failed: {e}")
        return False

async def main():
    """Main setup function"""
    
    print("=" * 60)
    print("🚀 PostgreSQL Setup for Phase 2")
    print("=" * 60)
    
    # Setup database
    setup_success = await setup_postgresql_database()
    
    if setup_success:
        # Test with SQLAlchemy
        sqlalchemy_success = await test_with_sqlalchemy()
        
        print("\n" + "=" * 60)
        if sqlalchemy_success:
            print("✅ PostgreSQL setup completed successfully!")
            print("🎯 Ready for Phase 2 development")
        else:
            print("⚠️  Database created but SQLAlchemy test failed")
    else:
        print("\n" + "=" * 60)
        print("❌ PostgreSQL setup failed")
        print("🔧 Please check PostgreSQL installation and configuration")
        print("\n💡 Troubleshooting:")
        print("   1. Install PostgreSQL: https://www.postgresql.org/download/windows/")
        print("   2. Start PostgreSQL service")
        print("   3. Check if port 5432 is available")
        print("   4. Verify credentials in .env file")
    
    print("=" * 60)
    
    return setup_success

if __name__ == "__main__":
    asyncio.run(main())
