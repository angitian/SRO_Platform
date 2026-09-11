"""Regression tests for Single Factor Analytics classroom-backed course resolution.

Covers the fix for empty "แผนการสอน" / "ข้อสอบ" tabs when the course picker
supplies a Classroom id (the production flow) instead of an AcademicContext id.

Verifies:
  - `/analytics/curriculum-alignment/{course_id}` exists and returns the
    AlignmentTable contract shape (not 404).
  - `/analytics/bloom-mismatch/{course_id}` exists and returns the
    SfBloomMismatch contract shape (not 404).
  - `assessment-gap` resolves a Classroom id to its AcademicContext objectives.
"""

import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator, Dict

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.config.database import get_db
from app.main import app
from app.models.user import User
from app.core.security import hash_password
from plugins.kru.models import (
    School,
    Teacher,
    AcademicContext,
    LessonPlan,
    LearningObjective,
    LearningOutcomeLevel,
    AssessmentItem,
    AssessmentType,
    Classroom,
)


pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def analytics_client(
    db_session: AsyncSession, mock_user: User, monkeypatch
) -> AsyncGenerator[AsyncClient, None]:
    """httpx client with get_db + get_current_user overridden to the test session."""
    from app.config.settings import settings as _settings
    monkeypatch.setattr(_settings, "csrf_enabled", False)
    # mock_user.role defaults to None until flushed; ensure it reads as 'teacher'
    # so get_current_teacher's role check passes.
    mock_user.role = "teacher"

    async def override_get_current_user():
        return mock_user

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_database_session] = override_get_db
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def classroom_with_context(
    db_session: AsyncSession, mock_user: User
):
    """Create a School + Teacher (bound to mock_user) + Classroom + an
    AcademicContext that mirrors the classroom (find-or-create target)."""
    # Persist the mock user so _resolve_course_context can fetch it by id.
    db_session.add(mock_user)
    await db_session.flush()

    school = School(name="Test School", code="TEST_ANALYTICS", province="Bangkok")
    db_session.add(school)
    await db_session.flush()

    teacher = Teacher(
        school_id=school.id,
        user_id=mock_user.id,
        first_name="Test",
        last_name="Teacher",
        email=mock_user.email,
        employee_id="T-ANALYTICS",
    )
    db_session.add(teacher)
    await db_session.flush()

    # Classroom (unified grade_level=5 → primary/2)
    classroom = Classroom(
        school_id=school.id,
        teacher_id=teacher.id,
        name="ป.2/1",
        grade_level=5,
        semester="1",
        academic_year="2024",
        class_size=30,
    )
    db_session.add(classroom)
    await db_session.flush()

    # Pre-create the AcademicContext that _find_or_create would produce, so the
    # analytics resolver finds it without needing to commit a Project.
    ctx = AcademicContext(
        school_id=school.id,
        owner_id=mock_user.id,
        name="ป.2/1",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=2,
        semester="1",
        academic_year="2024",
        class_size=30,
        curriculum_standards=[],
        language_of_instruction="Thai",
    )
    db_session.add(ctx)
    await db_session.flush()

    # A lesson plan under the context, citing an OBEC standard code.
    lp = LessonPlan(
        school_id=school.id,
        teacher_id=teacher.id,
        academic_context_id=ctx.id,
        title="Test Lesson Plan",
        subject_area="mathematics",
        academic_level="primary",
        grade_level=2,
        duration_minutes=50,
        processing_status="completed",
        obec_standard_codes=["ค1.1"],
        sro_extracted_at=datetime.now(timezone.utc),
    )
    db_session.add(lp)
    await db_session.flush()

    obj = LearningObjective(
        lesson_plan_id=lp.id,
        academic_context_id=ctx.id,
        title="Test Objective",
        description="Understand addition",
        bloom_taxonomy_level=LearningOutcomeLevel.UNDERSTAND,
        cognitive_domain="cognitive",
        position_in_lesson=1,
    )
    db_session.add(obj)
    await db_session.flush()

    item = AssessmentItem(
        lesson_plan_id=lp.id,
        teacher_id=teacher.id,
        learning_objective_id=obj.id,
        title="Test Item",
        assessment_type=AssessmentType.FORMATIVE,
        question_type="short_answer",
        question_text="What is 2 + 2?",
        max_points=5.0,
        bloom_level="understand",
        position_in_lesson=1,
    )
    db_session.add(item)
    await db_session.commit()

    return {
        "school": school,
        "teacher": teacher,
        "classroom": classroom,
        "context": ctx,
        "lesson_plan": lp,
        "objective": obj,
        "item": item,
    }


class TestAnalyticsClassroomResolution:
    async def test_curriculum_alignment_route_exists_and_returns_standards(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        course_id = classroom_with_context["context"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/curriculum-alignment/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        # AlignmentTable contract
        assert "standards" in data
        assert isinstance(data["standards"], list)

    async def test_curriculum_alignment_resolves_classroom_id(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        # Pass the Classroom id (not the AcademicContext id) — the production flow.
        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/curriculum-alignment/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "standards" in data
        # The lesson plan cites ค1.1, so at least one standard row should appear.
        assert len(data["standards"]) >= 1
        codes = [s["code"] for s in data["standards"]]
        assert "ค1.1" in codes
        # Each row carries the AlignmentTable fields.
        s0 = data["standards"][0]
        for k in ("code", "name", "body", "covered", "total", "score", "status"):
            assert k in s0
        assert s0["status"] in ("pass", "warn", "fail")

    async def test_bloom_mismatch_route_exists_and_returns_items(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        course_id = classroom_with_context["context"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/bloom-mismatch/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        # SfBloomMismatch contract
        for k in ("items", "total_items", "mismatched_count", "mismatch_rate"):
            assert k in data

    async def test_bloom_mismatch_resolves_classroom_id(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/bloom-mismatch/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "items" in data
        # The assessment item is linked to an objective, so it should surface.
        assert data["total_items"] >= 1
        assert data["has_objective_link"] is True

    async def test_assessment_gap_resolves_classroom_id(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/assessment-gap/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "gaps" in data
        # The objective exists under the resolved context, so it should not be
        # the synthetic default gaps (which use "LO-01" ids).
        real_gaps = [g for g in data["gaps"] if g.get("objective_id") != "LO-01"]
        assert len(real_gaps) >= 1
