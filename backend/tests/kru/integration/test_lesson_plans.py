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
