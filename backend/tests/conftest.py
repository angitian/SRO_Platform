"""
Pytest configuration and fixtures for SRO App V2

Reference: docs/DEVELOPMENT_SETUP.md#testing-guidelines
Reference: docs/DEVELOPMENT_GUIDELINES.md#testing-guidelines
"""

# Standard Library Imports
import asyncio
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncGenerator, Generator, Dict

# ── Test database selection ──────────────────────────────────────────────────
# Default: SQLite file DB (fast, zero-setup) for pure unit tests.
# To run against a REAL PostgreSQL (catches enum/constraint/index/RLS bugs
# that SQLite cannot see — the class of bugs that passed unit tests but broke
# on deploy), set TEST_DATABASE_URL to a postgresql+asyncpg:// URL. The app
# settings (settings.database_url) and Alembic migrations then target that
# same DB, mirroring the production deploy path.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "sqlite+aiosqlite:///./test_temp.db"
)
_IS_POSTGRES = TEST_DATABASE_URL.startswith("postgresql")

# Must be set BEFORE app.config.settings is imported (module-level singleton).
# Default mode is SQLite (deterministic, zero-setup); TEST_DATABASE_URL pointing
# at postgresql+asyncpg opts into the layer-2 PG suite. Forcing the value here
# also prevents backend/.env's DATABASE_URL (a real dev PostgreSQL URL) from
# leaking into tests that hit un-overridden DB dependencies.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

# Third-party Imports
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine, text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker

# Local Application Imports
from app.api.deps import get_database_session
from app.config.database import get_db_session
from app.main import app
from app.models.base import BaseModel

# Import KRU models so they're registered with Base.metadata. Import the whole
# module (not just a subset): the SQLite reset fixture recreates ALL tables per
# test via create_all, and a missing registration (e.g. Classroom, ExamBatch,
# ScoreAnalysisReport) surfaces as "no such table" only in full-suite runs
# where the failing module's own imports land later in the run order.
import plugins.kru.models  # noqa: F401 — registers every KRU model
from plugins.kru.models import (
    School, Teacher, AcademicContext, LessonPlan,
    LearningObjective, AssessmentItem, Student, StudentPerformance,
    KRUSRORelationship
)

# Configure pytest-asyncio
pytest_plugins = ('pytest_asyncio',)

# Import pytest_asyncio for fixture decorator
import pytest_asyncio

# Create test engine
_test_connect_args = {} if _IS_POSTGRES else {"check_same_thread": False}
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args=_test_connect_args,
)

# Create test session
TestSessionLocal = sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


async def _reset_database() -> None:
    """Reset all tables for a clean per-test state.

    PostgreSQL: TRUNCATE ... RESTART IDENTITY CASCADE — the schema itself is
    created by Alembic migrations (production deploy path), never drop/create.
    SQLite: drop_all + create_all (legacy unit-test behavior).
    """
    async with test_engine.begin() as conn:
        if _IS_POSTGRES:
            tables = list(BaseModel.metadata.sorted_tables)
            if tables:
                names = ", ".join(f'"{t.name}"' for t in reversed(tables))
                await conn.execute(
                    sa_text(f"TRUNCATE TABLE {names} RESTART IDENTITY CASCADE")
                )
        else:
            await conn.run_sync(BaseModel.metadata.drop_all)
            await conn.run_sync(BaseModel.metadata.create_all)


@pytest.fixture(scope="session")
def _migrated_pg_database() -> Generator[None, None, None]:
    """Apply Alembic migrations to the test PostgreSQL once per session.

    Mirrors the production deploy path (migrations, not create_all) so the
    native enums / unique indexes / RLS policies / constraints defined in
    migrations are exercised. No-op on SQLite (unit mode keeps legacy
    create_all behavior).

    Deliberately a SYNC session fixture: alembic command.upgrade() drives the
    async engine internally, and pytest-asyncio 1.x rejects session-scoped
    async fixtures under function-scoped loop configuration (ScopeMismatch).
    """
    if _IS_POSTGRES:
        from alembic import command
        from alembic.config import Config

        alembic_ini = Path(__file__).resolve().parent.parent / "alembic.ini"
        cfg = Config(str(alembic_ini))
        command.upgrade(cfg, "head")
    yield


@pytest_asyncio.fixture(scope="function")
async def db_session(_migrated_pg_database) -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    # Drop/truncate first to guarantee a clean slate even if a previous run
    # left state behind (e.g. teardown was interrupted). This makes the
    # fixture idempotent and avoids "table already exists" errors.
    await _reset_database()

    async with TestSessionLocal() as session:
        yield session

    await _reset_database()


