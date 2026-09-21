import pytest
import pytest_asyncio
import time
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from httpx import AsyncClient
from plugins.kru.models import (
    School, Teacher, LessonPlan, Student, StudentPerformance, LearningObjective
)


@pytest_asyncio.fixture
async def seeded_db(db_session: AsyncSession):
    """Seed test data for performance tests."""
    from app.models.user import User
    from app.core.security import create_access_token, get_password_hash

    school = School(name="Perf Test School", code="PTS001", school_mode_enabled=False)
    db_session.add(school)
    await db_session.flush()

    user = User(
        email="perf@example.com", username="perf_teacher",
        password_hash=get_password_hash("Test123!"), full_name="Perf Teacher",
        role="teacher", is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    teacher = Teacher(
        school_id=school.id, user_id=user.id, first_name="Perf", last_name="Teacher",
        email="perf@example.com", employee_id="PERF-001"
    )
    db_session.add(teacher)
    await db_session.flush()

    from plugins.kru.models import AcademicContext
    context = AcademicContext(
        school_id=school.id, name="Perf Context", academic_level="primary",
        subject_area="mathematics", grade_level=1
    )
    db_session.add(context)
    await db_session.flush()

    lesson = LessonPlan(
        school_id=school.id, teacher_id=teacher.id, academic_context_id=context.id,
        title="Perf Lesson", subject_area="mathematics",
        academic_level="primary", duration_minutes=60, processing_status="completed"
    )
    db_session.add(lesson)
    await db_session.flush()

    # Create 100 students — PDPA zero-knowledge: no plaintext name/id columns.
    import base64
    students = []
    for i in range(100):
        enc_name = base64.b64encode(f"Student{i} Test".encode()).decode()
        enc_sid = base64.b64encode(f"STU-{i:03d}".encode()).decode()
        s = Student(
            school_id=school.id,
            anonymized_id=f"STD-PERF-{i:03d}",
            encrypted_name=enc_name,
            encrypted_student_id=enc_sid,
            encryption_key_version=1,
            grade_level=1,
            classroom="ม.1/1"
        )
        students.append(s)
    db_session.add_all(students)
    await db_session.flush()

    # Create performances
    from datetime import datetime, timezone
    performances = []
    for i, s in enumerate(students):
        p = StudentPerformance(
            student_id=s.id, lesson_plan_id=lesson.id,
            assessment_date=datetime.now(timezone.utc),
            composite_token=f"STD-{i:03d}-G1-C1-Y2569-MATH",
            score=50 + i % 50, percentage=round((50 + i % 50) / 100 * 100, 2),
            time_taken_minutes=10 + i % 30, attempts=1 + i % 3
        )
        performances.append(p)
    db_session.add_all(performances)

    # Create learning objectives for bloom heatmap
    blooms = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
    objectives = []
    for i in range(30):
        lo = LearningObjective(
            lesson_plan_id=lesson.id,
            title=f"LO-{i:02d}",
            description=f"Objective {i}",
            bloom_taxonomy_level=blooms[i % 6]
        )
        objectives.append(lo)
    db_session.add_all(objectives)

    await db_session.commit()

    token = create_access_token({"sub": str(user.id), "role": "teacher"})
    auth_headers = {"Authorization": f"Bearer {token}"}

    return {"school_id": school.id, "lesson_id": lesson.id, "auth_headers": auth_headers}


@pytest.mark.asyncio
async def test_student_query_performance_with_data(db_session: AsyncSession, seeded_db):
    """Test student query performance with RLS and seeded data."""
    school_id = seeded_db["school_id"]
    start = time.time()
    result = await db_session.execute(
        select(Student).where(Student.school_id == school_id)
    )
    students = result.scalars().all()
    query_time = time.time() - start

    assert len(students) == 100, f"Expected 100 students, got {len(students)}"
    assert query_time < 0.5, f"Query too slow: {query_time:.3f}s"


@pytest.mark.asyncio
async def test_bulk_student_query_performance(db_session: AsyncSession, seeded_db):
    """Test bulk student query performance (100+ students under 1s)."""
    start = time.time()
    result = await db_session.execute(
        select(Student).limit(150)
    )
    _ = result.scalars().all()
    query_time = time.time() - start
    assert query_time < 1.0, f"Bulk query too slow: {query_time:.3f}s"


@pytest.mark.asyncio
async def test_analytics_hard_stats_performance(client: AsyncClient, seeded_db):
    """Test analytics hard-stats endpoint performance."""
    lesson_id = seeded_db["lesson_id"]
    auth_headers = seeded_db["auth_headers"]
    start = time.time()
    response = await client.get(
        f"/api/v1/analytics/hard-stats/{lesson_id}",
        headers=auth_headers
    )
    query_time = time.time() - start

    assert response.status_code == 200, f"Hard stats failed: {response.text}"
    data = response.json()
    assert "mean" in data
    assert "sd" in data
    # First call in unit mode includes the Redis rate-limiter cold-connect
    # (localhost:6379 has no server here -> ~4s TCP timeout); the endpoint
    # itself responds in tens of ms. Warm-call assertion below.
    assert query_time < 5.0, f"Hard stats endpoint too slow: {query_time:.3f}s"

    start = time.time()
    await client.get(
        f"/api/v1/analytics/hard-stats/{lesson_id}",
        headers=auth_headers
    )
    warm_time = time.time() - start
    assert warm_time < 1.0, f"Hard stats warm call too slow: {warm_time:.3f}s"


@pytest.mark.asyncio
async def test_analytics_bloom_heatmap_performance(client: AsyncClient, seeded_db):
    """Test analytics bloom-heatmap endpoint performance."""
    lesson_id = seeded_db["lesson_id"]
    auth_headers = seeded_db["auth_headers"]
    start = time.time()
    response = await client.get(
        f"/api/v1/analytics/bloom-heatmap/{lesson_id}",
        headers=auth_headers
    )
    query_time = time.time() - start

    assert response.status_code == 200, f"Bloom heatmap failed: {response.text}"
    data = response.json()
    assert isinstance(data, (list, dict))
    assert query_time < 1.0, f"Bloom heatmap endpoint too slow: {query_time:.3f}s"


@pytest.mark.asyncio
async def test_analytics_item_analysis_performance(client: AsyncClient, seeded_db):
    """Test analytics item-analysis endpoint performance."""
    lesson_id = seeded_db["lesson_id"]
    auth_headers = seeded_db["auth_headers"]
    start = time.time()
    response = await client.get(
        f"/api/v1/analytics/item-analysis/{lesson_id}",
        headers=auth_headers
    )
    query_time = time.time() - start

    # May return 404 if no assessment items, but should not timeout
    assert response.status_code in (200, 404)
    assert query_time < 1.5, f"Item analysis endpoint too slow: {query_time:.3f}s"
    assert query_time < 1.5, f"Item analysis endpoint too slow: {query_time:.3f}s"


@pytest.mark.asyncio
async def test_curriculum_standards_query_performance(db_session: AsyncSession):
    """Test curriculum standards query performance."""
    from plugins.kru.models import CurriculumStandard
    start = time.time()
    result = await db_session.execute(
        select(CurriculumStandard).limit(100)
    )
    _ = result.scalars().all()
    query_time = time.time() - start
    assert query_time < 0.5, f"Curriculum query too slow: {query_time:.3f}s"
