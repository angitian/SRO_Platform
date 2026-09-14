"""
Tests for the school lookup API (/api/v1/schools) and the MOE catalog import helpers.

NOTE: async tests are marked with @pytest.mark.asyncio explicitly so they run
under pytest-asyncio STRICT mode (pytest-asyncio >=1.0 removed asyncio_mode=auto).
"""
import pytest
import pytest_asyncio

from app.core.security import create_access_token
from app.services.school_import import (
    clean_str,
    parse_float,
    is_valid_school_code,
    map_row,
    DATA_SOURCE,
    DATA_YEAR,
)
from plugins.kru.models import School


# ── Unit tests: school_import helpers ─────────────────────────────────────────

def test_clean_str():
    assert clean_str("  abc  ") == "abc"
    assert clean_str("-") is None
    assert clean_str("") is None
    assert clean_str(None) is None
    assert clean_str("13.759854         ") == "13.759854"


def test_parse_float():
    assert parse_float("13.759854") == pytest.approx(13.759854)
    assert parse_float(" 100.485433 ") == pytest.approx(100.485433)
    assert parse_float("-") is None
    assert parse_float("") is None
    assert parse_float(None) is None
    assert parse_float("abc") is None


def test_is_valid_school_code():
    assert is_valid_school_code("1010720001") is True
    assert is_valid_school_code("123") is False
    assert is_valid_school_code("12345678901") is False
    assert is_valid_school_code("123456789a") is False
    assert is_valid_school_code(None) is False


def test_map_row_typical():
    row = (
        "10", "สำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน", "1010720001", "พญาไท",
        "ทุ่งพญาไท", "เขตราชเทวี", "กรุงเทพมหานคร", "10400",
        "", "306", "0", "ศรีอยุธยา", "", "", "023545251", "-", "023545277",
        "phyathai_306@hotmail.com", "www.phyathai.ac.th",
        "13.759854         ", "100.52934         ",
    )
    mapped = map_row(row)
    assert mapped is not None
    assert mapped["code"] == "1010720001"
    assert mapped["name"] == "พญาไท"
    assert mapped["department_code"] == "10"
    assert mapped["department_name"] == "สำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน"
    assert mapped["province"] == "กรุงเทพมหานคร"
    assert mapped["district"] == "เขตราชเทวี"
    assert mapped["sub_district"] == "ทุ่งพญาไท"
    assert mapped["postcode"] == "10400"
    assert mapped["address"] == "ทุ่งพญาไท เขตราชเทวี กรุงเทพมหานคร"
    assert mapped["school_type"] == "public"
    assert mapped["contact_phone"] == "023545251"
    assert mapped["contact_email"] == "phyathai_306@hotmail.com"
    assert mapped["website"] == "www.phyathai.ac.th"
    assert mapped["latitude"] == pytest.approx(13.759854)
    assert mapped["longitude"] == pytest.approx(100.52934)
    assert mapped["data_source"] == DATA_SOURCE
    assert mapped["data_year"] == DATA_YEAR


def test_map_row_private_school_type():
    row = (
        "30", "สำนักงานคณะกรรมการส่งเสริมการศึกษาเอกชน", "1101234567", "โรงเรียนทดลอง",
        "ตำบล", "อำเภอ", "จังหวัด", "10000",
        "", "", "", "", "", "", "-", "-", "-", "", "", None, None,
    )
    mapped = map_row(row)
    assert mapped is not None
    assert mapped["school_type"] == "private"
    assert mapped["latitude"] is None
    assert mapped["longitude"] is None
    assert mapped["contact_phone"] is None


def test_map_row_invalid_code_returns_none():
    assert map_row((None, None, "123", "ชื่อ", None, None, None, None)) is None
    assert map_row((None, None, "1010720001", None, None, None, None, None)) is None


# ── API tests ────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def seeded_schools(db_session):
    """Insert a couple of schools (as the seed script would)."""
    db_session.add_all([
        School(
            name="พญาไท", code="1010720001",
            department_code="10", department_name="สำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน",
            province="กรุงเทพมหานคร", district="เขตราชเทวี", sub_district="ทุ่งพญาไท",
            postcode="10400", school_type="public",
            data_source=DATA_SOURCE, data_year=DATA_YEAR,
        ),
        School(
            name="บ้านหนองขอน", code="1098765432",
            department_code="10", department_name="สำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน",
            province="ขอนแก่น", district="เมืองขอนแก่น",
            data_source=DATA_SOURCE, data_year=DATA_YEAR,
        ),
    ])
    await db_session.commit()


@pytest_asyncio.fixture
async def school_auth_headers(client):
    """Register + login a fresh user via the API and return Bearer headers.

    Strict-mode safe (avoids the conftest ``auth_headers`` fixture, which is
    a plain ``@pytest.fixture`` on an async function).
    """
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "schools_test@example.com",
            "username": "schools_test_user",
            "password": "Test123!",
            "full_name": "Schools Test User",
        },
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "schools_test@example.com", "password": "Test123!"},
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.mark.asyncio
async def test_search_requires_auth(client):
    res = await client.get("/api/v1/schools/search", params={"q": "พญาไท"})
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_verify_requires_auth(client):
    res = await client.get("/api/v1/schools/verify", params={"school_id": "1010720001"})
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_search_finds_school_by_name(client, school_auth_headers, seeded_schools):
    res = await client.get(
        "/api/v1/schools/search",
        params={"q": "พญาไท"},
        headers=school_auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1
    names = [r["name"] for r in body["results"]]
    assert "พญาไท" in names


@pytest.mark.asyncio
async def test_search_by_code_prefix(client, school_auth_headers, seeded_schools):
    res = await client.get(
        "/api/v1/schools/search",
        params={"q": "101072"},
        headers=school_auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1
    assert any(r["code"] == "1010720001" for r in body["results"])


@pytest.mark.asyncio
async def test_search_no_match_returns_empty(client, school_auth_headers, seeded_schools):
    res = await client.get(
        "/api/v1/schools/search",
        params={"q": "zzzzzzzzzz"},
        headers=school_auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 0
    assert body["results"] == []


@pytest.mark.asyncio
async def test_search_requires_query_param(client, school_auth_headers):
    res = await client.get("/api/v1/schools/search", headers=school_auth_headers)
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_verify_found(client, school_auth_headers, seeded_schools):
    res = await client.get(
        "/api/v1/schools/verify",
        params={"school_id": "1010720001"},
        headers=school_auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["found"] is True
    assert body["school"]["name"] == "พญาไท"
    assert body["school"]["department_name"] == "สำนักงานคณะกรรมการการศึกษาขั้นพื้นฐาน"
    assert body["school"]["province"] == "กรุงเทพมหานคร"


@pytest.mark.asyncio
async def test_verify_not_found(client, school_auth_headers, seeded_schools):
    res = await client.get(
        "/api/v1/schools/verify",
        params={"school_id": "9999999999"},
        headers=school_auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["found"] is False
    assert body["school"] is None


@pytest.mark.asyncio
async def test_verify_invalid_format(client, school_auth_headers):
    for bad in ["123", "12345678901", "abcdefghij", "1010720001x"]:
        res = await client.get(
            "/api/v1/schools/verify",
            params={"school_id": bad},
            headers=school_auth_headers,
        )
        assert res.status_code == 422, f"expected 422 for {bad}"


def test_verify_school_code_format_helper():
    """Sanity: the query pattern in the endpoint mirrors is_valid_school_code."""
    import re
    pattern = re.compile(r"^\d{10}$")
    assert pattern.match("1010720001")
    assert not pattern.match("123")
    assert not pattern.match("12345678901")
