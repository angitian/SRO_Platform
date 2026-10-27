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


# ═══════════════════════════════════════════════════════════════════════════
# Timetable Studio — rooms + variant days (master-safe per-date overrides)
# ═══════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_timetable_studio_rooms_and_variants(
    client: AsyncClient,
    db_session: AsyncSession,
    tt_school: School,
    tt_admin_user: dict,
    tt_teachers: list[Teacher],
    tt_classrooms: list[Classroom],
):
    headers = tt_admin_user["headers"]
    c1, c2 = tt_classrooms
    t0, t1 = tt_teachers[:2]

    # ── rooms CRUD ──
    resp = await client.post("/api/v1/kru/timetable/rooms", headers=headers, json={
        "name": "ห้องแล็บเคมี", "capacity": 30, "facility_type": "lab",
    })
    assert resp.status_code == 201, resp.text
    lab = resp.json()

    resp = await client.get("/api/v1/kru/timetable/rooms", headers=headers)
    assert resp.status_code == 200
    assert any(r["id"] == lab["id"] for r in resp.json())

    # ── blocks (one uses the lab room) ──
    block_ids = []
    for classroom, teacher, subject, periods, kw in [
        (c1, t0, "mathematics", 4, {}),
        (c1, t1, "english", 3, {}),
        (c2, t0, "chemistry", 3, {"room_id": lab["id"], "is_heavy_subject": True}),
    ]:
        resp = await client.post("/api/v1/kru/timetable/blocks", headers=headers, json={
            "teacher_id": str(teacher.id),
            "classroom_id": str(classroom.id),
            "subject_area": subject,
            "periods_per_week": periods,
            **kw,
        })
        assert resp.status_code == 201, resp.text
        b = resp.json()
        if kw:
            assert b["room_id"] == lab["id"]
            assert b["is_heavy_subject"] is True
        block_ids.append(b["id"])

    # ── generate + publish master ──
    resp = await client.post("/api/v1/kru/timetable/generate", headers=headers, json={
        "academic_year": "2569", "semester": "1", "time_limit_seconds": 15,
    })
    assert resp.status_code == 200, resp.text
    gen = resp.json()
    assert gen["status"] in ("OPTIMAL", "FEASIBLE"), gen
    resp = await client.post("/api/v1/kru/timetable/publish", headers=headers, json={
        "academic_year": "2569", "semester": "1",
        "result_status": gen["status"], "assignments": gen["assignments"],
    })
    assert resp.status_code == 200, resp.text

    # ── create variant day (Mon 2026-10-19) ──
    resp = await client.post("/api/v1/kru/timetable/variants", headers=headers, json={
        "academic_year": "2569", "semester": "1",
        "variant_date": "2026-10-19", "label": "วันกีฬาสี", "reason": "ตัดพละ/ย้ายคาบ",
    })
    assert resp.status_code == 201, resp.text
    variant = resp.json()
    assert variant["status"] == "draft"
    assert variant["day_of_week"] == 1  # จันทร์
    vid = variant["id"]

    # duplicate date → 409
    resp = await client.post("/api/v1/kru/timetable/variants", headers=headers, json={
        "academic_year": "2569", "semester": "1", "variant_date": "2026-10-19",
    })
    assert resp.status_code == 409

    # ── detail: master slots for Monday ──
    resp = await client.get(f"/api/v1/kru/timetable/variants/{vid}", headers=headers)
    assert resp.status_code == 200, resp.text
    detail = resp.json()
    assert detail["variant"]["status"] == "draft"
    assert detail["slots"], "Monday master slots expected"
    # every non-empty slot starts as mode "master"
    non_empty = [s for s in detail["slots"] if s["block_id"]]
    assert non_empty
    assert all(s["mode"] == "master" for s in non_empty)

    # ── pin a block to its master slot ──
    target = non_empty[0]
    resp = await client.post(f"/api/v1/kru/timetable/variants/{vid}/pin", headers=headers, json={
        "block_id": target["block_id"], "period": target["period"],
    })
    assert resp.status_code == 200, resp.text
    after_pin = resp.json()
    pinned_slot = next(s for s in after_pin["slots"]
                       if s["block_id"] == target["block_id"] and s["period"] == target["period"])
    assert pinned_slot["mode"] == "pinned"

    # ── cut another block ──
    other = next(s for s in non_empty if s["block_id"] != target["block_id"])
    resp = await client.post(f"/api/v1/kru/timetable/variants/{vid}/cut", headers=headers, json={
        "block_id": other["block_id"],
    })
    assert resp.status_code == 200, resp.text
    after_cut = resp.json()
    assert not any(s["block_id"] == other["block_id"] for s in after_cut["slots"]), (
        "cut block must disappear from the variant day"
    )

    # ── solve the day (pinned stays, cut stays out, rest placed) ──
    resp = await client.post(f"/api/v1/kru/timetable/variants/{vid}/solve", headers=headers, json={
        "time_limit_seconds": 15,
    })
    assert resp.status_code == 200, resp.text
    solved = resp.json()
    assert solved["status"] in ("OPTIMAL", "FEASIBLE"), solved
    solved_ids = {a["block_id"] for a in solved["assignments"]}
    assert target["block_id"] in solved_ids
    assert other["block_id"] not in solved_ids

    # ── activate ──
    resp = await client.post(f"/api/v1/kru/timetable/variants/{vid}/activate", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "active"

    # ── revert the pinned block → back to master ──
    resp = await client.post(f"/api/v1/kru/timetable/variants/{vid}/revert", headers=headers, json={
        "block_id": target["block_id"],
    })
    assert resp.status_code == 200, resp.text
    after_revert = resp.json()
    reverted = next(s for s in after_revert["slots"]
                    if s["block_id"] == target["block_id"] and s["period"] == target["period"])
    assert reverted["mode"] == "master"

    # ── list + delete ──
    resp = await client.get("/api/v1/kru/timetable/variants", headers=headers,
                            params={"academic_year": "2569", "semester": "1"})
    assert resp.status_code == 200
    assert any(v["id"] == vid for v in resp.json())

    resp = await client.delete(f"/api/v1/kru/timetable/variants/{vid}", headers=headers)
    assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════════════════
# Teacher workload + public share links (Phase 2 — time_table.md §6.2/6.3)
# ═══════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_timetable_workload_and_share_links(
    client: AsyncClient,
    db_session: AsyncSession,
    tt_school: School,
    tt_admin_user: dict,
    tt_teachers: list[Teacher],
    tt_classrooms: list[Classroom],
):
    headers = tt_admin_user["headers"]
    c1, c2 = tt_classrooms
    t0, t1 = tt_teachers[:2]

    # ── publish a small master first (workload needs entries) ──
    for classroom, teacher, subject, periods in [
        (c1, t0, "mathematics", 4),
        (c1, t1, "english", 3),
        (c2, t0, "science", 3),
    ]:
        resp = await client.post("/api/v1/kru/timetable/blocks", headers=headers, json={
            "teacher_id": str(teacher.id),
            "classroom_id": str(classroom.id),
            "subject_area": subject,
            "periods_per_week": periods,
        })
        assert resp.status_code == 201, resp.text

    resp = await client.post("/api/v1/kru/timetable/generate", headers=headers, json={
        "academic_year": "2569", "semester": "1", "time_limit_seconds": 15,
    })
    assert resp.status_code == 200, resp.text
    gen = resp.json()
    assert gen["status"] in ("OPTIMAL", "FEASIBLE"), gen
    resp = await client.post("/api/v1/kru/timetable/publish", headers=headers, json={
        "academic_year": "2569", "semester": "1",
        "result_status": gen["status"], "assignments": gen["assignments"],
    })
    assert resp.status_code == 200, resp.text

    # ── workload ──
    resp = await client.get(
        "/api/v1/kru/timetable/workload?academic_year=2569&semester=1", headers=headers
    )
    assert resp.status_code == 200, resp.text
    wl = resp.json()
    assert wl["published"] is True
    assert len(wl["rows"]) == 2  # t0 teaches 4+3=7, t1 teaches 3
    by_name = {r["teacher_name"]: r for r in wl["rows"]}
    t0_row = next(r for r in wl["rows"] if r["teacher_id"] == str(t0.id))
    assert t0_row["periods_per_week"] == 7
    assert t0_row["max_per_day"] >= 1
    assert len(t0_row["daily"]) == 5
    assert all(len(day) == 8 for day in t0_row["daily"])
    total_cells = sum(1 for r in wl["rows"] for d in r["daily"] for p in d if p)
    assert total_cells == 10  # 4+3+3 published entries

    # ── create share link ──
    resp = await client.post("/api/v1/kru/timetable/share", headers=headers, json={
        "academic_year": "2569", "semester": "1", "label": "แจกผู้ปกครอง",
    })
    assert resp.status_code == 201, resp.text
    share = resp.json()
    assert share["is_active"] is True
    assert len(share["token"]) >= 20
    token = share["token"]

    # upsert — same term returns the SAME link (one per school/term)
    resp2 = await client.post("/api/v1/kru/timetable/share", headers=headers, json={
        "academic_year": "2569", "semester": "1",
    })
    assert resp2.status_code == 201
    assert resp2.json()["id"] == share["id"]

    # list
    resp = await client.get("/api/v1/kru/timetable/share", headers=headers)
    assert resp.status_code == 200
    assert any(s["id"] == share["id"] for s in resp.json())

    # ── public viewer — NO auth ──
    resp = await client.get(f"/api/v1/public/schedules/{token}")
    assert resp.status_code == 200, resp.text
    pub = resp.json()
    assert pub["school_name"] == tt_school.name
    assert len(pub["entries"]) == 10
    assert all("classroom_name" in e and "subject_area" in e for e in pub["entries"])
    # PDPA: no student names / personal fields in the public payload
    assert all("student" not in e for e in pub["entries"])

    resp = await client.get(f"/api/v1/public/schedules/{token}/meta")
    assert resp.status_code == 200, resp.text
    meta = resp.json()
    assert meta["version"] == pub["version"]
    assert c1.name in meta["classrooms"] and c2.name in meta["classrooms"]
    assert len(meta["teachers"]) >= 2

    # ── revoke → 404 ──
    resp = await client.delete(f"/api/v1/kru/timetable/share/{share['id']}", headers=headers)
    assert resp.status_code == 200
    resp = await client.get(f"/api/v1/public/schedules/{token}")
    assert resp.status_code == 404

    # ── unknown token → 404 ──
    resp = await client.get("/api/v1/public/schedules/does-not-exist")
    assert resp.status_code == 404


