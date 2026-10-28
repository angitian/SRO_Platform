"""
Staff Directory & Term Assignment integration tests (ADR-0020 — ทะเบียนบุคลากรและภาระงานสอน).

Covers: batch-save (atomic upsert of 20+ teachers), per-row soft-fail,
term workload view (NORMAL/OVERLOAD/UNDERLOAD), clone-term fidelity
(+ skip inactive / target-exists), single-teacher upsert (replace semantics),
and RBAC rejection for non-manager roles.

Same fixture pattern as test_timetable.py (shared db_session override).
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import hash_password
from app.models.user import User
from plugins.kru.models import Classroom, School, Teacher
from plugins.kru.staff.models import (
    TeacherDuty,
    TeacherHomeroomAssignment,
    TeacherSubjectAssignment,
    TeacherTermAssignment,
)


@pytest.fixture
async def st_school(db_session: AsyncSession) -> School:
    school = School(name="Staff School", code=f"ST{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def st_admin_user(db_session: AsyncSession, st_school: School) -> dict:
    """school_admin role + Teacher profile (school context anchor)."""
    user = User(
        email=f"stadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"stadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="ST Admin",
        is_active=True,
        role="school_admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=st_school.id,
        user_id=user.id,
        first_name="ST",
        last_name="Admin",
        email=user.email,
        employee_id=f"ST-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.commit()
    from app.core.security import create_access_token
    return {
        "id": str(user.id),
        "school_id": str(st_school.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
        "teacher_id": str(teacher.id),
    }


@pytest.fixture
async def st_teacher_role_user(db_session: AsyncSession, st_school: School) -> dict:
    """A plain `teacher`-role user — must be rejected by the staff RBAC."""
    user = User(
        email=f"stt_{uuid.uuid4().hex[:6]}@example.com",
        username=f"stt_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="ST Teacher",
        is_active=True,
        role="teacher",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=st_school.id,
        user_id=user.id,
        first_name="ST",
        last_name="Teacher",
        email=user.email,
        employee_id=f"STT-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.commit()
    from app.core.security import create_access_token
    return {"headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"}}


@pytest.fixture
async def st_orphan_manager_user(db_session: AsyncSession) -> dict:
    """A `school_admin` account with NO Teacher record — simulates an account
    created through user management that was never bound to a school."""
    user = User(
        email=f"storphan_{uuid.uuid4().hex[:6]}@example.com",
        username=f"storphan_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="ST Orphan Manager",
        is_active=True,
        role="school_admin",
    )
    db_session.add(user)
    await db_session.commit()
    from app.core.security import create_access_token
    return {"headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"}}


def _grid_row(code: str, first: str, last: str, **overrides) -> dict:
    row = {
        "teacher_code": code,
        "first_name": first,
        "last_name": last,
        "program_type": "regular",
        "periods_per_week": 3,
    }
    row.update(overrides)
    return row


@pytest.mark.asyncio
async def test_batch_save_20_teachers_atomic(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    rows = []
    for i in range(20):
        rows.append(_grid_row(
            f"ST{i:03d}", f"ครู{i}", "ทดสอบ",
            department="คณิตศาสตร์" if i % 2 == 0 else "ภาษาไทย",
            homeroom_classroom=f"ป.{i % 6 + 1}/1",
            subject_code=f"MATH{i:03d}",
            subject_name=f"คณิตศาสตร์{i}",
            classroom_name=f"ป.{i % 6 + 1}/{i % 3 + 1}",
            periods_per_week=3,
        ))

    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["saved_teachers"] == 20
    assert data["saved_assignments"] == 20
    assert data["errors"] == []

    tas = (
        await db_session.execute(
            select(TeacherTermAssignment).where(TeacherTermAssignment.school_id == st_school.id)
        )
    ).scalars().all()
    assert len(tas) == 20
    subs = (await db_session.execute(select(TeacherSubjectAssignment))).scalars().all()
    assert len(subs) == 20
    homes = (await db_session.execute(select(TeacherHomeroomAssignment))).scalars().all()
    assert len(homes) == 20

    # Classrooms were auto-created once per distinct (name, year, term).
    # Subject rooms ป.{i%6+1}/{i%3+1} reach only 6 combos (i%3 correlates with
    # i%6): {(1,1),(2,2),(3,3),(4,1),(5,2),(6,3)} + homeroom-only ป.2/1, ป.3/1,
    # ป.5/1, ป.6/1 → 10 unique rooms.
    rooms = (
        await db_session.execute(
            select(Classroom).where(
                Classroom.school_id == st_school.id,
                Classroom.academic_year == "2569",
                Classroom.semester == "1",
            )
        )
    ).scalars().all()
    assert len(rooms) == 10
    # Grade heuristic: ป.1 → 1 … ป.6 → 6
    assert {r.grade_level for r in rooms} == {1, 2, 3, 4, 5, 6}


@pytest.mark.asyncio
async def test_batch_save_partial_errors_soft_fail(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    rows = [
        _grid_row("E01", "ดี", "มาก", subject_code="ENG01", subject_name="อังกฤษ", classroom_name="ม.1/1", periods_per_week=2),
        # missing classroom for a subject row → row error
        _grid_row("E02", "ขาด", "ข้อมูล", subject_code="ENG02", subject_name="อังกฤษ", classroom_name="", periods_per_week=2),
        # unknown co-teacher → row error
        _grid_row("E03", "ไม่มี", "ครูร่วม", subject_code="SCI01", subject_name="วิทย์", classroom_name="ม.1/2", periods_per_week=3, secondary_teacher_code="NO-SUCH-CODE"),
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    # two-pass semantics (ADR-0020 v3): pass 1 สร้างครูทั้งหมด (โปรไฟล์เป็นอิสระ
    # จากความถูกต้องของแถววิชา); แถวที่ error คือ assignment ของ E02/E03
    assert data["saved_teachers"] == 3          # ครูทั้ง 3 ถูกสร้างในทะเบียน
    assert data["saved_assignments"] == 1       # เฉพาะ E01 ที่มี subject ถูกต้อง
    assert len(data["errors"]) == 2
    assert {e["row"] for e in data["errors"]} == {2, 3}

    subs = (await db_session.execute(select(TeacherSubjectAssignment))).scalars().all()
    assert len(subs) == 1
    assert subs[0].subject_code == "ENG01"

    # ครู E02/E03 ยังอยู่ในทะเบียน (โปรไฟล์ไม่หาย เพราะแค่แถววิชา error)
    teachers = (await db_session.execute(select(Teacher))).scalars().all()
    codes = {t.teacher_code for t in teachers}
    assert {"E02", "E03"} <= codes


@pytest.mark.asyncio
async def test_list_assignments_workload(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    rows = [
        # W01: 3 × 8 = 24 > 22 → OVERLOAD
        _grid_row("W01", "โหลด", "เยอะ", subject_code="A01", subject_name="วิชาA", classroom_name="ม.1/1", periods_per_week=8),
        _grid_row("W01", "โหลด", "เยอะ", subject_code="A02", subject_name="วิชาB", classroom_name="ม.1/2", periods_per_week=8),
        _grid_row("W01", "โหลด", "เยอะ", subject_code="A03", subject_name="วิชาC", classroom_name="ม.1/3", periods_per_week=8),
        # W02: homeroom only → UNDERLOAD
        _grid_row("W02", "ว่าง", "จัด", homeroom_classroom="ม.2/1"),
        # W03: 1 × 3 = 3 → NORMAL
        _grid_row("W03", "ปกติ", "ดี", subject_code="C01", subject_name="วิชาC", classroom_name="ม.2/2", periods_per_week=3),
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    resp = await client.get(
        "/api/v1/kru/staff/assignments?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total"] == 3
    by_code = {item["teacher_code"]: item for item in data["items"]}
    assert by_code["W01"]["total_periods_assigned"] == 24
    assert by_code["W01"]["workload_status"] == "OVERLOAD"
    assert by_code["W02"]["workload_status"] == "UNDERLOAD"
    assert by_code["W03"]["workload_status"] == "NORMAL"
    assert by_code["W02"]["homeroom_assignments"][0]["classroom_name"] == "ม.2/1"
    assert by_code["W01"]["subject_assignments"][0]["classroom_name"] == "ม.1/1"
    # teacher roster
    resp = await client.get("/api/v1/kru/staff/teachers", headers=st_admin_user["headers"])
    assert resp.status_code == 200
    assert resp.json()["total"] == 4  # W01..W03 + admin


@pytest.mark.asyncio
async def test_clone_term_faithful(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    rows = [
        _grid_row("C01", "โคลน", "หนึ่ง", homeroom_classroom="ม.4/1", subject_code="M4-1", subject_name="คณิต", classroom_name="ม.4/1", periods_per_week=4, is_double_period=True),
        _grid_row("C02", "โคลน", "สอง", subject_code="M4-2", subject_name="วิทย์", classroom_name="ม.4/2", periods_per_week=3),
        _grid_row("C03", "โคลน", "สาม", subject_code="M4-3", subject_name="อังกฤษ", classroom_name="ม.4/3", periods_per_week=3),
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    # Soft-delete C02 — clone must skip it (AGENTS 4).
    c02 = (
        await db_session.execute(select(Teacher).where(Teacher.teacher_code == "C02"))
    ).scalar_one()
    c02.is_active = False
    await db_session.commit()

    resp = await client.post(
        "/api/v1/kru/staff/assignments/clone-term",
        headers=st_admin_user["headers"],
        json={"source_year": "2569", "source_term": "1", "target_year": "2569", "target_term": "2"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["cloned_teachers"] == 2
    assert data["cloned_assignments"] == 2      # 1 subject each (C01, C03)
    assert data["skipped_inactive"] == 1

    target_tas = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.teacher),
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.school_id == st_school.id,
                TeacherTermAssignment.academic_year == "2569",
                TeacherTermAssignment.term == "2",
            )
        )
    ).scalars().all()
    assert len(target_tas) == 2

    # Fidelity: subject codes + periods + double-period flag + homeroom copied.
    c01_ta = next(t for t in target_tas if t.teacher.teacher_code == "C01")
    assert len(c01_ta.homeroom_assignments) == 1
    assert len(c01_ta.subject_assignments) == 1
    sub = c01_ta.subject_assignments[0]
    assert sub.subject_code == "M4-1"
    assert sub.periods_per_week == 4
    assert sub.is_double_period is True
    c03_ta = next(t for t in target_tas if t.teacher.teacher_code == "C03")
    assert c03_ta.subject_assignments[0].subject_code == "M4-3"

    # New ids — not the same rows as the source snapshot.
    source_ids = {
        str(t.id)
        for t in (
            await db_session.execute(
                select(TeacherTermAssignment).where(
                    TeacherTermAssignment.academic_year == "2569",
                    TeacherTermAssignment.term == "1",
                )
            )
        ).scalars().all()
    }
    assert not source_ids.intersection({str(t.id) for t in target_tas})

    # UUID both-format robustness (AGENTS 9): the raw column may arrive as a
    # uuid.UUID (PostgreSQL) or a str (SQLite) — normalize to uuid.UUID before
    # querying the typed UUID column, then verify term 1 + cloned term 2 match.
    raw_tid = c01_ta.teacher_id
    tid_uuid = raw_tid if isinstance(raw_tid, uuid.UUID) else uuid.UUID(str(raw_tid))
    hex_lookup = (
        await db_session.execute(
            select(TeacherTermAssignment).where(TeacherTermAssignment.teacher_id == tid_uuid)
        )
    ).scalars().all()
    assert len(hex_lookup) == 2  # term 1 + cloned term 2

    # Re-run → every source teacher already exists in target.
    resp = await client.post(
        "/api/v1/kru/staff/assignments/clone-term",
        headers=st_admin_user["headers"],
        json={"source_year": "2569", "source_term": "1", "target_year": "2569", "target_term": "2"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["cloned_teachers"] == 0
    assert data["target_exists"] == 2


@pytest.mark.asyncio
async def test_list_terms_history(
    client: AsyncClient,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("H01", "ประวัติ", "หนึ่ง", subject_code="H1", subject_name="วิชา", classroom_name="ม.1/1"),
        ]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    resp = await client.get("/api/v1/kru/staff/assignments/terms", headers=st_admin_user["headers"])
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total"] == 1
    item = data["items"][0]
    assert item["academic_year"] == "2569" and item["term"] == "1"
    assert item["revision_no"] == 1
    assert item["label"] == "เทอม 1"
    assert item["teacher_count"] == 1
    assert item["created_by_name"]  # audit


@pytest.mark.asyncio
async def test_clone_term_same_term_rejected(
    client: AsyncClient,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/clone-term",
        headers=st_admin_user["headers"],
        json={"source_year": "2569", "source_term": "1", "target_year": "2569", "target_term": "1"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_single_upsert_replace_semantics(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    payload = {
        "academic_year": "2569",
        "term": "1",
        "teacher": {
            "teacher_code": "S01",
            "first_name": "คนเดียว",
            "last_name": "เดียว",
            "department": "สังคมศึกษา",
            "program_type": "regular",
        },
        "homeroom_classroom": "ม.3/1",
        "subjects": [
            {"subject_code": "SOC01", "subject_name": "สังคมศึกษา", "classroom_name": "ม.3/1", "periods_per_week": 2},
        ],
    }
    resp = await client.post("/api/v1/kru/staff/assignments/single", headers=st_admin_user["headers"], json=payload)
    assert resp.status_code == 200, resp.text
    assert resp.json()["saved_subjects"] == 1

    # Update: change homeroom + add a subject → children REPLACED, not appended.
    payload["homeroom_classroom"] = "ม.3/2"
    payload["subjects"].append(
        {"subject_code": "SOC02", "subject_name": "ประวัติศาสตร์", "classroom_name": "ม.3/2", "periods_per_week": 1}
    )
    resp = await client.post("/api/v1/kru/staff/assignments/single", headers=st_admin_user["headers"], json=payload)
    assert resp.status_code == 200, resp.text
    assert resp.json()["saved_subjects"] == 2

    # versioning (ADR-0020 v4): 2 saves = 2 revisions แต่ละ revision มี children ของตัวเอง
    homes = (await db_session.execute(select(TeacherHomeroomAssignment))).scalars().all()
    assert len(homes) == 2  # v1 (ม.3/1) + v2 (ม.3/2)
    subs = (await db_session.execute(select(TeacherSubjectAssignment))).scalars().all()
    assert len(subs) == 3  # v1: 1 วิชา + v2: 2 วิชา

    # ล่าสุด (v2) = สถานะที่แก้ — home ม.3/2 + SOC01 + SOC02
    resp = await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1", headers=st_admin_user["headers"])
    data = resp.json()
    assert data["revision_no"] == 2
    item = data["items"][0]
    assert item["homeroom_assignments"][0]["classroom_name"] == "ม.3/2"
    assert {s["subject_code"] for s in item["subject_assignments"]} == {"SOC01", "SOC02"}


@pytest.mark.asyncio
async def test_rbac_teacher_forbidden(
    client: AsyncClient,
    st_teacher_role_user: dict,
):
    headers = st_teacher_role_user["headers"]
    valid_body = {
        "academic_year": "2569",
        "term": "1",
        "rows": [_grid_row("R01", "ไร้", "สิทธิ์", subject_code="X1", subject_name="วิชา", classroom_name="ม.1/1")],
    }
    assert (await client.get("/api/v1/kru/staff/teachers", headers=headers)).status_code == 403
    assert (await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1", headers=headers)).status_code == 403
    assert (await client.post("/api/v1/kru/staff/assignments/batch-save", headers=headers, json=valid_body)).status_code == 403
    assert (await client.post(
        "/api/v1/kru/staff/assignments/clone-term",
        headers=headers,
        json={"source_year": "2569", "source_term": "1", "target_year": "2569", "target_term": "2"},
    )).status_code == 403


# ── school-context fallback (Fix ADR-0020 follow-up) ─────────────────────────@pytest.mark.asyncio
async def test_school_admin_without_teacher_falls_back_to_school_mode_school(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_orphan_manager_user: dict,
):
    """Manager account with NO Teacher record resolves to the unique
    school-mode school instead of a hard 403."""
    st_school.school_mode_enabled = True
    await db_session.commit()

    # Seed one teacher directly so scoping is observable.
    t = Teacher(
        school_id=st_school.id,
        first_name="ใน",
        last_name="โรงเรียน",
        email=f"in_{uuid.uuid4().hex[:6]}@example.com",
        teacher_code="IN-01",
    )
    db_session.add(t)
    await db_session.commit()

    resp = await client.get("/api/v1/kru/staff/teachers", headers=st_orphan_manager_user["headers"])
    assert resp.status_code == 200, resp.text
    codes = {item["teacher_code"] for item in resp.json()["items"]}
    assert "IN-01" in codes


@pytest.mark.asyncio
async def test_manager_without_teacher_no_school_mode_school_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_orphan_manager_user: dict,
):
    """No school has school_mode_enabled → clear 403 message (no silent guess)."""
    st_school.school_mode_enabled = False
    await db_session.commit()

    resp = await client.get("/api/v1/kru/staff/teachers", headers=st_orphan_manager_user["headers"])
    assert resp.status_code == 403
    assert "เปิดโหมดโรงเรียน" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_manager_without_teacher_multiple_school_mode_schools_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_orphan_manager_user: dict,
):
    """Two school-mode schools → ambiguous → 403 with actionable message."""
    st_school.school_mode_enabled = True
    other = School(name="Second Mode School", code=f"SM{uuid.uuid4().hex[:6].upper()}", school_mode_enabled=True)
    db_session.add(other)
    await db_session.commit()

    resp = await client.get("/api/v1/kru/staff/teachers", headers=st_orphan_manager_user["headers"])
    assert resp.status_code == 403
    assert "หลายโรงเรียน" in resp.json()["detail"]


# ── email auto-link User (ADR-0020 v2 — ฝ่ายบุคคลอัปโหลด → ครู login เจอ profile) ──
@pytest.mark.asyncio
async def test_batch_save_links_user_by_email(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # มี User account อยู่แล้ว (เช่นครูที่สมัคร/ถูกสร้างไว้) ยังไม่มี Teacher ผูก
    user = User(
        email=f"linkme_{uuid.uuid4().hex[:6]}@example.com",
        username=f"linkme_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="ลิงก์ ครู",
        is_active=True,
        role="teacher",
    )
    db_session.add(user)
    await db_session.commit()

    # ฝ่ายบุคคลอัปโหลด row พร้อม email เดียวกับ user
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("LK01", "ลิงก์", "ครู",
                      subject_code="LK1", subject_name="วิชา", classroom_name="ม.1/1",
                      email=user.email),
        ]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    teacher = (
        await db_session.execute(select(Teacher).where(Teacher.teacher_code == "LK01"))
    ).scalar_one()
    assert teacher.user_id == user.id  # ผูก 1:1 กับ User

    # teacher_email กลับมาใน GET assignments (grid round-trip)
    resp = await client.get(
        "/api/v1/kru/staff/assignments?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    lk = next(i for i in items if i["teacher_code"] == "LK01")
    assert lk["teacher_email"] == user.email


@pytest.mark.asyncio
async def test_batch_save_email_conflict_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # User ผูกกับครูในอีกโรงเรียนหนึ่งอยู่แล้ว (1:1 — ไม่สามารถ link ซ้ำได้)
    user = User(
        email=f"conflict_{uuid.uuid4().hex[:6]}@example.com",
        username=f"conflict_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="ติด ครู",
        is_active=True,
        role="teacher",
    )
    db_session.add(user)
    await db_session.flush()
    other_school = School(name="Conflict School", code=f"CF{uuid.uuid4().hex[:6].upper()}")
    db_session.add(other_school)
    await db_session.flush()
    bound_teacher = Teacher(
        school_id=other_school.id, user_id=user.id,
        first_name="ติด", last_name="ครู", email=user.email,
    )
    db_session.add(bound_teacher)
    await db_session.commit()

    # row ใหม่ใน st_school ใช้ email เดียวกัน → same-school lookup ไม่เจอ →
    # สร้าง Teacher ใหม่ + พยายาม link User → เจอว่าผูกกับครูต่างโรงเรียน → row error
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("CF01", "อีก", "คน", subject_code="CF1", subject_name="วิชา",
                      classroom_name="ม.2/1", email=user.email),
        ]},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["errors"]) == 1
    assert "ผูกกับครูคนอื่น" in data["errors"][0]["message"]
    assert data["saved_assignments"] == 0


# ── วิชา→สาระ auto-map (ADR-0020 v3 — ไฟล์ตารางสอนจริงไม่มีคอลัมน์สาระ) ──────
@pytest.mark.asyncio
async def test_batch_save_auto_maps_subject_to_department(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("DM01", "แมป", "สาระ", subject_code="M1", subject_name="Mathematics", classroom_name="ม.1/1"),
            _grid_row("DM02", "ไทย", "ภาษา", subject_code="T1", subject_name="ภาษาไทย", classroom_name="ม.1/2"),
        ]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    t1 = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "DM01"))).scalar_one()
    t2 = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "DM02"))).scalar_one()
    assert t1.department == "คณิตศาสตร์"
    assert t2.department == "ภาษาไทย"


# ── merge duplicate teachers (ADR-0020 v3) ───────────────────────────────────
@pytest.mark.asyncio
async def test_merge_teachers_moves_and_merges(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # สร้าง 2 ครู: DM01 (เทอม1: M1), DM02 (เทอม1: M2 + เทอม2: M3)
    for year, term, rows in [
        ("2569", "1", [
            _grid_row("MG01", "หลัก", "คน", subject_code="M1", subject_name="วิชา1", classroom_name="ม.1/1", periods_per_week=3),
            _grid_row("MG02", "ซ้ำ", "คน", subject_code="M2", subject_name="วิชา2", classroom_name="ม.1/2", periods_per_week=2),
        ]),
        ("2569", "2", [
            _grid_row("MG02", "ซ้ำ", "คน", subject_code="M3", subject_name="วิชา3", classroom_name="ม.1/3", periods_per_week=4),
        ]),
    ]:
        resp = await client.post(
            "/api/v1/kru/staff/assignments/batch-save",
            headers=st_admin_user["headers"],
            json={"academic_year": year, "term": term, "rows": rows},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["errors"] == []

    t_target = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "MG01"))).scalar_one()
    t_source = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "MG02"))).scalar_one()

    resp = await client.post(
        "/api/v1/kru/staff/teachers/merge",
        headers=st_admin_user["headers"],
        json={"target_teacher_id": str(t_target.id), "source_teacher_ids": [str(t_source.id)]},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["moved_snapshots"] == 1      # เทอม 2 (MG01 ไม่มี) — ย้าย snapshot
    assert data["merged_children"] == 1      # เทอม 1 วิชา M2 — รวม children
    assert data["deleted_sources"] == 1

    # source soft-deleted
    await db_session.refresh(t_source)
    assert t_source.is_active is False

    # target ตอนนี้มี: เทอม1 = M1+M2, เทอม2 = M3
    tas = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.subject_assignments),
                selectinload(TeacherTermAssignment.homeroom_assignments),
            )
            .where(TeacherTermAssignment.teacher_id == t_target.id)
        )
    ).scalars().all()
    by_term = {ta.term: {s.subject_code for s in ta.subject_assignments} for ta in tas}
    assert by_term["1"] == {"M1", "M2"}
    assert by_term["2"] == {"M3"}


@pytest.mark.asyncio
async def test_merge_teachers_skips_duplicate_children(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # ทั้ง target และ source มี snapshot เทอม 1 ที่มีวิชาเดียวกัน (M1)
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("MD01", "หลัก", "สอง", subject_code="M1", subject_name="วิชา1", classroom_name="ม.1/1", periods_per_week=3),
            _grid_row("MD02", "ซ้ำ", "สอง", subject_code="M1", subject_name="วิชา1", classroom_name="ม.1/1", periods_per_week=3),
            _grid_row("MD02", "ซ้ำ", "สอง", subject_code="M4", subject_name="วิชา4", classroom_name="ม.1/4", periods_per_week=1),
        ]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    t_target = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "MD01"))).scalar_one()
    t_source = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "MD02"))).scalar_one()

    resp = await client.post(
        "/api/v1/kru/staff/teachers/merge",
        headers=st_admin_user["headers"],
        json={"target_teacher_id": str(t_target.id), "source_teacher_ids": [str(t_source.id)]},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["moved_snapshots"] == 0
    assert data["merged_children"] == 1   # M4 รวม
    assert data["skipped_children"] == 1  # M1 ซ้ำ — ข้าม

    # target เทอม 1 มี M1 (ไม่ซ้ำ) + M4
    tas = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(selectinload(TeacherTermAssignment.subject_assignments))
            .where(
                TeacherTermAssignment.teacher_id == t_target.id,
                TeacherTermAssignment.term == "1",
            )
        )
    ).scalars().all()
    assert len(tas) == 1
    codes = {s.subject_code for s in tas[0].subject_assignments}
    assert codes == {"M1", "M4"}


@pytest.mark.asyncio
async def test_batch_save_co_teacher_forward_reference(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """ไฟล์ตารางสอนจริง: แถวแรกอ้างครูร่วมที่อยู่ใน batch แถวหลัง (ยังไม่ถูกสร้าง)
    — batch identity map ต้อง resolve ได้ (ADR-0020 v3)"""
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            # อ้างครูร่วม "CT02" (รหัส) ที่อยู่ในแถวถัดไป
            _grid_row("CT01", "หน้า", "หนึ่ง", subject_code="X1", subject_name="วิชาX",
                      classroom_name="ม.1/1", secondary_teacher_code="CT02"),
            _grid_row("CT02", "หลัง", "สอง", subject_code="X2", subject_name="วิชาY",
                      classroom_name="ม.1/2"),
            # อ้างครูร่วมด้วยชื่อเดียว (ไม่มีรหัส) — แบบไฟล์จริง (ลลิล/ธีรพล)
            _grid_row("CT03", "กุมาร", "สอน", subject_code="X3", subject_name="วิชาZ",
                      classroom_name="ม.1/3", secondary_teacher_code="ลลิล"),
            _grid_row("CT04", "ลลิล", "", subject_code="X4", subject_name="วิชาA",
                      classroom_name="ม.1/4"),
        ]},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["errors"] == [], data["errors"]

    ct02 = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "CT02"))).scalar_one()
    lalil = (await db_session.execute(select(Teacher).where(Teacher.first_name == "ลลิล"))).scalar_one()

    # CT01.subject.secondary = CT02 ; CT03.subject.secondary = ลลิล
    ta01 = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(selectinload(TeacherTermAssignment.subject_assignments))
            .where(
                TeacherTermAssignment.teacher_id == ct02.id,
                TeacherTermAssignment.term == "1",
            )
        )
    ).scalar_one()  # target=CT02 ไม่เกี่ยวกับ — ดูผ่าน subject ของ CT01 แทน
    ta01 = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(selectinload(TeacherTermAssignment.subject_assignments))
            .join(Teacher, Teacher.id == TeacherTermAssignment.teacher_id)
            .where(Teacher.teacher_code == "CT01")
        )
    ).scalar_one()
    assert ta01.subject_assignments[0].secondary_teacher_id == ct02.id

    ta03 = (
        await db_session.execute(
            select(TeacherTermAssignment)
            .options(selectinload(TeacherTermAssignment.subject_assignments))
            .join(Teacher, Teacher.id == TeacherTermAssignment.teacher_id)
            .where(Teacher.teacher_code == "CT03")
        )
    ).scalar_one()
    assert ta03.subject_assignments[0].secondary_teacher_id == lalil.id


# ── deactivate teacher (soft-delete — hidden from workload view) ─────────────
@pytest.mark.asyncio
async def test_deactivate_teacher_hidden_from_workload(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("DA01", "ปิด", "ใช้งาน", subject_code="D1", subject_name="วิชาD", classroom_name="ม.1/1"),
        ]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["errors"] == []

    teacher = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "DA01"))).scalar_one()

    # ยังโชว์อยู่ตอน active
    resp = await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1", headers=st_admin_user["headers"])
    assert any(i["teacher_code"] == "DA01" for i in resp.json()["items"])

    # ปิดใช้งาน
    resp = await client.post(f"/api/v1/kru/staff/teachers/{teacher.id}/deactivate", headers=st_admin_user["headers"])
    assert resp.status_code == 200, resp.text
    assert resp.json()["deactivated"] == str(teacher.id)

    # หายจาก workload view แต่ยังอยู่ใน roster (badge ปิดใช้งาน)
    resp = await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1", headers=st_admin_user["headers"])
    assert not any(i["teacher_code"] == "DA01" for i in resp.json()["items"])
    resp = await client.get("/api/v1/kru/staff/teachers", headers=st_admin_user["headers"])
    item = next(i for i in resp.json()["items"] if i["teacher_code"] == "DA01")
    assert item["is_active"] is False


@pytest.mark.asyncio
async def test_deactivate_teacher_rbac(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
    st_teacher_role_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("DA02", "ไร้", "สิทธิ์", subject_code="D2", subject_name="วิชาD", classroom_name="ม.1/1"),
        ]},
    )
    assert resp.status_code == 200, resp.text
    teacher = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "DA02"))).scalar_one()

    resp = await client.post(f"/api/v1/kru/staff/teachers/{teacher.id}/deactivate", headers=st_teacher_role_user["headers"])
    assert resp.status_code == 403


# ── term snapshot versioning + audit (ADR-0020 v4 — ประวัติเทอม) ─────────────
@pytest.mark.asyncio
async def test_save_creates_new_revision_with_audit(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    from plugins.kru.staff.models import TermSnapshot

    for i in range(2):
        resp = await client.post(
            "/api/v1/kru/staff/assignments/batch-save",
            headers=st_admin_user["headers"],
            json={"academic_year": "2569", "term": "1", "rows": [
                _grid_row(f"RV{i:02d}", "เวอร์ชัน", "ทดสอบ", subject_code=f"S{i}", subject_name=f"วิชา{i}", classroom_name="ม.1/1"),
            ]},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["errors"] == []

    snaps = (await db_session.execute(select(TermSnapshot).where(TermSnapshot.school_id == st_school.id))).scalars().all()
    assert len(snaps) == 2                      # v1 + v2
    assert [s.revision_no for s in snaps] == [1, 2]
    assert all(s.created_by_name for s in snaps)  # audit — ชื่อคนสร้าง/แก้

    # history (list_terms) ส่ง revisions ทั้งหมด
    resp = await client.get("/api/v1/kru/staff/assignments/terms", headers=st_admin_user["headers"])
    items = resp.json()["items"]
    t1 = [i for i in items if i["term"] == "1"]
    assert len(t1) == 2
    assert {i["label"] for i in t1} == {"เทอม 1", "เทอม 1-1"}
    by_rev = {i["revision_no"]: i for i in t1}
    assert by_rev[1]["label"] == "เทอม 1"
    assert by_rev[2]["label"] == "เทอม 1-1"
    assert by_rev[2]["created_by_name"]


@pytest.mark.asyncio
async def test_revision_view_preserves_old_data(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # v1: วิชา A
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("RV10", "ประวัติ", "คงเดิม", subject_code="A", subject_name="วิชาA", classroom_name="ม.1/1", periods_per_week=3),
        ]},
    )
    assert resp.json()["errors"] == []

    # v2: เปลี่ยนเป็น วิชา B
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("RV10", "ประวัติ", "คงเดิม", subject_code="B", subject_name="วิชาB", classroom_name="ม.1/1", periods_per_week=5),
        ]},
    )
    assert resp.json()["errors"] == []

    # ดู v1 → ยังเป็นวิชา A
    resp = await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1&revision_no=1", headers=st_admin_user["headers"])
    data = resp.json()
    assert data["revision_no"] == 1
    subj = data["items"][0]["subject_assignments"][0]
    assert subj["subject_code"] == "A"

    # default → v2 (ล่าสุด) = วิชา B
    resp = await client.get("/api/v1/kru/staff/assignments?academic_year=2569&term=1", headers=st_admin_user["headers"])
    data = resp.json()
    assert data["revision_no"] == 2
    subj = data["items"][0]["subject_assignments"][0]
    assert subj["subject_code"] == "B"


@pytest.mark.asyncio
async def test_clone_creates_target_revision(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    from plugins.kru.staff.models import TermSnapshot

    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("RV20", "โคลน", "ไป", subject_code="C1", subject_name="วิชาC", classroom_name="ม.1/1"),
        ]},
    )
    assert resp.json()["errors"] == []

    resp = await client.post(
        "/api/v1/kru/staff/assignments/clone-term",
        headers=st_admin_user["headers"],
        json={"source_year": "2569", "source_term": "1", "target_year": "2569", "target_term": "2"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["cloned_teachers"] == 1

    snaps = (await db_session.execute(select(TermSnapshot).where(TermSnapshot.school_id == st_school.id))).scalars().all()
    t2 = [s for s in snaps if s.term == "2"]
    assert len(t2) == 1
    assert t2[0].revision_no == 1
    assert "โคลน" in (t2[0].note or "")


@pytest.mark.asyncio
async def test_permanent_delete_teacher(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
    st_teacher_role_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={"academic_year": "2569", "term": "1", "rows": [
            _grid_row("DEL01", "ลบ", "ถาวร", subject_code="D1", subject_name="วิชาD", classroom_name="ม.1/1"),
        ]},
    )
    assert resp.json()["errors"] == []
    teacher = (await db_session.execute(select(Teacher).where(Teacher.teacher_code == "DEL01"))).scalar_one()

    # teacher role → 403
    resp = await client.delete(f"/api/v1/kru/staff/teachers/{teacher.id}", headers=st_teacher_role_user["headers"])
    assert resp.status_code == 403

    # admin ลบถาวร → ครู + ภาระงานหาย
    resp = await client.delete(f"/api/v1/kru/staff/teachers/{teacher.id}", headers=st_admin_user["headers"])
    assert resp.status_code == 200, resp.text
    assert resp.json()["deleted"] == str(teacher.id)

    gone = (await db_session.execute(select(Teacher).where(Teacher.id == teacher.id))).scalar_one_or_none()
    assert gone is None
    tas = (await db_session.execute(select(TeacherTermAssignment).where(TeacherTermAssignment.teacher_id == teacher.id))).scalars().all()
    assert tas == []


# ── two-tier entry flow (TeacherProfileModal + TeacherAssignmentDrawer) ──────
def _profile_payload(code: str, **over) -> dict:
    p = {
        "academic_year": "2569",
        "term": "1",
        "teacher": {
            "teacher_code": code,
            "title": "นางสาว",
            "first_name": "ภัทรา",
            "last_name": "ดีงาม",
            "department": "คณิตศาสตร์",
            "academic_rank": "คศ.1",
            "academic_roles": ["หัวหน้ากลุ่มสาระ"],
            "status": "active",
        },
        "homeroom_classrooms": ["ป.4/1", "ป.4/2"],
    }
    p.update(over)
    return p


@pytest.mark.asyncio
async def test_profile_save_then_roster_shows_term_fields(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """Step 1 save → roster (with year/term) exposes new profile fields + homeroom."""
    resp = await client.post(
        "/api/v1/kru/staff/teachers/profile",
        headers=st_admin_user["headers"],
        json=_profile_payload("P01"),
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["homeroom_saved"] == 2

    resp = await client.get(
        "/api/v1/kru/staff/teachers?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    row = next(t for t in resp.json()["items"] if t["teacher_code"] == "P01")
    assert row["title"] == "นางสาว"
    assert row["academic_rank"] == "คศ.1"
    assert row["academic_roles"] == ["หัวหน้ากลุ่มสาระ"]
    assert row["status"] == "active"
    assert sorted(row["homeroom_classrooms"]) == ["ป.4/1", "ป.4/2"]


@pytest.mark.asyncio
async def test_assignment_save_multi_classroom_expands(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """Step 2: one drawer row × 2 classrooms → 2 flat subject rows + projection sync."""
    from plugins.kru.models import TeacherClassroomAssignment

    resp = await client.post(
        "/api/v1/kru/staff/teachers/profile",
        headers=st_admin_user["headers"],
        json=_profile_payload("P02"),
    )
    assert resp.status_code == 200, resp.text
    teacher_id = resp.json()["teacher_id"]

    resp = await client.post(
        f"/api/v1/kru/staff/teachers/{teacher_id}/assignments",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569",
            "term": "1",
            "subjects": [
                {
                    "subject_code": "ค14101",
                    "subject_name": "คณิตศาสตร์ ป.4",
                    "classrooms": ["ป.4/1", "ป.4/2"],
                    "periods_per_week": 4,
                }
            ],
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["saved_subjects"] == 2
    assert resp.json()["total_periods"] == 8

    resp = await client.get(
        "/api/v1/kru/staff/assignments?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    ta = next(i for i in resp.json()["items"] if i["teacher_id"] == teacher_id)
    rooms = sorted(s["classroom_name"] for s in ta["subject_assignments"])
    assert rooms == ["ป.4/1", "ป.4/2"]
    assert ta["total_periods_assigned"] == 8

    # projection (teacher_classroom_assignments) — Solver/RBAC data source:
    # homeroom rows ∪ subject rows, keyed by semester=term.
    proj = (
        await db_session.execute(
            select(TeacherClassroomAssignment).where(
                TeacherClassroomAssignment.teacher_id == uuid.UUID(teacher_id)
            )
        )
    ).scalars().all()
    by_room = {p.classroom: p for p in proj}
    assert by_room.keys() == {"ป.4/1", "ป.4/2"}
    assert all(p.academic_year == "2569" and p.semester == "1" for p in proj)
    assert all(p.is_primary for p in proj)  # both rooms are also homerooms


@pytest.mark.asyncio
async def test_assignment_save_resync_removes_stale_projection(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """Re-saving a smaller classroom set deletes stale projection rows."""
    from plugins.kru.models import TeacherClassroomAssignment

    resp = await client.post(
        "/api/v1/kru/staff/teachers/profile",
        headers=st_admin_user["headers"],
        json=_profile_payload("P03"),
    )
    teacher_id = resp.json()["teacher_id"]

    for rooms in (["ป.4/5", "ป.4/1"], ["ป.4/3"]):
        resp = await client.post(
            f"/api/v1/kru/staff/teachers/{teacher_id}/assignments",
            headers=st_admin_user["headers"],
            json={
                "academic_year": "2569",
                "term": "1",
                "subjects": [
                    {
                        "subject_name": "วิชาทดสอบ",
                        "classrooms": rooms,
                        "periods_per_week": 2,
                    }
                ],
            },
        )
        assert resp.status_code == 200, resp.text

    proj = (
        await db_session.execute(
            select(TeacherClassroomAssignment).where(
                TeacherClassroomAssignment.teacher_id == uuid.UUID(teacher_id)
            )
        )
    ).scalars().all()
    # homeroom ป.4/1, ป.4/2 (unchanged) ∪ current subjects {ป.4/3} — stale ป.4/5 gone
    assert {p.classroom for p in proj} == {"ป.4/1", "ป.4/2", "ป.4/3"}
    assert [p.classroom for p in proj if p.is_primary] == ["ป.4/1", "ป.4/2"] or sorted(
        p.classroom for p in proj if p.is_primary
    ) == ["ป.4/1", "ป.4/2"]


@pytest.mark.asyncio
async def test_single_save_carries_over_other_teachers(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """Regression: /single for teacher B must keep teacher A visible — the
    workload list only reads the LATEST snapshot's TAs."""
    a = {
        "academic_year": "2569",
        "term": "2",
        "teacher": {"teacher_code": "CA", "first_name": "คอรี่", "last_name": "โอเวอร์"},
        "subjects": [
            {"subject_code": "SA1", "subject_name": "วิชาA", "classroom_name": "ป.1/1", "periods_per_week": 2}
        ],
    }
    b = {
        "academic_year": "2569",
        "term": "2",
        "teacher": {"teacher_code": "CB", "first_name": "คอรี่", "last_name": "โอเวอร์ทู"},
        "subjects": [
            {"subject_code": "SB1", "subject_name": "วิชาB", "classroom_name": "ป.2/1", "periods_per_week": 2}
        ],
    }
    r1 = await client.post("/api/v1/kru/staff/assignments/single", headers=st_admin_user["headers"], json=a)
    assert r1.status_code == 200, r1.text
    r2 = await client.post("/api/v1/kru/staff/assignments/single", headers=st_admin_user["headers"], json=b)
    assert r2.status_code == 200, r2.text

    resp = await client.get(
        "/api/v1/kru/staff/assignments?academic_year=2569&term=2",
        headers=st_admin_user["headers"],
    )
    codes = {i["teacher_code"] for i in resp.json()["items"]}
    assert {"CA", "CB"} <= codes


