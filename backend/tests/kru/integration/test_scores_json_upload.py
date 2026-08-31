"""Integration tests for the KRU score upload via scores_json (paste-grid).

Covers:
- scores_json without a file — builds records directly from JSON
- scores_json with exam_batch_id — maps scores to assessment items
- missing both file and scores_json → 400
- invalid scores_json → 400
"""

import json

import pytest

from plugins.kru.models import Student, Classroom, ExamBatch, AssessmentItem, AssessmentType


pytestmark = pytest.mark.asyncio


async def _make_classroom_with_students(db_session, school_teacher, n_students=3):
    """Helper: create a Classroom + N active Students with encrypted names."""
    school = school_teacher["school"]
    teacher = school_teacher["teacher"]

    classroom = Classroom(
        school_id=school.id,
        teacher_id=teacher.id,
        name="5/1",
        grade_level=5,
        semester="1",
        academic_year="2024",
        class_size=n_students,
    )
    db_session.add(classroom)
    await db_session.flush()

    students = []
    for i in range(1, n_students + 1):
        s = Student(
            school_id=school.id,
            teacher_id=teacher.id,
            first_name="",
            last_name="",
            classroom=classroom.name,
            anonymized_id=f"ANON{i:03d}",
            encrypted_name=f"enc(name{i})",
            encrypted_student_id=f"enc(id{i})",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(s)
        students.append(s)
    await db_session.commit()
    await db_session.refresh(classroom)
    return classroom, students


class TestScoresJsonUpload:
    async def test_scores_json_without_file_builds_records(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """scores_json mode: no file needed, records built from JSON."""
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )

        scores_payload = json.dumps([
            {"student_id": str(students[0].id), "scores": [80]},
            {"student_id": str(students[1].id), "scores": [90]},
        ])

        resp = await kru_client.post(
            "/api/v1/kru/scores/upload",
            data={
                "scores_json": scores_payload,
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "title": "Grid Test",
                "assessment_type": "เก็บคะแนน",
                "exam_date": "2026-01-15",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["saved_count"] == 2
        assert data["report_card_id"]

    async def test_scores_json_with_exam_batch_maps_items(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """scores_json with exam_batch_id maps scores to assessment items."""
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )
        teacher = sample_school_teacher["teacher"]

        batch = ExamBatch(
            source_filename="grid_exam.pdf",
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=2,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        item1 = AssessmentItem(
            extraction_batch_id=batch.id,
            teacher_id=teacher.id,
            title="Q1",
            question_text="?",
            assessment_type=AssessmentType.FORMATIVE,
            question_type="short_answer",
            max_points=2.0,
            question_no=1,
            difficulty_level=1,
            is_active=True,
        )
        item2 = AssessmentItem(
            extraction_batch_id=batch.id,
            teacher_id=teacher.id,
            title="Q2",
            question_text="?",
            assessment_type=AssessmentType.FORMATIVE,
            question_type="short_answer",
            max_points=3.0,
            question_no=2,
            difficulty_level=1,
            is_active=True,
        )
        db_session.add_all([item1, item2])
        await db_session.commit()
        await db_session.refresh(batch)

        scores_payload = json.dumps([
            {"student_id": str(students[0].id), "scores": [2, 3]},
            {"student_id": str(students[1].id), "scores": [1, 2]},
        ])

        resp = await kru_client.post(
            "/api/v1/kru/scores/upload",
            data={
                "scores_json": scores_payload,
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "exam_batch_id": str(batch.id),
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["saved_count"] == 2
        # max_score should be 5 (2+3) from the two items
        records = data.get("records", [])
        if records:
            assert records[0]["max_score"] == 5.0

    async def test_missing_file_and_scores_json_returns_400(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Both file and scores_json absent → 400."""
        classroom, _ = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=1
        )
        resp = await kru_client.post(
            "/api/v1/kru/scores/upload",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400

    async def test_invalid_scores_json_returns_400(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Invalid JSON in scores_json → 400."""
        classroom, _ = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=1
        )
        resp = await kru_client.post(
            "/api/v1/kru/scores/upload",
            data={
                "scores_json": "not valid json{",
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400
