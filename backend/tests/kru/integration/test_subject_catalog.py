"""Subject catalog (ทะเบียนวิชาเรียน) + placeholder-identifier tests.

Covers:
* catalog CRUD / code uniqueness / soft-delete / school scoping via API;
* ``get_or_create_subject`` match rules — per-grade same-name rows, (name,
  NULL-code) dedup, duplicate file codes → distinct effective codes,
  re-import idempotency, teacher-pool auto-link;
* ``generate_subject_code`` — sequential SUBJ-###, never collides;
* placeholder identifiers — repeated K001 / repeated email never merges
  teachers; warnings are returned;
* title stripping — ``อ.สมชาย`` vs ``สมชาย`` accepted, different names not;
* card integration — createAcademicContext links/creates catalog subject,
  card_count reflects only linked cards.
"""
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.user import User
from plugins.kru.models import AcademicContext, School, Teacher
from plugins.kru.subjects.models import SchoolSubject, SchoolSubjectTeacher
from plugins.kru.subjects.service import (
    catalog_grade_from_classroom_name,
    generate_subject_code,
    get_or_create_subject,
)
from plugins.kru.teacher_codes import names_agree, strip_name_title


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
async def subj_school(db_session: AsyncSession) -> School:
    school = School(name="Subj School", code=f"SB{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def subj_admin(db_session: AsyncSession, subj_school: School) -> dict:
    user = User(
        email=f"sbadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"sbadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="Subj Admin",
        is_active=True,
        role="school_admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=subj_school.id,
        user_id=user.id,
        first_name="Subj",
        last_name="Admin",
        email=user.email,
    )
    db_session.add(teacher)
    await db_session.commit()
    return {
        "id": str(user.id),
        "school_id": str(subj_school.id),
        "teacher_id": str(teacher.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
    }


@pytest.fixture
async def subj_teacher(db_session: AsyncSession, subj_school: School) -> Teacher:
    t = Teacher(
        school_id=subj_school.id,
        first_name="ครูวิชา",
        last_name="ทดสอบ",
        email=f"t_{uuid.uuid4().hex[:6]}@example.com",
    )
    db_session.add(t)
    await db_session.commit()
    return t


def _payload(**overrides) -> dict:
    p = {
        "name": "คณิตศาสตร์พื้นฐาน",
        "subject_code": "ค11101",
        "subject_area": "คณิตศาสตร์",
        "grade_levels": [1],
        "teacher_ids": [],
    }
    p.update(overrides)
    return p


# ── unit: title stripping / name agreement ────────────────────────────────────

def test_strip_name_title_thai_and_english():
    assert strip_name_title("อ.สมชาย ใจดี") == "สมชาย ใจดี"
    assert strip_name_title("นายสมชาย ใจดี") == "สมชาย ใจดี"
    assert strip_name_title("ครู สมชาย") == "สมชาย"
    assert strip_name_title("ว่าที่ ร.ต. สมชาย ดี") == "สมชาย ดี"
    assert strip_name_title("Mr. Somchai Jaidee") == "Somchai Jaidee"
    assert strip_name_title("Dr. somchai") == "somchai"
    # not a title prefix → unchanged
    assert strip_name_title("สมชาย") == "สมชาย"
    assert strip_name_title("เด็กหญิงมานี") == "มานี"


def test_names_agree_title_only_difference():
    # names_agree(file_name, stored_first, stored_last=None)
    # identical after strip → legit code-owner match
    assert names_agree("อ.สมชาย", "สมชาย") is True
    assert names_agree("นายสมชาย", "สมชาย") is True
    assert names_agree("อ.สมชาย ใจดี", "สมชาย", "ใจดี") is True
    # different beyond titles → conflict
    assert names_agree("Dono", "สมชาย") is False
    assert names_agree("สมหญิง", "สมชาย") is False


# ── catalog service: get_or_create + code generation ─────────────────────────

@pytest.mark.asyncio
async def test_per_grade_subjects_stay_separate(db_session: AsyncSession, subj_school: School):
    """คณิตศาสตร์ ป.1 (ค11101) and ป.2 (ค12101) → TWO catalog rows."""
    s1, c1 = await get_or_create_subject(
        db_session, subj_school.id, "คณิตศาสตร์", code="ค11101", grade_level=1
    )
    s2, c2 = await get_or_create_subject(
        db_session, subj_school.id, "คณิตศาสตร์", code="ค12101", grade_level=2
    )
    await db_session.commit()
    assert c1 and c2
    assert s1.id != s2.id
    assert s1.subject_code == "ค11101"
    assert s2.subject_code == "ค12101"


@pytest.mark.asyncio
async def test_name_null_code_dedup(db_session: AsyncSession, subj_school: School):
    """(name, NULL code) must not duplicate itself."""
    s1, _ = await get_or_create_subject(db_session, subj_school.id, "สังคมศึกษา", grade_level=1)
    s2, c2 = await get_or_create_subject(db_session, subj_school.id, "สังคมศึกษา", grade_level=2)
    await db_session.commit()
    assert s1.id == s2.id
    assert not c2  # second call matched the existing NULL-code row
    # grade was appended to the existing row
    await db_session.refresh(s1)
    assert 2 in (s1.grade_levels or [])


@pytest.mark.asyncio
async def test_duplicate_file_codes_survive(db_session: AsyncSession, subj_school: School):
    """Every row carrying placeholder ค21101 → distinct effective codes, no
    collapse: first name keeps the code, later rows get NULL (auto-created)."""
    s1, _ = await get_or_create_subject(db_session, subj_school.id, "คณิตศาสตร์", code="ค21101")
    s2, _ = await get_or_create_subject(db_session, subj_school.id, "วิทยาศาสตร์", code="ค21101")
    await db_session.commit()
    assert s1.id != s2.id
    codes = set(
        (await db_session.execute(
            select(SchoolSubject.subject_code).where(
                SchoolSubject.id.in_([s1.id, s2.id])
            )
        )).scalars().all()
    )
    # exactly one row may carry ค21101; the other's code was dropped
    assert codes == {"ค21101", None}


@pytest.mark.asyncio
async def test_reimport_is_idempotent(db_session: AsyncSession, subj_school: School):
    s1, _ = await get_or_create_subject(
        db_session, subj_school.id, "ภาษาไทย", code="ท11101", grade_level=1
    )
    s2, c2 = await get_or_create_subject(
        db_session, subj_school.id, "ภาษาไทย", code="ท11101", grade_level=1
    )
    await db_session.commit()
    assert s1.id == s2.id and not c2
    count = (
        await db_session.execute(
            select(SchoolSubject).where(SchoolSubject.school_id == subj_school.id)
        )
    ).scalars().all()
    assert len(count) == 1


@pytest.mark.asyncio
async def test_generate_subject_code_sequential(db_session: AsyncSession, subj_school: School):
    c1 = await generate_subject_code(db_session, subj_school.id)
    db_session.add(SchoolSubject(
        school_id=subj_school.id, name="x1", subject_code=c1
    ))
    await db_session.flush()
    c2 = await generate_subject_code(db_session, subj_school.id)
    await db_session.commit()
    assert c1 == "SUBJ-001"
    assert c2 == "SUBJ-002"


@pytest.mark.asyncio
async def test_teacher_pool_auto_link(db_session: AsyncSession, subj_school: School, subj_teacher: Teacher):
    s, _ = await get_or_create_subject(
        db_session, subj_school.id, "ศิลปะ",
        auto_link_teacher_id=subj_teacher.id,
    )
    # idempotent — link again, no dup
    await get_or_create_subject(
        db_session, subj_school.id, "ศิลปะ",
        auto_link_teacher_id=subj_teacher.id,
    )
    await db_session.commit()
    links = (
        await db_session.execute(
            select(SchoolSubjectTeacher).where(SchoolSubjectTeacher.subject_id == s.id)
        )
    ).scalars().all()
    assert len(links) == 1
    assert links[0].teacher_id == subj_teacher.id


# ── grade normalisation helpers ───────────────────────────────────────────────

def test_catalog_grade_from_classroom_name():
    assert catalog_grade_from_classroom_name("ป.4/1") == 4
    assert catalog_grade_from_classroom_name("ม.1/3") == 7
    assert catalog_grade_from_classroom_name("อ.2/1") == 14  # +12, no collision with ป.2
    assert catalog_grade_from_classroom_name("คอมพิวเตอร์") is None


# ── API: CRUD / uniqueness / scoping / soft-delete ────────────────────────────

@pytest.mark.asyncio
async def test_subject_crud_api(client: AsyncClient, db_session: AsyncSession, subj_admin: dict):
    # create
    resp = await client.post(
        "/api/v1/kru/subjects", headers=subj_admin["headers"], json=_payload()
    )
    assert resp.status_code in (200, 201), resp.text
    sid = resp.json()["subject"]["id"]
    assert resp.json()["subject"]["subject_code"] == "ค11101"

    # duplicate (name, code) → 409
    resp2 = await client.post(
        "/api/v1/kru/subjects", headers=subj_admin["headers"], json=_payload()
    )
    assert resp2.status_code == 409

    # same name DIFFERENT code → allowed (per-grade rows)
    resp3 = await client.post(
        "/api/v1/kru/subjects", headers=subj_admin["headers"],
        json=_payload(subject_code="ค12101", grade_levels=[2]),
    )
    assert resp3.status_code in (200, 201)

    # list returns both + card_count
    resp4 = await client.get("/api/v1/kru/subjects", headers=subj_admin["headers"])
    assert resp4.status_code == 200
    subjects = resp4.json()["subjects"]
    assert len(subjects) == 2
    assert all("card_count" in s for s in subjects)
    assert all("teachers" in s for s in subjects)

    # update
    resp5 = await client.patch(
        f"/api/v1/kru/subjects/{sid}", headers=subj_admin["headers"],
        json={"subject_area": "คณิตศาสตร์ปฐม", "grade_levels": [1, 2]},
    )
    assert resp5.status_code == 200
    assert resp5.json()["subject"]["grade_levels"] == [1, 2]

    # soft delete → excluded from default list, present with include_inactive
    resp6 = await client.delete(f"/api/v1/kru/subjects/{sid}", headers=subj_admin["headers"])
    assert resp6.status_code == 200
    resp7 = await client.get("/api/v1/kru/subjects", headers=subj_admin["headers"])
    assert len(resp7.json()["subjects"]) == 1
    resp8 = await client.get(
        "/api/v1/kru/subjects", headers=subj_admin["headers"],
        params={"include_inactive": "true"},
    )
    assert len(resp8.json()["subjects"]) == 2


@pytest.mark.asyncio
async def test_subject_code_update_uniqueness(
    client: AsyncClient, db_session: AsyncSession, subj_admin: dict
):
    """PATCH cannot steal another row's code."""
    r1 = await client.post(
        "/api/v1/kru/subjects", headers=subj_admin["headers"],
        json=_payload(name="วิชาA", subject_code="A001"),
    )
    r2 = await client.post(
        "/api/v1/kru/subjects", headers=subj_admin["headers"],
        json=_payload(name="วิชาB", subject_code="B001"),
    )
    sid2 = r2.json()["subject"]["id"]
    resp = await client.patch(
        f"/api/v1/kru/subjects/{sid2}", headers=subj_admin["headers"],
        json={"subject_code": "A001"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_school_scoping(db_session: AsyncSession, subj_school: School):
    """Same (name, code) in a different school is a different row."""
    other = School(name="Other", code=f"OT{uuid.uuid4().hex[:6].upper()}")
    db_session.add(other)
    await db_session.flush()
    s1, _ = await get_or_create_subject(db_session, subj_school.id, "ไทย", code="ท1")
    s2, _ = await get_or_create_subject(db_session, other.id, "ไทย", code="ท1")
    await db_session.commit()
    assert s1.id != s2.id
    # no cross-school leakage
    s3, _ = await get_or_create_subject(db_session, subj_school.id, "ไทย", code="ท1")
    assert s3.id == s1.id


# ── placeholder identifiers via batch-save ────────────────────────────────────

@pytest.mark.asyncio
async def test_duplicate_teacher_codes_never_merge(
    client: AsyncClient, db_session: AsyncSession, subj_school: School, subj_admin: dict
):
    """K001 on 3 different names → 3 teachers, sequential T###, warnings."""
    rows = [
        {"teacher_code": "K001", "first_name": "สมชาย", "last_name": "ใจดี",
         "subject_name": "คณิตศาสตร์", "classroom_name": "ป.1/1", "periods_per_week": 2},
        {"teacher_code": "K001", "first_name": "สมหญิง", "last_name": "รักเรียน",
         "subject_name": "ภาษาไทย", "classroom_name": "ป.1/2", "periods_per_week": 2},
        {"teacher_code": "K001", "first_name": "Dono", "last_name": "West",
         "subject_name": "วิทยาศาสตร์", "classroom_name": "ป.2/1", "periods_per_week": 3},
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=subj_admin["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["saved_teachers"] == 3
    assert data["errors"] == []
    assert len(data.get("warnings", [])) >= 1

    teachers = (
        await db_session.execute(
            select(Teacher).where(Teacher.school_id == subj_school.id)
        )
    ).scalars().all()
    named = {t.first_name: t for t in teachers if t.first_name in {"สมชาย", "สมหญิง", "Dono"}}
    assert set(named) == {"สมชาย", "สมหญิง", "Dono"}
    # exactly one may keep K001; the rest got sequential T###
    codes = {t.teacher_code for t in named.values()}
    assert len(codes) == 3
    assert codes - {"K001"}  # at least two generated
    assert all(not c.startswith("K001") or c == "K001" for c in codes)


@pytest.mark.asyncio
async def test_duplicate_email_never_merge(
    client: AsyncClient, db_session: AsyncSession, subj_school: School, subj_admin: dict
):
    rows = [
        {"first_name": "อรรถพล", "last_name": "ขยัน", "email": "teacher@school.ac.th",
         "subject_name": "อังกฤษ", "classroom_name": "ม.1/1", "periods_per_week": 2},
        {"first_name": "ประเสริฐ", "last_name": "ดีมาก", "email": "teacher@school.ac.th",
         "subject_name": "สังคมศึกษา", "classroom_name": "ม.1/2", "periods_per_week": 2},
    ]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=subj_admin["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["saved_teachers"] == 2
    assert len(data.get("warnings", [])) >= 1

    teachers = (
        await db_session.execute(
            select(Teacher).where(Teacher.school_id == subj_school.id)
        )
    ).scalars().all()
    named = {t.first_name for t in teachers if t.first_name in {"อรรถพล", "ประเสริฐ"}}
    assert named == {"อรรถพล", "ประเสริฐ"}


@pytest.mark.asyncio
async def test_title_only_difference_keeps_code(
    client: AsyncClient, db_session: AsyncSession, subj_school: School, subj_admin: dict
):
    """Existing teacher 'สมชาย' with code T999; file row 'อ.สมชาย' + T999 →
    SAME teacher (title difference is legitimate), no new record."""
    existing = Teacher(
        school_id=subj_school.id, first_name="สมชาย", last_name="ใจดี",
        teacher_code="T999",
        email=f"sm_{uuid.uuid4().hex[:6]}@example.com",
    )
    db_session.add(existing)
    await db_session.commit()

    rows = [{
        "teacher_code": "T999", "first_name": "อ.สมชาย", "last_name": "ใจดี",
        "subject_name": "คณิตศาสตร์", "classroom_name": "ป.3/1", "periods_per_week": 2,
    }]
    resp = await client.post(
        "/api/v1/kru/staff/assignments/batch-save",
        headers=subj_admin["headers"],
        json={"academic_year": "2569", "term": "1", "rows": rows},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["errors"] == []
    teachers = (
        await db_session.execute(
            select(Teacher).where(
                Teacher.school_id == subj_school.id,
                Teacher.teacher_code == "T999",
            )
        )
    ).scalars().all()
    assert len(teachers) == 1  # no duplicate teacher created


# ── card integration ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_academic_context_links_catalog(
    client: AsyncClient, db_session: AsyncSession, subj_school: School, subj_admin: dict
):
    """createAcademicContext auto-creates + links the catalog subject."""
    resp = await client.post(
        "/api/v1/kru/academic-contexts",
        headers=subj_admin["headers"],
        json={
            "name": "วิทยาการคำนวณ",
            "academic_level": "primary",
            "subject_area": "วิทยาศาสตร์และเทคโนโลยี",
            "grade_level": 4,
            "semester": "1",
            "academic_year": "2569",
        },
    )
    assert resp.status_code in (200, 201), resp.text
    ctx_id = resp.json()["id"]
    subject_id = resp.json().get("subject_id")
    assert subject_id

    subj = await db_session.get(SchoolSubject, uuid.UUID(subject_id))
    assert subj is not None
    assert subj.name == "วิทยาการคำนวณ"
    assert subj.auto_created is True
    assert 4 in (subj.grade_levels or [])

    # card_count = 1 for this subject
    resp2 = await client.get("/api/v1/kru/subjects", headers=subj_admin["headers"])
    row = next(s for s in resp2.json()["subjects"] if s["id"] == subject_id)
    assert row["card_count"] == 1

    # same-name context → same subject reused, card_count grows
    resp3 = await client.post(
        "/api/v1/kru/academic-contexts",
        headers=subj_admin["headers"],
        json={
            "name": "วิทยาการคำนวณ",
            "academic_level": "primary",
            "subject_area": "วิทยาศาสตร์และเทคโนโลยี",
            "grade_level": 4,
            "semester": "2",
            "academic_year": "2569",
        },
    )
    assert resp3.json().get("subject_id") == subject_id
    resp4 = await client.get("/api/v1/kru/subjects", headers=subj_admin["headers"])
    row = next(s for s in resp4.json()["subjects"] if s["id"] == subject_id)
    assert row["card_count"] == 2
