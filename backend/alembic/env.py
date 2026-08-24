"""
Alembic environment configuration for PostgreSQL async support
"""

import asyncio
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

# Import models and database configuration
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.config.database import Base
from app.config.settings import settings

# ── SQLite compatibility ─────────────────────────────────────────────────────
# Legacy migrations use postgresql.JSONB / UUID defaults that SQLite cannot
# compile. On SQLite we teach the compiler to render JSONB as plain JSON so a
# fresh dev database can replay the full migration history.
if "sqlite" in settings.database_url.lower():
    from sqlalchemy.ext.compiler import compiles
    from sqlalchemy.dialects.postgresql import JSONB, ARRAY

    @compiles(JSONB, "sqlite")
    def _compile_jsonb_sqlite(type_, compiler, **kw):
        return "JSON"

    @compiles(ARRAY, "sqlite")
    def _compile_array_sqlite(type_, compiler, **kw):
        return "JSON"

# Import all models for autogenerate support
# These imports are required for SQLAlchemy metadata to be available
from app.models.user import User  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.document import Document  # noqa: F401
from app.models.text_chunk import TextChunk  # noqa: F401
from app.models.sro import SRO  # noqa: F401
from app.models.entity import Entity  # noqa: F401
from app.models.knowledge_graph import KnowledgeGraph  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def get_url():
    """Get database URL from settings"""
    return settings.database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with connection"""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_object=include_object,
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in async mode"""
    configuration = context.config
    
    # Override URL with PostgreSQL settings
    configuration.set_main_option("sqlalchemy.url", settings.database_url)

    connectable = async_engine_from_config(
        configuration.get_section(configuration.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    Supports both CLI usage (no running loop → asyncio.run) and in-process
    startup via ``app.config.database.create_tables`` (called from inside a
    running event loop → run Alembic on a fresh loop in a worker thread to
    avoid "asyncio.run() cannot be called from a running event loop").
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(run_async_migrations())
        return

    # Called from inside a running event loop — migrate on a worker thread.
    import threading

    outcome: dict = {}

    def _worker() -> None:
        new_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(new_loop)
        try:
            new_loop.run_until_complete(run_async_migrations())
            outcome["ok"] = True
        except Exception as exc:  # pragma: no cover - propagated below
            outcome["err"] = exc
        finally:
            new_loop.close()

    worker = threading.Thread(target=_worker)
    worker.start()
    worker.join()
    if "err" in outcome:
        raise outcome["err"]


def include_object(object, name, type_, reflected, compare_to):
    """Include objects in migrations"""
    if type_ == "table" and name in ["alembic_version"]:
        return False
    return True


def process_revision_directives(context, revision, directives):
    """Process revision directives for PostgreSQL-specific features"""
    # Add PostgreSQL-specific optimizations here if needed
    pass


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
