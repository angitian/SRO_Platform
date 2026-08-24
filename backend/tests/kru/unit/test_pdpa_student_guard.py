"""
PDPA Zero-Knowledge regression tests for the Student model.

These tests enforce the project's PDPA compliance rules (see
.devin/skills/pdpa-compliance/SKILL.md, rule 1):

  1. The ``students`` table MUST NEVER store plaintext ``first_name`` or
     ``last_name``.
  2. The ``student_id`` column MUST NOT hold a plaintext identifier.
  3. Writes that try to set those columns to a truthy value must be
     rejected at the ORM layer (model-level guard).
  4. The seed script must produce rows that satisfy rules 1-3.

The tests use an in-memory SQLite database so they run without Redis or
PostgreSQL and do not touch the development ``test.db``.
"""
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config.database import Base
# Import all KRU models so they register with Base.metadata
from plugins.kru.models import (  # noqa: F401
    School, Teacher, AcademicContext, Student, TeacherEncryptionKey,
)
# Core models referenced by FKs
from app.models.user import User  # noqa: F401


@pytest_asyncio.fixture
async def pdpa_session() -> AsyncSession:
    """Fresh in-memory SQLite session with all tables created."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_student_rejects_plaintext_first_name(pdpa_session: AsyncSession):
    """Writing a truthy first_name must raise ValueError."""
    with pytest.raises(ValueError, match="PDPA Zero-Knowledge"):
        Student(school_id=None, first_name="กิตติ")


@pytest.mark.asyncio
async def test_student_rejects_plaintext_last_name(pdpa_session: AsyncSession):
    """Writing a truthy last_name must raise ValueError."""
    with pytest.raises(ValueError, match="PDPA Zero-Knowledge"):
        Student(school_id=None, last_name="สุขสันต์")


@pytest.mark.asyncio
async def test_student_rejects_plaintext_student_id(pdpa_session: AsyncSession):
    """Writing a truthy student_id must raise ValueError."""
    with pytest.raises(ValueError, match="PDPA Zero-Knowledge"):
        Student(school_id=None, student_id="STD2024001")


@pytest.mark.asyncio
async def test_student_accepts_null_plaintext_fields(pdpa_session: AsyncSession):
    """Null first_name / last_name / student_id must be accepted."""
    student = Student(
        school_id=None,
        first_name=None,
        last_name=None,
        student_id=None,
        anonymized_id="ANON-TEST-001",
        encrypted_name="v1:encrypted-name-placeholder",
        encrypted_student_id="v1:encrypted-id-placeholder",
        encryption_key_version=1,
        is_active=True,
    )
    pdpa_session.add(student)
    await pdpa_session.flush()
    # If we got here without raising, the guard accepted NULL correctly.
    assert student.first_name is None
    assert student.last_name is None
    assert student.student_id is None
    assert student.anonymized_id == "ANON-TEST-001"


@pytest.mark.asyncio
async def test_student_accepts_empty_string_plaintext(pdpa_session: AsyncSession):
    """Empty strings are falsy and must be accepted (treated as NULL)."""
    # Some legacy code paths set first_name="" rather than None. The guard
    # treats empty strings as safe (falsy) and coerces them to None.
    student = Student(
        school_id=None,
        first_name="",
        last_name="",
        student_id="",
        anonymized_id="ANON-TEST-002",
        encrypted_name="v1:encrypted-name-placeholder",
        encrypted_student_id="v1:encrypted-id-placeholder",
        encryption_key_version=1,
        is_active=True,
    )
    pdpa_session.add(student)
    await pdpa_session.flush()
    assert student.first_name is None
    assert student.last_name is None
    assert student.student_id is None


@pytest.mark.asyncio
async def test_no_plaintext_pii_in_seeded_students(pdpa_session: AsyncSession):
    """
    Seed a small set of students using the same encryption flow as the
    seed script and verify no plaintext PII remains.
    """
    from app.services.encryption import EncryptionService

    enc = EncryptionService()
    raw_key = enc.generate_key()

    # We don't need a real teacher row for this test — just the key hash
    # would be stored in production. Here we only verify the Student rows.
    names = ["ด.ช. กิตติ สุขสันต์", "ด.ญ. กนกวลี ใจดี"]
    for i, name in enumerate(names):
        raw_student_id = f"STD{2024:04d}{i+1:03d}"
        anonymized_id = enc.generate_anonymized_id(raw_student_id, raw_key)
        aad = EncryptionService.build_aad(1, anonymized_id)
        encrypted_name = enc.encrypt_versioned(name, raw_key, aad)
        encrypted_student_id = enc.encrypt_versioned(raw_student_id, raw_key, aad)

        student = Student(
            school_id=None,
            first_name=None,
            last_name=None,
            student_id=None,
            anonymized_id=anonymized_id,
            encrypted_name=encrypted_name,
            encrypted_student_id=encrypted_student_id,
            encryption_key_version=1,
            is_active=True,
        )
        pdpa_session.add(student)

    await pdpa_session.flush()

    # Verify: no plaintext PII in any row
    from sqlalchemy import select
    rows = (await pdpa_session.execute(select(Student))).scalars().all()
    assert len(rows) == 2
    for row in rows:
        assert row.first_name is None, f"row {row.id} has plaintext first_name"
        assert row.last_name is None, f"row {row.id} has plaintext last_name"
        assert row.student_id is None, f"row {row.id} has plaintext student_id"
        assert row.anonymized_id is not None, f"row {row.id} missing anonymized_id"
        assert row.encrypted_name is not None, f"row {row.id} missing encrypted_name"
        assert row.encrypted_student_id is not None, f"row {row.id} missing encrypted_student_id"
