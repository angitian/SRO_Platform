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

    async def test_list_exam_batches_returns_document_id(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression: ``GET /scores/exam-batches`` must include
        ``document_id`` for each batch so the frontend can pre-select the
        batch when the teacher clicks "กรอกคะแนน" on an exam card (which
        only knows the document id)."""
        import uuid as _uuid

        teacher = sample_school_teacher["teacher"]
        # Use a random UUID as document_id — we don't need a real
        # Document row for this contract test (the endpoint reads
        # ExamBatch.document_id directly).
        doc_id = _uuid.uuid4()
        batch = ExamBatch(
            source_filename="linked_exam.pdf",
            document_id=doc_id,
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        db_session.add(AssessmentItem(
            extraction_batch_id=batch.id,
            teacher_id=teacher.id,
            title="Q1",
            question_text="?",
            assessment_type=AssessmentType.FORMATIVE,
            question_type="short_answer",
            max_points=1.0,
            question_no=1,
            difficulty_level=1,
            is_active=True,
        ))
        # Also create a batch with NO document_id — should return null
        batch_no_doc = ExamBatch(
            source_filename="legacy_exam.pdf",
            document_id=None,
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch_no_doc)
        await db_session.flush()
        db_session.add(AssessmentItem(
            extraction_batch_id=batch_no_doc.id,
            teacher_id=teacher.id,
            title="Q1",
            question_text="?",
            assessment_type=AssessmentType.FORMATIVE,
            question_type="short_answer",
            max_points=1.0,
            question_no=1,
            difficulty_level=1,
            is_active=True,
        ))
        await db_session.commit()

        resp = await kru_client.get("/api/v1/kru/scores/exam-batches", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        items = data.get("items", [])
        # Find our two batches
        linked = next((b for b in items if b["id"] == str(batch.id)), None)
        legacy = next((b for b in items if b["id"] == str(batch_no_doc.id)), None)
        assert linked is not None, "linked batch missing from response"
        assert legacy is not None, "legacy batch missing from response"
        # The linked batch must report its document_id as a string
        assert linked["document_id"] == str(doc_id), (
            f"Expected document_id={doc_id}, got {linked.get('document_id')}"
        )
        # The legacy batch must report null (None → JSON null)
        assert legacy["document_id"] is None

    async def test_list_exam_batches_resolves_classroom_backed_course_id(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression (P16-audit data-browser): ``GET /scores/exam-batches``
        with a Classroom id as ``course_id`` must resolve to the matching
        AcademicContext and return batches whose documents belong to that
        context's project. Before the fix, the endpoint only matched
        ``AcademicContext.id == course_id``, so classroom-backed course ids
        produced an empty list and the analytics "ข้อสอบ" tab rendered blank
        even when batches existed."""
        from app.models.document import Document, ProcessingStatus
        from app.models.project import Project, PluginType, ProjectStatus
        from plugins.kru.models import AcademicContext, Classroom

        school = sample_school_teacher["school"]
        teacher = sample_school_teacher["teacher"]

        # Project + Document (the upload that produced the exam batch)
        project = Project(
            name="Classroom-backed Project",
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
            filename="classroom_exam.docx",
            file_path="/tmp/classroom_exam.docx",
            file_hash="hash-classroom-1",
            file_size=200,
            processing_status=ProcessingStatus.UPLOADED,
        )
        db_session.add(document)
        await db_session.flush()

        # AcademicContext bound to the project (mirrors the find-or-create
        # helper that runs in production when a classroom-backed course is
        # opened for the first time).
        ctx = AcademicContext(
            school_id=school.id,
            owner_id=teacher.user_id,
            name="ป2/1",
            academic_level="primary",
            subject_area="mathematics",
            grade_level=2,
            semester="1",
            academic_year="2569",
            class_size=30,
            project_id=project.id,
        )
        db_session.add(ctx)
        await db_session.flush()

        # Classroom sharing the same name/year/semester (the student-creation
        # source). grade_level=5 is the unified picker scale for ป.2.
        classroom = Classroom(
            school_id=school.id,
            teacher_id=teacher.id,
            name="ป2/1",
            grade_level=5,
            semester="1",
            academic_year="2569",
            class_size=30,
        )
        db_session.add(classroom)
        await db_session.flush()

        # ExamBatch linked to the document (so the Document.project_id branch
        # of the filter must match once the classroom id resolves to ctx).
        batch = ExamBatch(
            source_filename="classroom_exam.docx",
            document_id=document.id,
            teacher_id=teacher.user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        db_session.add(AssessmentItem(
            extraction_batch_id=batch.id,
            teacher_id=teacher.id,
            title="Q1",
            question_text="?",
            assessment_type=AssessmentType.FORMATIVE,
            question_type="short_answer",
            max_points=1.0,
            question_no=1,
            difficulty_level=1,
            is_active=True,
        ))
        await db_session.commit()

        # Query with the CLASSROOM id (not the AcademicContext id) — this is
        # what the analytics dashboard sends for classroom-backed courses.
        resp = await kru_client.get(
            f"/api/v1/kru/scores/exam-batches?course_id={classroom.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        found = next((b for b in items if b["id"] == str(batch.id)), None)
        assert found is not None, (
            "batch linked to classroom-backed course not returned — "
            "list_exam_batches did not resolve the classroom id to its "
            "AcademicContext/project"
        )

    async def test_list_exam_batches_enriches_obec_indicators(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression (P16-audit data-browser): ``obec_indicators`` on each
        item must be returned as a list (raw strings preserved when the OBEC
        catalog is unavailable, enriched objects when it is). Before the
        enrichment fix the frontend rendered a bare ``1`` chip with no label,
        which teachers could not interpret. This test guards the response
        shape so the enrichment code path never crashes the endpoint even
        when the OBEC SQLite DB is absent (e.g. CI)."""
        from app.models.document import Document, ProcessingStatus
        from app.models.project import Project, PluginType, ProjectStatus
        from plugins.kru.models import AcademicContext, LessonPlan

        school = sample_school_teacher["school"]
        teacher = sample_school_teacher["teacher"]

        project = Project(
            name="OBEC Enrich Project",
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
            filename="obec_exam.docx",
            file_path="/tmp/obec_exam.docx",
            file_hash="hash-obec-1",
            file_size=200,
            processing_status=ProcessingStatus.UPLOADED,
        )
        db_session.add(document)
        await db_session.flush()

        ctx = AcademicContext(
            school_id=school.id,
            owner_id=teacher.user_id,
            name="ป2/1",
            academic_level="primary",
            subject_area="english",
            grade_level=2,
            semester="1",
            academic_year="2569",
            class_size=30,
            project_id=project.id,
        )
        db_session.add(ctx)
        await db_session.flush()

        # LessonPlan carrying OBEC indicator group ids — the source the
        # enrichment uses to resolve raw indicator numbers.
        plan = LessonPlan(
            school_id=school.id,
            teacher_id=teacher.id,
            academic_context_id=ctx.id,
            title="Plan OBEC",
            subject_area="english",
            academic_level="primary",
            grade_level=2,
            duration_minutes=50,
            obec_indicator_ids=["ป2_Eng_ต1.2_G01"],
        )
        db_session.add(plan)
        await db_session.flush()

        batch = ExamBatch(
            source_filename="obec_exam.docx",
            document_id=document.id,
            lesson_plan_id=plan.id,
            teacher_id=teacher.user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        db_session.add(AssessmentItem(
            extraction_batch_id=batch.id,
            teacher_id=teacher.id,
            title="Q1",
            question_text="?",
            assessment_type=AssessmentType.SUMMATIVE,
            question_type="short_answer",
            max_points=1.0,
            question_no=1,
            difficulty_level=1,
            is_active=True,
            obec_indicators=["1"],
        ))
        await db_session.commit()

        resp = await kru_client.get(
            f"/api/v1/kru/scores/exam-batches?course_id={ctx.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        found = next((b for b in items if b["id"] == str(batch.id)), None)
        assert found is not None
        assert found["items"], "batch should have at least one item"
        inds = found["items"][0].get("obec_indicators")
        assert isinstance(inds, list), (
            f"obec_indicators must be a list, got {type(inds).__name__}"
        )
        assert len(inds) == 1
        # When the OBEC catalog resolves the group id, the entry is an object
        # with a description; otherwise the raw "1" string is preserved.
        first = inds[0]
        if isinstance(first, dict):
            assert "description" in first, "enriched indicator must carry description"
        else:
            assert str(first) == "1", f"raw fallback must preserve '1', got {first!r}"

    async def test_list_report_cards_exposes_full_stats_and_grouping(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """``GET /scores/report-cards`` must expose the full statistics
        (sd/max/min/count) and grouping payload, plus ``classroom_id``,
        so the workspace's right-side report cards can render rich
        summaries without an extra round-trip to the detail endpoint."""
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=3
        )

        scores_payload = json.dumps([
            {"student_id": str(students[0].id), "scores": [80]},
            {"student_id": str(students[1].id), "scores": [60]},
            {"student_id": str(students[2].id), "scores": [40]},
        ])

        resp = await kru_client.post(
            "/api/v1/kru/scores/upload",
            data={
                "scores_json": scores_payload,
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "title": "Stats Exposure Test",
                "assessment_type": "เก็บคะแนน",
                "exam_date": "2026-01-15",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text

        list_resp = await kru_client.get(
            f"/api/v1/kru/scores/report-cards?classroom_id={classroom.id}",
            headers=auth_headers,
        )
        assert list_resp.status_code == 200
        items = list_resp.json().get("items", [])
        assert items, "expected at least one report card in the list"
        rc = next((it for it in items if it["title"] == "Stats Exposure Test"), None)
        assert rc is not None, "uploaded report card missing from list"

        # classroom_id is exposed for cross-referencing with classroomList
        assert rc["classroom_id"] == str(classroom.id)

        # Full statistics are exposed (not just mean/pass_rate)
        assert rc["count"] == 3
        assert rc["max"] == 80.0
        assert rc["min"] == 40.0
        assert rc["sd"] is not None and isinstance(rc["sd"], (int, float))
        # pass_rate: 2 of 3 students scored >= 50% of max_score (100) → 66.7%
        assert rc["pass_rate"] == 66.7

        # Grouping payload is exposed with high/medium/low counts
        grouping = rc.get("grouping") or {}
        assert grouping.get("high", {}).get("count") == 1  # 80 >= 80%
        assert grouping.get("medium", {}).get("count") == 1  # 60 in [50, 80)
        assert grouping.get("low", {}).get("count") == 1  # 40 < 50%
