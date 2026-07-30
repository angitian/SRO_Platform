"""
Encryption API Integration Tests
"""
import pytest
import base64
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from plugins.kru.models import School, Teacher, TeacherEncryptionKey, SchoolEncryptionKey


@pytest.fixture
async def test_school_for_encryption(db_session: AsyncSession):
    """Create a test school for encryption tests"""
    school = School(
        name="Encryption Test School",
        code="ENC001",
        school_mode_enabled=False,
    )
    db_session.add(school)
    await db_session.flush()
    return school


@pytest.fixture
async def test_teacher_for_encryption(
    db_session: AsyncSession, test_school_for_encryption, test_user
):
    """Create a test teacher linked to user and school"""
    import uuid
    u_id = uuid.UUID(str(test_user["id"])) if isinstance(test_user, dict) else test_user.id
    u_email = test_user["email"] if isinstance(test_user, dict) else test_user.email
    teacher = Teacher(
        school_id=test_school_for_encryption.id,
        first_name="Encrypt",
        last_name="Teacher",
        email=u_email,
        employee_id="ENC-001",
        user_id=u_id,
    )
    db_session.add(teacher)
    await db_session.flush()
    return teacher


@pytest.fixture
async def test_admin_for_encryption(
    db_session: AsyncSession, test_school_for_encryption, test_admin_user
):
    """Create a test admin teacher linked to user and school"""
    import uuid
    u_id = uuid.UUID(str(test_admin_user["id"])) if isinstance(test_admin_user, dict) else test_admin_user.id
    u_email = test_admin_user["email"] if isinstance(test_admin_user, dict) else test_admin_user.email
    teacher = Teacher(
        school_id=test_school_for_encryption.id,
        first_name="Admin",
        last_name="Encrypt",
        email=u_email,
        employee_id="ENC-ADM",
        user_id=u_id,
    )
    db_session.add(teacher)
    await db_session.flush()
    return teacher


@pytest.mark.asyncio
async def test_generate_teacher_key(
    client: AsyncClient,
    auth_headers: dict,
    test_user,
    test_teacher_for_encryption,
    db_session: AsyncSession,
):
    """Test teacher key generation"""
    response = await client.post(
        "/api/v1/encryption/teacher-key/generate",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "key" in data
    assert "key_version" in data
    assert data["key_version"] == 1
    assert "warning" in data

    # Verify key was stored in DB
    result = await db_session.execute(
        select(TeacherEncryptionKey).where(
            TeacherEncryptionKey.teacher_id == test_teacher_for_encryption.id
        )
    )
    stored_key = result.scalar_one_or_none()
    assert stored_key is not None
    assert stored_key.is_active is True
    assert stored_key.key_version == 1


@pytest.mark.asyncio
async def test_verify_teacher_key(
    client: AsyncClient,
    auth_headers: dict,
    test_user,
    test_teacher_for_encryption,
    db_session: AsyncSession,
):
    """Test teacher key verification"""
    # First generate a key
    gen_response = await client.post(
        "/api/v1/encryption/teacher-key/generate",
        headers=auth_headers,
    )
    gen_data = gen_response.json()
    key_b64 = gen_data["key"]

    # Now verify it
    response = await client.post(
        "/api/v1/encryption/teacher-key/verify",
        json={"teacher_id": str(test_teacher_for_encryption.id), "key_b64": key_b64},
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["key_version"] == 1


@pytest.mark.asyncio
async def test_generate_school_key(
    client: AsyncClient,
    admin_auth_headers: dict,
    test_admin_user,
    test_admin_for_encryption,
    test_school_for_encryption,
    db_session: AsyncSession,
):
    """Test school key generation (admin/school_admin only)"""
    response = await client.post(
        f"/api/v1/encryption/school-key/generate?school_id={test_school_for_encryption.id}",
        headers=admin_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "key" in data
    assert "key_version" in data
    assert data["key_version"] == 1

    # Verify key was stored in DB
    result = await db_session.execute(
        select(SchoolEncryptionKey).where(
            SchoolEncryptionKey.school_id == test_school_for_encryption.id
        )
    )
    stored_key = result.scalar_one_or_none()
    assert stored_key is not None
    assert stored_key.is_active is True


@pytest.mark.asyncio
async def test_verify_school_key(
    client: AsyncClient,
    admin_auth_headers: dict,
    test_admin_user,
    test_admin_for_encryption,
    test_school_for_encryption,
    db_session: AsyncSession,
):
    """Test school key verification"""
    # First generate a school key
    gen_response = await client.post(
        f"/api/v1/encryption/school-key/generate?school_id={test_school_for_encryption.id}",
        headers=admin_auth_headers,
    )
    gen_data = gen_response.json()
    key_b64 = gen_data["key"]

    # Now verify it
    response = await client.post(
        "/api/v1/encryption/school-key/verify",
        json={
            "school_id": str(test_school_for_encryption.id),
            "key_b64": key_b64,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["key_version"] == 1


@pytest.mark.asyncio
async def test_migrate_to_school_mode(
    client: AsyncClient,
    admin_auth_headers: dict,
    test_admin_user,
    test_admin_for_encryption,
    test_school_for_encryption,
    db_session: AsyncSession,
):
    """Test migration to school mode"""
    # First generate a school key (required for migration)
    await client.post(
        f"/api/v1/encryption/school-key/generate?school_id={test_school_for_encryption.id}",
        headers=admin_auth_headers,
    )

    # Now migrate
    response = await client.post(
        "/api/v1/encryption/migrate-to-school-mode",
        json={"school_id": str(test_school_for_encryption.id)},
        headers=admin_auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "students_migrated" in data
    assert "message" in data
