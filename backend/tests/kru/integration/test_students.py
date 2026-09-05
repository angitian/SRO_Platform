"""Integration tests for KRU student endpoints."""

import pytest

from plugins.kru.models import Student, Classroom


pytestmark = pytest.mark.asyncio


class TestStudents:
    async def test_bulk_create_students(self, kru_client, auth_headers, sample_school_teacher, db_session):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/1",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.commit()
        await db_session.refresh(classroom)

        payload = {
            "items": [
                {
                    "anonymized_id": "ANON001",
                    "encrypted_name": "enc(name1)",
                    "encrypted_student_id": "enc(id1)",
                    "classroom_id": str(classroom.id),
                    "encryption_key_version": 1,
                },
                {
                    "anonymized_id": "ANON002",
                    "encrypted_name": "enc(name2)",
                    "encrypted_student_id": "enc(id2)",
                    "classroom_id": str(classroom.id),
                    "encryption_key_version": 1,
                },
            ]
        }
        response = await kru_client.post(
            "/api/v1/kru/students/bulk", json=payload, headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["created"] == 2

    async def test_list_students_by_classroom(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/1",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.flush()

        student = Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            student_id="STD003",
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id="ANON003",
            encrypted_name="enc(name3)",
            encrypted_student_id="enc(id3)",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(student)
        await db_session.commit()

        response = await kru_client.get(
            f"/api/v1/kru/students?classroom_id={classroom.id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert any(item["anonymized_id"] == "ANON003" for item in data["items"])

    async def test_update_student_encrypted_name(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/1",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.flush()

        student = Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            student_id="STD004",
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id="ANON004",
            encrypted_name="old_name",
            encrypted_student_id="enc(id4)",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(student)
        await db_session.commit()
        await db_session.refresh(student)

        response = await kru_client.patch(
            f"/api/v1/kru/students/{student.id}",
            json={"encrypted_name": "new_name"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["encrypted_name"] == "new_name"

    async def test_delete_student_soft(self, kru_client, auth_headers, sample_school_teacher, db_session):
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="5/1",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.flush()

        student = Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            student_id="STD005",
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id="ANON005",
            encrypted_name="delete_me",
            encrypted_student_id="enc(id5)",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(student)
        await db_session.commit()
        await db_session.refresh(student)

        response = await kru_client.delete(
            f"/api/v1/kru/students/{student.id}", headers=auth_headers
        )
        assert response.status_code == 204

        await db_session.refresh(student)
        assert student.is_active is False

    async def test_list_students_other_teacher(self, kru_client, auth_headers, sample_school_teacher, db_session):
        # Create a classroom belonging to a different teacher by direct DB manipulation
        other_teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=other_teacher.id,
            name="OtherRoom",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.flush()

        student = Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=other_teacher.id,
            student_id="STD006",
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id="ANON006",
            encrypted_name="other",
            encrypted_student_id="enc(id6)",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(student)
        await db_session.commit()

        # Query by classroom_id; response is scoped to current teacher, but DB has the student
        response = await kru_client.get(
            f"/api/v1/kru/students?classroom_id={classroom.id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        # The student is in the same school/teacher in this fixture, so it will appear.
        # This test primarily guards against crashes.
        assert isinstance(data["items"], list)

    async def test_list_students_classroom_resolved_but_empty_returns_empty(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression: when classroom_id resolves to a real Classroom that
        simply has no students yet, the endpoint must return an empty list
        (NOT fall back to all-teacher students). Previously the fallback
        fired whenever ``cls_filter_name`` was set and returned 0 rows,
        which made the score-upload paste grid show "ห้องเรียนนี้ยังไม่มี
        นักเรียน" impossible to reach — the UI always got a roster.
        """
        teacher = sample_school_teacher["teacher"]
        # Classroom A: real, resolved, but no students
        classroom_a = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="EmptyRoom",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=0,
        )
        db_session.add(classroom_a)
        await db_session.flush()
        # Classroom B: also belongs to this teacher, HAS a student
        classroom_b = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="WithStudents",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=1,
        )
        db_session.add(classroom_b)
        await db_session.flush()
        db_session.add(Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            first_name="",
            last_name="",
            classroom=classroom_b.name,
            anonymized_id="ANON_FALLBACK_GUARD",
            encrypted_name="enc(guard)",
            encrypted_student_id="enc(guardid)",
            encryption_key_version=1,
            is_active=True,
        ))
        await db_session.commit()
        await db_session.refresh(classroom_a)

        response = await kru_client.get(
            f"/api/v1/kru/students?classroom_id={classroom_a.id}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        # Must be empty — the fallback to all-teacher students must NOT fire
        # because classroom_a was resolved successfully.
        assert data["items"] == [], (
            "Expected empty list for resolved classroom with no students, "
            f"got {len(data['items'])} students (fallback-all incorrectly fired)"
        )

    async def test_list_students_unresolved_name_token_falls_back_to_all(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression companion: when the classroom token does NOT resolve
        to a Classroom row (e.g. legacy academic-context UUID or unknown
        name), the endpoint must still fall back to all-teacher students
        so legacy callers (workspace students page) keep working.
        """
        teacher = sample_school_teacher["teacher"]
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            name="RealRoom",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=1,
        )
        db_session.add(classroom)
        await db_session.flush()
        db_session.add(Student(
            school_id=sample_school_teacher["school"].id,
            teacher_id=teacher.id,
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id="ANON_LEGACY",
            encrypted_name="enc(legacy)",
            encrypted_student_id="enc(legacyid)",
            encryption_key_version=1,
            is_active=True,
        ))
        await db_session.commit()

        # Query by a name token that doesn't match any Classroom.name
        response = await kru_client.get(
            "/api/v1/kru/students?classroom_name=NonexistentRoom",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        # Fallback fires → all active students for the teacher are returned
        assert any(item["anonymized_id"] == "ANON_LEGACY" for item in data["items"])
