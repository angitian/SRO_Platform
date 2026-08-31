"""Integration tests for the KRU score template download endpoint.

Covers:
- empty classroom → 400 with Thai detail
- classroom with students, no exam batch → single คะแนนรวม column
- classroom with students + exam batch → per-item ข้อ N columns + คะแนนเต็ม row
- missing encryption key → 400
- response is a valid .xlsx (openpyxl can read it)
- P14-followup: info sheet carries classroom_id/exam_batch_id + editable
  metadata cells (ชื่อชุดคะแนน / ประเภทการสอบ / วันที่สอบ)
- P14-followup: document_id resolves the exam batch when exam_batch_id
  is not supplied
- P14-followup: round-trip — parse_score_file_with_metadata reads the
  "คะแนน" sheet (not the info sheet) and recovers the embedded metadata
"""

import io

import pytest
import openpyxl

from plugins.kru.models import Student, Classroom, ExamBatch, AssessmentItem, AssessmentType
from app.services.score_extractor import parse_score_file_with_metadata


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
            encrypted_name=f"enc(name{i})",  # not decryptable without real key
            encrypted_student_id=f"enc(id{i})",
            encryption_key_version=1,
            is_active=True,
        )
        db_session.add(s)
        students.append(s)
    await db_session.commit()
    await db_session.refresh(classroom)
    return classroom, students


