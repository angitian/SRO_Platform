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

# ── Idempotent DDL guards ─────────────────────────────────────────────────────
# PRODUCTION FIX: several legacy migrations replay CREATE TABLE / ADD COLUMN /
# DROP COLUMN / CREATE INDEX statements against objects that already exist on
# a fresh PostgreSQL volume (the core plugin tables are created by
# `add_kru_plugin_tables` from the current models, so later "add column"
# migrations would fail with duplicate-column errors). These wrappers skip a
# DDL statement when its target already exists, making the whole chain
# replayable on a fresh DB without editing every migration. Behaviour on
# existing DBs is unchanged (Alembic only runs unapplied migrations, and the
# guards are no-ops when the object does not exist yet).
import logging
from alembic import op
from alembic.operations import Operations
import sqlalchemy as sa

_ops_log = logging.getLogger("alembic.runtime.idempotent")

_orig_create_table = Operations.create_table
_orig_add_column = Operations.add_column
_orig_drop_column = Operations.drop_column
_orig_create_index = Operations.create_index
_orig_drop_index = Operations.drop_index
_orig_alter_column = Operations.alter_column


def _insp():
    return sa.inspect(op.get_bind())


def _idempotent_create_table(self, table_name, *args, **kwargs):
    if _insp().has_table(table_name):
        _ops_log.warning("create_table skipped (already exists): %s", table_name)
        return None
    return _orig_create_table(self, table_name, *args, **kwargs)


def _idempotent_add_column(self, table_name, column, *args, **kwargs):
    insp = _insp()
    if not insp.has_table(table_name):
        _ops_log.warning("add_column skipped (missing table): %s.%s", table_name, column.name)
        return None
    if any(c["name"] == column.name for c in insp.get_columns(table_name)):
        _ops_log.warning("add_column skipped (already exists): %s.%s", table_name, column.name)
        return None
    return _orig_add_column(self, table_name, column, *args, **kwargs)


def _idempotent_drop_column(self, table_name, column_name, *args, **kwargs):
    insp = _insp()
    if not insp.has_table(table_name) or not any(
        c["name"] == column_name for c in insp.get_columns(table_name)
    ):
        _ops_log.warning("drop_column skipped (missing): %s.%s", table_name, column_name)
        return None
    return _orig_drop_column(self, table_name, column_name, *args, **kwargs)


def _idempotent_create_index(self, index_name, table_name, columns, *args, **kwargs):
    insp = _insp()
    if not insp.has_table(table_name):
        _ops_log.warning("create_index skipped (missing table): %s", index_name)
        return None
    if insp.has_table(table_name):
        existing = {i["name"] for i in insp.get_indexes(table_name)}
        existing |= {uc["name"] for uc in insp.get_unique_constraints(table_name)}
        if index_name in existing:
            _ops_log.warning("create_index skipped (already exists): %s", index_name)
            return None
        # Some legacy indexes reference columns that no longer exist in the
        # current schema (e.g. sros.project_id) — skip instead of failing.
        table_cols = {c["name"] for c in insp.get_columns(table_name)}
        for col in columns:
            name = col.name if hasattr(col, "name") else col
            if name not in table_cols:
                _ops_log.warning(
                    "create_index skipped (missing column %s.%s): %s",
                    table_name, name, index_name,
                )
                return None
    return _orig_create_index(self, index_name, table_name, columns, *args, **kwargs)


def _idempotent_drop_index(self, index_name, *args, **kwargs):
    table_name = kwargs.get("table_name")
    if table_name is not None:
        insp = _insp()
        if insp.has_table(table_name):
            existing = {i["name"] for i in insp.get_indexes(table_name)}
            existing |= {uc["name"] for uc in insp.get_unique_constraints(table_name)}
            if index_name not in existing:
                _ops_log.warning("drop_index skipped (missing): %s", index_name)
                return None
    return _orig_drop_index(self, index_name, *args, **kwargs)


def _idempotent_alter_column(self, table_name, column_name, *args, **kwargs):
    insp = _insp()
    if not insp.has_table(table_name) or not any(
        c["name"] == column_name for c in insp.get_columns(table_name)
    ):
        _ops_log.warning("alter_column skipped (missing): %s.%s", table_name, column_name)
        return None
    return _orig_alter_column(self, table_name, column_name, *args, **kwargs)


Operations.create_table = _idempotent_create_table
Operations.add_column = _idempotent_add_column
Operations.drop_column = _idempotent_drop_column
Operations.create_index = _idempotent_create_index
Operations.drop_index = _idempotent_drop_index
Operations.alter_column = _idempotent_alter_column

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
# Guard: when running inside the FastAPI app (alembic upgrade at startup),
# the app already configured root logging (app/config/logging_config.py).
# fileConfig() with alembic.ini would clobber it — root→WARN, replace the
# handler, and disable existing loggers — silently dropping all request
# logs. Only apply alembic.ini logging when running standalone (no root
# handlers configured yet), e.g. manual `alembic upgrade` from the CLI.
if config.config_file_name is not None and not logging.getLogger().handlers:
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
