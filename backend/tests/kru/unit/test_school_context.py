"""
Unit tests for ``resolve_school_scope`` (ADR-0021 — admin school switcher).

Covers the admin branch added so a platform-level superuser can manage any
school WITHOUT a Teacher profile: explicit ``school_id`` selection, bound-
teacher and unique-enabled-school fallbacks, the new "please select a school"
error (replacing the old "please bind a Teacher profile" demand), and the
privilege-escalation guard that ignores explicit selections for non-admins.
"""
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.school_context import resolve_school_scope
from plugins.kru.models import School, Teacher


async def _make_school(
    db: AsyncSession,
    name: str,
    *,
    enabled: bool = False,
    code: str | None = None,
    is_active: bool = True,
) -> School:
    school = School(
        name=name,
        code=code or f"S{uuid.uuid4().hex[:6].upper()}",
        school_mode_enabled=enabled,
        is_active=is_active,
    )
    db.add(school)
    await db.flush()
    return school


async def _make_teacher(db: AsyncSession, school: School, user_id: uuid.UUID) -> Teacher:
    teacher = Teacher(
        school_id=school.id,
        user_id=user_id,
        first_name="T",
        last_name="User",
        email=f"t_{uuid.uuid4().hex[:6]}@example.com",
        teacher_code=f"T-{uuid.uuid4().hex[:6]}",
    )
    db.add(teacher)
    await db.flush()
    return teacher


# ── admin branch ─────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_admin_explicit_school_selection(db_session: AsyncSession):
    """admin + ?school_id=<valid> → that school, no Teacher profile needed."""
    school = await _make_school(db_session, "Chosen School")
    admin_id = uuid.uuid4()  # no Teacher profile at all

    resolved, error = await resolve_school_scope(
        db_session, admin_id, "admin", explicit_school_id=school.id
    )
    assert error is None
    assert resolved == school.id


@pytest.mark.asyncio
async def test_admin_explicit_school_must_be_active(db_session: AsyncSession):
    """admin + ?school_id=<inactive> → clear error."""
    school = await _make_school(db_session, "Dead School", is_active=False)

    resolved, error = await resolve_school_scope(
        db_session, uuid.uuid4(), "admin", explicit_school_id=school.id
    )
    assert resolved is None
    assert "ไม่พบโรงเรียน" in error


@pytest.mark.asyncio
async def test_admin_explicit_nonexistent_school_rejected(db_session: AsyncSession):
    resolved, error = await resolve_school_scope(
        db_session, uuid.uuid4(), "admin", explicit_school_id=uuid.uuid4()
    )
    assert resolved is None
    assert "ไม่พบโรงเรียน" in error


@pytest.mark.asyncio
async def test_admin_multiple_enabled_schools_requires_selection(db_session: AsyncSession):
    """The bug that started ADR-0021: several enabled schools + no selection
    must NOT demand a Teacher profile — it asks for a school choice."""
    await _make_school(db_session, "School A", enabled=True)
    await _make_school(db_session, "School B", enabled=True)

    resolved, error = await resolve_school_scope(db_session, uuid.uuid4(), "admin")
    assert resolved is None
    assert "เลือกโรงเรียน" in error
    assert "ไม่ต้องผูก" in error  # guidance, not a profile-binding demand


@pytest.mark.asyncio
async def test_admin_unique_enabled_school_fallback(db_session: AsyncSession):
    """admin + no selection + exactly one enabled school → resolved
    automatically (single-school UX kept)."""
    school = await _make_school(db_session, "Only School", enabled=True)

    resolved, error = await resolve_school_scope(db_session, uuid.uuid4(), "admin")
    assert error is None
    assert resolved == school.id


@pytest.mark.asyncio
async def test_admin_no_enabled_schools_clear_error(db_session: AsyncSession):
    await _make_school(db_session, "Off School", enabled=False)

    resolved, error = await resolve_school_scope(db_session, uuid.uuid4(), "admin")
    assert resolved is None
    assert "เปิดโหมดโรงเรียน" in error


@pytest.mark.asyncio
async def test_admin_with_bound_teacher_uses_teacher_school(db_session: AsyncSession):
    """admin who is also a teacher (no selection) → their bound school."""
    school = await _make_school(db_session, "Bound School")
    admin_id = uuid.uuid4()
    await _make_teacher(db_session, school, admin_id)

    resolved, error = await resolve_school_scope(db_session, admin_id, "admin")
    assert error is None
    assert resolved == school.id


# ── non-admin: explicit selection is IGNORED (privilege-escalation guard) ────
@pytest.mark.asyncio
async def test_teacher_explicit_school_id_ignored(db_session: AsyncSession):
    """teacher passing ?school_id=<other school> stays bound to their own."""
    own = await _make_school(db_session, "Own School")
    other = await _make_school(db_session, "Other School")
    user_id = uuid.uuid4()
    await _make_teacher(db_session, own, user_id)

    resolved, error = await resolve_school_scope(
        db_session, user_id, "teacher", explicit_school_id=other.id
    )
    assert error is None
    assert resolved == own.id  # NOT `other` — no cross-school access


@pytest.mark.asyncio
async def test_school_admin_explicit_school_id_ignored(db_session: AsyncSession):
    """school_admin can never point itself at a different school either."""
    own = await _make_school(db_session, "Managed School")
    other = await _make_school(db_session, "Foreign School")
    user_id = uuid.uuid4()
    await _make_teacher(db_session, own, user_id)

    resolved, error = await resolve_school_scope(
        db_session, user_id, "school_admin", explicit_school_id=other.id
    )
    assert error is None
    assert resolved == own.id


# ── existing behavior preserved ──────────────────────────────────────────────
@pytest.mark.asyncio
async def test_manager_without_teacher_unique_enabled_fallback(db_session: AsyncSession):
    """school_admin with NO Teacher record → unique enabled school (ADR-0020
    follow-up behavior unchanged)."""
    school = await _make_school(db_session, "Mode School", enabled=True)

    resolved, error = await resolve_school_scope(
        db_session, uuid.uuid4(), "school_admin"
    )
    assert error is None
    assert resolved == school.id


@pytest.mark.asyncio
async def test_manager_multiple_enabled_schools_old_error(db_session: AsyncSession):
    """Non-admin managers still get the "bind a Teacher profile" message —
    the admin switcher is not available to them."""
    await _make_school(db_session, "A", enabled=True)
    await _make_school(db_session, "B", enabled=True)

    resolved, error = await resolve_school_scope(
        db_session, uuid.uuid4(), "school_admin"
    )
    assert resolved is None
    assert "หลายโรงเรียน" in error
    assert "Teacher profile" in error


@pytest.mark.asyncio
async def test_teacher_without_profile_error(db_session: AsyncSession):
    resolved, error = await resolve_school_scope(db_session, uuid.uuid4(), "teacher")
    assert resolved is None
    assert "Teacher profile" in error
