# -*- coding: utf-8 -*-
"""AcademicContext partial-unique-index tests (bace5a2 bug class).

The migration `add_unique_active_academic_contexts` creates:
    CREATE UNIQUE INDEX uq_academic_contexts_owner_active_unique
    ON academic_contexts (owner_id, name, academic_level, grade_level,
                          semester, academic_year) WHERE is_active = true

Two concurrent requests auto-created the same context (classroom "2/1",
0.8ms apart) on 2026-09-20, then `scalar_one_or_none()` 500'd with
"Multiple rows were found". These tests verify the index enforces the
invariant on real PostgreSQL (SQLite has no partial unique index semantics
here and never caught it).
"""
import asyncio

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from plugins.kru.models import AcademicContext, School


async def _make_school_and_owner(db_session) -> tuple:
    user = User(
        email="ctx-owner@example.com",
        username="ctx_owner",
        password_hash="x",
        full_name="Context Owner",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.flush()

    school = School(
        name="Unique Index Test School",
        code="UITS001",
        address="Test",
        province="Bangkok",
    )
    db_session.add(school)
    await db_session.flush()
    return school, user


def _make_context(school, owner) -> AcademicContext:
    return AcademicContext(
        school_id=school.id,
        owner_id=owner.id,
        name="ม.1/1",
        academic_level="lower_secondary",
        subject_area="mathematics",
        grade_level=7,
        semester="1",
        academic_year="2568",
        class_size=30,
        is_active=True,
    )


async def test_duplicate_active_context_rejected(db_session):
    school, owner = await _make_school_and_owner(db_session)

    db_session.add(_make_context(school, owner))
    await db_session.flush()

    db_session.add(_make_context(school, owner))
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


async def test_inactive_context_allows_recreate(db_session):
    """Partial index only guards ACTIVE rows — deactivate, then recreate."""
    school, owner = await _make_school_and_owner(db_session)

    first = _make_context(school, owner)
    db_session.add(first)
    await db_session.flush()

    first.is_active = False
    await db_session.flush()

    second = _make_context(school, owner)
    db_session.add(second)
    await db_session.flush()  # must NOT raise


async def test_different_owner_same_fields_allowed(db_session):
    """The index is per-owner — two teachers may both have 'ม.1/1'."""
    school, owner_a = await _make_school_and_owner(db_session)
    owner_b = User(
        email="ctx-owner-b@example.com",
        username="ctx_owner_b",
        password_hash="x",
        full_name="Owner B",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(owner_b)
    await db_session.flush()

    ctx_a = _make_context(school, owner_a)
    ctx_b = _make_context(school, owner_b)
    db_session.add(ctx_a)
    db_session.add(ctx_b)
    await db_session.flush()  # must NOT raise


async def test_race_duplicate_create_yields_single_row(db_session):
    """The exact production race: two concurrent creates -> exactly 1 row.

    Uses two independent sessions so the IntegrityError path is exercised
    (same-session duplicates behave differently than cross-session races).
    """
    from tests.conftest import TestSessionLocal

    school, owner = await _make_school_and_owner(db_session)
    await db_session.commit()

    async def _insert() -> None:
        async with TestSessionLocal() as session:
            session.add(_make_context(school, owner))
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()

    await asyncio.gather(_insert(), _insert())

    result = await db_session.execute(
        select(AcademicContext).where(AcademicContext.owner_id == owner.id)
    )
    rows = result.scalars().all()
    assert len(rows) == 1, f"expected 1 row after race, got {len(rows)}"


async def test_unique_index_registered(db_session):
    """The partial unique index exists in pg_indexes."""
    async with db_session.bind.connect() as conn:
        idx = await conn.execute(
            text(
                "SELECT 1 FROM pg_indexes "
                "WHERE indexname = 'uq_academic_contexts_owner_active_unique' "
                "AND tablename = 'academic_contexts'"
            )
        )
        assert idx.scalar_one_or_none() == 1