class TestScoreTemplate:
    async def test_empty_classroom_returns_400_thai(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        # Classroom with no students
        classroom = Classroom(
            school_id=sample_school_teacher["school"].id,
            teacher_id=sample_school_teacher["teacher"].id,
            name="empty",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=0,
        )
        db_session.add(classroom)
        await db_session.commit()
        await db_session.refresh(classroom)

        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400
        detail = resp.json().get("detail", "")
        assert "นักเรียน" in detail

    async def test_missing_encryption_key_returns_400(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        classroom, _ = await _make_classroom_with_students(db_session, sample_school_teacher)
        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={"classroom_id": str(classroom.id)},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    async def test_template_no_exam_batch_single_total_column(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=3
        )
        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert (
            "spreadsheetml"
            in resp.headers.get("content-type", "")
        )
        # Parse the workbook
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        assert "คะแนน" in wb.sheetnames
        ws = wb["คะแนน"]
        # Header row: เลขที่ | ชื่อ-สกุล | คะแนนรวม
        headers = [c.value for c in ws[1]]
        assert "เลขที่" in headers
        assert "ชื่อ-สกุล" in headers
        assert "คะแนนรวม" in headers
        # 3 student rows + header
        assert ws.max_row == 4
        # First student row should carry the anonymized_id
        assert ws.cell(row=2, column=1).value == "ANON001"

    async def test_template_with_exam_batch_per_item_columns(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )
        teacher = sample_school_teacher["teacher"]

        # Create an ExamBatch + 2 AssessmentItems
        # ExamBatch.teacher_id stores User.id (not Teacher.id)
        batch = ExamBatch(
            source_filename="test_exam.pdf",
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
            question_text="2+2=?",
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
            question_text="3+3=?",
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

        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "exam_batch_id": str(batch.id),
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        ws = wb["คะแนน"]
        # Row 1: เลขที่ | ชื่อ-สกุล | ข้อ 1 | ข้อ 2
        row1 = [c.value for c in ws[1]]
        assert row1[0] == "เลขที่"
        assert row1[1] == "ชื่อ-สกุล"
        assert row1[2] == "ข้อ 1"
        assert row1[3] == "ข้อ 2"
        # Row 2: "" | "" | คะแนนเต็ม: 2 | คะแนนเต็ม: 3
        row2 = [c.value for c in ws[2]]
        assert "คะแนนเต็ม: 2" in str(row2[2])
        assert "คะแนนเต็ม: 3" in str(row2[3])
        # 2 student rows + 2 header rows = 4
        assert ws.max_row == 4

    async def test_template_info_sheet_carries_metadata_cells(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """P14-followup: the info sheet must carry classroom_id,
        exam_batch_id, and editable metadata cells so re-upload can
        recover them without the teacher re-entering them.
        """
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )
        teacher = sample_school_teacher["teacher"]
        batch = ExamBatch(
            source_filename="meta_exam.pdf",
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        item = AssessmentItem(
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
        db_session.add(item)
        await db_session.commit()
        await db_session.refresh(batch)

        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "exam_batch_id": str(batch.id),
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        assert "ข้อมูลแบบฟอร์ม" in wb.sheetnames
        info_ws = wb["ข้อมูลแบบฟอร์ม"]
        info_map = {}
        for row in info_ws.iter_rows(values_only=True):
            if row and row[0]:
                info_map[str(row[0]).strip()] = row[1]
        # Linkage written by the backend
        assert info_map.get("classroom_id") == str(classroom.id)
        assert info_map.get("exam_batch_id") == str(batch.id)
        assert info_map.get("ชุดข้อสอบ") == "meta_exam.pdf"
        assert info_map.get("จำนวนข้อ") == 1
        # Editable metadata cells (empty by default — teacher fills them)
        assert "ชื่อชุดคะแนน" in info_map
        assert "ประเภทการสอบ" in info_map
        assert "วันที่สอบ" in info_map

    async def test_template_resolves_exam_batch_from_document_id(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """P14-followup: when exam_batch_id is not supplied but document_id
        is, the backend resolves the batch via ExamBatch.document_id.
        """
        from app.models.document import Document
        from app.models.project import Project

        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )
        teacher = sample_school_teacher["teacher"]

        # Create a Project + Document to link the ExamBatch to
        project = Project(
            name="Exam Project",
            owner_id=sample_school_teacher["teacher"].user_id,
        )
        db_session.add(project)
        await db_session.flush()
        doc = Document(
            project_id=project.id,
            filename="linked_exam.pdf",
            file_path="dummy",
            file_hash="dummyhash1234567890",
            file_size=1,
            mime_type="application/pdf",
        )
        db_session.add(doc)
        await db_session.flush()
        batch = ExamBatch(
            source_filename="linked_exam.pdf",
            document_id=doc.id,
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=1,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        item = AssessmentItem(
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
        db_session.add(item)
        await db_session.commit()
        await db_session.refresh(batch)
        await db_session.refresh(doc)

        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "document_id": str(doc.id),
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        ws = wb["คะแนน"]
        # Per-item column emitted → batch was resolved from document_id
        row1 = [c.value for c in ws[1]]
        assert "ข้อ 1" in row1
        # Info sheet carries the resolved exam_batch_id
        info_ws = wb["ข้อมูลแบบฟอร์ม"]
        info_map = {}
        for row in info_ws.iter_rows(values_only=True):
            if row and row[0]:
                info_map[str(row[0]).strip()] = row[1]
        assert info_map.get("exam_batch_id") == str(batch.id)

    async def test_template_round_trip_parses_score_sheet_and_metadata(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """P14-followup: re-uploading a template-generated workbook must
        parse the "คะแนน" sheet (not the "ข้อมูลแบบฟอร์ม" info sheet)
        and recover the embedded metadata. This is the round-trip bug
        fix — previously parse_score_file read the first sheet blindly.
        """
        classroom, students = await _make_classroom_with_students(
            db_session, sample_school_teacher, n_students=2
        )
        teacher = sample_school_teacher["teacher"]
        batch = ExamBatch(
            source_filename="roundtrip_exam.pdf",
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=2,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        for i in range(1, 3):
            db_session.add(AssessmentItem(
                extraction_batch_id=batch.id,
                teacher_id=teacher.id,
                title=f"Q{i}",
                question_text="?",
                assessment_type=AssessmentType.FORMATIVE,
                question_type="short_answer",
                max_points=2.0,
                question_no=i,
                difficulty_level=1,
                is_active=True,
            ))
        await db_session.commit()
        await db_session.refresh(batch)

        # Download the template
        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "exam_batch_id": str(batch.id),
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        template_bytes = resp.content

        # Parse it back with parse_score_file_with_metadata
        df, columns, metadata = parse_score_file_with_metadata(
            template_bytes, "แบบฟอร์มคะแนน.xlsx"
        )
        # The score sheet must be parsed — the first column should be
        # "เลขที่" (from the คะแนน sheet), NOT "หัวข้อ" (from the info
        # sheet). This is the round-trip bug regression check.
        headers = [str(h) for h in df.columns]
        assert "เลขที่" in headers, f"score sheet not parsed; got headers={headers}"
        assert "ชื่อ-สกุล" in headers
        # Multi-row header flattening joins "ข้อ 1" + "คะแนนเต็ม: 2" into
        # "ข้อ 1 คะแนนเต็ม: 2" — check substring instead of exact match.
        assert any("ข้อ 1" in h for h in headers), f"ข้อ 1 not in {headers}"
        assert any("ข้อ 2" in h for h in headers), f"ข้อ 2 not in {headers}"
        # Metadata recovered from the info sheet
        assert metadata.get("classroom_id") == str(classroom.id)
        assert metadata.get("exam_batch_id") == str(batch.id)
        assert metadata.get("ชุดข้อสอบ") == "roundtrip_exam.pdf"
        assert metadata.get("จำนวนข้อ") == 2

    async def test_template_thai_classroom_and_exam_filename_returns_200(
        self, kru_client, auth_headers, sample_school_teacher, db_session
    ):
        """Regression: ดาวน์โหลดแบบฟอร์มคะแนน returned 500 when the classroom
        name (e.g. "ป.2/1") or exam filename (e.g. "T.2 Final P.5 Conver
        สอบในห้อง.docx") contained Thai characters. Starlette encodes header
        values as latin-1, so a non-ASCII Content-Disposition crashed the
        response. The fix reuses the canonical _content_disposition helper
        (ASCII ``filename=`` fallback + RFC 5987 ``filename*``).
        """
        school = sample_school_teacher["school"]
        teacher = sample_school_teacher["teacher"]

        # Classroom with a Thai name (the real-world failing case)
        classroom = Classroom(
            school_id=school.id,
            teacher_id=teacher.id,
            name="ป.2/1",
            grade_level=2,
            semester="1",
            academic_year="2569",
            class_size=2,
        )
        db_session.add(classroom)
        await db_session.flush()
        for i in range(1, 3):
            db_session.add(Student(
                school_id=school.id,
                teacher_id=teacher.id,
                first_name="",
                last_name="",
                classroom=classroom.name,
                anonymized_id=f"THAI{i:03d}",
                encrypted_name=f"enc(name{i})",
                encrypted_student_id=f"enc(id{i})",
                encryption_key_version=1,
                is_active=True,
            ))
        # ExamBatch with a Thai source filename (the real-world failing case)
        batch = ExamBatch(
            source_filename="T.2 Final P.5 Conver สอบในห้อง.docx",
            teacher_id=sample_school_teacher["teacher"].user_id,
            total_items_extracted=2,
            status="completed",
        )
        db_session.add(batch)
        await db_session.flush()
        for i in range(1, 3):
            db_session.add(AssessmentItem(
                extraction_batch_id=batch.id,
                teacher_id=teacher.id,
                title=f"Q{i}",
                question_text="?",
                assessment_type=AssessmentType.FORMATIVE,
                question_type="short_answer",
                max_points=2.0,
                question_no=i,
                difficulty_level=1,
                is_active=True,
            ))
        await db_session.commit()
        await db_session.refresh(classroom)
        await db_session.refresh(batch)

        resp = await kru_client.post(
            "/api/v1/kru/scores/template",
            data={
                "classroom_id": str(classroom.id),
                "encryption_key": "dummy",
                "exam_batch_id": str(batch.id),
            },
            headers=auth_headers,
        )
        # Must NOT be 500 — the bug crashed here with UnicodeEncodeError
        assert resp.status_code == 200, resp.text
        assert "spreadsheetml" in resp.headers.get("content-type", "")
        # Content-Disposition header must be present and latin-1 safe
        cd = resp.headers.get("content-disposition", "")
        assert "attachment" in cd
        assert "filename=" in cd  # ASCII fallback
        assert "filename*=UTF-8''" in cd  # RFC 5987 Thai name
        # Workbook is valid and carries the per-item columns
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        assert "คะแนน" in wb.sheetnames
        ws = wb["คะแนน"]
        row1 = [c.value for c in ws[1]]
        assert row1[0] == "เลขที่"
        assert row1[1] == "ชื่อ-สกุล"
        assert "ข้อ 1" in row1
        assert "ข้อ 2" in row1
        # 2 student rows + 2 header rows = 4
        assert ws.max_row == 4
