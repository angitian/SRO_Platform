"""
Teacher-code auto-generation on import — unit + integration tests.

Both Excel ingestion paths (staff batch-save + timetable workbook import)
must persist รหัสครู from the file when present and generate a per-school
``T###`` otherwise, so co-teaching / คาบคู่ references always resolve by code.
Generated codes never renumber on re-import.
"""
import io
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import hash_password
from app.models.user import User
from plugins.kru.models import Classroom, School, Teacher, TimetableSchedule
from plugins.kru.teacher_codes import ensure_teacher_code, next_teacher_code
from plugins.kru.timetable.schedule_import import import_schedule_workbook


@pytest.fixture
async def tc_school(db_session: AsyncSession) -> School:
    school = School(name="Code School", code=f"TC{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def tc_admin_user(db_session: AsyncSession, tc_school: School) -> dict:
    user = User(
        email=f"tcadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"tcadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="TC Admin",
        is_active=True,
        role="school_admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=tc_school.id,
        user_id=user.id,
        first_name="TC",
        last_name="Admin",
        email=user.email,
        employee_id=f"TC-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.commit()
    from app.core.security import create_access_token
    return {
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
        "teacher_id": str(teacher.id),
    }


# ── helpers ───────────────────────────────────────────────────────────────────


async def _school_teachers(db: AsyncSession, school: School) -> list[Teacher]:
    return (
        (
            await db.execute(
                select(Teacher).where(Teacher.school_id == school.id).order_by(Teacher.first_name)
            )
        )
        .scalars()
        .all()
    )


# ── unit: code generation ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_next_teacher_code_increments(
    db_session: AsyncSession, tc_school: School
):
    # T005 + a non-T code must be ignored by the max scan
    db_session.add_all([
        Teacher(school_id=tc_school.id, first_name="A", last_name="", email=f"a{uuid.uuid4().hex[:6]}@x.local", teacher_code="T005"),
        Teacher(school_id=tc_school.id, first_name="B", last_name="", email=f"b{uuid.uuid4().hex[:6]}@x.local", teacher_code="K999"),
        Teacher(school_id=tc_school.id, first_name="C", last_name="", email=f"c{uuid.uuid4().hex[:6]}@x.local", teacher_code=None),
    ])
    await db_session.flush()
    assert await next_teacher_code(db_session, tc_school.id) == "T006"


@pytest.mark.asyncio
async def test_ensure_teacher_code_idempotent(
    db_session: AsyncSession, tc_school: School
):
    coded = Teacher(
        school_id=tc_school.id, first_name="Has", last_name="Code",
        email=f"has{uuid.uuid4().hex[:6]}@x.local", teacher_code="K001",
    )
    plain = Teacher(
        school_id=tc_school.id, first_name="No", last_name="Code",
        email=f"no{uuid.uuid4().hex[:6]}@x.local", teacher_code=None,
    )
    db_session.add_all([coded, plain])
    await db_session.flush()

    assert await ensure_teacher_code(db_session, coded) == "K001"  # kept verbatim
    generated = await ensure_teacher_code(db_session, plain)
    assert generated == "T001"
    # second call returns the same code — never renumbers
    assert await ensure_teacher_code(db_session, plain) == "T001"


# ── staff batch-save ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_batch_save_generates_codes_when_missing(
    client: AsyncClient, db_session: AsyncSession, tc_school: School, tc_admin_user: dict
):
    rows = [
        {
            "teacher_code": None,
            "first_name": "ครูหนึ่ง", "last_name": "ไม่มีรหัส",
            "subject_name": "คณิตศาสตร์", "classroom_name": "ป.1/1",
            "periods_per_week": 3, "program_type": "regular",
        },
        {
            "teacher_code": "K007",
            "first_name": "ครูสอง", "last_name": "มีรหัส",
            "subject_name": "ภาษาไทย", "classroom_name": "ป.1/2",
            "periods_per_week": 2, "program_type": "regular",
        },
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=tc_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    teachers = await _school_teachers(db_session, tc_school)
    by_name = {t.first_name: t for t in teachers}
    assert by_name["ครูสอง"].teacher_code == "K007"          # file code wins
    generated = by_name["ครูหนึ่ง"].teacher_code
    assert generated and generated.startswith("T")           # auto-generated

    # Re-import the same file — codes must not change (idempotent).
    resp2 = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=tc_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp2.status_code == 200, resp2.text
    await db_session.refresh(by_name["ครูหนึ่ง"])
    assert by_name["ครูหนึ่ง"].teacher_code == generated


# ── timetable blocks/import (multipart CSV — user-facing path) ────────────────


@pytest.mark.asyncio
async def test_blocks_import_creates_teachers_with_codes(
    client: AsyncClient, db_session: AsyncSession, tc_school: School, tc_admin_user: dict
):
    room = Classroom(
        school_id=tc_school.id, name="ป.1/1",
        academic_year="2569", semester="1", grade_level=1,
        teacher_id=uuid.UUID(tc_admin_user["teacher_id"]),
    )
    db_session.add(room)
    await db_session.commit()

    csv_text = (
        "ครู,รหัสครู,ห้อง,วิชา,คาบ/สัปดาห์,ครูคู่\n"
        "สมชาย,K001,ป.1/1,คณิตศาสตร์,3,สมหญิง\n"
        "ครูไม่มีรหัส,,ป.1/1,ภาษาไทย,2,\n"
    )
    resp = await client.post(
        "/api/v1/kru/timetable/blocks/import",
        params={"academic_year": "2569", "semester": "1"},
        headers=tc_admin_user["headers"],
        files={"file": ("blocks.csv", io.BytesIO(csv_text.encode("utf-8")), "text/csv")},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["errors"] == [], data
    assert data["imported"] == 2

    teachers = await _school_teachers(db_session, tc_school)
    by_name = {t.first_name: t for t in teachers}
    assert by_name["สมชาย"].teacher_code == "K001"           # from รหัสครู column
    assert by_name["สมหญิง"].teacher_code                   # co-teacher generated
    assert by_name["ครูไม่มีรหัส"].teacher_code.startswith("T")  # auto-generated

    # Re-import — no duplicates, codes stable.
    resp2 = await client.post(
        "/api/v1/kru/timetable/blocks/import",
        params={"academic_year": "2569", "semester": "1"},
        headers=tc_admin_user["headers"],
        files={"file": ("blocks.csv", io.BytesIO(csv_text.encode("utf-8")), "text/csv")},
    )
    assert resp2.status_code == 200, resp2.text
    await db_session.refresh(by_name["ครูไม่มีรหัส"])
    before = by_name["ครูไม่มีรหัส"].teacher_code
    teachers2 = await _school_teachers(db_session, tc_school)
    assert len([t for t in teachers2 if t.first_name == "ครูไม่มีรหัส"]) == 1
    assert before == by_name["ครูไม่มีรหัส"].teacher_code


# ── schedule workbook import (service level — Course_Mapping path) ────────────


@pytest.mark.asyncio
async def test_schedule_import_assigns_codes(
    db_session: AsyncSession, tc_school: School
):
    schedule = TimetableSchedule(
        school_id=tc_school.id,
        name=f"S-{uuid.uuid4().hex[:6]}",
        academic_year="2569",
        semester="1",
    )
    db_session.add(schedule)
    await db_session.flush()
    # reload with the snapshot relationship eager-loaded (mirrors the endpoint)
    schedule = (
        await db_session.execute(
            select(TimetableSchedule)
            .options(selectinload(TimetableSchedule.schedule_classrooms))
            .where(TimetableSchedule.id == schedule.id)
        )
    ).scalar_one()

    csv_text = (
        "ชื่อครู,รหัสครู,ห้อง,วิชา,คาบ/สัปดาห์,ครูผู้สอนร่วม\n"
        "ครูวรรณา,K010,ป.2/1,คณิตศาสตร์,3,ครูร่วมคนหนึ่ง\n"
        "ครูสมบูรณ์,,ป.2/1,วิทยาศาสตร์,2,\n"
    )
    result = await import_schedule_workbook(
        db_session, tc_school.id, schedule, csv_text.encode("utf-8"), "course_mapping.csv"
    )
    assert result["errors"] == [], result

    teachers = await _school_teachers(db_session, tc_school)
    by_name = {t.first_name: t for t in teachers}
    assert by_name["ครูวรรณา"].teacher_code == "K010"
    assert by_name["ครูสมบูรณ์"].teacher_code.startswith("T")
    assert by_name["ครูร่วมคนหนึ่ง"].teacher_code  # co-teacher also gets a code
    await db_session.rollback()
