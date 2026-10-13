"""
Notifications API tests (Phase 3 — in-app hub).

User-scoped: a user only sees their own notifications; mark-read is scoped;
hooks (timetable publish / substitute decide) create rows.
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.services import notification_service
from plugins.kru.models import School, Teacher


@pytest.fixture
async def notif_user(db_session: AsyncSession) -> dict:
    user = User(
        email=f"notif_{uuid.uuid4().hex[:6]}@example.com",
        username=f"notif_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Notif User",
        role="teacher",
    )
    db_session.add(user)
    await db_session.commit()
    return {
        "id": str(user.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
    }


@pytest.mark.asyncio
async def test_notification_lifecycle(
    client: AsyncClient, db_session: AsyncSession, notif_user: dict
):
    # Create 2 notifications directly via service
    await notification_service.create_notification(
        db_session, notif_user["id"], "ตารางสอนใหม่", "เผยแพร่แล้ว",
        type="timetable", ref_type="timetable_publish",
    )
    await notification_service.create_notification(
        db_session, notif_user["id"], "งานใกล้ครบกำหนด", "ส่ง ปพ.5",
        type="task", ref_type="teacher_action_task",
    )
    await db_session.commit()

    # List
    resp = await client.get("/api/v1/notifications", headers=notif_user["headers"])
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2

    # Unread count
    resp = await client.get("/api/v1/notifications/unread-count", headers=notif_user["headers"])
    assert resp.json()["count"] == 2

    # Mark one read
    resp = await client.post(f"/api/v1/notifications/{data[0]['id']}/read", headers=notif_user["headers"])
    assert resp.status_code == 200
    resp = await client.get("/api/v1/notifications/unread-count", headers=notif_user["headers"])
    assert resp.json()["count"] == 1

    # Read-all
    resp = await client.post("/api/v1/notifications/read-all", headers=notif_user["headers"])
    assert resp.status_code == 200
    resp = await client.get("/api/v1/notifications/unread-count", headers=notif_user["headers"])
    assert resp.json()["count"] == 0


@pytest.mark.asyncio
async def test_notifications_are_user_scoped(
    client: AsyncClient, db_session: AsyncSession, notif_user: dict
):
    """Another user must not see or mark notif_user's notifications."""
    other = User(
        email=f"other_{uuid.uuid4().hex[:6]}@example.com",
        username=f"other_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Other User",
        role="teacher",
    )
    db_session.add(other)
    await db_session.commit()
    other_headers = {"Authorization": f"Bearer {create_access_token(data={'sub': str(other.id)})}"}

    n = await notification_service.create_notification(
        db_session, notif_user["id"], "ลับเฉพาะ", "เฉพาะ user แรก",
    )
    await db_session.commit()

    resp = await client.get("/api/v1/notifications", headers=other_headers)
    assert resp.json() == []

    resp = await client.post(f"/api/v1/notifications/{n.id}/read", headers=other_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_substitute_decision_hook_creates_notifications(
    client: AsyncClient, db_session: AsyncSession
):
    """approve/reject a substitute → both teachers get a notification row."""
    school = School(name="Hook School", code=f"HK{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.flush()

    admin = User(
        email=f"hookadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"hookadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Hook Admin",
        is_superuser=True,
        role="admin",
    )
    db_session.add(admin)
    await db_session.flush()
    admin_teacher = Teacher(
        school_id=school.id, user_id=admin.id,
        first_name="Hook", last_name="Admin",
        email=admin.email, employee_id=f"HK-{uuid.uuid4().hex[:6]}",
    )
    # Teachers must be linked to USER accounts — notifications reference users.id.
    u_orig = User(
        email=f"orig_{uuid.uuid4().hex[:6]}@example.com",
        username=f"orig_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Orig T",
        role="teacher",
    )
    u_sub = User(
        email=f"sub_{uuid.uuid4().hex[:6]}@example.com",
        username=f"sub_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Sub T",
        role="teacher",
    )
    db_session.add_all([u_orig, u_sub])
    await db_session.flush()
    t_orig = Teacher(
        school_id=school.id, user_id=u_orig.id, first_name="Orig", last_name="T",
        email=u_orig.email, employee_id=f"O-{uuid.uuid4().hex[:6]}",
    )
    t_sub = Teacher(
        school_id=school.id, user_id=u_sub.id, first_name="Sub", last_name="T",
        email=u_sub.email, employee_id=f"S-{uuid.uuid4().hex[:6]}",
    )
    db_session.add_all([admin_teacher, t_orig, t_sub])
    await db_session.flush()

    from plugins.kru.models import SubstituteLog
    log = SubstituteLog(
        school_id=school.id,
        original_teacher_id=t_orig.id,
        substitute_teacher_id=t_sub.id,
        timetable_entry_id=uuid.uuid4(),  # FK not enforced on SQLite create_all
        date=__import__("datetime").datetime(2026, 10, 14),
        period=1,
        status="pending",
    )
    db_session.add(log)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(data={'sub': str(admin.id)})}"}
    resp = await client.post(f"/api/v1/kru/timetable/substitutes/{log.id}/approve", headers=headers)
    assert resp.status_code == 200, resp.text

    rows = (
        await db_session.execute(
            select(__import__("app.models.notification", fromlist=["Notification"]).Notification).where(
                __import__("app.models.notification", fromlist=["Notification"]).Notification.ref_type == "substitute_log"
            )
        )
    ).scalars().all()
    assert len(rows) == 2  # original + substitute teachers
    assert all("อนุมัติ" in r.title for r in rows)
