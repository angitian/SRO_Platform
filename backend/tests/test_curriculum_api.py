"""
Curriculum API Integration Tests
"""
import pytest
import csv
import io
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from plugins.kru.models import School, CurriculumStandard


@pytest.fixture
async def test_school_for_curriculum(db_session: AsyncSession):
    """Create a test school for curriculum tests"""
    school = School(
        name="Curriculum Test School",
        code="CUR001",
        school_mode_enabled=False,
        default_standards=["OBEC", "MOE"],
    )
    db_session.add(school)
    await db_session.flush()
    return school


@pytest.fixture
async def test_curriculum_standard(db_session: AsyncSession):
    """Create a test curriculum standard"""
    standard = CurriculumStandard(
        standard_code="M1.1",
        standard_name="จำนวนนับ",
        standard_body="OBEC",
        subject_area="mathematics",
        grade_level=1,
        description="นับจำนวน 1-100",
        learning_expectations=["นับจำนวนได้"],
        performance_indicators=["ตัวชี้วัด 1"],
    )
    db_session.add(standard)
    await db_session.flush()
    return standard


@pytest.mark.asyncio
async def test_get_import_status(
    client: AsyncClient,
    db_session: AsyncSession,
    test_curriculum_standard,
):
    """Test import status endpoint returns counts"""
    response = await client.get("/api/v1/curriculum/status")
    assert response.status_code == 200
    data = response.json()
    assert "OBEC" in data
    assert "MOE" in data
    assert "Common Core" in data
    # At least OBEC should have 1 from our fixture
    assert data["OBEC"]["count"] >= 1


@pytest.mark.asyncio
async def test_import_obec_csv(
    client: AsyncClient,
    admin_auth_headers: dict,
    db_session: AsyncSession,
):
    """Test OBEC CSV import endpoint (admin only)"""
    # Build CSV in memory
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=[
        "code", "name", "subject", "grade", "strand", "substrand",
        "description", "expectations", "indicators"
    ])
    writer.writeheader()
    writer.writerow({
        "code": "T1.1",
        "name": "การอ่าน",
        "subject": "ภาษาไทย",
        "grade": "1",
        "strand": "การอ่าน",
        "substrand": "อ่านออกเสียง",
        "description": "อ่านคำง่ายๆ ได้",
        "expectations": '["อ่านคำได้"]',  # JSON string for CSV
        "indicators": '["ตัวชี้วัด 1"]',
    })

    csv_bytes = csv_buffer.getvalue().encode("utf-8")

    response = await client.post(
        "/api/v1/curriculum/import/obec",
        headers=admin_auth_headers,
        files={"file": ("obec.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["inserted"] >= 1


@pytest.mark.asyncio
async def test_import_moe_json(
    client: AsyncClient,
    admin_auth_headers: dict,
    db_session: AsyncSession,
):
    """Test MOE JSON import endpoint (admin only)"""
    import json

    json_data = [
        {
            "code": "S2.1",
            "name": "พืช",
            "subject": "วิทยาศาสตร์",
            "grade": 2,
            "strand": "ชีววิทยา",
            "description": "รู้จักพืช",
            "expectations": ["ระบุส่วนประกอบของพืชได้"],
            "indicators": ["ตัวชี้วัด B"],
        }
    ]
    json_bytes = json.dumps(json_data).encode("utf-8")

    response = await client.post(
        "/api/v1/curriculum/import/moe",
        headers=admin_auth_headers,
        files={"file": ("moe.json", io.BytesIO(json_bytes), "application/json")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["inserted"] >= 1


@pytest.mark.asyncio
async def test_set_school_preferences(
    client: AsyncClient,
    admin_auth_headers: dict,
    test_school_for_curriculum,
):
    """Test school preferences endpoint"""
    response = await client.post(
        "/api/v1/curriculum/school-preferences",
        headers=admin_auth_headers,
        json={
            "school_id": str(test_school_for_curriculum.id),
            "standards": ["OBEC", "Common Core"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["standards"] == ["OBEC", "Common Core"]


@pytest.mark.asyncio
async def test_set_school_preferences_not_found(
    client: AsyncClient,
    admin_auth_headers: dict,
):
    """Test school preferences with non-existent school"""
    import uuid
    response = await client.post(
        "/api/v1/curriculum/school-preferences",
        headers=admin_auth_headers,
        json={
            "school_id": str(uuid.uuid4()),
            "standards": ["OBEC"],
        },
    )
    assert response.status_code == 404
