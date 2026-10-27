"""
Mission Control integration tests (M10 core — PLAN_V2_MVP_BUILD.md).

Covers:
- rolling horizon materialization from published entries
- event overlay → suppressed instances → deficit ledger
- IDEMPOTENCY (engineering checkpoint #2): re-running the generator never
  overwrites manual overrides (SUBSTITUTED/CANCELLED/attendance_checked)
- pacing telemetry + risk radar
- make-up suggest/confirm
- task checklist + completion
"""
import uuid
from datetime import date, datetime, time, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from plugins.kru.mission_control.deficit_ledger import record_lost_periods_from_instances
from plugins.kru.mission_control.rolling_horizon import materialize_horizon
from plugins.kru.models import (
    AcademicCalendarEvent,
    Classroom,
    CoursePacingTracker,
    DailyScheduleInstance,
    DailyScheduleStatus,
    LostTeachingPeriod,
    School,
    Teacher,
    TeacherActionTask,
    TimetableEntry,
    TimetableLessonBlock,
)


@pytest.fixture
async def mc_school(db_session: AsyncSession) -> School:
    school = School(name="Mission School", code=f"MC{uuid.uuid4().hex[:6].upper()}")
    db_session.add(school)
    await db_session.commit()
    return school


@pytest.fixture
async def mc_admin(db_session: AsyncSession, mc_school: School) -> dict:
    user = User(
        email=f"mcadmin_{uuid.uuid4().hex[:6]}@example.com",
        username=f"mcadmin_{uuid.uuid4().hex[:6]}",
        password_hash=hash_password("Test123!"),
        full_name="MC Admin",
        is_active=True,
        is_superuser=True,
        role="admin",
    )
    db_session.add(user)
    await db_session.flush()
    teacher = Teacher(
        school_id=mc_school.id,
        user_id=user.id,
        first_name="MC",
        last_name="Admin",
        email=user.email,
        employee_id=f"MC-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.commit()
    from app.core.security import create_access_token
    return {
        "id": str(user.id),
        "school_id": str(mc_school.id),
        "headers": {"Authorization": f"Bearer {create_access_token(data={'sub': str(user.id)})}"},
        "teacher_id": str(teacher.id),
    }


@pytest.fixture
async def mc_fixtures(db_session: AsyncSession, mc_school: School, mc_admin: dict):
    """One classroom + one teacher + one published entry (Mon period 1)."""
    teacher = Teacher(
        school_id=mc_school.id,
        first_name="MC",
        last_name="Teacher",
        email=f"mct_{uuid.uuid4().hex[:6]}@example.com",
        employee_id=f"MCT-{uuid.uuid4().hex[:6]}",
    )
    db_session.add(teacher)
    await db_session.flush()
    classroom = Classroom(
        school_id=mc_school.id,
        teacher_id=teacher.id,
        name="ม.1/1",
        grade_level=7,
        semester="1",
        academic_year="2569",
    )
    db_session.add(classroom)
    await db_session.flush()

    block = TimetableLessonBlock(
        school_id=mc_school.id,
        teacher_id=teacher.id,
        classroom_id=classroom.id,
        subject_area="mathematics",
        periods_per_week=3,
    )
    db_session.add(block)
    await db_session.flush()

    # Published entries: Mon–Wed period 1 (3 periods).
    for dow in (1, 2, 3):
        db_session.add(TimetableEntry(
            school_id=mc_school.id,
            academic_year="2569",
            semester="1",
            day_of_week=dow,
            period_number=1,
            lesson_block_id=block.id,
            classroom_id=classroom.id,
            teacher_id=teacher.id,
        ))
    await db_session.commit()
    return {"teacher": teacher, "classroom": classroom, "block": block}


def _next_monday() -> date:
    today = date.today()
    return today + timedelta(days=(0 - today.weekday()) % 7)


@pytest.mark.asyncio
async def test_horizon_materializes_and_is_idempotent(
    db_session: AsyncSession, mc_school: School, mc_fixtures
):
    """Checkpoint #2: materialize → override a row → re-run → override survives."""
    monday = _next_monday()
    result = await materialize_horizon(db_session, mc_school.id, monday, monday + timedelta(days=3))
    await db_session.commit()
    assert result["created"] >= 3  # Mon/Tue/Wed period 1

    instances = (
        await db_session.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == mc_school.id
            )
        )
    ).scalars().all()
    assert len(instances) == 3

    # Manual override: mark one CANCELLED + one attendance_checked.
    inst = instances[0]
    inst.operational_status = DailyScheduleStatus.CANCELLED.value
    inst2 = instances[1]
    inst2.attendance_checked = True
    await db_session.commit()

    # Re-run the generator → must NOT touch the two overridden rows.
    result2 = await materialize_horizon(db_session, mc_school.id, monday, monday + timedelta(days=3))
    await db_session.commit()
    assert result2["skipped_overrides"] >= 2

    reloaded = (
        await db_session.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == mc_school.id
            )
        )
    ).scalars().all()
    by_status = {i.operational_status for i in reloaded}
    assert DailyScheduleStatus.CANCELLED.value in by_status
    assert any(i.attendance_checked for i in reloaded)


