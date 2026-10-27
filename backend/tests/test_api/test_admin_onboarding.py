"""Super-admin school onboarding flow — POST /admin/schools + /admin/school-admins.

Covers the real-world bootstrap path: super admin creates a school, provisions
a school admin bound to it (User + Teacher in one transaction, temp password
returned once), and scope/permission guards hold.
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from plugins.kru.models import School, Teacher
from app.models.user import User


# ── POST /admin/schools ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_school_auto_code_and_mode(client: AsyncClient, admin_auth_headers: dict):
    resp = await client.post(
        "/api/v1/admin/schools",
        json={"name": "Onboarding Test School", "school_mode_enabled": True},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 201, resp.text
    school = resp.json()["school"]
    assert school["name"] == "Onboarding Test School"
    assert school["code"].startswith("STU") and len(school["code"]) == 7
    assert school["school_mode_enabled"] is True


@pytest.mark.asyncio
async def test_create_school_explicit_code(client: AsyncClient, admin_auth_headers: dict):
    resp = await client.post(
        "/api/v1/admin/schools",
        json={"name": "Explicit Code School", "code": "MYCODE01"},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["school"]["code"] == "MYCODE01"
    assert resp.json()["school"]["school_mode_enabled"] is False


@pytest.mark.asyncio
async def test_create_school_duplicate_name_rejected(client: AsyncClient, admin_auth_headers: dict):
    body = {"name": "Duplicate Name School"}
    r1 = await client.post("/api/v1/admin/schools", json=body, headers=admin_auth_headers)
    assert r1.status_code == 201
    r2 = await client.post("/api/v1/admin/schools", json=body, headers=admin_auth_headers)
    assert r2.status_code == 400


@pytest.mark.asyncio
async def test_create_school_duplicate_code_rejected(client: AsyncClient, admin_auth_headers: dict):
    body = {"name": "Code Owner", "code": "DUPE01"}
    r1 = await client.post("/api/v1/admin/schools", json=body, headers=admin_auth_headers)
    assert r1.status_code == 201
    r2 = await client.post(
        "/api/v1/admin/schools",
        json={"name": "Code Thief", "code": "DUPE01"},
        headers=admin_auth_headers,
    )
    assert r2.status_code == 400


@pytest.mark.asyncio
async def test_create_school_forbidden_for_non_admin(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/api/v1/admin/schools",
        json={"name": "Should Not Exist School"},
        headers=auth_headers,
    )
    assert resp.status_code in (401, 403)


# ── POST /admin/school-admins ─────────────────────────────────────────────────

async def _mk_school(client: AsyncClient, headers: dict, name: str = "Admin Target School") -> str:
    resp = await client.post("/api/v1/admin/schools", json={"name": name}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["school"]["id"]


@pytest.mark.asyncio
async def test_create_school_admin_atomic(
    client: AsyncClient, admin_auth_headers: dict, db_session
):
    school_id = await _mk_school(client, admin_auth_headers)
    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": school_id,
            "full_name": "School Admin One",
            "email": "schooladmin1@example.com",
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["role"] == "school_admin"
    assert data["email"] == "schooladmin1@example.com"
    assert data["school_id"] == school_id
    assert data["username"]  # auto-derived
    pw = data["temp_password"]
    assert len(pw) == 12
    assert any(c.isupper() for c in pw) and any(c.islower() for c in pw) and any(c.isdigit() for c in pw)

    # Atomic binding: User + Teacher row in the same school.
    user = (
        await db_session.execute(select(User).where(User.id == uuid.UUID(data["user_id"])))
    ).scalar_one()
    assert user.role == "school_admin" and not user.is_superuser
    teacher = (
        await db_session.execute(select(Teacher).where(Teacher.user_id == user.id))
    ).scalar_one()
    assert str(teacher.school_id) == school_id
    assert teacher.email == "schooladmin1@example.com"


@pytest.mark.asyncio
async def test_create_school_admin_claims_unlinked_teacher(
    client: AsyncClient, admin_auth_headers: dict, db_session
):
    """If the email already exists as an unlinked Teacher (imported roster),
    the endpoint claims that row instead of failing on Teacher.email unique."""
    school_id = await _mk_school(client, admin_auth_headers, "Claim Target School")
    orphan = Teacher(
        school_id=uuid.UUID(school_id),
        user_id=None,
        first_name="Roster",
        last_name="Admin",
        email="roster.admin@example.com",
    )
    db_session.add(orphan)
    await db_session.commit()

    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": school_id,
            "full_name": "Roster Admin",
            "email": "roster.admin@example.com",
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 201, resp.text
    teacher = (
        await db_session.execute(select(Teacher).where(Teacher.email == "roster.admin@example.com"))
    ).scalar_one()
    assert str(teacher.user_id) == resp.json()["user_id"]


@pytest.mark.asyncio
async def test_create_school_admin_duplicate_user_email_rejected(
    client: AsyncClient, admin_auth_headers: dict, test_user: dict
):
    school_id = await _mk_school(client, admin_auth_headers, "Dup Email School")
    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": school_id,
            "full_name": "Impostor",
            "email": test_user["email"],
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_school_admin_missing_school(client: AsyncClient, admin_auth_headers: dict):
    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": str(uuid.uuid4()),
            "full_name": "Nobody",
            "email": "nobody@example.com",
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_school_admin_forbidden_for_non_admin(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": str(uuid.uuid4()),
            "full_name": "Hacker",
            "email": "hacker@example.com",
        },
        headers=auth_headers,
    )
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_school_admin_scope_resolves_to_bound_school(
    client: AsyncClient, admin_auth_headers: dict, db_session
):
    """The Teacher binding created by the endpoint is what resolve_school_scope
    uses — verify a fresh school_admin resolves to their school, not a guess."""
    from app.services.school_context import resolve_school_scope

    school_id = await _mk_school(client, admin_auth_headers, "Scoped School")
    resp = await client.post(
        "/api/v1/admin/school-admins",
        json={
            "school_id": school_id,
            "full_name": "Scoped Admin",
            "email": "scoped.admin@example.com",
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 201, resp.text

    resolved, err = await resolve_school_scope(
        db_session, uuid.UUID(resp.json()["user_id"]), "school_admin"
    )
    assert err is None
    assert str(resolved) == school_id
