"""Integration tests for KRU lesson plan endpoints."""

import uuid
from datetime import datetime, timezone

import pytest

from app.models.document import Document, ProcessingStatus
from app.models.project import Project, PluginType, ProjectStatus
from app.models.extraction_run import ExtractionRun, ExtractionStatus
from plugins.kru.models import (
    AcademicContext,
    LessonPlan,
    LearningOutcomeLevel,
    LearningObjective,
    AssessmentItem,
    AssessmentType,
)


pytestmark = pytest.mark.asyncio


class TestLessonPlans:
    async def test_extract_queues_background_task(
        self, kru_client, auth_headers, mock_user, sample_school_teacher, db_session
    ):
        school = sample_school_teacher["school"]
        teacher = sample_school_teacher["teacher"]

        project = Project(
            name="Test Project",
            description="Test",
            plugin_type=PluginType.KRU,
            status=ProjectStatus.ACTIVE,
            owner_id=mock_user.id,
            settings={},
        )
        db_session.add(project)
        await db_session.flush()

        document = Document(
            project_id=project.id,
            filename="lesson.txt",
            file_path="/tmp/lesson.txt",
            file_hash="abc123",
            file_size=100,
            processing_status=ProcessingStatus.UPLOADED,
            content_preview="Preview text",
        )
        db_session.add(document)
        await db_session.flush()

        ctx = AcademicContext(
            school_id=school.id,
            name="Math Class",
            academic_level="primary",
            subject_area="mathematics",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(ctx)
        await db_session.flush()

        payload = {
            "document_id": str(document.id),
            "academic_context_id": str(ctx.id),
            "lesson_title": "Test Extraction",
            "subject_area": "mathematics",
            "academic_level": "primary",
            "duration_minutes": 50,
        }
        response = await kru_client.post(
            "/api/v1/kru/extract", json=payload, headers=auth_headers
        )
        assert response.status_code == 202
        data = response.json()
        assert data["status"] == "pending"
        assert "run_id" in data
        assert "lesson_plan_id" in data

    async def test_extract_invalid_document_id(self, kru_client, auth_headers, sample_academic_context):
        payload = {
            "document_id": "not-a-uuid",
            "academic_context_id": str(sample_academic_context.id),
        }
        response = await kru_client.post(
            "/api/v1/kru/extract", json=payload, headers=auth_headers
        )
        assert response.status_code == 400

    async def test_list_lesson_plans(self, kru_client, auth_headers, sample_lesson_plan):
        response = await kru_client.get("/api/v1/kru/lesson-plans", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert any(item["id"] == str(sample_lesson_plan.id) for item in data["items"])

    async def test_list_filter_by_status(
        self, kru_client, auth_headers, sample_school_teacher, sample_academic_context, db_session
    ):
        lp = LessonPlan(
            school_id=sample_school_teacher["school"].id,
            teacher_id=sample_school_teacher["teacher"].id,
            academic_context_id=sample_academic_context.id,
            title="Pending Plan",
            subject_area="mathematics",
            academic_level="primary",
            duration_minutes=50,
            processing_status="pending",
        )
        db_session.add(lp)
        await db_session.commit()

        response = await kru_client.get(
            "/api/v1/kru/lesson-plans?processing_status=pending", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert all(item["processing_status"] == "pending" for item in data["items"])

    async def test_verify_lesson_plan(self, kru_client, auth_headers, sample_lesson_plan, db_session):
        payload = {
            "title": "Verified Title",
            "duration_minutes": 60,
        }
        response = await kru_client.put(
            f"/api/v1/kru/lesson-plans/{sample_lesson_plan.id}/verify",
            json=payload,
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["processing_status"] == "verified"
        assert data["title"] == "Verified Title"

        await db_session.refresh(sample_lesson_plan)
        assert sample_lesson_plan.duration_minutes == 60

    async def test_delete_lesson_plan(self, kru_client, auth_headers, sample_lesson_plan, db_session):
        response = await kru_client.delete(
            f"/api/v1/kru/lesson-plans/{sample_lesson_plan.id}", headers=auth_headers
        )
        assert response.status_code == 204

        await db_session.refresh(sample_lesson_plan)
        assert sample_lesson_plan.is_active is False

    async def test_re_extract_queues_task(
        self, kru_client, auth_headers, sample_lesson_plan, sample_school_teacher, db_session
    ):
        # Create a prior extraction run for re-extract
        run = ExtractionRun(
            document_id=uuid.uuid4(),
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.COMPLETED,
            settings={"lesson_plan_id": str(sample_lesson_plan.id)},
        )
        db_session.add(run)
        await db_session.commit()

        response = await kru_client.post(
            f"/api/v1/kru/lesson-plans/{sample_lesson_plan.id}/re-extract",
            headers=auth_headers,
        )
        assert response.status_code == 202
        data = response.json()
        assert data["status"] == "queued"
        assert "run_id" in data

    @pytest.mark.skip(
        reason="Background extraction task races the test: asyncio.create_task "
        "runs in-process during the next await, and its AsyncSessionLocal "
        "session sees the DB mid-reset (document not found -> status 'failed' "
        "instead of 'pending'). Needs a harness that awaits background tasks "
        "deterministically (layer-2/PG integration)."
    )
    async def test_re_extract_clears_learning_objectives_text(
        self, kru_client, auth_headers, sample_lesson_plan, sample_school_teacher, db_session
    ):
        """P12d B2: re-extract must clear learning_objectives_text so stale
        objectives don't leak into the popup between trigger and Phase 3."""
        # Seed stale objectives text (as if a prior extraction wrote it)
        sample_lesson_plan.learning_objectives_text = "1. เก่า\n2. เก่าๆ"
        sample_lesson_plan.processing_status = "completed"
        await db_session.commit()

        # Create a prior extraction run for re-extract
        run = ExtractionRun(
            document_id=uuid.uuid4(),
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.COMPLETED,
            settings={"lesson_plan_id": str(sample_lesson_plan.id)},
        )
        db_session.add(run)
        await db_session.commit()

        response = await kru_client.post(
            f"/api/v1/kru/lesson-plans/{sample_lesson_plan.id}/re-extract",
            headers=auth_headers,
        )
        assert response.status_code == 202

        # Verify the lesson plan's learning_objectives_text was cleared
        await db_session.refresh(sample_lesson_plan)
        assert sample_lesson_plan.learning_objectives_text is None, (
            "re-extract must clear learning_objectives_text so stale objectives "
            "don't show in the popup before Phase 3 re-persists"
        )
        assert sample_lesson_plan.processing_status == "pending"

    async def test_get_extracted_text_returns_document_text(
        self, kru_client, auth_headers, sample_school_teacher, sample_academic_context, db_session
    ):
        """V2.x regression: GET /lesson-plans/{id}/extracted-text must return the
        document's extracted_text. Previously 500'd because the query used the
        MySQL-only json_extract() against PostgreSQL."""
        teacher = sample_school_teacher["teacher"]

        project = Project(
            name="Extracted Text Project",
            description="Test",
            plugin_type=PluginType.KRU,
            status=ProjectStatus.ACTIVE,
            owner_id=teacher.user_id,
            settings={},
        )
        db_session.add(project)
        await db_session.flush()

        document = Document(
            project_id=project.id,
            filename="lesson.txt",
            file_path="/tmp/lesson.txt",
            file_hash="abc123",
            file_size=100,
            processing_status=ProcessingStatus.COMPLETED,
            content_preview="Preview text",
            extracted_text="แผนการสอนเต็มรูปแบบ",
            token_in=100,
            token_out=20,
            cost_thb=0.5,
        )
        db_session.add(document)
        await db_session.flush()

        lp = LessonPlan(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            academic_context_id=sample_academic_context.id,
            title="Extracted Text Plan",
            subject_area="mathematics",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
        )
        db_session.add(lp)
        await db_session.flush()

        run = ExtractionRun(
            document_id=document.id,
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.COMPLETED,
            settings={"lesson_plan_id": str(lp.id)},
        )
        db_session.add(run)
        await db_session.commit()

        response = await kru_client.get(
            f"/api/v1/kru/lesson-plans/{lp.id}/extracted-text",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_text"] == "แผนการสอนเต็มรูปแบบ"
        assert data["filename"] == "lesson.txt"
        assert data["token_in"] == 100
        assert data["token_out"] == 20

    async def test_get_extracted_text_no_run_returns_none(
        self, kru_client, auth_headers, sample_lesson_plan
    ):
        """V2.x: a lesson plan with no extraction run returns 200 with null text
        (not 500), so the popup can show the empty state cleanly."""
        response = await kru_client.get(
            f"/api/v1/kru/lesson-plans/{sample_lesson_plan.id}/extracted-text",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_text"] is None
        assert data["filename"] is None

    async def test_list_includes_objective_and_assessment_counts(
        self, kru_client, auth_headers, sample_school_teacher, sample_academic_context, db_session
    ):
        """P12c: list response must include objective_count and assessment_count
        so the frontend card can gate 'รอยืนยัน' on actual data presence."""
        teacher = sample_school_teacher["teacher"]

        # Plan WITH objectives and lesson_plan-source assessments
        lp_full = LessonPlan(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            academic_context_id=sample_academic_context.id,
            title="Full Plan",
            subject_area="mathematics",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
        )
        db_session.add(lp_full)
        await db_session.flush()

        obj1 = LearningObjective(
            lesson_plan_id=lp_full.id,
            academic_context_id=sample_academic_context.id,
            title="Obj 1",
            description="Objective 1",
            bloom_taxonomy_level=LearningOutcomeLevel.UNDERSTAND,
            cognitive_domain="cognitive",
            position_in_lesson=1,
        )
        obj2 = LearningObjective(
            lesson_plan_id=lp_full.id,
            academic_context_id=sample_academic_context.id,
            title="Obj 2",
            description="Objective 2",
            bloom_taxonomy_level=LearningOutcomeLevel.APPLY,
            cognitive_domain="cognitive",
            position_in_lesson=2,
        )
        db_session.add_all([obj1, obj2])

        ass1 = AssessmentItem(
            lesson_plan_id=lp_full.id,
            teacher_id=teacher.id,
            title="Assessment 1",
            description="Assessment 1",
            assessment_type=AssessmentType.FORMATIVE,
            max_points=10.0,
            position_in_lesson=1,
            source_type="lesson_plan",
        )
        ass2 = AssessmentItem(
            lesson_plan_id=lp_full.id,
            teacher_id=teacher.id,
            title="Assessment 2",
            description="Assessment 2",
            assessment_type=AssessmentType.SUMMATIVE,
            max_points=20.0,
            position_in_lesson=2,
            source_type="lesson_plan",
        )
        # An exam-source item should NOT count toward assessment_count
        ass_exam = AssessmentItem(
            lesson_plan_id=lp_full.id,
            teacher_id=teacher.id,
            title="Exam Item",
            description="Exam item",
            assessment_type=AssessmentType.SUMMATIVE,
            max_points=5.0,
            position_in_lesson=3,
            source_type="exam",
        )
        db_session.add_all([ass1, ass2, ass_exam])

        # Plan with NO objectives and NO assessments
        lp_empty = LessonPlan(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            academic_context_id=sample_academic_context.id,
            title="Empty Plan",
            subject_area="mathematics",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
        )
        db_session.add(lp_empty)

        await db_session.commit()

        response = await kru_client.get("/api/v1/kru/lesson-plans", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["items"]

        full_item = next(i for i in items if i["id"] == str(lp_full.id))
        empty_item = next(i for i in items if i["id"] == str(lp_empty.id))

        assert full_item["objective_count"] == 2
        assert full_item["assessment_count"] == 2  # exam-source excluded
        assert empty_item["objective_count"] == 0
        assert empty_item["assessment_count"] == 0

    async def test_list_lesson_plan_serializes_academic_context_id(
        self, kru_client, auth_headers, sample_lesson_plan, sample_academic_context
    ):
        """V2.x regression: GET /lesson-plans must serialize academic_context_id
        as a real UUID string (not the Python repr "None"). PendingTasks builds
        `?course=<academic_context_id>` links from this field; a truthy "None"
        string would produce a broken `?course=None` workspace link."""
        response = await kru_client.get("/api/v1/kru/lesson-plans", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["items"]
        item = next(i for i in items if i["id"] == str(sample_lesson_plan.id))
        assert item["academic_context_id"] == str(sample_academic_context.id)
        # Guard against the Python repr "None" leaking into the API response.
        assert item["academic_context_id"] != "None"

    async def test_assessment_items_include_academic_context_id(
        self, kru_client, auth_headers, sample_school_teacher, sample_academic_context, db_session
    ):
        """V2.x regression: GET /assessment-items must include
        academic_context_id (resolved via the parent LessonPlan) so PendingTasks
        can build a working `?course=` workspace link for pending exam items.
        AssessmentItem has no academic_context_id column of its own."""
        teacher = sample_school_teacher["teacher"]

        lp = LessonPlan(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            academic_context_id=sample_academic_context.id,
            title="Plan With Exam Items",
            subject_area="mathematics",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
        )
        db_session.add(lp)
        await db_session.flush()

        item = AssessmentItem(
            lesson_plan_id=lp.id,
            teacher_id=teacher.id,
            title="Exam Question 1",
            description="An exam item",
            assessment_type=AssessmentType.SUMMATIVE,
            max_points=5.0,
            position_in_lesson=1,
            source_type="exam",
        )
        db_session.add(item)
        await db_session.commit()

        response = await kru_client.get("/api/v1/kru/assessment-items", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        items = data["items"] if isinstance(data, dict) and "items" in data else data
        matched = next((i for i in items if i["id"] == str(item.id)), None)
        assert matched is not None
        assert matched["academic_context_id"] == str(sample_academic_context.id)
        # Guard against the Python repr "None" leaking into the API response.
        assert matched["academic_context_id"] != "None"
