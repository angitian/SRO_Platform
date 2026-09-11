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
    StudentPerformance,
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
    await db_session.flush()

    # StudentPerformance records linked to the lesson plan.
    # Mirrors production: grade_level=5 (unified), token="ป2/1 " (trailing space),
    # score=0/1 raw, percentage=0 or 100.
    for pct in (100.0, 0.0, 100.0, 0.0):
        perf = StudentPerformance(
            student_id=uuid.uuid4(),  # dummy — no FK constraint in SQLite test
            lesson_plan_id=lp.id,
            score=pct / 100.0,
            max_score=1.0,
            percentage=pct,
            assessment_date=datetime.now(timezone.utc),
            composite_token="STD-1-G5-C1-Y2024-MATH",
            grade_level=5,
            classroom_token="ป2/1 ",
            academic_year="2024",
            subject_code="MATH",
        )
        db_session.add(perf)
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

    async def test_hard_stats_resolves_classroom_id_and_uses_percentage(
        self, analytics_client, auth_headers, classroom_with_context
    ):
        """hard-stats should resolve a Classroom id and compute stats from
        percentage (0-100), not raw score (0-1)."""
        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/hard-stats/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "classrooms" in data
        assert isinstance(data["classrooms"], list)
        # 4 performances with 4 distinct student_ids: 2×100% + 2×0%.
        # Per-student aggregation: 2 students avg 100, 2 students avg 0 → mean=50.
        assert len(data["classrooms"]) >= 1
        row = data["classrooms"][0]
        assert row["mean_score"] == 50.0, f"expected 50.0 from percentage, got {row['mean_score']}"
        assert row["pass_rate"] == 50.0, f"expected 50.0 pass_rate, got {row['pass_rate']}"
        # Summary should also reflect per-student stats.
        assert data["mean"] == 50.0
        assert data["pass_rate"] == 50.0
        # 2 students averaged 0% → red_zone counts students, not records.
        assert data["red_zone"] == 2

    async def test_hard_stats_aggregates_per_student_not_per_record(
        self, analytics_client, auth_headers, classroom_with_context, db_session
    ):
        """A total-score sheet stores N records per student (one per item).
        Red Zone / pass_rate / SD must count students, not records.

        Adds 3 students × 2 records each:
          A: 100, 0   → avg 50  (watch)
          B: 100, 100 → avg 100 (normal)
          C: 0, 0     → avg 0   (risk / red zone)
        Expected per-student stats: mean=50, pass_rate≈33.3 (1/3), red_zone=1.
        If the code regressed to per-record counting, red_zone would be 3
        (the three 0% records) and pass_rate would be 50% (3 of 6 records).
        """
        lp = classroom_with_context["lesson_plan"]
        token = "ป2/1 "
        sid_a, sid_b, sid_c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        for sid, pcts in ((sid_a, (100.0, 0.0)), (sid_b, (100.0, 100.0)), (sid_c, (0.0, 0.0))):
            for pct in pcts:
                db_session.add(StudentPerformance(
                    student_id=sid,
                    lesson_plan_id=lp.id,
                    score=pct / 100.0,
                    max_score=1.0,
                    percentage=pct,
                    assessment_date=datetime.now(timezone.utc),
                    composite_token=f"STD-{sid.hex[:6]}-G5-C1-Y2024-MATH",
                    grade_level=5,
                    classroom_token=token,
                    academic_year="2024",
                    subject_code="MATH",
                ))
        await db_session.commit()

        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/hard-stats/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        # 4 original (4 distinct students) + 3 new students = 7 students total.
        # Original: 2×100 + 2×0 → contributes 200 + 0 = 200 across 4 students.
        # New: 50 + 100 + 0 = 150 across 3 students.
        # Combined mean = (200 + 150) / 7 ≈ 50.0.
        # Red zone (avg < 50): 2 original (avg 0) + 1 new (avg 0) = 3 students.
        assert data["red_zone"] == 3, (
            f"expected 3 students in red zone (per-student), got {data['red_zone']}"
        )
        # Pass rate: students with avg >= 60. Original: 2 (avg 100). New: 1 (avg 100).
        # = 3 of 7 ≈ 42.9%.
        assert 42.0 <= data["pass_rate"] <= 44.0, (
            f"expected ~42.9% pass_rate (per-student), got {data['pass_rate']}"
        )

    async def test_hard_stats_does_not_leak_other_teacher_data(
        self, analytics_client, auth_headers, classroom_with_context, db_session
    ):
        """Performances from a different lesson plan must not be counted."""
        # Add a performance under a different lesson plan (not in our context).
        other_lp_id = uuid.uuid4()
        other_perf = StudentPerformance(
            student_id=uuid.uuid4(),
            lesson_plan_id=other_lp_id,
            score=1.0,
            max_score=1.0,
            percentage=100.0,
            assessment_date=datetime.now(timezone.utc),
            composite_token="STD-OTHER-G2-C2-Y2024-MATH",
            grade_level=2,
            classroom_token="ป.2/2",
            academic_year="2024",
            subject_code="MATH",
        )
        db_session.add(other_perf)
        await db_session.commit()

        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/hard-stats/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        # Only our 4 performances (2×100 + 2×0) should be counted, not the other.
        assert data["mean"] == 50.0, f"leak detected: mean={data['mean']}"
        # The other classroom "ป.2/2" should not appear.
        names = [c["name"] for c in data["classrooms"]]
        assert "ป.2/2" not in names

    async def test_red_zone_uses_average_not_worst_score(
        self, analytics_client, auth_headers, classroom_with_context, db_session
    ):
        """Red Zone should bucket students by per-student average, not worst
        record. A student with records (100, 0) averages 50 → "watch", not
        "risk" (which worst-score semantics would produce)."""
        lp = classroom_with_context["lesson_plan"]
        token = "ป2/1 "
        # 3 new students × 2 records each:
        #   A: 100, 0   → avg 50  (watch)
        #   B: 100, 100 → avg 100 (normal)
        #   C: 0, 0     → avg 0   (risk)
        sid_a, sid_b, sid_c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        for sid, pcts in ((sid_a, (100.0, 0.0)), (sid_b, (100.0, 100.0)), (sid_c, (0.0, 0.0))):
            for pct in pcts:
                db_session.add(StudentPerformance(
                    student_id=sid,
                    lesson_plan_id=lp.id,
                    score=pct / 100.0,
                    max_score=1.0,
                    percentage=pct,
                    assessment_date=datetime.now(timezone.utc),
                    composite_token=f"STD-{sid.hex[:6]}-G5-C1-Y2024-MATH",
                    grade_level=5,
                    classroom_token=token,
                    academic_year="2024",
                    subject_code="MATH",
                ))
        await db_session.commit()

        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/red-zone/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        rows = resp.json()["rows"]
        # The original fixture has 4 records all sharing composite_token
        # "STD-1-G5-C1-Y2024-MATH" → 1 student with avg (100+0+100+0)/4 = 50 → watch.
        # New 3 students (unique tokens): B avg 100 → normal, A avg 50 → watch, C avg 0 → risk.
        # Combined: normal=1, watch=2, risk=1, total=4.
        row = next((r for r in rows if r["classroom"] == "ป.2/1"), None)
        assert row is not None, f"ป.2/1 not in {rows}"
        assert row["normal"] == 1, f"expected 1 normal, got {row['normal']}"
        assert row["watch"] == 2, f"expected 2 watch, got {row['watch']}"
        assert row["risk"] == 1, f"expected 1 risk, got {row['risk']}"
        assert row["total"] == 4, f"expected total 4, got {row['total']}"

    async def test_remediation_groups_fallback_for_unlinked_records(
        self, analytics_client, auth_headers, classroom_with_context, db_session
    ):
        """When performance records have no learning_objective_id (total-score
        sheet), remediation-groups should still surface students below
        threshold via a per-classroom fallback group, not return empty."""
        lp = classroom_with_context["lesson_plan"]
        token = "ป2/1 "
        # 2 students with no learning_objective_id:
        #   A: 100, 0 → avg 50 (below 60 threshold → needs remediation)
        #   B: 100, 100 → avg 100 (above threshold → no remediation)
        sid_a, sid_b = uuid.uuid4(), uuid.uuid4()
        for sid, pcts in ((sid_a, (100.0, 0.0)), (sid_b, (100.0, 100.0))):
            for pct in pcts:
                db_session.add(StudentPerformance(
                    student_id=sid,
                    lesson_plan_id=lp.id,
                    score=pct / 100.0,
                    max_score=1.0,
                    percentage=pct,
                    assessment_date=datetime.now(timezone.utc),
                    composite_token=f"STD-{sid.hex[:6]}-G5-C1-Y2024-MATH",
                    grade_level=5,
                    classroom_token=token,
                    academic_year="2024",
                    subject_code="MATH",
                    learning_objective_id=None,  # no LO link → fallback path
                ))
        await db_session.commit()

        course_id = classroom_with_context["classroom"].id
        resp = await analytics_client.get(
            f"/api/v1/analytics/remediation-groups/{course_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        groups = resp.json()["groups"]
        # The original fixture's 4 records share composite_token "STD-1-..."
        # → 1 student avg 50 (below 60). New: A avg 50 (below 60), B avg 100 (above).
        # Fallback group for ป.2/1 should include original 1 + new A = 2 students.
        fallback = [g for g in groups if "ไม่ระบุจุดประสงค์" in g["title"]]
        assert len(fallback) >= 1, f"expected fallback group, got {groups}"
        assert fallback[0]["studentCount"] >= 1
        assert fallback[0]["lo"] == "ป.2/1"