# Fixed token used by the test client's CSRF auto-echo hook. Auth endpoints
# overwrite the cookie with a real token; the hook always echoes whichever
# cookie is current, so double-submit validation passes for state-changing
# test requests without each test needing to manage CSRF manually.
TEST_CSRF_TOKEN = "test-csrf-token-0000000000000000"


def _make_csrf_hook(clients: list) -> callable:
    """Return an httpx async request hook that echoes the CSRF cookie into the header.

    Safe methods (GET/HEAD/OPTIONS/TRACE) and auth endpoints are exempt in the
    middleware itself — the hook only touches state-changing requests. If a
    test sets an explicit X-CSRF-Token header, it is respected (enables
    dedicated CSRF-mismatch tests).
    """

    async def _csrf_hook(request):
        from app.config.settings import settings

        if request.method.upper() in {m.upper() for m in settings.csrf_safe_methods}:
            return
        client = clients[0]
        # Read the current cookie if the jar has exactly one; a Set-Cookie from
        # an auth endpoint may have left multiple same-name cookies, in which
        # case httpx raises CookieConflict — fall back to the fixed test token.
        try:
            token = client.cookies.get(settings.csrf_cookie_name) or TEST_CSRF_TOKEN
        except Exception:
            token = TEST_CSRF_TOKEN
        # httpx merges the cookie jar into the request BEFORE event hooks run,
        # so mutating client.cookies here would be too late (and can conflict
        # with Set-Cookie entries). Patch the Cookie header directly instead,
        # merging with whatever the jar already attached (e.g. auth cookies).
        existing_cookie = request.headers.get("cookie", "")
        if settings.csrf_cookie_name not in existing_cookie:
            separator = "; " if existing_cookie else ""
            request.headers["cookie"] = (
                f"{existing_cookie}{separator}{settings.csrf_cookie_name}={token}"
            )
        if settings.csrf_header_name not in request.headers:
            request.headers[settings.csrf_header_name] = token

    return _csrf_hook


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client sharing db_session (CSRF-aware)."""

    async def override_get_db():
        yield db_session

    # Override all database session dependencies
    app.dependency_overrides[get_database_session] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db
    from app.config.database import get_db
    app.dependency_overrides[get_db] = override_get_db
    from app.utils.database import get_db_session as utils_get_db_session
    app.dependency_overrides[utils_get_db_session] = override_get_db

    transport = ASGITransport(app=app)
    clients: list = []

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        event_hooks={"request": [_make_csrf_hook(clients)]},
    ) as c:
        clients.append(c)
        yield c

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sync_client(db_session: AsyncSession) -> Generator[AsyncClient, None, None]:
    """Create a synchronous test client (CSRF-aware)."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_database_session] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db
    from app.config.database import get_db
    app.dependency_overrides[get_db] = override_get_db
    from app.utils.database import get_db_session as utils_get_db_session
    app.dependency_overrides[utils_get_db_session] = override_get_db

    transport = ASGITransport(app=app)
    clients: list = []

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        event_hooks={"request": [_make_csrf_hook(clients)]},
    ) as c:
        clients.append(c)
        yield c

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient) -> Dict[str, str]:
    """Create authenticated headers for testing."""
    # Register user
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "kru_test@example.com",
            "username": "kru_test_user",
            "password": "Test123!",
            "full_name": "KRU Test User"
        }
    )
    
    # Login
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "kru_test@example.com",
            "password": "Test123!"
        }
    )
    assert response.status_code == 200
    data = response.json()
    token = data["access_token"]
    
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> dict:
    """Create a test user."""
    from app.models.user import User
    from app.core.security import hash_password
    
    test_user_obj = User(
        email="test@example.com",
        username="testuser",
        password_hash=hash_password("Test123!"),
        full_name="Test User",
        is_active=True,
        is_superuser=False
    )
    
    db_session.add(test_user_obj)
    await db_session.commit()
    await db_session.refresh(test_user_obj)
    
    return {
        "id": str(test_user_obj.id),
        "email": test_user_obj.email,
        "username": test_user_obj.username,
        "password": "Test123!"
    }


@pytest_asyncio.fixture
async def test_admin_user(db_session: AsyncSession) -> dict:
    """Create a test admin user."""
    from app.models.user import User
    from app.core.security import hash_password
    
    admin_user_obj = User(
        email="admin@example.com",
        username="admin",
        password_hash=hash_password("Admin123!"),
        full_name="Admin User",
        is_active=True,
        is_superuser=True,
        role="admin"
    )
    
    db_session.add(admin_user_obj)
    await db_session.commit()
    await db_session.refresh(admin_user_obj)
    
    return {
        "id": str(admin_user_obj.id),
        "email": admin_user_obj.email,
        "username": admin_user_obj.username,
        "full_name": admin_user_obj.full_name,
        "password": "Admin123!"
    }


