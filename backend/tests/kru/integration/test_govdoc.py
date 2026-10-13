"""
GovDoc API integration test (M4 — PLAN_V2_MVP_BUILD.md).

Full flow: build a real .docx (python-docx) → POST /govdoc/extract →
draft SchoolDocument + canonical JSON → confirm → SmartDoc connector creates
academic_calendar_events + teacher_action_tasks → sign.
"""
import io
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.user import User
from plugins.kru.models import AcademicCalendarEvent, School, Teacher, TeacherActionTask


def _build_docx() -> bytes:
    from docx import Document

    doc = Document()
    doc.add_paragraph("บันทึกข้อความ")
    doc.add_paragraph("ส่วนราชการ กลุ่มสาระการเรียนรู้วิทยาศาสตร์")
    doc.add_paragraph("ที่ ศธ 04001/ว 123 วันที่ 10 กันยายน 2569")
    doc.add_paragraph("เรื่อง ขออนุมัติจัดกิจกรรมค่ายวิทยาศาสตร์")
    doc.add_paragraph(
        "ตามที่กลุ่มสาระการเรียนรู้วิทยาศาสตร์กำหนดจัดกิจกรรมค่ายวิทยาศาสตร์ "
        "ในการนี้ จึงขออนุมัติจัดกิจกรรมตามกำหนดการดังนี้"
    )
    doc.add_paragraph("กำหนดการจัดกิจกรรม")
    doc.add_paragraph("วันแรก 14 ตุลาคม 2569 ณ ศูนย์เรียนรู้ธรรมชาติ")
    doc.add_paragraph("วันที่สอง 15 ตุลาคม 2569 ณ ทุ่งนาเรียนรู้")
    doc.add_paragraph("จึงเรียนมาเพื่อโปรดพิจารณาอนุมัติ")
    doc.add_paragraph("ส่งรายงานผลการดำเนินงานภายใน 18 พฤศจิกายน 2569")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture
async def gd_school(db_session: AsyncSession) -> School:
    school = School(name="GovDoc School", code=f"GD{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def gd_admin(db_session: AsyncSession, gd_school: School) -> dict:
    user = User(
        email=f"gdadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"gdadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="GD Admin",
        is_active=True,
        is_superuser=True,
        role="admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=gd_school.id,
        user_id=user.id,
        first_name="GD",
        last_name="Admin",
        email=user.email,
        employee_id=f"GD-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.flush()
    # One more teacher so connector tasks have recipients.
    t2 = Teacher(
        school_id=gd_school.id,
        first_name="GD2",
        last_name="Teacher",
        email=f"gd2_{uuid.uuid4().hex[:6]}@example.com",
        employee_id=f"GD2-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(t2)
    await db_session.commit()
    return {
        "id": str(user.id),
        "school_id": str(gd_school.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
    }


@pytest.mark.asyncio
async def test_govdoc_full_flow(
    client: AsyncClient, db_session: AsyncSession, gd_school: School, gd_admin: dict
):
    headers = gd_admin["headers"]

    # 1. Extract
    resp = await client.post(
        "/api/v1/kru/govdoc/extract",
        headers=headers,
        files={"file": ("memo.docx", _build_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    doc = data["document"]
    extraction = data["extraction"]
    assert doc["status"] == "draft"
    assert extraction["header"]["doc_number"] == "ศธ04001/ว123"
    assert extraction["header"]["doc_date_iso"] == "2026-09-10"
    assert len(extraction["schedule_activities"]) == 2
    assert any(d["due_date_iso"] == "2026-11-18" for d in extraction["deadlines"])

    # 2. List
    resp = await client.get("/api/v1/kru/govdoc/documents", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    # 3. Confirm → connector creates events + tasks
    resp = await client.post(
        f"/api/v1/kru/govdoc/documents/{doc['id']}/confirm",
        headers=headers,
        json={"extracted_data": extraction},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["connector"]["created_events"] == 2
    assert resp.json()["connector"]["created_tasks"] >= 1

    events = (
        await db_session.execute(
            select(AcademicCalendarEvent).where(AcademicCalendarEvent.school_id == gd_school.id)
        )
    ).scalars().all()
    assert len(events) == 2
    assert all((e.event_metadata or {}).get("smartdoc_id") == doc["id"] for e in events)

    tasks = (
        await db_session.execute(
            select(TeacherActionTask).where(TeacherActionTask.school_id == gd_school.id)
        )
    ).scalars().all()
    assert tasks
    assert all(str(t.source_smartdoc_id) == doc["id"] for t in tasks)

    # 4. Re-confirm → idempotent (no duplicates)
    resp = await client.post(
        f"/api/v1/kru/govdoc/documents/{doc['id']}/confirm",
        headers=headers,
        json={"extracted_data": extraction},
    )
    assert resp.status_code == 200
    events_after = (
        await db_session.execute(
            select(AcademicCalendarEvent).where(AcademicCalendarEvent.school_id == gd_school.id)
        )
    ).scalars().all()
    assert len(events_after) == 2, "re-confirm must not duplicate events"

    # 5. Sign
    resp = await client.post(
        f"/api/v1/kru/govdoc/documents/{doc['id']}/sign",
        headers=headers,
        json={"signed_file_url": "uploads/signed/memo_signed.pdf"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "signed"
