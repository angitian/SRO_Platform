"""
RBAC Unit Tests

Tests for role-based access control and row-level security policies.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.main import app
from app.models.user import User
from plugins.kru.models import Teacher, School, TeacherClassroomAssignment, LessonPlan, AcademicContext


@pytest.fixture
async def test_school(db_session: AsyncSession):
    """Create a test school"""
    school = School(
        name="Test School",
        code="TEST001",
        school_mode_enabled=False,
    )
    db_session.add(school)
    await db_session.flush()
    return school


@pytest.fixture
async def test_teacher(db_session: AsyncSession, test_school, test_user):
    """Create a test teacher linked to user and school"""
    import uuid
    u_id = uuid.UUID(str(test_user["id"])) if isinstance(test_user, dict) else test_user.id
    u_email = test_user["email"] if isinstance(test_user, dict) else test_user.email
    teacher = Teacher(
        school_id=test_school.id,
        first_name="Test",
        last_name="Teacher",
        email=u_email,
        employee_id="EMP-001",
        user_id=u_id,
    )
    db_session.add(teacher)
    await db_session.flush()
    return teacher


@pytest.fixture
async def test_classroom_assignment(db_session: AsyncSession, test_teacher):
    """Create a classroom assignment for the teacher"""
    assignment = TeacherClassroomAssignment(
        teacher_id=test_teacher.id,
        classroom="ม.1/1",
        grade_level=1,
        academic_year="2567",
        semester="1",
        is_primary=True,
    )
    db_session.add(assignment)
    await db_session.commit()
    return assignment


@pytest.fixture
async def test_lesson_plan(db_session: AsyncSession, test_school, test_teacher):
    """Create a lesson plan for the teacher"""
    context = AcademicContext(
        school_id=test_school.id,
        name="Test Context",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=1,
    )
    db_session.add(context)
    await db_session.flush()

    lesson = LessonPlan(
        school_id=test_school.id,
        teacher_id=test_teacher.id,
        academic_context_id=context.id,
        title="Test Lesson",
        subject_area="mathematics",
        academic_level="primary",
        duration_minutes=60,
        processing_status="completed",
    )
    db_session.add(lesson)
    await db_session.commit()
    return lesson


@pytest.mark.asyncio
async def test_admin_can_access_admin_endpoints(
    client: AsyncClient, test_admin_user, admin_auth_headers: dict
):
    """Test admin can access admin-only endpoints"""
    response = await client.get("/api/v1/admin/users", headers=admin_auth_headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_non_admin_cannot_access_admin_endpoints(
    client: AsyncClient, test_user, auth_headers: dict
):
    """Test non-admin user is blocked from admin endpoints"""
    response = await client.get("/api/v1/admin/users", headers=auth_headers)
    # Should be 403 Forbidden (RBAC dependency blocks non-admin)
    assert response.status_code in (403, 401)


@pytest.mark.asyncio
async def test_teacher_can_access_lesson_plans(
    client: AsyncClient,
    test_user,
    auth_headers: dict,
    test_teacher,
    test_lesson_plan,
):
    """Test teacher can access their own lesson plans"""
    response = await client.get("/api/v1/kru/lesson-plans", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    # Should see their own lesson plan
    assert any(str(test_lesson_plan.id) == item["id"] for item in data.get("items", []))


@pytest.mark.asyncio
async def test_unauthorized_access_is_blocked(client: AsyncClient):
    """Test unauthorized access is denied"""
    response = await client.get("/api/v1/kru/lesson-plans")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_role_change_endpoint(
    client: AsyncClient,
    test_admin_user,
    test_user,
    admin_auth_headers: dict,
    db_session: AsyncSession,
):
    """Test admin can change user role"""
    u_id = test_user["id"] if isinstance(test_user, dict) else test_user.id
    response = await client.put(
        f"/api/v1/admin/users/{u_id}/role?role=school_admin",
        headers=admin_auth_headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_school_mode_toggle(
    client: AsyncClient,
    test_admin_user,
    test_school,
    admin_auth_headers: dict,
    db_session: AsyncSession,
):
    """Test admin can toggle school mode"""
    response = await client.put(
        f"/api/v1/admin/schools/{test_school.id}/mode?enabled=true",
        headers=admin_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["school_mode_enabled"] is True

    # Verify in DB
    await db_session.refresh(test_school)
    assert test_school.school_mode_enabled is True
