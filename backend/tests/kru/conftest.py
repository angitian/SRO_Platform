"""
Pytest configuration for KRU plugin tests.

This conftest is intentionally layered on top of backend/tests/conftest.py,
which already provides the KRU models and base async fixtures.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_database_session
from app.api.v1.kru import router as kru_router

from app.main import app
from app.models.user import User
from app.models.project import Project, PluginType, ProjectStatus
from app.core.security import hash_password, create_access_token
from app.services.llm.factory import get_provider
from plugins.kru.models import (
    School,
    Teacher,
    AcademicContext,
    LessonPlan,
    LearningObjective,
    AssessmentItem,
    LearningOutcomeLevel,
    AssessmentType,
)


@pytest.fixture(scope="session")
def app_instance():
    """Return the FastAPI application instance."""
    return app


@pytest.fixture
def mock_user() -> User:
    """Return a mock user for dependency override."""
    return User(
        id=uuid.uuid4(),
        email="kru_test@example.com",
        username="kru_test_user",
        password_hash=hash_password("Test123!"),
        full_name="KRU Test User",
        is_active=True,
        is_superuser=False,
    )


@pytest_asyncio.fixture
async def kru_client(
    db_session: AsyncSession, mock_user: User, monkeypatch
) -> AsyncGenerator[AsyncClient, None]:
    """
    Async httpx client for KRU endpoints with auth and db dependency overrides.

    CSRF protection is disabled for these tests because the double-submit cookie
    pattern is not compatible with the ASGI test transport (no browser to manage
    cookies). Auth is handled via dependency override instead.
    """
    from app.config.settings import settings as _settings
    monkeypatch.setattr(_settings, "csrf_enabled", False)

    async def override_get_current_user():
        return mock_user

    async def override_get_database_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_database_session] = override_get_database_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(mock_user: User) -> Dict[str, str]:
    """Return authorization headers for the mock user."""
    token = create_access_token(data={"sub": str(mock_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_llm_provider(monkeypatch):
    """Patch get_provider to return a fake LLM provider for deterministic extraction."""
    import json as _json
    from unittest.mock import AsyncMock

    fake_provider = AsyncMock()

    async def fake_chat(messages):
        last_content = messages[-1].get("content", "").lower()

        if "วัตถุประสงค์" in last_content or "objective" in last_content:
            return _json.dumps(
                [
                    {
                        "title": "Test Objective",
                        "description": "Students will understand basic concepts",
                        "bloom_level": "understand",
                        "cognitive_domain": "cognitive",
                        "difficulty_level": 2,
                        "confidence": 0.8,
                    }
                ]
            )

        if "ประเมิน" in last_content or "assessment" in last_content:
            return _json.dumps(
                [
                    {
                        "title": "Test Assessment",
                        "question_text": "What is 2 + 2?",
                        "assessment_type": "formative",
                        "question_type": "short_answer",
                        "difficulty_level": 2,
                        "max_points": 5.0,
                        "confidence": 0.8,
                    }
                ]
            )

        if "สอน" in last_content or "teaching" in last_content or "methods" in last_content:
            return _json.dumps(
                {
                    "teaching_methods": ["lecture", "group work"],
                    "teaching_materials": ["slides"],
                    "resources_needed": ["whiteboard"],
                    "homework_assignment": "page 10",
                }
            )

        if "ความสัมพันธ์" in last_content or "relationship" in last_content:
            return _json.dumps(
                [
                    {
                        "source_type": "lesson_plan",
                        "target_type": "objective",
                        "relationship_type": "teaches",
                        "evidence": "Extracted from lesson plan",
                        "confidence": 0.8,
                    }
                ]
            )

        return "{}"

    fake_provider.chat = fake_chat

    def fake_get_provider(*args, **kwargs):
        return fake_provider

    monkeypatch.setattr("app.services.llm.factory.get_provider", fake_get_provider)
    monkeypatch.setattr("app.api.v1.kru.router.get_provider", fake_get_provider)

    return fake_provider


@pytest_asyncio.fixture
async def sample_school_teacher(db_session: AsyncSession, mock_user: User):
    """Create a school and teacher for the mock user."""
    school = School(
        name="Test School",
        code="TEST001",
        address="Test Address",
        province="Bangkok",
    )
    db_session.add(school)
    await db_session.flush()

    teacher = Teacher(
        school_id=school.id,
        user_id=mock_user.id,
        first_name="Test",
        last_name="Teacher",
        email=mock_user.email,
        employee_id="T001",
    )
    db_session.add(teacher)
    await db_session.commit()

    return {"school": school, "teacher": teacher}


@pytest_asyncio.fixture
async def sample_academic_context(
    db_session: AsyncSession, sample_school_teacher: Dict[str, Any]
):
    """Create an academic context."""
    school = sample_school_teacher["school"]
    ctx = AcademicContext(
        school_id=school.id,
        name="Test Math Class",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=5,
        semester="1",
        academic_year="2024",
        class_size=30,
    )
    db_session.add(ctx)
    await db_session.commit()
    await db_session.refresh(ctx)
    return ctx


@pytest_asyncio.fixture
async def sample_classroom(
    db_session: AsyncSession, sample_school_teacher: Dict[str, Any]
):
    """Create a classroom row."""
    school = sample_school_teacher["school"]
    teacher = sample_school_teacher["teacher"]
    ctx = AcademicContext(
        school_id=school.id,
        name="Classroom 5/1",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=5,
        semester="1",
        academic_year="2024",
        class_size=30,
    )
    db_session.add(ctx)
    await db_session.flush()
    return ctx


@pytest_asyncio.fixture
async def sample_lesson_plan(
    db_session: AsyncSession,
    sample_school_teacher: Dict[str, Any],
    sample_academic_context,
):
    """Create a completed lesson plan."""
    school = sample_school_teacher["school"]
    teacher = sample_school_teacher["teacher"]
    ctx = sample_academic_context

    lp = LessonPlan(
        school_id=school.id,
        teacher_id=teacher.id,
        academic_context_id=ctx.id,
        title="Test Lesson Plan",
        description="A test lesson plan for KRU",
        subject_area="mathematics",
        academic_level="primary",
        unit_number=1,
        unit_title="Numbers",
        lesson_number=1,
        duration_minutes=50,
        processing_status="completed",
        sro_extracted_at=datetime.now(timezone.utc),
        extraction_confidence=0.85,
    )
    db_session.add(lp)
    await db_session.flush()

    obj = LearningObjective(
        lesson_plan_id=lp.id,
        academic_context_id=ctx.id,
        title="Test Learning Objective",
        description="Students will understand basic addition",
        bloom_taxonomy_level=LearningOutcomeLevel.UNDERSTAND,
        cognitive_domain="cognitive",
        difficulty_level=2,
        extraction_confidence=0.80,
        position_in_lesson=1,
    )
    db_session.add(obj)
    await db_session.flush()

    ass = AssessmentItem(
        lesson_plan_id=lp.id,
        teacher_id=teacher.id,
        learning_objective_id=obj.id,
        title="Test Assessment",
        description="A test assessment",
        assessment_type=AssessmentType.FORMATIVE,
        question_type="short_answer",
        question_text="What is 2 + 2?",
        max_points=5.0,
        difficulty_level=2,
        extraction_confidence=0.75,
        position_in_lesson=1,
    )
    db_session.add(ass)
    await db_session.commit()
    await db_session.refresh(lp)

    return lp