@pytest_asyncio.fixture
async def test_project(db_session: AsyncSession, test_user: dict) -> dict:
    """Create a test project."""
    from app.models.project import Project, ProjectStatus, PluginType
    import uuid
    
    test_project_obj = Project(
        name="Test Project",
        description="A test project for testing",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
        owner_id=uuid.UUID(test_user["id"]),
        settings={}
    )
    
    db_session.add(test_project_obj)
    await db_session.commit()
    await db_session.refresh(test_project_obj)
    
    return {
        "id": str(test_project_obj.id),
        "name": test_project_obj.name,
        "description": test_project_obj.description,
        "plugin_type": test_project_obj.plugin_type.value,
        "status": test_project_obj.status.value,
        "owner_id": str(test_project_obj.owner_id)
    }


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, test_user: dict) -> dict:
    """Get authentication headers for test user."""
    from app.core.security import create_access_token
    
    token = create_access_token(data={"sub": test_user["id"]})
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_auth_headers(client: AsyncClient, test_admin_user: dict) -> dict:
    """Get authentication headers for admin user."""
    from app.core.security import create_access_token
    
    token = create_access_token(data={"sub": test_admin_user["id"]})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_pdf_file() -> bytes:
    """Create a sample PDF file for testing."""
    # This is a minimal valid PDF file
    return b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Test PDF) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000054 00000 n 