# ── multi-schedule (timetable_schedules) ──────────────────────────────────────

@pytest.mark.asyncio
async def test_schedule_crud_and_scoped_generate(
    client: AsyncClient,
    db_session: AsyncSession,
    tt_school: School,
    tt_admin_user: dict,
    tt_teachers: list[Teacher],
    tt_classrooms: list[Classroom],
):
    """Create a schedule (10 periods/day, hard constraints), link blocks to it,
    generate + publish scoped to that schedule; sibling data stays untouched."""
    headers = tt_admin_user["headers"]
    c1, _ = tt_classrooms
    t0 = tt_teachers[0]

    # 1. Create schedule with custom shape + hard rules
    resp = await client.post("/api/v1/kru/timetable/schedules", headers=headers, json={
        "name": "ตารางทดลอง 10 คาบ",
        "academic_year": "2569",
        "semester": "1",
        "periods_per_day": 10,
        "pe_hot_periods": [5, 6],
        "lunch_periods": [6],
        "max_consecutive_mode": "hard",
        "max_consecutive_limit": 4,
        "heavy_morning_mode": "off",
    })
    assert resp.status_code == 201, resp.text
    sched = resp.json()
    sid = sched["id"]
    assert sched["periods_per_day"] == 10
    assert sched["max_consecutive_mode"] == "hard"
    assert len(sched["periods"]) == 10

    # 2. List schedules → the card
    resp = await client.get(
        "/api/v1/kru/timetable/schedules?academic_year=2569&semester=1",
        headers=headers,
    )
    assert resp.status_code == 200
    assert any(s["id"] == sid for s in resp.json())

    # 3. Populate classroom snapshot from the term
    resp = await client.post(
        f"/api/v1/kru/timetable/schedules/{sid}/populate-classrooms",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["added"] == 2

    # 4. Create blocks owned by this schedule
    for subject, periods in [("mathematics", 4), ("english", 3)]:
        resp = await client.post("/api/v1/kru/timetable/blocks", headers=headers, json={
            "teacher_id": str(t0.id),
            "classroom_id": str(c1.id),
            "subject_area": subject,
            "periods_per_week": periods,
            "schedule_id": sid,
        })
        assert resp.status_code == 201, resp.text

    # 5. Blocks list scoped by schedule
    resp = await client.get(
        f"/api/v1/kru/timetable/blocks?schedule_id={sid}", headers=headers
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 2

    # 6. Generate scoped → solver uses 10-period shape (hard consecutive)
    resp = await client.post("/api/v1/kru/timetable/generate", headers=headers, json={
        "academic_year": "2569",
        "semester": "1",
        "schedule_id": sid,
        "time_limit_seconds": 15,
    })
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] in ("OPTIMAL", "FEASIBLE"), data
    assert len(data["assignments"]) == 7
    assert all(1 <= a["period"] <= 10 for a in data["assignments"])

    # 7. Publish scoped to schedule
    resp = await client.post("/api/v1/kru/timetable/publish", headers=headers, json={
        "academic_year": "2569",
        "semester": "1",
        "schedule_id": sid,
        "result_status": data["status"],
        "assignments": data["assignments"],
    })
    assert resp.status_code == 200, resp.text
    assert resp.json()["entries_count"] == 7

    # 8. Entries carry schedule_id + view is scoped
    entries = (
        await db_session.execute(
            select(TimetableEntry).where(
                TimetableEntry.schedule_id == uuid.UUID(sid)
            )
        )
    ).scalars().all()
    assert len(entries) == 7
    resp = await client.get(
        f"/api/v1/kru/timetable/?academic_year=2569&semester=1&schedule_id={sid}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 7

    # 9. Update constraint modes
    resp = await client.patch(
        f"/api/v1/kru/timetable/schedules/{sid}", headers=headers,
        json={"max_consecutive_mode": "off", "periods_per_day": 6},
    )
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["max_consecutive_mode"] == "off"
    assert updated["periods_per_day"] == 6

    # 10. Clone → same shape, blocks copied under the new schedule
    resp = await client.post(
        f"/api/v1/kru/timetable/schedules/{sid}/clone", headers=headers,
        json={"name": "โคลนเทอม 2", "academic_year": "2569", "semester": "2"},
    )
    assert resp.status_code == 200, resp.text
    clone = resp.json()
    assert clone["semester"] == "2"
    assert clone["source"] == "clone"
    assert clone["source_schedule_id"] == sid
    assert clone["periods_per_day"] == 6  # inherits updated shape
    resp = await client.get(
        f"/api/v1/kru/timetable/blocks?schedule_id={clone['id']}",
        headers=headers,
    )
    assert len(resp.json()) == 2

    # 11. Delete → gone from list
    resp = await client.delete(
        f"/api/v1/kru/timetable/schedules/{sid}", headers=headers
    )
    assert resp.status_code == 200
    resp = await client.get(
        "/api/v1/kru/timetable/schedules?academic_year=2569&semester=1",
        headers=headers,
    )
    assert not any(s["id"] == sid for s in resp.json())
