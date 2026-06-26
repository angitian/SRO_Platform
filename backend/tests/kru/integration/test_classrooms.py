"""Integration tests for KRU classroom endpoints."""

import pytest

from plugins.kru.models import Classroom


pytestmark = pytest.mark.asyncio


class TestClassrooms:
    async def test_create_classroom(self, kru_client, auth_headers, sample_school_teacher):
        payload = {
            "name": "5/1",
            "grade_level": 5,
            "semester": "1",
            "academic_year": "2024",
            "class_size": 30,
        }
        response = await kru_client.post("/api/v1/kru/classrooms", json=payload, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "5/1"
        assert data["grade_level"] == 5
        assert "id" in data

    async def test_list_classrooms_teacher_scoped(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        # Pre-create a classroom for the teacher
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/2",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=25,
        )
        db_session.add(classroom)
        await db_session.commit()

        response = await kru_client.get("/api/v1/kru/classrooms", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1
        assert any(item["name"] == "5/2" for item in data["items"])

    async def test_update_classroom(self, kru_client, auth_headers, sample_school_teacher, db_session):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/3",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=20,
        )
        db_session.add(classroom)
        await db_session.commit()
        await db_session.refresh(classroom)

        response = await kru_client.patch(
            f"/api/v1/kru/classrooms/{classroom.id}",
            json={"name": "5/3 Updated", "class_size": 28},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "5/3 Updated"
        assert data["class_size"] == 28

    async def test_delete_classroom(self, kru_client, auth_headers, sample_school_teacher, db_session):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/4",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=20,
        )
        db_session.add(classroom)
        await db_session.commit()
        await db_session.refresh(classroom)

        response = await kru_client.delete(
            f"/api/v1/kru/classrooms/{classroom.id}", headers=auth_headers
        )
        assert response.status_code == 204

        # Verify soft delete
        await db_session.refresh(classroom)
        assert classroom.is_active is False

    async def test_get_classrooms_route_not_duplicated(self, kru_client, auth_headers):
        """Regression test for bug C1: /classrooms must return a dict, not List[str]."""
        response = await kru_client.get("/api/v1/kru/classrooms", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert "items" in data
        assert "total" in data
        assert isinstance(data["items"], list)
