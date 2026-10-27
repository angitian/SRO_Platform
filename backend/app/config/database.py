"""
Database Configuration for PostgreSQL
"""

import asyncio
from pathlib import Path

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


def _alembic_config() -> "object":
    """Build an Alembic Config pointing at backend/alembic.ini.

    ``script_location`` is set to an absolute path because Alembic resolves
    it against the process CWD (``/app`` inside the Docker image), not the
    ini file's directory — without this the container fails with
    "Path doesn't exist: alembic".
    """
    from alembic.config import Config as AlembicConfig

    backend_root = Path(__file__).resolve().parents[2]
    alembic_ini = backend_root / "alembic.ini"
    cfg = AlembicConfig(str(alembic_ini))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    cfg.set_main_option("script_location", str(backend_root / "alembic"))
    return cfg


def _run_alembic_upgrade():
    """Run ``alembic upgrade head`` (blocking, worker-thread safe)."""
    from alembic import command

    command.upgrade(_alembic_config(), "head")
    logger.info("Alembic migrations applied up to head")


def _run_alembic_stamp_head():
    """Stamp the DB as already at head (used for fresh SQLite baselines)."""
    from alembic import command

    command.stamp(_alembic_config(), "head")
    logger.info("Alembic stamped at head (fresh baseline from models)")


async def create_tables():
    """Apply schema on startup.

    Strategy (user-approved):
    - SQLite dev, fresh database (no tables): build schema directly from the
      models (the legacy 40+ migration history is PostgreSQL-flavoured and
      cannot replay cleanly on SQLite) then stamp Alembic at head so future
      migrations apply normally.
    - SQLite dev, existing database: run ``alembic upgrade head`` — every
      migration guards against missing tables/columns, so only new columns
      are applied.
    - PostgreSQL (prod): always run ``alembic upgrade head`` — RLS policies
      and functions live in migrations, so the full history must replay.
    """
    try:
        is_sqlite = "sqlite" in settings.database_url.lower()
        if is_sqlite:
            async with engine.begin() as conn:
                await conn.execute(text("PRAGMA journal_mode=WAL"))
                await conn.execute(text("PRAGMA synchronous=NORMAL"))
                await conn.execute(text("PRAGMA busy_timeout=3000"))
            logger.info("SQLite WAL mode enabled")

        if is_sqlite:
            # Detect fresh database
            async with engine.begin() as conn:
                result = await conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                )
                existing = {r[0] for r in result.fetchall()}
            if not existing:
                # Ensure every model is registered on Base.metadata before the
                # baseline create_all (mirrors alembic/env.py imports).
                import app.models  # noqa: F401
                import plugins.kru.models  # noqa: F401

                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                logger.info("Fresh SQLite database initialized from models")
                await asyncio.to_thread(_run_alembic_stamp_head)
                return

        await asyncio.to_thread(_run_alembic_upgrade)
        logger.info("Database schema verified via Alembic (head)")
        await _seed_admin_user()
    except Exception as e:
        logger.error(f"Failed to apply database schema: {e}")
        raise


async def _seed_admin_user():
    """Idempotent admin seed on PostgreSQL — mirrors scripts/seed-admin.sh.

    The postgresql-init script defers when the ``users`` table does not exist
    yet (fresh volume), and the manual seed-admin.sh is easy to forget, so a
    fresh deployment can end up with no admin account at all. Seeding here —
    after migrations have created the table — closes that gap. No-op when the
    account (or any 'admin' username) already exists.
    """
    pw = settings.postgres_admin_password
    if not pw:
        logger.warning(
            "POSTGRES_ADMIN_PASSWORD not set — admin seed skipped "
            "(fresh deployments will have no admin account)"
        )
        return
    if len(pw) < 12:
        logger.warning("POSTGRES_ADMIN_PASSWORD < 12 chars — admin seed skipped")
        return
    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
            await conn.execute(
                text(
                    "INSERT INTO users (id, email, username, password_hash, full_name, "
                    "is_active, is_superuser, role, is_deleted, onboarding_completed, created_at) "
                    "SELECT gen_random_uuid(), 'admin@sro.app', 'admin', "
                    "crypt(:pw, gen_salt('bf', 12)), 'System Administrator', "
                    "true, true, 'admin', false, true, NOW() "
                    "WHERE NOT EXISTS (SELECT 1 FROM users "
                    "WHERE email = 'admin@sro.app' OR username = 'admin')"
                ),
                {"pw": pw},
            )
        logger.info("Admin user seed checked (admin@sro.app)")
    except Exception as exc:
        logger.warning("Admin seed skipped: %s", exc)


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