0000000123 00000 n 
0000000201 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
299
%%EOF"""


@pytest.fixture
def sample_text_file() -> bytes:
    """Create a sample text file for testing."""
    return b"This is a sample text file for testing document upload functionality."


# Async test helpers
@pytest_asyncio.fixture
async def create_user(db_session: AsyncSession):
    """Helper function to create users."""
    async def _create_user(email: str, username: str, password: str, is_superuser: bool = False):
        from app.models.user import User
        from app.core.security import hash_password
        
        new_user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            full_name=f"{username.title()} User",
            is_active=True,
            is_superuser=is_superuser
        )
        
        db_session.add(new_user)
        await db_session.commit()
        await db_session.refresh(new_user)
        
        return {
            "id": str(new_user.id),
            "email": new_user.email,
            "username": new_user.username,
            "password": password
        }
    
    return _create_user


@pytest_asyncio.fixture
async def create_project(db_session: AsyncSession):
    """Helper function to create projects."""
    async def _create_project(name: str, owner_id: str, plugin_type: str = "kru"):
        from app.models.project import Project, ProjectStatus, PluginType
        import uuid
        
        new_project = Project(
            name=name,
            description=f"Description for {name}",
            plugin_type=PluginType(plugin_type),
            status=ProjectStatus.ACTIVE,
            owner_id=uuid.UUID(owner_id),
            settings={}
        )
        
        db_session.add(new_project)
        await db_session.commit()
        # No refresh: the test session uses expire_on_commit=False, so all
        # attributes are already in memory. refresh() trips a SQLite UUID
        # processor quirk for fixed owner uuids like 00000000-...-0001.
        
        return {
            "id": str(new_project.id),
            "name": new_project.name,
            "description": new_project.description,
            "plugin_type": new_project.plugin_type.value,
            "status": new_project.status.value,
            "owner_id": str(new_project.owner_id)
        }
    
    return _create_project


# ---------------------------------------------------------------------------
# KRU-specific fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
async def kru_db_session(db_session: AsyncSession) -> AsyncSession:
    """
    Database session with KRU tables created.
    This fixture ensures all KRU models are available in the test database.
    """
    # KRU models are already imported at the top, so they're registered
    # Just return the existing db_session
    return db_session


@pytest.fixture
async def kru_populated_client(client: AsyncClient, kru_db_session: AsyncSession) -> AsyncClient:
    """
    Test client with pre-populated KRU data (school, teacher, academic context, lesson plan).
    """
    from plugins.kru.models import (
        School, Teacher, AcademicContext, LessonPlan,
        LearningObjective, AssessmentItem, AcademicLevel, SubjectArea,
        AssessmentType, LearningOutcomeLevel
    )
    from app.models.user import User
    from app.models.project import Project, ProjectStatus, PluginType
    from app.models.user_plugin_setting import UserPluginSetting, ProviderType
    from app.core.security import hash_password
    from app.utils.encryption import encrypt_api_key
    import uuid

    # Create test user
    user = User(
        email="kru_test@example.com",
        username="kru_test_user",
        password_hash=hash_password("Test123!"),
        full_name="KRU Test User",
        is_active=True,
        is_superuser=False
    )
    kru_db_session.add(user)
    await kru_db_session.flush()

    # Create project
    project = Project(
        name="KRU Test Project",
        description="Test project for KRU plugin",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
        owner_id=user.id,
        settings={}
    )
    kru_db_session.add(project)
    await kru_db_session.flush()

    # Create school
    school = School(
        name="Test School",
        code="TEST001",
        address="Test Address",
        province="Bangkok"
    )
    kru_db_session.add(school)
    await kru_db_session.flush()

    # Create teacher
    teacher = Teacher(
        school_id=school.id,
        first_name="Test",
        last_name="Teacher",
        email="kru_test@example.com",
        employee_id="T001"
    )
    kru_db_session.add(teacher)
    await kru_db_session.flush()

    # Create academic context
    ctx = AcademicContext(
        school_id=school.id,
        name="Test Math Class",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=5,
        semester="1",
        academic_year="2024",
        class_size=30
    )
    kru_db_session.add(ctx)
    await kru_db_session.flush()

    # Create lesson plan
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
        extraction_confidence=0.85
    )
    kru_db_session.add(lp)
    await kru_db_session.flush()

    # Create learning objective
    obj = LearningObjective(
        lesson_plan_id=lp.id,
        academic_context_id=ctx.id,
        title="Test Learning Objective",
        description="Students will understand basic addition",
        bloom_taxonomy_level=LearningOutcomeLevel.UNDERSTAND,
        cognitive_domain="cognitive",
        difficulty_level=2,
        extraction_confidence=0.80,
        position_in_lesson=1
    )
    kru_db_session.add(obj)
    await kru_db_session.flush()

    # Create assessment item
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
        position_in_lesson=1
    )
    kru_db_session.add(ass)
    await kru_db_session.flush()

    # Create user plugin setting for Gemini if API key is available
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if gemini_api_key:
        setting = UserPluginSetting(
            user_id=user.id,
            plugin_type=PluginType.KRU,
            is_enabled=True,
            is_default=True,
            provider=ProviderType.GEMINI,
            model="gemini-2.5-flash-lite",
            api_key_encrypted=encrypt_api_key(gemini_api_key)
        )
        kru_db_session.add(setting)

    await kru_db_session.commit()

    # Return the client
    yield client


@pytest.fixture
def mock_llm_provider():
    """
    Mock LLM provider for testing without real API calls.
    Returns pre-formatted JSON responses for objectives, assessments, and relationships.
    """
    from unittest.mock import AsyncMock
    import json

    mock_provider = AsyncMock()

    # Mock chat responses
    async def mock_chat(messages):
        last_content = messages[-1].get("content", "").lower()
        
        if "วัตถุประสงค์" in last_content or "objective" in last_content:
            return json.dumps([
                {
                    "title": "Test Objective 1",
                    "description": "Students will understand basic concepts",
                    "bloom_level": "understand",
                    "cognitive_domain": "cognitive",
                    "difficulty_level": 2,
                    "confidence": 0.8
                },
                {
                    "title": "Test Objective 2",
                    "description": "Students will apply knowledge",
                    "bloom_level": "apply",
                    "cognitive_domain": "psychomotor",
                    "difficulty_level": 3,
                    "confidence": 0.75
                }
            ])
        elif "ประเมิน" in last_content or "assessment" in last_content:
            return json.dumps([
                {
                    "title": "Test Assessment 1",
                    "question_text": "What is 2 + 2?",
                    "assessment_type": "formative",
                    "question_type": "short_answer",
                    "difficulty_level": 2,
                    "max_points": 5.0,
                    "confidence": 0.8
                }
            ])
        elif "ความสัมพันธ์" in last_content or "relationship" in last_content:
            return json.dumps([
                {
                    "source_type": "lesson_plan",
                    "target_type": "objective",
                    "relationship_type": "teaches",
                    "evidence": "Extracted from lesson plan",
                    "confidence": 0.8
                }
            ])
        else:
            return "Mock response"

    mock_provider.chat = mock_chat
    mock_provider.extract_sros = AsyncMock(return_value=[
        {
            "subject": "Teacher",
            "relationship_type": "teaches",
            "object": "Student",
            "context": "Classroom",
            "confidence": 0.8,
            "subject_type": "person",
            "object_type": "person"
        }
    ])

    return mock_provider
