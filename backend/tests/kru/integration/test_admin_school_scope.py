"""
Admin school-switcher API tests (ADR-0021).

A platform-level superuser (role=admin, no Teacher profile) manages any school
via ``?school_id=`` — propagated by the frontend AdminSchoolContext interceptor
and captured by ``get_current_user`` into the request-scoped resolver context.
Non-admin roles may NOT use the parameter to escape their own school.

Uses the staff-directory endpoints (``/api/v1/kru/staff/*``) as the observable
surface — they are the same school-bound resolution path shared by timetable,
govdoc and calendar.
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.user import User
from plugins.kru.models import School, Teacher


async def _school(
    db: AsyncSession, name: str, *, enabled: bool = True, is_active: bool = True
) -> School:
    school = School(
        name=name,
        code=f"AS{uuid.uuid4().hex[:6].upper()}",
        school_mode_enabled=enabled,
        is_active=is_active,
    )
    db.add(school)
    await db.flush()
    return school


async def _teacher(db: AsyncSession, school: School, code: str) -> Teacher:
    teacher = Teacher(
        school_id=school.id,
        first_name="T",
        last_name=code,
        email=f"{code.lower()}_{uuid.uuid4().hex[:6]}@example.com",
        teacher_code=code,
    )
    db.add(teacher)
    await db.flush()
    return teacher


async def _user(db: AsyncSession, role: str, school: School | None = None) -> dict:
    """Create a user (+ optional bound Teacher) and return headers."""
    user = User(
        email=f"{role}_{uuid.uuid4().hex[:6]}@example.com",
        username=f"{role}_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name=f"{role} user",
        is_active=True,
        is_superuser=(role == "admin"),
        role=role,
    )
    db.add(user)
    await db.flush()
    if school is not None:
        db.add(
            Teacher(
                school_id=school.id,
                user_id=user.id,
                first_name="Bound",
                last_name=role,
                email=user.email,
                teacher_code=f"B-{uuid.uuid4().hex[:6]}",
            )
        )
    await db.flush()
    return {
        "id": str(user.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
    }


# ── admin switcher ───────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_admin_without_profile_selects_school(
    client: AsyncClient, db_session: AsyncSession
):
    """The reported bug: super admin with no Teacher profile manages a school
    via ?school_id= — no profile binding demanded."""
    school_a = await _school(db_session, "Scope School A")
    school_b = await _school(db_session, "Scope School B")
    await _teacher(db_session, school_a, "A-T01")
    await _teacher(db_session, school_b, "B-T01")
    admin = await _user(db_session, "admin")  # NO Teacher profile
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/kru/staff/teachers?school_id={school_a.id}",
        headers=admin["headers"],
    )
    assert resp.status_code == 200, resp.text
    codes = {item["teacher_code"] for item in resp.json()["items"]}
    assert "A-T01" in codes
    assert "B-T01" not in codes  # cross-school isolation per selection

    resp_b = await client.get(
        f"/api/v1/kru/staff/teachers?school_id={school_b.id}",
        headers=admin["headers"],
    )
    assert resp_b.status_code == 200
    codes_b = {item["teacher_code"] for item in resp_b.json()["items"]}
    assert "B-T01" in codes_b
    assert "A-T01" not in codes_b


@pytest.mark.asyncio
async def test_admin_no_selection_multiple_schools_gets_prompt(
    client: AsyncClient, db_session: AsyncSession
):
    """Multiple enabled schools + no ?school_id= → 400 "please select" —
    NEVER the old "bind a Teacher profile" message."""
    await _school(db_session, "Multi A")
    await _school(db_session, "Multi B")
    admin = await _user(db_session, "admin")
    await db_session.commit()

    resp = await client.get("/api/v1/kru/staff/teachers", headers=admin["headers"])
    assert resp.status_code == 400, resp.text
    detail = resp.json()["detail"]
    assert "เลือกโรงเรียน" in detail
    assert "ไม่ต้องผูก" in detail  # guidance, not the old profile-binding demand


@pytest.mark.asyncio
async def test_admin_invalid_school_id_rejected(
    client: AsyncClient, db_session: AsyncSession
):
    admin = await _user(db_session, "admin")
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/kru/staff/teachers?school_id={uuid.uuid4()}",
        headers=admin["headers"],
    )
    assert resp.status_code == 400
    assert "ไม่พบโรงเรียน" in resp.json()["detail"]

    resp2 = await client.get(
        "/api/v1/kru/staff/teachers?school_id=not-a-uuid",
        headers=admin["headers"],
    )
    assert resp2.status_code == 400


# ── non-admin: the parameter is ignored — no cross-school access ─────────────
@pytest.mark.asyncio
async def test_school_admin_cannot_escape_own_school(
    client: AsyncClient, db_session: AsyncSession
):
    """A school_admin bound to school A passing ?school_id=<B> still sees A —
    explicit selection is honored only for platform admins."""
    school_a = await _school(db_session, "Bound A")
    school_b = await _school(db_session, "Bound B")
    await _teacher(db_session, school_a, "A-T01")
    await _teacher(db_session, school_b, "B-T01")
    manager = await _user(db_session, "school_admin", school=school_a)
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/kru/staff/teachers?school_id={school_b.id}",
        headers=manager["headers"],
    )
    assert resp.status_code == 200, resp.text
    codes = {item["teacher_code"] for item in resp.json()["items"]}
    assert "A-T01" in codes
    assert "B-T01" not in codes


@pytest.mark.asyncio
async def test_admin_switcher_on_timetable_blocks(
    client: AsyncClient, db_session: AsyncSession
):
    """Same school-bound path on a second module (timetable blocks) — the
    resolver is shared, so ?school_id= works identically."""
    school_a = await _school(db_session, "TT School A")
    await _school(db_session, "TT School B")
    admin = await _user(db_session, "admin")
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/kru/timetable/blocks?school_id={school_a.id}",
        headers=admin["headers"],
    )
    assert resp.status_code == 200, resp.text
