"""Integration tests for KRU academic context endpoints."""

import pytest

from plugins.kru.models import AcademicContext


pytestmark = pytest.mark.asyncio


class TestAcademicContexts:
    async def test_create_context(self, kru_client, auth_headers, sample_school_teacher):
        payload = {
            "name": "Science 5/1",
            "academic_level": "primary",
            "subject_area": "science",
            "grade_level": 5,
            "semester": "1",
            "academic_year": "2024",
            "class_size": 30,
        }
        response = await kru_client.post(
            "/api/v1/kru/academic-contexts", json=payload, headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Science 5/1"
        assert data["subject_area"] == "science"
        assert "id" in data

    async def test_list_contexts(self, kru_client, auth_headers, sample_academic_context):
        response = await kru_client.get("/api/v1/kru/academic-contexts", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "options" in data
        assert any(item["id"] == str(sample_academic_context.id) for item in data["items"])

    async def test_list_filter_by_level(self, kru_client, auth_headers, sample_academic_context):
        response = await kru_client.get(
            "/api/v1/kru/academic-contexts?academic_level=primary", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert all(item["academic_level"] == "primary" for item in data["items"])

    async def test_update_context(self, kru_client, auth_headers, sample_academic_context):
        response = await kru_client.patch(
            f"/api/v1/kru/academic-contexts/{sample_academic_context.id}",
            json={"name": "Updated Class", "class_size": 35},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Class"
        assert data["class_size"] == 35

    async def test_delete_context(self, kru_client, auth_headers, sample_academic_context, db_session):
        response = await kru_client.delete(
            f"/api/v1/kru/academic-contexts/{sample_academic_context.id}", headers=auth_headers
        )
        assert response.status_code == 204

        await db_session.refresh(sample_academic_context)
        assert sample_academic_context.is_active is False

    async def test_delete_not_found(self, kru_client, auth_headers):
        import uuid

        response = await kru_client.delete(
            f"/api/v1/kru/academic-contexts/{uuid.uuid4()}", headers=auth_headers
        )
        assert response.status_code == 404
