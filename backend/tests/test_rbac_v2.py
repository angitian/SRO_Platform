"""
RBAC v2 Unit Tests (M1 — PLAN_V2_MVP_BUILD.md)

Covers the 3 new roles (mep_head/academic_head/director):
- DB CHECK constraint ck_users_role rejects unknown roles (both PG + SQLite)
- mep_head scope isolation (program_type == 'mep')
- director is read-only (require_write_access rejects)
- require_role accepts the new roles
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import rbac
from app.core.security import hash_password
from app.models.user import User
from plugins.kru.models import School, Teacher

VALID_ROLES = ["admin", "school_admin", "teacher", "viewer", "mep_head", "academic_head", "director"]


@pytest.mark.asyncio
async def test_roles_check_constraint_rejects_unknown_role(db_session: AsyncSession):
    """DB CHECK (ck_users_role) must reject roles outside the 7 (AGENTS 1/6 parity)."""
    bad = User(
        email=f"bad_{uuid.uuid4().hex[:8]}@example.com",
        username=f"bad_{uuid.uuid4().hex[:8]}",
        password_hash=hash_password("Test123!"),
        full_name="Bad Role",
        role="superadmin",
    )
    db_session.add(bad)
    with pytest.raises(Exception):
        await db_session.flush()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_all_7_roles_are_accepted_by_constraint(db_session: AsyncSession):
    """Each of the 7 roles must insert cleanly."""
    for i, role in enumerate(VALID_ROLES):
        u = User(
            email=f"role_{role}_{uuid.uuid4().hex[:6]}@example.com",
            username=f"role_{role}_{uuid.uuid4().hex[:6]}",
            password_hash=hash_password("Test123!"),
            full_name=f"Role {role}",
            role=role,
        )
        db_session.add(u)
        await db_session.flush()
    await db_session.commit()


@pytest.mark.asyncio
async def test_require_role_accepts_new_roles():
    """require_role(['mep_head','academic_head','director']) must be constructible
    and the role checker must admit each new role."""
    for role in ["mep_head", "academic_head", "director"]:
        checker = rbac.require_role([role])
        fake = type("FakeUser", (), {"role": role, "id": uuid.uuid4()})()
        result = await checker(current_user=fake, db=None)
        assert result.role == role


@pytest.mark.asyncio
async def test_require_role_rejects_director_when_not_listed():
    checker = rbac.require_role(["teacher", "school_admin"])

    class FakeUser:
        role = "director"
        id = uuid.uuid4()

    with pytest.raises(Exception):
        await checker(current_user=FakeUser(), db=None)


@pytest.fixture
async def mep_school(db_session: AsyncSession) -> School:
    """Minimal school for mep_head scope tests (test_school lives in test_rbac.py)."""
    school = School(name="MEP Test School", code=f"MEP{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.mark.asyncio
async def test_mep_head_scope_accepts_mep_program(
    db_session: AsyncSession, mep_school, test_user
):
    """mep_head whose Teacher.program_type == 'mep' passes require_mep_head_scope."""
    u_id = uuid.UUID(str(test_user["id"])) if isinstance(test_user, dict) else test_user.id
    user = await db_session.get(User, u_id)
    user.role = "mep_head"
    teacher = Teacher(
        school_id=mep_school.id,
        user_id=u_id,
        first_name="MEP",
        last_name="Head",
        email=test_user["email"],
        employee_id=f"EMP-MEP-{uuid.uuid4().hex[:6]}",
        program_type="mep",
    )
    db_session.add(teacher)
    await db_session.commit()

    class FakeUser:
        role = "mep_head"
        id = u_id

    resolved = await rbac.require_mep_head_scope(current_user=FakeUser(), db=db_session)
    assert resolved is not None
    assert resolved.program_type == "mep"


@pytest.mark.asyncio
async def test_mep_head_scope_rejects_non_mep_program(
    db_session: AsyncSession, mep_school, test_user
):
    """mep_head whose Teacher.program_type == 'regular' is blocked (scope isolation)."""
    u_id = uuid.UUID(str(test_user["id"])) if isinstance(test_user, dict) else test_user.id
    user = await db_session.get(User, u_id)
    user.role = "mep_head"
    teacher = Teacher(
        school_id=mep_school.id,
        user_id=u_id,
        first_name="Regular",
        last_name="Head",
        email=test_user["email"],
        employee_id=f"EMP-REG-{uuid.uuid4().hex[:6]}",
        program_type="regular",
    )
    db_session.add(teacher)
    await db_session.commit()

    class FakeUser:
        role = "mep_head"
        id = u_id

    with pytest.raises(Exception) as exc_info:
        await rbac.require_mep_head_scope(current_user=FakeUser(), db=db_session)
    assert "MEP" in str(exc_info.value)


@pytest.mark.asyncio
async def test_director_rejected_by_require_write_access():
    """director must be read-only: require_write_access rejects it."""
    from fastapi import HTTPException

    class FakeUser:
        role = "director"
        id = uuid.uuid4()

    with pytest.raises(HTTPException) as exc_info:
        await rbac.require_write_access(current_user=FakeUser(), db=None)
    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_academic_head_allowed_to_write():
    """academic_head is a school-manager role: allowed by require_write_access."""
    class FakeUser:
        role = "academic_head"
        id = uuid.uuid4()

    result = await rbac.require_write_access(current_user=FakeUser(), db=None)
    assert result.role == "academic_head"
