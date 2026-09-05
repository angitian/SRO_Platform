# -*- coding: utf-8 -*-
"""Integration tests for P13-followup: document asset serving + assessment
item image backfill.

Covers:
- ``GET /api/v1/kru/documents/{document_id}/assets/{filename}``
  - rejects path traversal (``..`` / absolute paths)
  - 404 for unknown document / asset
  - serves a real file when the asset row + on-disk file exist
- ``GET /api/v1/kru/assessment-items`` returns ``images`` /
  ``parent_image_url`` and backfills from the latest ExamBatch
  ``structured_json`` for legacy items.
"""
import io
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image

from app.models.document import Document
from app.models.project import Project, PluginType, ProjectStatus
from plugins.kru.models import (
    AcademicContext,
    AssessmentItem,
    AssessmentType,
    DocumentAsset,
    ExamBatch,
    LessonPlan,
    School,
    Teacher,
)


pytestmark = pytest.mark.asyncio


def _make_png_bytes(w: int = 50, h: int = 50) -> bytes:
    img = Image.new("RGB", (w, h), (255, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


async def _seed_exam_doc(db_session, mock_user, with_asset_file: bool = True):
    """Create a School/Teacher/Project/Document (+ optional asset file)."""
    school = School(name="Asset School", code="ASSET001", province="Bangkok")
    db_session.add(school)
    await db_session.flush()

    teacher = Teacher(
        school_id=school.id,
        user_id=mock_user.id,
        first_name="Asset",
        last_name="Teacher",
        email=mock_user.email,
        employee_id="A001",
    )
    db_session.add(teacher)
    await db_session.flush()

    project = Project(
        owner_id=mock_user.id,
        name="Asset Project",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
    )
    db_session.add(project)
    await db_session.flush()

    doc = Document(
        project_id=project.id,
        filename="exam.docx",
        file_path="uploads/exam.docx",
        file_size=100,
        file_hash="abc",
        processing_status="completed",
        source_type="exam",
    )
    db_session.add(doc)
    await db_session.flush()

    asset_filename = None
    asset = None
    if with_asset_file:
        # Write a real file under uploads/images/
        os.makedirs("uploads/images", exist_ok=True)
        asset_filename = f"{str(doc.id)[:8]}-testasset.webp"
        rel_path = f"uploads/images/{asset_filename}"
        with open(rel_path, "wb") as fh:
            fh.write(_make_png_bytes())
        asset = DocumentAsset(
            document_id=doc.id,
            source_type="exam",
            asset_type="image",
            file_path=rel_path,
            mime_type="image/webp",
            file_hash="deadbeef",
            file_size=100,
            position=0,
            context_ref="question_1",
        )
        db_session.add(asset)
        await db_session.flush()

    await db_session.commit()
    return {
        "school": school,
        "teacher": teacher,
        "project": project,
        "document": doc,
        "asset": asset,
        "asset_filename": asset_filename,
    }


class TestDocumentAssetEndpoint:
    async def test_path_traversal_rejected(self, kru_client, auth_headers, db_session, mock_user):
        seed = await _seed_exam_doc(db_session, mock_user, with_asset_file=False)
        doc_id = seed["document"].id
        # ``..`` in filename → basename mismatch → 400
        resp = await kru_client.get(
            f"/api/v1/kru/documents/{doc_id}/assets/..%2Fsecret.txt",
            headers=auth_headers,
        )
        # httpx doesn't decode %2F here; the route receives the raw segment.
        # Either way the guard rejects anything where basename != input.
        assert resp.status_code in (400, 404)

    async def test_unknown_document_404(self, kru_client, auth_headers):
        random_id = str(uuid.uuid4())
        resp = await kru_client.get(
            f"/api/v1/kru/documents/{random_id}/assets/anything.webp",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_unknown_asset_404(self, kru_client, auth_headers, db_session, mock_user):
        seed = await _seed_exam_doc(db_session, mock_user, with_asset_file=False)
        doc_id = seed["document"].id
        resp = await kru_client.get(
            f"/api/v1/kru/documents/{doc_id}/assets/missing.webp",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_serves_existing_asset(self, kru_client, auth_headers, db_session, mock_user):
        seed = await _seed_exam_doc(db_session, mock_user, with_asset_file=True)
        doc_id = seed["document"].id
        filename = seed["asset_filename"]
        resp = await kru_client.get(
            f"/api/v1/kru/documents/{doc_id}/assets/{filename}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.headers.get("content-type", "").startswith("image/")
        assert len(resp.content) > 0
        # Cleanup
        try:
            os.remove(f"uploads/images/{filename}")
        except OSError:
            pass


class TestAssessmentItemsImages:
    async def test_items_return_images_and_parent_image_url(
        self, kru_client, auth_headers, db_session, mock_user
    ):
        seed = await _seed_exam_doc(db_session, mock_user, with_asset_file=False)
        doc = seed["document"]
        teacher = seed["teacher"]

        ctx = AcademicContext(
            school_id=seed["school"].id,
            name="Asset CTX",
            academic_level="primary",
            subject_area="foreign_language",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(ctx)
        await db_session.flush()

        lp = LessonPlan(
            school_id=seed["school"].id,
            teacher_id=teacher.id,
            academic_context_id=ctx.id,
            title="LP",
            subject_area="foreign_language",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
            sro_extracted_at=datetime.now(timezone.utc),
            extraction_confidence=0.9,
        )
        db_session.add(lp)
        await db_session.flush()

        item = AssessmentItem(
            lesson_plan_id=lp.id,
            document_id=str(doc.id),
            teacher_id=teacher.id,
            title="Q1",
            assessment_type=AssessmentType.SUMMATIVE,
            question_text="What?",
            question_type="multiple_choice",
            question_no=1,
            position_in_lesson=1,
            is_active=True,
            source_type="exam",
            has_parent_context=True,
            parent_context_type="image",
            parent_image_url="uploads/images/abc.webp",
            raw_extracted_json={"images": ["uploads/images/abc.webp"]},
        )
        db_session.add(item)
        await db_session.commit()

        resp = await kru_client.get(
            f"/api/v1/kru/assessment-items?document_id={doc.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        it = data["items"][0]
        assert it["images"] == ["uploads/images/abc.webp"]
        assert it["parent_image_url"] == "uploads/images/abc.webp"

    async def test_backfill_from_exam_batch_structured_json(
        self, kru_client, auth_headers, db_session, mock_user
    ):
        """Legacy item without images should be backfilled from the latest
        ExamBatch.structured_json.questions[].images by question_no."""
        seed = await _seed_exam_doc(db_session, mock_user, with_asset_file=False)
        doc = seed["document"]
        teacher = seed["teacher"]

        ctx = AcademicContext(
            school_id=seed["school"].id,
            name="Asset CTX 2",
            academic_level="primary",
            subject_area="foreign_language",
            grade_level=5,
            semester="1",
            academic_year="2024",
            class_size=30,
        )
        db_session.add(ctx)
        await db_session.flush()

        lp = LessonPlan(
            school_id=seed["school"].id,
            teacher_id=teacher.id,
            academic_context_id=ctx.id,
            title="LP2",
            subject_area="foreign_language",
            academic_level="primary",
            duration_minutes=50,
            processing_status="completed",
            sro_extracted_at=datetime.now(timezone.utc),
            extraction_confidence=0.9,
        )
        db_session.add(lp)
        await db_session.flush()

        # Legacy item: no images, no parent_image_url, no raw_extracted_json
        item = AssessmentItem(
            lesson_plan_id=lp.id,
            document_id=str(doc.id),
            teacher_id=teacher.id,
            title="Q1",
            assessment_type=AssessmentType.SUMMATIVE,
            question_text="What?",
            question_type="multiple_choice",
            question_no=1,
            position_in_lesson=1,
            is_active=True,
            source_type="exam",
        )
        db_session.add(item)

        batch = ExamBatch(
            source_filename="exam.docx",
            document_id=doc.id,
            lesson_plan_id=lp.id,
            teacher_id=mock_user.id,
            status="completed",
            structured_json={
                "questions": [
                    {"no": 1, "images": ["uploads/images/backfill.webp"]},
                    {"no": 2, "images": ["uploads/images/other.webp"]},
                ]
            },
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )
        db_session.add(batch)
        await db_session.commit()

        resp = await kru_client.get(
            f"/api/v1/kru/assessment-items?document_id={doc.id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        it = next(i for i in data["items"] if i["question_no"] == 1)
        assert it["images"] == ["uploads/images/backfill.webp"]
        assert it["parent_image_url"] == "uploads/images/backfill.webp"