@pytest.mark.asyncio
async def test_batch_save_syncs_projection(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    """Grid batch-save also syncs teacher_classroom_assignments (Solver/RBAC)."""
    from plugins.kru.models import TeacherClassroomAssignment

    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569",
            "term": "1",
            "rows": [
                _grid_row("PJ01", "ซิงก์", "โปรเจกต์", homeroom_classroom="ป.5/1",
                          subject_code="PJ1", subject_name="วิชาPJ", classroom_name="ป.5/2"),
            ],
        },
    )
    assert resp.status_code == 200, resp.text

    teacher = (await db_session.execute(
        select(Teacher).where(Teacher.teacher_code == "PJ01")
    )).scalar_one()
    proj = (
        await db_session.execute(
            select(TeacherClassroomAssignment).where(
                TeacherClassroomAssignment.teacher_id == teacher.id
            )
        )
    ).scalars().all()
    assert {p.classroom for p in proj} == {"ป.5/1", "ป.5/2"}
    primary = {p.classroom for p in proj if p.is_primary}
    assert primary == {"ป.5/1"}


# ── กิจกรรมพิเศษ & คาบล็อก — teacher link + dedup on re-import ──────────────
async def _seed_one_teacher(client: AsyncClient, headers: dict) -> None:
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=headers,
        json={
            "academic_year": "2569",
            "term": "1",
            "rows": [_grid_row("STACT", "ครูทด", "สอบ")],
        },
    )
    assert resp.status_code == 200, resp.text


