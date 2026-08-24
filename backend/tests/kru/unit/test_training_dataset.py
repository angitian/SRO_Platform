# -*- coding: utf-8 -*-
"""Unit tests for the training-dataset export endpoint."""
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select

from app.config.database import Base
from app.models.document import Document, ProcessingStatus
from app.models.project import Project, ProjectStatus, PluginType
from app.models.user import User
from app.core.security import hash_password
from plugins.kru.models import (
    ExamBatch,
    LessonPlan,
    DocumentAsset,
    School,
    Teacher,
    AcademicContext,
)
from app.api.v1.kru._training_dataset import _anonymize_text, _anonymize_node


@pytest_asyncio.fixture
async def export_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_docs(export_session: AsyncSession) -> dict:
    """Seed a user, project, and 3 documents (2 unique files, 1 duplicate)."""
    db = export_session
    user = User(
        email="export@test.com",
        username="export_user",
        password_hash=hash_password("Test123!"),
        full_name="Export Tester",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    project = Project(
        name="Export Test",
        description="test",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
        owner_id=user.id,
        settings={},
    )
    db.add(project)
    await db.flush()

    # Doc A: consented, exam
    doc_a = Document(
        project_id=project.id,
        filename="exam_a.docx",
        file_path="uploads/a.docx",
        file_hash="hash_aaa",
        file_size=1000,
        processing_status=ProcessingStatus.COMPLETED,
        consent_for_training=True,
        source_type="exam",
        doc_metadata={"subject_area": "foreign_language", "grade_level": 5},
    )
    # Doc B: consented, lesson_plan
    doc_b = Document(
        project_id=project.id,
        filename="plan_b.docx",
        file_path="uploads/b.docx",
        file_hash="hash_bbb",
        file_size=2000,
        processing_status=ProcessingStatus.COMPLETED,
        consent_for_training=True,
        source_type="lesson_plan",
        doc_metadata={"subject_area": "mathematics"},
    )
    # Doc C: duplicate of A (same hash), consented
    doc_c = Document(
        project_id=project.id,
        filename="exam_a_copy.docx",
        file_path="uploads/c.docx",
        file_hash="hash_aaa",
        file_size=1000,
        processing_status=ProcessingStatus.COMPLETED,
        consent_for_training=True,
        source_type="exam",
    )
    # Doc D: NOT consented — must be excluded
    doc_d = Document(
        project_id=project.id,
        filename="no_consent.docx",
        file_path="uploads/d.docx",
        file_hash="hash_ddd",
        file_size=500,
        processing_status=ProcessingStatus.COMPLETED,
        consent_for_training=False,
        source_type="exam",
    )
    db.add_all([doc_a, doc_b, doc_c, doc_d])
    await db.flush()

    # ExamBatch for doc_a
    batch = ExamBatch(
        source_filename="exam_a.docx",
        document_id=doc_a.id,
        teacher_id=user.id,
        status="completed",
        structured_json={"questions": [{"question": "What is 2+2?"}]},
    )
    db.add(batch)

    # LessonPlan for doc_b
    school = School(name="Test School", code="TS001")
    db.add(school)
    await db.flush()
    teacher = Teacher(school_id=school.id, user_id=user.id, first_name="T", last_name="S", email="t@s.com")
    db.add(teacher)
    await db.flush()
    ctx = AcademicContext(
        school_id=school.id,
        name="Test Context",
        academic_level="primary",
        subject_area="mathematics",
        grade_level=1,
        semester="1",
        academic_year="2024",
        class_size=30,
    )
    db.add(ctx)
    await db.flush()
    lp = LessonPlan(
        school_id=school.id,
        teacher_id=teacher.id,
        academic_context_id=ctx.id,
        title="Test Plan",
        subject_area="mathematics",
        academic_level="primary",
        duration_minutes=50,
        document_id=doc_b.id,
        sections=[{"section_key": "objectives", "content_markdown": "![img](uploads/images/x.webp)"}],
        description="A lesson plan with PII: 0812345678 and test@example.com",
    )
    db.add(lp)

    # DocumentAsset for doc_a
    asset = DocumentAsset(
        document_id=doc_a.id,
        source_type="exam",
        asset_type="image",
        file_path="uploads/images/asset1.webp",
        mime_type="image/webp",
        file_hash="asset_hash_1",
        file_size=5000,
        width=800,
        height=600,
        position=0,
    )
    db.add(asset)
    await db.commit()

    return {
        "user_id": str(user.id),
        "project_id": str(project.id),
        "doc_a_id": str(doc_a.id),
        "doc_b_id": str(doc_b.id),
        "doc_c_id": str(doc_c.id),
        "doc_d_id": str(doc_d.id),
    }


# ── Anonymization ──────────────────────────────────────────────────────

def test_anonymize_redacts_citizen_id():
    text = "รหัสบัตร 1234567890123 ของนักเรียน"
    out = _anonymize_text(text)
    assert "1234567890123" not in out
    assert "[REDACTED-ID]" in out


def test_anonymize_redacts_phone():
    text = "โทร 0812345678 ติดต่อได้"
    out = _anonymize_text(text)
    assert "0812345678" not in out
    assert "[REDACTED-PHONE]" in out


def test_anonymize_redacts_email():
    text = "ส่งอีเมล test@example.com"
    out = _anonymize_text(text)
    assert "test@example.com" not in out
    assert "[REDACTED-EMAIL]" in out


def test_anonymize_node_recurses():
    node = {
        "sections": [
            {"content": "call 0801234567", "nested": {"email": "a@b.com"}},
        ]
    }
    out = _anonymize_node(node)
    assert "0801234567" not in str(out)
    assert "a@b.com" not in str(out)


# ── Export endpoint (integration via direct call) ──────────────────────

@pytest.mark.asyncio
async def test_export_dedup_by_file_hash(export_session: AsyncSession, seeded_docs: dict):
    """Duplicate uploads (same file_hash) produce 1 record with duplicate_count."""
    from app.api.v1.kru._training_dataset import export_training_dataset

    # Patch get_current_active_user dependency by calling the function directly
    # with a fake user object
    class FakeUser:
        def __init__(self, uid):
            self.id = uid
            self.is_superuser = True
    fake_user = FakeUser(seeded_docs["user_id"])

    result = await export_training_dataset(
        format="jsonl",
        limit=100,
        offset=0,
        source_type=None,
        db=export_session,
        current_user=fake_user,
    )
    # 3 consented docs, but hash_aaa appears twice → 2 unique records
    assert result["count"] == 2
    # The duplicate (hash_aaa) should have duplicate_count=2
    hash_aaa_record = next(r for r in result["records"] if r["file_hash"] == "hash_aaa")
    assert hash_aaa_record["duplicate_count"] == 2
    # The non-duplicate (hash_bbb) should have duplicate_count=1
    hash_bbb_record = next(r for r in result["records"] if r["file_hash"] == "hash_bbb")
    assert hash_bbb_record["duplicate_count"] == 1
    # Non-consented doc (hash_ddd) must NOT appear
    assert not any(r["file_hash"] == "hash_ddd" for r in result["records"])


@pytest.mark.asyncio
async def test_export_anonymizes_pii(export_session: AsyncSession, seeded_docs: dict):
    """Export must redact PII from content and structure."""
    from app.api.v1.kru._training_dataset import export_training_dataset

    class FakeUser:
        def __init__(self, uid):
            self.id = uid
            self.is_superuser = True
    fake_user = FakeUser(seeded_docs["user_id"])

    result = await export_training_dataset(
        format="jsonl", limit=100, offset=0, source_type=None,
        db=export_session, current_user=fake_user,
    )
    # Find the lesson_plan record (doc_b) — its description had phone + email
    lp_record = next(r for r in result["records"] if r["source_type"] == "lesson_plan")
    assert "0812345678" not in lp_record["content"]
    assert "test@example.com" not in lp_record["content"]
    assert "[REDACTED-PHONE]" in lp_record["content"]
    assert "[REDACTED-EMAIL]" in lp_record["content"]


@pytest.mark.asyncio
async def test_export_includes_image_assets(export_session: AsyncSession, seeded_docs: dict):
    """Export must include image asset references for documents that have them."""
    from app.api.v1.kru._training_dataset import export_training_dataset

    class FakeUser:
        def __init__(self, uid):
            self.id = uid
            self.is_superuser = True
    fake_user = FakeUser(seeded_docs["user_id"])

    result = await export_training_dataset(
        format="jsonl", limit=100, offset=0, source_type=None,
        db=export_session, current_user=fake_user,
    )
    exam_record = next(r for r in result["records"] if r["source_type"] == "exam")
    assert len(exam_record["image_assets"]) == 1
    assert exam_record["image_assets"][0]["path"] == "uploads/images/asset1.webp"
    assert exam_record["image_assets"][0]["deduplicated"] is False


@pytest.mark.asyncio
async def test_export_filter_by_source_type(export_session: AsyncSession, seeded_docs: dict):
    """source_type filter should narrow results."""
    from app.api.v1.kru._training_dataset import export_training_dataset

    class FakeUser:
        def __init__(self, uid):
            self.id = uid
            self.is_superuser = True
    fake_user = FakeUser(seeded_docs["user_id"])

    result = await export_training_dataset(
        format="jsonl", limit=100, offset=0, source_type="lesson_plan",
        db=export_session, current_user=fake_user,
    )
    assert result["count"] == 1
    assert result["records"][0]["source_type"] == "lesson_plan"
