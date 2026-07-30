"""
Database Configuration for PostgreSQL
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text, event
import logging

from .settings import settings

logger = logging.getLogger(__name__)

# Create async engine for database
if "postgresql" in settings.database_url:
    engine = create_async_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
        pool_recycle=settings.db_pool_recycle,
        echo=settings.debug,
        future=True,
    )
else:
    # SQLite configuration
    engine = create_async_engine(
        settings.database_url,
        echo=settings.debug,
        future=True,
        connect_args={"timeout": 3},
    )

    # Enable foreign keys constraint for SQLite
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Create base class for models
Base = declarative_base()


async def get_db_session() -> AsyncSession:
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def check_database_health() -> dict:
    """Check PostgreSQL database health"""
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            result.fetchone()
        
        return {
            "status": "healthy",
            "database": settings.database_name,
            "host": settings.database_host,
            "port": settings.database_port
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def _ensure_column(conn, table_name: str, column_name: str, column_def: str):
    """Idempotently add a column to a table if it doesn't exist (SQLite/PostgreSQL)."""
    try:
        if "sqlite" in settings.database_url.lower():
            result = await conn.execute(text(f"PRAGMA table_info({table_name})"))
            rows = result.fetchall()
            if not rows:
                return  # table doesn't exist yet
            existing_cols = {row[1] for row in rows}
            if column_name not in existing_cols:
                await conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}"))
                logger.info("Added column %s.%s", table_name, column_name)
        else:
            result = await conn.execute(text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name=:tbl AND column_name=:col"
            ), {"tbl": table_name, "col": column_name})
            if not result.fetchone():
                await conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}"))
                logger.info("Added column %s.%s", table_name, column_name)
    except Exception as exc:
        logger.warning("ensure_column(%s.%s) skipped: %s", table_name, column_name, exc)


async def create_tables():
    """Create all database tables (skip existing ones)"""
    try:
        async with engine.begin() as conn:
            if "sqlite" in settings.database_url.lower():
                await conn.execute(text("PRAGMA journal_mode=WAL"))
                await conn.execute(text("PRAGMA synchronous=NORMAL"))
                await conn.execute(text("PRAGMA busy_timeout=3000"))
                logger.info("SQLite WAL mode enabled")
            await conn.run_sync(Base.metadata.create_all, checkfirst=True)

            # Idempotent column additions (no Alembic needed for dev DB)
            await _ensure_column(conn, "documents", "extracted_text", "TEXT")
            await _ensure_column(conn, "documents", "token_in", "BIGINT")
            await _ensure_column(conn, "documents", "token_out", "BIGINT")
            await _ensure_column(conn, "documents", "cost_thb", "FLOAT")
            await _ensure_column(conn, "teachers", "teacher_code", "VARCHAR(50)")
            await _ensure_column(conn, "teachers", "academic_rank", "VARCHAR(100)")
        logger.info("Database tables created/verified successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise


async def close_database():
    """Close database connections"""
    await engine.dispose()
    logger.info("Database connections closed")


# Database dependency for FastAPI
async def get_db() -> AsyncSession:
    """FastAPI dependency for database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
