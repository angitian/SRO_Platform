"""
PostgreSQL Database Utilities for SRO App V2
"""

import asyncio
import logging
from typing import AsyncGenerator, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError, OperationalError

from ..config.database import engine, AsyncSessionLocal
from ..config.settings import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """PostgreSQL database manager with connection pooling and retry logic"""
    
    def __init__(self):
        self.engine = engine
        self.session_factory = AsyncSessionLocal
        self.max_retries = 3
        self.retry_delay = 1.0
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session with error handling"""
        async with self.session_factory() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                logger.error(f"Database session error: {e}")
                raise
            finally:
                await session.close()
    
    async def execute_with_retry(self, operation, *args, **kwargs):
        """Execute database operation with retry logic"""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return await operation(*args, **kwargs)
            except OperationalError as e:
                last_error = e
                logger.warning(f"Database operation failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"Database operation failed after {self.max_retries} attempts")
            except SQLAlchemyError as e:
                last_error = e
                logger.error(f"Database operation failed: {e}")
                break
        
        raise last_error
    
    async def health_check(self) -> Dict[str, Any]:
        """Enhanced PostgreSQL health check"""
        try:
            async with self.engine.begin() as conn:
                # Test basic connection
                result = await conn.execute(text("SELECT 1"))
                await result.fetchone()
                
                # Get PostgreSQL version
                version_result = await conn.execute(text("SELECT version()"))
                version = version_result.scalar()
                
                # Check database size
                size_result = await conn.execute(text(
                    f"SELECT pg_size_pretty(pg_database_size('{settings.database_name}'))"
                ))
                db_size = size_result.scalar()
                
                # Check active connections
                conn_result = await conn.execute(text(
                    "SELECT count(*) FROM pg_stat_activity WHERE state = 'active'"
                ))
                active_connections = conn_result.scalar()
                
                return {
                    "status": "healthy",
                    "database": settings.database_name,
                    "host": settings.database_host,
                    "port": settings.database_port,
                    "version": version,
                    "size": db_size,
                    "active_connections": active_connections,
                    "pool_size": settings.db_pool_size,
                    "max_overflow": settings.db_max_overflow
                }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "database": settings.database_name
            }
    
    async def test_connection(self) -> bool:
        """Test database connection"""
        try:
            health = await self.health_check()
            return health["status"] == "healthy"
        except Exception:
            return False
    
    async def get_connection_pool_info(self) -> Dict[str, Any]:
        """Get connection pool information"""
        pool = self.engine.pool
        return {
            "pool_size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            "invalid": pool.invalid()
        }
    
    async def close_connections(self):
        """Close all database connections"""
        await self.engine.dispose()
        logger.info("Database connections closed")


# Global database manager instance
db_manager = DatabaseManager()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session"""
    async for session in db_manager.get_session():
        yield session


async def init_database():
    """Initialize database with extensions and basic setup"""
    try:
        async with db_manager.engine.begin() as conn:
            # Enable required PostgreSQL extensions
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"pg_trgm\""))
            
            # Set timezone
            await conn.execute(text("SET timezone = 'UTC'"))
            
            logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


async def reset_database():
    """Reset database (for testing purposes)"""
    try:
        async with db_manager.engine.begin() as conn:
            # Drop all tables
            await conn.execute(text("DROP SCHEMA public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
            
            # Re-enable extensions
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"pg_trgm\""))
            
            logger.info("Database reset successfully")
    except Exception as e:
        logger.error(f"Database reset failed: {e}")
        raise


class DatabaseMetrics:
    """Database metrics collector"""
    
    @staticmethod
    async def get_table_sizes() -> Dict[str, str]:
        """Get sizes of all tables"""
        try:
            async with db_manager.engine.begin() as conn:
                result = await conn.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
                    FROM pg_tables 
                    WHERE schemaname = 'public'
                    ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                """))
                
                return {row.tablename: row.size for row in result}
        except Exception as e:
            logger.error(f"Failed to get table sizes: {e}")
            return {}
    
    @staticmethod
    async def get_index_usage() -> Dict[str, Any]:
        """Get index usage statistics"""
        try:
            async with db_manager.engine.begin() as conn:
                result = await conn.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        indexname,
                        idx_scan,
                        idx_tup_read,
                        idx_tup_fetch
                    FROM pg_stat_user_indexes
                    ORDER BY idx_scan DESC
                """))
                
                return [
                    {
                        "schema": row.schemaname,
                        "table": row.tablename,
                        "index": row.indexname,
                        "scans": row.idx_scan,
                        "tuples_read": row.idx_tup_read,
                        "tuples_fetched": row.idx_tup_fetch
                    }
                    for row in result
                ]
        except Exception as e:
            logger.error(f"Failed to get index usage: {e}")
            return []
    
    @staticmethod
    async def get_query_performance() -> Dict[str, Any]:
        """Get query performance statistics"""
        try:
            async with db_manager.engine.begin() as conn:
                result = await conn.execute(text("""
                    SELECT 
                        query,
                        calls,
                        total_time,
                        mean_time,
                        rows
                    FROM pg_stat_statements
                    ORDER BY total_time DESC
                    LIMIT 10
                """))
                
                return [
                    {
                        "query": row.query[:100] + "..." if len(row.query) > 100 else row.query,
                        "calls": row.calls,
                        "total_time": row.total_time,
                        "mean_time": row.mean_time,
                        "rows": row.rows
                    }
                    for row in result
                ]
        except Exception as e:
            logger.error(f"Failed to get query performance: {e}")
            return []


# Utility functions
async def ping_database() -> bool:
    """Simple database ping"""
    return await db_manager.test_connection()


async def get_database_info() -> Dict[str, Any]:
    """Get comprehensive database information"""
    health = await db_manager.health_check()
    pool_info = await db_manager.get_connection_pool_info()
    table_sizes = await DatabaseMetrics.get_table_sizes()
    
    return {
        "health": health,
        "pool": pool_info,
        "tables": table_sizes
    }