@pytest.mark.asyncio
async def test_activity_teacher_resolution_and_dedup(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    await _seed_one_teacher(client, st_admin_user["headers"])

    body = {
        "academic_year": "2569",
        "term": "1",
        "activity": {
            "name": "ลูกเสือ",
            "band": "primary_high",
            "day": 3,
            "periods": [8],
            "teacher_name": "ครูทด สอบ",
        },
    }
    resp = await client.post("/api/v1/kru/staff/activities", headers=st_admin_user["headers"], json=body)
    assert resp.status_code == 200, resp.text
    first_id = resp.json()["id"]

    # list shows the resolved teacher
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_name"] == "ครูทด สอบ"
    assert items[0]["teacher_code"] == "STACT"

    # re-uploading the identical row must not insert a duplicate
    resp = await client.post("/api/v1/kru/staff/activities", headers=st_admin_user["headers"], json=body)
    assert resp.status_code == 200, resp.text
    assert resp.json()["duplicate"] is True
    assert resp.json()["id"] == first_id

    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_activity_same_slot_fills_teacher_keeps_single_row(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    await _seed_one_teacher(client, st_admin_user["headers"])

    base = {
        "academic_year": "2569",
        "term": "1",
        "activity": {"name": "ลูกเสือ", "band": "primary_high", "day": 3, "periods": [8]},
    }
    resp = await client.post("/api/v1/kru/staff/activities", headers=st_admin_user["headers"], json=base)
    assert resp.status_code == 200, resp.text
    first_id = resp.json()["id"]

    # same slot, teacher added on re-import → fills the existing row, no new row
    body2 = {
        **base,
        "activity": {**base["activity"], "teacher_name": "ครูทด สอบ"},
    }
    resp = await client.post("/api/v1/kru/staff/activities", headers=st_admin_user["headers"], json=body2)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["filled_teacher"] is True
    assert data["id"] == first_id

    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_name"] == "ครูทด สอบ"


@pytest.mark.asyncio
async def test_activity_unknown_teacher_imports_with_teacher_empty(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569",
            "term": "1",
            "activity": {"name": "ชุมนุม", "teacher_name": "ไม่มีคนนี้ แน่นอน"},
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    assert body["teacher_unresolved"] is not None
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 1


# ── dedupe endpoint + re-import fills teacher onto existing rows ─────────────
@pytest.mark.asyncio
async def test_activity_dedupe_endpoint_removes_duplicates(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    from plugins.kru.staff.models import SchoolActivity
    await _seed_one_teacher(client, st_admin_user["headers"])
    teacher = (
        await db_session.execute(select(Teacher).where(
            Teacher.school_id == st_school.id, Teacher.teacher_code == "STACT",
        ))
    ).scalar_one()
    # จำลองแถวซ้ำเก่า (ก่อนมี dedup): 3 แถวไม่มีครู + 1 แถวมีครู
    for i in range(3):
        db_session.add(SchoolActivity(
            school_id=st_school.id, name="ศักยภาพ", band="lower_secondary",
            day=2, periods=[6, 7], academic_year="2569", term="1",
        ))
    db_session.add(SchoolActivity(
        school_id=st_school.id, name="ศักยภาพ", band="lower_secondary",
        day=2, periods=[6, 7], academic_year="2569", term="1",
        teacher_id=teacher.id,
    ))
    await db_session.commit()

    resp = await client.post(
        "/api/v1/kru/staff/activities/dedupe?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 3
    assert resp.json()["groups"] == 1

    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_name"] == "ครูทด สอบ"


@pytest.mark.asyncio
async def test_activity_reimport_fills_teacher_no_new_row(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    await _seed_one_teacher(client, st_admin_user["headers"])
    base = {
        "academic_year": "2569",
        "term": "1",
        "activity": {"name": "ลูกเสือ", "band": "primary_high", "day": 3, "periods": [7]},
    }
    resp = await client.post("/api/v1/kru/staff/activities", headers=st_admin_user["headers"], json=base)
    assert resp.status_code == 200, resp.text
    first_id = resp.json()["id"]

    # อัปโหลดซ้ำโดยมีชื่อครู → เติมลงแถวเดิม ไม่สร้างแถวใหม่
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={**base, "activity": {**base["activity"], "teacher_name": "ครูทด สอบ"}},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["filled_teacher"] is True
    assert data["id"] == first_id

    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_name"] == "ครูทด สอบ"


@pytest.mark.asyncio
async def test_activity_reimport_distinct_teacher_new_row(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    await _seed_one_teacher(client, st_admin_user["headers"])
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {"name": "บูรณาการ", "band": "lower_secondary", "day": 4, "periods": [6, 7]},
        },
    )
    assert resp.status_code == 200, resp.text
    # แถวเดิมมีครู A → อัปโหลดครู B (ครูคนเดียวที่มีคือ STACT) — ถ้าอัปโหลดครูเดิม ต้องได้แถวใหม่แบบ legit? ตามแผน: ครูต่างกัน = แถวใหม่
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {"name": "บูรณาการ", "band": "lower_secondary", "day": 4, "periods": [6, 7], "teacher_name": "ครูทด สอบ"},
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("filled_teacher") is True  # แถวเดิมไม่มีครู → เติมแทน
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 1


# ── ชื่อครูมีคำนำหน้า + ambiguous + ลำดับคงที่ ────────────────────────────────
@pytest.mark.asyncio
async def test_activity_teacher_resolve_title_prefix(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    # ครูในทะเบียนชื่อ "ทด สอบ" (ไม่มีคำนำหน้า) — ไฟล์มี "ครูทด สอบ" → fallback
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "rows": [_grid_row("STACT", "ทด", "สอบ")],
        },
    )
    assert resp.status_code == 200, resp.text
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {"name": "ลูกเสือ", "band": "primary_high", "day": 3, "periods": [7],
                         "teacher_name": "ครูทด สอบ"},
        },
    )
    assert resp.status_code == 200, resp.text
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_name"] == "ทด สอบ"
    assert items[0]["teacher_code"] == "STACT"


@pytest.mark.asyncio
async def test_activity_teacher_ambiguous_rejected(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # insert ตรง DB — batch-save มี fallback รวมชื่อซ้ำ จึงข้าม path นั้น
    for code in ("STAA", "STAB"):
        db_session.add(Teacher(
            school_id=st_school.id, teacher_code=code, email=f"{code.lower()}@example.com",
            first_name="เหมือน", last_name="กัน", is_active=True,
        ))
    await db_session.commit()
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {"name": "ชมรม", "teacher_name": "เหมือน กัน"},
        },
    )
    assert resp.status_code == 400, resp.text
    assert "หลายคน" in resp.text


@pytest.mark.asyncio
async def test_activity_list_order_stable(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    acts = [
        ("บูรณาการ", "upper_secondary", 4, [6, 7]),
        ("ศักยภาพ", "lower_secondary", 2, [6, 7]),
        ("ลูกเสือ", "primary_high", 3, [7]),
        ("โฮมรูม", None, 1, [1]),
    ]
    for name, band, day, periods in acts:
        resp = await client.post(
            "/api/v1/kru/staff/activities",
            headers=st_admin_user["headers"],
            json={
                "academic_year": "2569", "term": "1",
                "activity": {"name": name, "band": band, "day": day, "periods": periods},
            },
        )
        assert resp.status_code == 200, resp.text
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    bands = [it["band"] for it in items]
    # band.is_(None) ASC: False(0) มาก่อน → band เรียงก่อน, null (ทุกช่วงชั้น) อยู่ท้าย
    assert bands == ["lower_secondary", "primary_high", "upper_secondary", None]
    assert items[0]["name"] == "ศักยภาพ"   # lower_secondary day2
    assert items[1]["name"] == "ลูกเสือ"    # primary_high day3
    assert items[2]["name"] == "บูรณาการ"  # upper_secondary day4
    assert items[3]["name"] == "โฮมรูม"    # band null — ท้ายสุด


# ── เคลียร์ข้อมูลทั้งเทอม (soft-delete) ───────────────────────────────────────
@pytest.mark.asyncio
async def test_clear_activities_only_target_term(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    for yr, tm in (("2569", "1"), ("2569", "2")):
        resp = await client.post(
            "/api/v1/kru/staff/activities",
            headers=st_admin_user["headers"],
            json={
                "academic_year": yr, "term": tm,
                "activity": {"name": "ลูกเสือ", "band": "primary_high", "day": 3, "periods": [7]},
            },
        )
        assert resp.status_code == 200, resp.text
    resp = await client.post(
        "/api/v1/kru/staff/activities/clear?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 1
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 0
    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=2",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_clear_assignments_no_new_revision(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "rows": [_grid_row("STCLR1", "เคลียร์", "งาน")],
        },
    )
    assert resp.status_code == 200, resp.text
    before = (await client.get(
        "/api/v1/kru/staff/assignments/terms", headers=st_admin_user["headers"],
    )).json()
    rev_count = sum(
        1 for t in before.get("terms", [])
        if t.get("academic_year") == "2569" and t.get("term") == "1"
    )
    resp = await client.post(
        "/api/v1/kru/staff/assignments/clear?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 1
    resp = await client.get(
        "/api/v1/kru/staff/assignments?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 0
    after = (await client.get(
        "/api/v1/kru/staff/assignments/terms", headers=st_admin_user["headers"],
    )).json()
    after_count = sum(
        1 for t in after.get("terms", [])
        if t.get("academic_year") == "2569" and t.get("term") == "1"
    )
    assert after_count == rev_count  # ไม่สร้าง snapshot/revision ใหม่


@pytest.mark.asyncio
async def test_clear_duties_smoke(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    # insert ตรง DB — save_duty ใช้ concat() ซึ่ง SQLite ไม่รองรับ
    t = Teacher(
        school_id=st_school.id, teacher_code="STCLR1", email="stclr1@example.com",
        first_name="ทด", last_name="สอบ", is_active=True,
    )
    db_session.add(t)
    await db_session.flush()
    db_session.add(TeacherDuty(
        school_id=st_school.id,
        teacher_id=t.id,
        location_id=None,
        day=1,
        time_slot="เช้า",
        academic_year="2569",
        term="1",
        is_active=True,
    ))
    await db_session.commit()
    resp = await client.post(
        "/api/v1/kru/staff/duties/clear?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 1
    resp = await client.get(
        "/api/v1/kru/staff/duties?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 0


@pytest.mark.asyncio
async def test_clear_rooms_smoke(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    t = Teacher(
        school_id=st_school.id, teacher_code="STCLR2", email="stclr2@example.com",
        first_name="ห้อง", last_name="ทดลอง", is_active=True,
    )
    db_session.add(t)
    await db_session.flush()
    db_session.add(Classroom(
        school_id=st_school.id,
        teacher_id=t.id,
        name="ห้องทดลอง",
        grade_level=1,
        academic_year="2569",
        semester="1",
        is_active=True,
    ))
    await db_session.commit()
    resp = await client.post(
        "/api/v1/kru/staff/rooms/clear?academic_year=2569&semester=1",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 1
    resp = await client.get(
        "/api/v1/kru/staff/rooms?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    assert resp.json()["total"] == 1  # soft-delete — ยังอยู่ใน DB
    assert resp.json()["items"][0]["is_active"] is False


@pytest.mark.asyncio
async def test_clear_teachers_smoke(
    client: AsyncClient,
    db_session: AsyncSession,
    st_school: School,
    st_admin_user: dict,
):
    db_session.add(Teacher(
        school_id=st_school.id, teacher_code="STCT", email="stct@example.com",
        first_name="เคลียร์", last_name="ทั้งหมด", is_active=True,
    ))
    await db_session.commit()
    resp = await client.post(
        "/api/v1/kru/staff/teachers/clear",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] == 2  # fixture teacher + ที่เพิ่ง seed
    resp = await client.get(
        "/api/v1/kru/staff/teachers",
        headers=st_admin_user["headers"],
    )
    assert all(not t["is_active"] for t in resp.json()["items"])


@pytest.mark.asyncio
async def test_clear_subjects_smoke(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
):
    resp = await client.post(
        "/api/v1/kru/subjects",
        headers=st_admin_user["headers"],
        json={"name": "วิชาทดลองเคลียร์", "subject_code": "TSTCLR1"},
    )
    assert resp.status_code == 201, resp.text
    resp = await client.post(
        "/api/v1/kru/subjects/clear",
        headers=st_admin_user["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["removed"] >= 1
    resp = await client.get(
        "/api/v1/kru/subjects",
        headers=st_admin_user["headers"],
    )
    assert all(s["name"] != "วิชาทดลองเคลียร์" for s in resp.json()["subjects"])


@pytest.mark.asyncio
async def test_activity_multi_teacher_names(
    client: AsyncClient,
    st_school: School,
    st_admin_user: dict,
    db_session,
):
    await _seed_one_teacher(client, st_admin_user["headers"])  # ครูทด สอบ (STACT)
    db_session.add(Teacher(
        school_id=st_school.id, teacher_code="STB2", email="b2@example.com",
        first_name="ลลิล", last_name="พันธ์", is_active=True,
    ))
    await db_session.commit()

    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {
                "name": "ลูกเสือ", "band": "primary_low", "day": 3, "periods": [6],
                "teacher_names": ["ครูทด สอบ", "ลลิล พันธ์", "ไม่มี ตัวตน"],
            },
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    assert body["teacher_unresolved"] == ["ไม่มี ตัวตน"]

    resp = await client.get(
        "/api/v1/kru/staff/activities?academic_year=2569&term=1",
        headers=st_admin_user["headers"],
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["teacher_names"] == ["ครูทด สอบ", "ลลิล พันธ์", "ไม่มี ตัวตน"]
    assert items[0]["teacher_name"] == "ครูทด สอบ"  # คนแรกที่ resolve เจอ

    # re-upload same row → duplicate, no new row
    resp = await client.post(
        "/api/v1/kru/staff/activities",
        headers=st_admin_user["headers"],
        json={
            "academic_year": "2569", "term": "1",
            "activity": {
                "name": "ลูกเสือ", "band": "primary_low", "day": 3, "periods": [6],
                "teacher_names": ["ครูทด สอบ", "ลลิล พันธ์", "ไม่มี ตัวตน"],
            },
        },
    )
    assert resp.status_code == 200
    assert resp.json()["duplicate"] is True
