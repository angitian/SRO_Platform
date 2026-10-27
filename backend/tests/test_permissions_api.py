"""
Feature Permission Registry API tests (ADR-0021 — หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ).

Covers:
- resolver precedence: built-in default → global row → school override
- CRUD RBAC: global = admin only; school = admin or own-school school_admin
- matrix view scoping (school_admin forced to own school)
- require_feature enforcement on staff-directory (deny via registry → 403)
- /permissions/effective for the FE gate

Same fixture pattern as tests/kru/integration (shared db_session override).
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from plugins.kru.models import School, Teacher


@pytest.fixture
async def pm_school(db_session: AsyncSession) -> School:
    school = School(name="Perm School", code=f"PM{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def pm_other_school(db_session: AsyncSession) -> School:
    school = School(name="Other School", code=f"OT{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


def _make_user(db: AsyncSession, email: str, role: str) -> User:
    user = User(
        email=email,
        username=email.split("@")[0],
        password_hash=hash_password("Test123!"),
        full_name=f"PM {role}",
        is_active=True,
        role=role,
    )
    db.add(user)
    return user


def _auth(user: User) -> dict:
    from app.core.security import create_access_token
    return {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"}


@pytest.fixture
async def pm_users(db_session: AsyncSession, pm_school: School, pm_other_school: School) -> dict:
    """admin (no teacher) · school_admin+teacher (own school) · teacher+teacher."""
    admin = _make_user(db_session, f"pmadmin_{uuid.uuid4().hex[:6]}@example.com", "admin")
    db_session.add(admin)
    await db_session.flush()

    sa = _make_user(db_session, f"pmsa_{uuid.uuid4().hex[:6]}@example.com", "school_admin")
    db_session.add(sa)
    await db_session.flush()
    db_session.add(Teacher(
        school_id=pm_school.id, user_id=sa.id, first_name="SA", last_name="Owner",
        email=sa.email, employee_id=f"PM-SA-{uuid.uuid4().hex[:6]}",
    ))

    teacher = _make_user(db_session, f"pmt_{uuid.uuid4().hex[:6]}@example.com", "teacher")
    db_session.add(teacher)
    await db_session.flush()
    db_session.add(Teacher(
        school_id=pm_school.id, user_id=teacher.id, first_name="PM", last_name="Teacher",
        email=teacher.email, employee_id=f"PM-T-{uuid.uuid4().hex[:6]}",
    ))
    await db_session.commit()

    return {
        "admin": {"user": admin, "headers": _auth(admin)},
        "school_admin": {"user": sa, "headers": _auth(sa), "school_id": pm_school.id},
        "teacher": {"user": teacher, "headers": _auth(teacher)},
    }


# ── resolver precedence ───────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_effective_defaults(
    client: AsyncClient,
    pm_users: dict,
):
    resp = await client.get("/api/v1/permissions/effective", headers=pm_users["teacher"]["headers"])
    assert resp.status_code == 200, resp.text
    by_key = {i["feature_key"]: i["allowed"] for i in resp.json()["items"]}
    assert by_key["timetable"] is True          # FREE — ทุกบทบาท
    assert by_key["gradebook"] is True          # PRO — teacher+
    assert by_key["staff-directory"] is False   # SCHOOL_LICENSE — teacher ไม่ได้
    assert by_key["timetable-admin"] is False


@pytest.mark.asyncio
async def test_global_deny_overrides_default_and_school_allow_restores(
    client: AsyncClient,
    db_session: AsyncSession,
    pm_users: dict,
):
    admin_h, sa_h = pm_users["admin"]["headers"], pm_users["school_admin"]["headers"]
    school_id = str(pm_users["school_admin"]["school_id"])

    # 1) default: school_admin can use staff-directory
    assert (await client.get("/api/v1/kru/staff/teachers", headers=sa_h)).status_code == 200

    # 2) global deny (admin only) → school_admin blocked everywhere
    resp = await client.put("/api/v1/permissions/global", headers=admin_h, json={
        "feature_key": "staff-directory",
        "rules": [{"role": "school_admin", "allowed": False}],
    })
    assert resp.status_code == 200, resp.text
    assert (await client.get("/api/v1/kru/staff/teachers", headers=sa_h)).status_code == 403

    # 3) school allow (their own school) → restored for that school
    resp = await client.put("/api/v1/permissions/school", headers=sa_h, json={
        "school_id": school_id,
        "feature_key": "staff-directory",
        "rules": [{"role": "school_admin", "allowed": True}],
    })
    assert resp.status_code == 200, resp.text
    assert (await client.get("/api/v1/kru/staff/teachers", headers=sa_h)).status_code == 200

    # 4) reset school override (inherit global) → blocked again
    resp = await client.put("/api/v1/permissions/school", headers=admin_h, json={
        "school_id": school_id,
        "feature_key": "staff-directory",
        "rules": [{"role": "school_admin", "allowed": None}],
    })
    assert resp.status_code == 200, resp.text
    assert (await client.get("/api/v1/kru/staff/teachers", headers=sa_h)).status_code == 403

    # 5) cleanup: reset global → default restored
    resp = await client.put("/api/v1/permissions/global", headers=admin_h, json={
        "feature_key": "staff-directory",
        "rules": [{"role": "school_admin", "allowed": None}],
    })
    assert resp.status_code == 200, resp.text
    assert (await client.get("/api/v1/kru/staff/teachers", headers=sa_h)).status_code == 200


@pytest.mark.asyncio
async def test_admin_bypass_even_when_denied(
    client: AsyncClient,
    db_session: AsyncSession,
    pm_school: School,
    pm_users: dict,
):
    # admin ไม่มี Teacher record → ต้องมี school-mode school ให้ fallback (ADR-0020)
    pm_school.school_mode_enabled = True
    await db_session.commit()

    admin_h = pm_users["admin"]["headers"]
    resp = await client.put("/api/v1/permissions/global", headers=admin_h, json={
        "feature_key": "staff-directory",
        "rules": [{"role": "admin", "allowed": False}],  # ควรโดน ignore (admin bypass เสมอ)
    })
    assert resp.status_code == 200, resp.text
    # admin ยังเข้าได้ — superuser bypass (mirror resolveAppAccess)
    assert (await client.get("/api/v1/kru/staff/teachers", headers=admin_h)).status_code == 200


# ── CRUD RBAC ─────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_global_edit_admin_only(
    client: AsyncClient,
    pm_users: dict,
):
    body = {"feature_key": "staff-directory", "rules": [{"role": "teacher", "allowed": True}]}
    assert (await client.put("/api/v1/permissions/global", headers=pm_users["teacher"]["headers"], json=body)).status_code == 403
    assert (await client.put("/api/v1/permissions/global", headers=pm_users["school_admin"]["headers"], json=body)).status_code == 403
    assert (await client.put("/api/v1/permissions/global", headers=pm_users["admin"]["headers"], json=body)).status_code == 200


@pytest.mark.asyncio
async def test_school_edit_scoped_to_own_school(
    client: AsyncClient,
    pm_users: dict,
    pm_other_school: School,
):
    sa_h = pm_users["school_admin"]["headers"]
    other_id = str(pm_other_school.id)
    own_id = str(pm_users["school_admin"]["school_id"])
    body = {"feature_key": "staff-directory", "rules": [{"role": "teacher", "allowed": True}]}

    # แก้โรงเรียนอื่น → 403 (defense-in-depth ADR-0009)
    assert (await client.put("/api/v1/permissions/school", headers=sa_h, json={**body, "school_id": other_id})).status_code == 403
    # แก้โรงเรียนตัวเอง → 200
    assert (await client.put("/api/v1/permissions/school", headers=sa_h, json={**body, "school_id": own_id})).status_code == 200
    # teacher แก้ไม่ได้เลย
    assert (await client.put("/api/v1/permissions/school", headers=pm_users["teacher"]["headers"], json={**body, "school_id": own_id})).status_code == 403


@pytest.mark.asyncio
async def test_matrix_view_scoped_for_school_admin(
    client: AsyncClient,
    pm_users: dict,
    pm_other_school: School,
):
    # school_admin ถาม matrix ของโรงเรียนอื่น → ถูกบังคับเป็นโรงเรียนตัวเอง
    resp = await client.get("/api/v1/permissions/matrix?school_id=" + str(pm_other_school.id), headers=pm_users["school_admin"]["headers"])
    assert resp.status_code == 200, resp.text
    assert resp.json()["school_id"] == str(pm_users["school_admin"]["school_id"])

    # teacher ดู matrix ไม่ได้
    assert (await client.get("/api/v1/permissions/matrix", headers=pm_users["teacher"]["headers"])).status_code == 403


@pytest.mark.asyncio
async def test_invalid_feature_key_rejected(
    client: AsyncClient,
    pm_users: dict,
):
    resp = await client.put("/api/v1/permissions/global", headers=pm_users["admin"]["headers"], json={
        "feature_key": "not-a-real-feature",
        "rules": [{"role": "teacher", "allowed": True}],
    })
    assert resp.status_code == 400
    assert "ไม่รู้จักฟีเจอร์" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_school_override_applies_to_manager_without_teacher(
    client: AsyncClient,
    db_session: AsyncSession,
    pm_school: School,
    pm_users: dict,
):
    """require_feature ใช้ SHARED school resolver — manager ที่ไม่มี Teacher record
    (fallback ไป school-mode school) ต้องเห็น school override ด้วย ไม่เช่นนั้น
    per-school override จะเงียบไม่ทำงานสำหรับบัญชีแบบนี้ (regression ADR-0021)"""
    pm_school.school_mode_enabled = True
    await db_session.commit()

    acad = _make_user(db_session, f"pmacad_{uuid.uuid4().hex[:6]}@example.com", "academic_head")
    db_session.add(acad)
    await db_session.commit()
    acad_h = _auth(acad)
    admin_h = pm_users["admin"]["headers"]

    # global deny → 403 (แม้ fallback school)
    await client.put("/api/v1/permissions/global", headers=admin_h, json={
        "feature_key": "staff-directory",
        "rules": [{"role": "academic_head", "allowed": False}],
    })
    assert (await client.get("/api/v1/kru/staff/teachers", headers=acad_h)).status_code == 403

    # school override allow (pm_school = fallback school ของ manager คนนี้) → 200
    await client.put("/api/v1/permissions/school", headers=admin_h, json={
        "school_id": str(pm_school.id),
        "feature_key": "staff-directory",
        "rules": [{"role": "academic_head", "allowed": True}],
    })
    assert (await client.get("/api/v1/kru/staff/teachers", headers=acad_h)).status_code == 200

    # cleanup — คืนค่า default
    await client.put("/api/v1/permissions/school", headers=admin_h, json={
        "school_id": str(pm_school.id),
        "feature_key": "staff-directory",
        "rules": [{"role": "academic_head", "allowed": None}],
    })
    await client.put("/api/v1/permissions/global", headers=admin_h, json={
        "feature_key": "staff-directory",
        "rules": [{"role": "academic_head", "allowed": None}],
    })
    assert (await client.get("/api/v1/kru/staff/teachers", headers=acad_h)).status_code == 200
