# -*- coding: utf-8 -*-
"""PostgreSQL-native schema & enum tests.

Reproduces the bace5a2 bug class: on SQLite the `documents.processing_status`
enum is a VARCHAR+CHECK so arbitrary strings silently pass; on PostgreSQL it
is a native enum type and an invalid literal (e.g. "verified") raises
InvalidTextRepresentationError -> 500 on the API.
"""
import pytest

from sqlalchemy import text

from app.models.document import Document, ProcessingStatus


async def _enum_type_exists(conn) -> bool:
    """Return True when the native PG enum type for ProcessingStatus exists."""
    row = await conn.execute(
        text(
            "SELECT 1 FROM pg_type WHERE typname = :name "
            "AND typtype = 'e'"
        ),
        {"name": "processingstatus"},
    )
    return row.scalar_one_or_none() is not None


async def test_migrations_applied_not_create_all(db_session):
    """The alembic_version table proves migrations (not create_all) ran."""
    row = await db_session.execute(
        text("SELECT version_num FROM alembic_version")
    )
    assert row.scalar_one() is not None


async def test_processing_status_is_native_pg_enum(db_session):
    """ProcessingStatus must exist as a native PG enum type."""
    async with db_session.bind.connect() as conn:
        assert await _enum_type_exists(conn), (
            "processingstatus enum type missing — migrations did not run?"
        )


async def test_valid_enum_literals_cast(db_session):
    """Every ProcessingStatus value must be a valid member of the enum."""
    async with db_session.bind.connect() as conn:
        for member in ProcessingStatus:
            row = await conn.execute(
                text("SELECT :val::processingstatus"),
                {"val": member.value},
            )
            assert row.scalar_one() == member.value


async def test_invalid_enum_literal_rejected(db_session):
    """An out-of-enum literal must FAIL loudly (the old 'verified' bug).

    SQLite accepted it (VARCHAR); PG must raise InvalidTextRepresentationError
    so callers can never silently store garbage statuses.
    """
    async with db_session.bind.connect() as conn:
        with pytest.raises(Exception) as excinfo:
            await conn.execute(
                text("SELECT 'verified'::processingstatus")
            )
        assert "invalid input value for enum" in str(excinfo.value).lower()


async def test_document_orm_roundtrip_all_statuses(db_session):
    """Insert/read a Document per ProcessingStatus via the ORM."""
    from app.models.project import Project, ProjectStatus, PluginType
    import uuid

    owner_id = uuid.uuid4()
    project = Project(
        name="pg-enum-roundtrip",
        description="test",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
        owner_id=owner_id,
        settings={},
    )
    db_session.add(project)
    await db_session.flush()

    for status in ProcessingStatus:
        doc = Document(
            project_id=project.id,
            filename=f"doc-{status.value}.pdf",
            file_path=f"/tmp/doc-{status.value}.pdf",
            file_hash="0" * 64,
            file_size=10,
            mime_type="application/pdf",
            processing_status=status,
        )
        db_session.add(doc)
        await db_session.flush()
        await db_session.refresh(doc)
        assert doc.processing_status == status