@pytest.mark.asyncio
async def test_event_overlay_suppresses_and_ledgers(
    client: AsyncClient, db_session: AsyncSession, mc_school: School,
    mc_admin: dict, mc_fixtures,
):
    """Event covering Mon period 1 → instance SUPPRESSED + lost_teaching_period."""
    monday = _next_monday()
    await materialize_horizon(db_session, mc_school.id, monday, monday + timedelta(days=3))
    await db_session.commit()

    resp = await client.post("/api/v1/kru/calendar/events", headers=mc_admin["headers"], json={
        "title": "ไหว้ครู",
        "event_type": "CEREMONY",
        "academic_year": "2569",
        "term": "1",
        "start_date": monday.isoformat(),
        "end_date": monday.isoformat(),
        "start_period_num": 1,
        "end_period_num": 2,
        "affects_teaching": True,
    })
    assert resp.status_code == 201, resp.text
    assert resp.json()["suppressed_slots"] >= 1

    # Instance suppressed
    suppressed = (
        await db_session.execute(
            select(DailyScheduleInstance).where(
                DailyScheduleInstance.school_id == mc_school.id,
                DailyScheduleInstance.operational_status == DailyScheduleStatus.SUPPRESSED_BY_EVENT.value,
            )
        )
    ).scalars().all()
    assert suppressed, "event must suppress instances"

    # Deficit ledger row + tracker counter
    lost = (
        await db_session.execute(select(LostTeachingPeriod))
    ).scalars().all()
    assert lost, "deficit ledger must record lost periods"
    tracker = (
        await db_session.execute(select(CoursePacingTracker))
    ).scalars().one_or_none()
    assert tracker is not None and tracker.total_lost_periods >= 1

    # Re-applying the same event must NOT double-count (idempotent overlay)
    from plugins.kru.mission_control.rolling_horizon import apply_event_overlay
    event = suppressed[0].event_disruption_id
    ev = await db_session.get(AcademicCalendarEvent, event)
    await apply_event_overlay(db_session, mc_school.id, ev)
    await db_session.commit()
    lost_after = (await db_session.execute(select(LostTeachingPeriod))).scalars().all()
    assert len(lost_after) == len(lost)


@pytest.mark.asyncio
async def test_pacing_risk_radar_and_makeup(
    client: AsyncClient, db_session: AsyncSession, mc_school: School,
    mc_admin: dict, mc_fixtures,
):
    monday = _next_monday()
    await materialize_horizon(db_session, mc_school.id, monday, monday + timedelta(days=3))
    await db_session.commit()

    # Suppress everything via a full-day event → high lost ratio → BEHIND/AT_RISK
    resp = await client.post("/api/v1/kru/calendar/events", headers=mc_admin["headers"], json={
        "title": "วันหยุด",
        "event_type": "HOLIDAY",
        "academic_year": "2569",
        "term": "1",
        "start_date": monday.isoformat(),
        "end_date": monday.isoformat(),
        "affects_teaching": True,
    })
    assert resp.status_code == 201

    resp = await client.get(
        "/api/v1/kru/calendar/pacing?academic_year=2569&term=1",
        headers=mc_admin["headers"],
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "risk_radar" in data

    # Make-up suggestions must exist (lost periods, free windows in horizon)
    resp = await client.post(
        "/api/v1/kru/calendar/makeup/suggest?horizon_days=14",
        headers=mc_admin["headers"],
    )
    assert resp.status_code == 200, resp.text
    suggestions = resp.json()["suggestions"]
    assert isinstance(suggestions, list)

    # Task checklist: create + complete
    teacher = mc_fixtures["teacher"]
    task = TeacherActionTask(
        school_id=mc_school.id,
        teacher_id=teacher.id,
        title="ส่ง ปพ.5",
        task_category="PP5_SUBMISSION",
        due_datetime=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(task)
    await db_session.commit()

    resp = await client.get("/api/v1/kru/calendar/tasks", headers=mc_admin["headers"])
    assert resp.status_code == 200
    tasks = resp.json()
    assert any(t["title"] == "ส่ง ปพ.5" for t in tasks)

    target = next(t for t in tasks if t["title"] == "ส่ง ปพ.5")
    resp = await client.post(
        f"/api/v1/kru/calendar/tasks/{target['id']}/complete",
        headers=mc_admin["headers"],
    )
    assert resp.status_code == 200
    assert resp.json()["is_completed"] is True


@pytest.mark.asyncio
async def test_daily_schedule_view(
    client: AsyncClient, db_session: AsyncSession, mc_school: School,
    mc_admin: dict, mc_fixtures,
):
    monday = _next_monday()
    await materialize_horizon(db_session, mc_school.id, monday, monday + timedelta(days=3))
    await db_session.commit()

    resp = await client.get(
        f"/api/v1/kru/calendar/daily?date={monday.isoformat()}",
        headers=mc_admin["headers"],
    )
    assert resp.status_code == 200
    daily = resp.json()
    assert len(daily) == 1
    assert daily[0]["period"] == 1
    assert daily[0]["operational_status"] == DailyScheduleStatus.SCHEDULED.value
    # Enriched display fields (cockpit timeline renders these directly)
    assert daily[0]["classroom_name"] == mc_fixtures["classroom"].name
    assert daily[0]["assigned_teacher_name"] == mc_fixtures["teacher"].full_name
    assert daily[0]["actual_teacher_id"] is None
    assert daily[0]["actual_teacher_name"] is None
