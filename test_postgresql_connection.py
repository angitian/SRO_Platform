#!/usr/bin/env python3
"""
Test PostgreSQL connection for Phase 2 preparation
"""

import asyncio
import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

async def test_postgresql_connection():
    """Test PostgreSQL connection using asyncpg"""
    
    print("🔍 Testing PostgreSQL connection...")
    
    try:
        # Import required modules
        import asyncpg
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        from app.config.settings import settings
        
        print("📋 Database Settings:")
        print(f"   Host: {settings.database_host}")
        print(f"   Port: {settings.database_port}")
        print(f"   User: {settings.database_user}")
        print(f"   Database: {settings.database_name}")
        print(f"   Current URL: {settings.database_url}")
        
        # Test 1: Direct asyncpg connection
        print("\n🔌 Test 1: Direct asyncpg connection...")
        
        conn = await asyncpg.connect(
            host=settings.database_host,
            port=settings.database_port,
            user=settings.database_user,
            password=settings.database_password,
            database=settings.database_name,
            timeout=10
        )
        
        # Test basic query
        result = await conn.fetchval("SELECT version()")
        print(f"✅ PostgreSQL version: {result}")
        
        # Test database info
        db_info = await conn.fetchrow("""
            SELECT 
                current_database() as database,
                current_user as user,
                version() as version,
                pg_size_pretty(pg_database_size(current_database())) as size
        """)
        
        print(f"✅ Database Info:")
        print(f"   Database: {db_info['database']}")
        print(f"   User: {db_info['user']}")
        print(f"   Size: {db_info['size']}")
        
        await conn.close()
        
        # Test 2: SQLAlchemy async connection
        print("\n🔌 Test 2: SQLAlchemy async connection...")
        
        # Build PostgreSQL URL
        postgres_url = f"postgresql+asyncpg://{settings.database_user}:{settings.database_password}@{settings.database_host}:{settings.database_port}/{settings.database_name}"
        
        engine = create_async_engine(
            postgres_url,
            echo=True,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle
        )
        
        # Test connection
        async with engine.begin() as conn:
            result = await conn.execute("SELECT 1 as test")
            print(f"✅ SQLAlchemy connection test: {result}")
        
        # Test 3: Session creation
        print("\n🔌 Test 3: Session creation...")
        
        async_session = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        
        async with async_session() as session:
            result = await session.execute("SELECT NOW() as current_time")
            time_result = result.fetchone()
            print(f"✅ Session test - Current time: {time_result[0]}")
        
        await engine.dispose()
        
        print("\n🎉 All PostgreSQL connection tests passed!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Try installing: pip install asyncpg sqlalchemy[asyncio]")
        return False
        
    except asyncpg.exceptions.ConnectionDoesNotExistError:
        print("❌ PostgreSQL connection failed - server not running or not accessible")
        print("💡 Check if PostgreSQL is running and accessible")
        return False
        
    except asyncpg.exceptions.InvalidPasswordError:
        print("❌ PostgreSQL authentication failed - invalid password")
        print("💡 Check database password in settings")
        return False
        
    except asyncpg.exceptions.InvalidCatalogNameError:
        print("❌ PostgreSQL database not found")
        print("💡 Create database or check database name in settings")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

async def test_environment_variables():
    """Test environment variables"""
    
    print("\n🔍 Testing environment variables...")
    
    # Check for .env file
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        print(f"✅ .env file found: {env_file}")
        with open(env_file, 'r') as f:
            print(f"   Contents: {f.read()[:200]}...")
    else:
        print(f"⚠️  .env file not found: {env_file}")
    
    # Check environment variables
    env_vars = [
        'DATABASE_URL',
        'DATABASE_HOST',
        'DATABASE_PORT',
        'DATABASE_USER',
        'DATABASE_PASSWORD',
        'DATABASE_NAME'
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {value[:20]}..." if len(value) > 20 else f"✅ {var}: {value}")
        else:
            print(f"⚠️  {var}: Not set")

async def main():
    """Main test function"""
    
    print("=" * 60)
    print("🚀 PostgreSQL Connection Test for Phase 2")
    print("=" * 60)
    
    # Test environment variables
    await test_environment_variables()
    
    # Test PostgreSQL connection
    success = await test_postgresql_connection()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ PostgreSQL is ready for Phase 2!")
        print("🎯 You can proceed with Phase 2 development")
    else:
        print("❌ PostgreSQL connection failed")
        print("🔧 Please fix the connection issues before starting Phase 2")
        print("\n💡 Common solutions:")
        print("   1. Install PostgreSQL: https://www.postgresql.org/download/")
        print("   2. Start PostgreSQL service")
        print("   3. Create database: CREATE DATABASE sro_app;")
        print("   4. Check .env file configuration")
        print("   5. Install required packages: pip install asyncpg sqlalchemy[asyncio]")
    
    print("=" * 60)
    
    return success

if __name__ == "__main__":
    asyncio.run(main())
