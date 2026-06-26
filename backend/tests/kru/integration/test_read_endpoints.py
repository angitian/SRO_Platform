"""Integration tests for read-only KRU endpoints."""

import io

import pytest


pytestmark = pytest.mark.asyncio


class TestReadEndpoints:
    async def test_get_learning_objectives(self, kru_client, auth_headers, sample_lesson_plan):
        response = await kru_client.get(
            f"/api/v1/kru/learning-objectives?lesson_plan_id={sample_lesson_plan.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1

    async def test_get_assessment_items(self, kru_client, auth_headers, sample_lesson_plan):
        response = await kru_client.get(
            f"/api/v1/kru/assessment-items?lesson_plan_id={sample_lesson_plan.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1

    async def test_get_student_performances(self, kru_client, auth_headers):
        response = await kru_client.get(
            "/api/v1/kru/student-performances", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "stats" in data
        assert "avg_score" in data["stats"]

    async def test_get_sro_relationships(self, kru_client, auth_headers):
        response = await kru_client.get(
            "/api/v1/kru/sro-relationships", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "alignment_scores" in data

    async def test_get_assessments_summative(self, kru_client, auth_headers):
        response = await kru_client.get(
            "/api/v1/kru/assessments?assessment_type=summative", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    async def test_exam_analyze_no_gemini_key(self, kru_client, auth_headers):
        content = b"What is 2+2?\nA) 3\nB) 4\nC) 5"
        files = {"file": ("exam.txt", io.BytesIO(content), "text/plain")}
        data = {
            "subject": "mathematics",
            "grade": "5",
            "curriculum_year": 2560,
        }
        response = await kru_client.post(
            "/api/v1/kru/exam-analyze",
            files=files,
            data=data,
            headers=auth_headers,
        )
        # Endpoint may return 404 (no OBEC indicators), 503 (no API key), or 502 (AI failure)
        assert response.status_code in (404, 503, 502)
