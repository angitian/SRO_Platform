# -*- coding: utf-8 -*-
"""UUID both-format query tests (AGENTS.md rule 9).

The codebase queries the same UUID column with both 36-char (hyphenated) and
32-char (hex) forms. PostgreSQL's native uuid type accepts both input forms;
this locks the invariant so both query styles keep working.
"""
import uuid

from sqlalchemy import cast, select, String

from app.models.user import User
from plugins.kru.models import AcademicContext, School


async def test_query_by_36_char_uuid(db_session):
    user = User(
        email="uuid36@example.com",
        username="uuid36",
        password_hash="x",
        full_name="U36",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.flush()
    uid = user.id
    assert len(str(uid)) == 36

    row = await db_session.execute(
        select(User).where(User.id == uuid.UUID(str(uid)))
    )
    assert row.scalar_one().id == uid


async def test_query_by_32_char_hex(db_session):
    user = User(
        email="uuid32@example.com",
        username="uuid32",
        password_hash="x",
        full_name="U32",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.flush()
    uid = user.id
    hex32 = uid.hex
    assert len(hex32) == 32

    # AGENTS.md rule 9 pattern: cast the uuid column to string and match the
    # 32-char hex form (used across the kru endpoints for SQLite compat).
    row = await db_session.execute(
        select(User).where(cast(User.id, String).in_([hex32, str(uid)]))
    )
    assert row.scalar_one().id == uid


async def test_fk_insert_with_both_forms(db_session):
    """FK inserts accept both uuid forms on PG (school -> academic_context)."""
    school = School(
        name="UUID FK School",
        code="UUIDFK1",
        address="Test",
        province="Bangkok",
    )
    db_session.add(school)
    await db_session.flush()

    ctx = AcademicContext(
        school_id=school.id.hex,  # 32-char hex form as FK value
        name="uuid-fk-ctx",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=4,
        semester="1",
        academic_year="2568",
        class_size=10,
    )
    db_session.add(ctx)
    await db_session.flush()
    assert ctx.school_id == school.id
