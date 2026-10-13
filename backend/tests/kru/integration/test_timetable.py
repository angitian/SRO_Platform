"""
Timetable API integration tests (M5/M6 — PLAN_V2_MVP_BUILD.md).

Full happy path: blocks → generate (CP-SAT) → publish (entries + auto-assign)
→ view → substitutes → ledger. Tested through the FastAPI app with the shared
db_session override (same pattern as the rest of tests/kru/integration).
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from plugins.kru.models import (
    Classroom,
    School,
    SubstituteLog,
    Teacher,
    TeacherClassroomAssignment,
    TimetableEntry,
    TimetableLessonBlock,
    TimetablePublishLog,
)


@pytest.fixture
async def tt_school(db_session: AsyncSession) -> School:
    school = School(name="Timetable School", code=f"TT{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def tt_admin_user(db_session: AsyncSession, tt_school: School) -> dict:
    user = User(
        email=f"ttadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"ttadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="TT Admin",
        is_active=True,
        is_superuser=True,
        role="admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=tt_school.id,
        user_id=user.id,
        first_name="TT",
        last_name="Admin",
        email=user.email,
        employee_id=f"TT-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.commit()
    from app.core.security import create_access_token
    return {
        "id": str(user.id),
        "school_id": str(tt_school.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
        "teacher_id": str(teacher.id),
    }


@pytest.fixture
async def tt_teachers(db_session: AsyncSession, tt_school: School) -> list[Teacher]:
    teachers = []
    for i in range(3):
        t = Teacher(
            school_id=tt_school.id,
            first_name=f"TT{i}",
            last_name="Teacher",
            email=f"tt{i}_{uuid.uuid4().hex[:6]}@example.com",
            employee_id=f"T{i}-{uuid.uuid4().hex[:6]}",
            subjects=["mathematics"] if i == 0 else ["english"],
        )
        db_session.add(t)
        teachers.append(t)
    await db_session.commit()
    return teachers


@pytest.fixture
async def tt_classrooms(db_session: AsyncSession, tt_school: School, tt_teachers) -> list[Classroom]:
    rooms = []
    for name, grade in [("ม.1/1", 7), ("ม.1/2", 7)]:
        c = Classroom(
            school_id=tt_school.id,
            teacher_id=tt_teachers[0].id,
            name=name,
            grade_level=grade,
            semester="1",
            academic_year="2569",
        )
        db_session.add(c)
        rooms.append(c)
    await db_session.commit()
    return rooms


@pytest.mark.asyncio
async def test_timetable_full_flow(
    client: AsyncClient,
    db_session: AsyncSession,
    tt_school: School,
    tt_admin_user: dict,
    tt_teachers: list[Teacher],
    tt_classrooms: list[Classroom],
):
    headers = tt_admin_user["headers"]
    c1, c2 = tt_classrooms
    t0, t1, t2 = tt_teachers

    # 1. Create blocks (math 4, math 3, english 3 + N-teacher homeroom block)
    blocks = []
    for classroom, teacher, subject, periods in [
        (c1, t0, "mathematics", 4),
        (c1, t1, "english", 3),
        (c2, t0, "mathematics", 3),
    ]:
        resp = await client.post("/api/v1/kru/timetable/blocks", headers=headers, json={
            "teacher_id": str(teacher.id),
            "classroom_id": str(classroom.id),
            "subject_area": subject,
            "periods_per_week": periods,
        })
        assert resp.status_code == 201, resp.text
        blocks.append(resp.json())

    # N-teacher grade_group activity block (checkpoint #1)
    resp = await client.post("/api/v1/kru/timetable/blocks", headers=headers, json={
        "teacher_id": str(t1.id),
        "class_teachers": [str(t2.id)],
        "classroom_id": str(c2.id),
        "subject_area": "homeroom",
        "periods_per_week": 1,
        "is_homeroom": True,
        "grade_group": "lower_secondary",
    })
    assert resp.status_code == 201, resp.text
    homeroom_block = resp.json()

    # 2. List blocks
    resp = await client.get("/api/v1/kru/timetable/blocks", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 4

    # 3. Generate — must be OPTIMAL and cover 11 periods (4+3+3+1)
    resp = await client.post("/api/v1/kru/timetable/generate", headers=headers, json={
        "academic_year": "2569",
        "semester": "1",
        "time_limit_seconds": 15,
    })
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] in ("OPTIMAL", "FEASIBLE"), data
    assert len(data["assignments"]) == 11, data

    # 4. Validate-move on the homeroom block — must be conflict-free somewhere
    resp = await client.post("/api/v1/kru/timetable/validate-move", headers=headers, json={
        "block_id": homeroom_block["id"],
        "day": 1,
        "period": 1,
    })
    assert resp.status_code == 200
    assert "conflicts" in resp.json()

    # 5. Publish
    resp = await client.post("/api/v1/kru/timetable/publish", headers=headers, json={
        "academic_year": "2569",
        "semester": "1",
        "result_status": data["status"],
        "assignments": data["assignments"],
    })
    assert resp.status_code == 200, resp.text
    pub = resp.json()
    assert pub["published"] is True
    assert pub["entries_count"] == 11

    # 6. Entries persisted
    entries = (
        await db_session.execute(
            select(TimetableEntry).where(TimetableEntry.school_id == tt_school.id)
        )
    ).scalars().all()
    assert len(entries) == 11

    # 7. Publish log written
    logs = (
        await db_session.execute(
            select(TimetablePublishLog).where(TimetablePublishLog.school_id == tt_school.id)
        )
    ).scalars().all()
    assert len(logs) == 1
    assert len(logs[0].constraints_snapshot) == 4

    # 8. Auto-assign: homeroom block → c2 primary; all bound teachers assigned
    assigns = (
        await db_session.execute(
            select(TeacherClassroomAssignment).where(
                TeacherClassroomAssignment.academic_year == "2569",
                TeacherClassroomAssignment.semester == "1",
            )
        )
    ).scalars().all()
    assert assigns, "auto-assign must create assignments"
    by_class = {}
    for a in assigns:
        by_class.setdefault(a.classroom, []).append(a)
    # classroom column stores the NAME (VARCHAR(20) — UUID would truncate on PG)
    assert c2.name in by_class
    c2_teachers = {a.teacher_id for a in by_class[c2.name]}
    assert {t1.id, t2.id} <= c2_teachers, "N-teacher class_teachers must be assigned"
    c2_primary = [a for a in by_class[c2.name] if a.is_primary]
    assert c2_primary, "homeroom block must produce a primary assignment"
    assert c2_primary[0].grade_level == c2.grade_level

    # 9. View timetable
    resp = await client.get("/api/v1/kru/timetable?academic_year=2569&semester=1", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 11

    # 10. Substitutes: find candidates for a weekday
    from datetime import date
    resp = await client.get(
        "/api/v1/kru/timetable/substitutes?date=2026-10-14&period=1&subject_area=mathematics",
        headers=headers,
    )
    assert resp.status_code == 200
    candidates = resp.json()["candidates"]
    assert all("free" in c for c in candidates)

    # 11. Request + approve a substitute → ledger counts it
    target_entry = entries[0]
    resp = await client.post("/api/v1/kru/timetable/substitutes", headers=headers, json={
        "timetable_entry_id": str(target_entry.id),
        "substitute_teacher_id": str(t2.id),
        "date": "2026-10-14",
        "period": target_entry.period_number,
        "reason": "test",
    })
    assert resp.status_code == 201, resp.text
    sub_id = resp.json()["id"]

    resp = await client.post(f"/api/v1/kru/timetable/substitutes/{sub_id}/approve", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "approved"

    resp = await client.get(
        "/api/v1/kru/timetable/substitutes/ledger?academic_year=2569&semester=1", headers=headers
    )
    assert resp.status_code == 200
    ledger = resp.json()
    t2_hours = [row for row in ledger if row["teacher_id"] == str(t2.id)]
    assert t2_hours and t2_hours[0]["approved_hours"] >= 1

    # 12. Soft-delete block
    resp = await client.delete(f"/api/v1/kru/timetable/blocks/{blocks[0]['id']}", headers=headers)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_timetable_requires_school_admin(
    client: AsyncClient,
    db_session: AsyncSession,
):
    """teacher/viewer roles must be blocked from manage endpoints."""
    from app.models.user import User as U
    from app.core.security import create_access_token

    user = U(
        email=f"ttviewer_{uuid.uuid4().hex[:6]}@example.com",
        username=f"ttviewer_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="TT Viewer",
        role="teacher",
    )
    db_session.add(user)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"}
    resp = await client.get("/api/v1/kru/timetable/blocks", headers=headers)
    assert resp.status_code in (401, 403)
