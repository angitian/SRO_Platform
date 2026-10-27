# -*- coding: utf-8 -*-
"""Admin school-directory API — GET /admin/school-directory/{search,filters,schools/{code}}.

Read-only lookup over powerbi/master_edu.db (mounted :ro). Admin-only —
the directory feeds the เพิ่มโรงเรียน autofill; it must never be public.
DB-dependent cases skip when master_edu.db is absent.
"""
import os

import pytest
from httpx import AsyncClient

from plugins.kru import school_directory as sd

REQUIRES_DB = pytest.mark.skipif(
    not os.path.exists(sd.DB_PATH), reason="powerbi/master_edu.db not present"
)


# ── Auth / scope guards ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_directory_search_forbidden_for_non_admin(
    client: AsyncClient, auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/search?q=test", headers=auth_headers
    )
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_directory_filters_forbidden_for_non_admin(
    client: AsyncClient, auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/filters", headers=auth_headers
    )
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_directory_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/v1/admin/school-directory/search")
    assert resp.status_code in (401, 403)


# ── Missing DB → 503 (catalog not mounted) ────────────────────────────────────

@pytest.mark.asyncio
async def test_directory_search_503_when_db_missing(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    monkeypatch.setattr(sd, "DB_PATH", "/nonexistent/master_edu.db")
    resp = await client.get(
        "/api/v1/admin/school-directory/search?q=test",
        headers=admin_auth_headers,
    )
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_directory_filters_503_when_db_missing(
    client: AsyncClient, admin_auth_headers: dict, monkeypatch
):
    monkeypatch.setattr(sd, "DB_PATH", "/nonexistent/master_edu.db")
    resp = await client.get(
        "/api/v1/admin/school-directory/filters", headers=admin_auth_headers
    )
    assert resp.status_code == 503


# ── Happy path (needs real master_edu.db) ─────────────────────────────────────

@REQUIRES_DB
@pytest.mark.asyncio
async def test_directory_search_by_name(
    client: AsyncClient, admin_auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/search",
        params={"q": "ราชวินิต", "limit": 5},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] >= 1
    item = body["items"][0]
    assert "school_code" in item and "school_name" in item
    assert "ราชวินิต" in item["school_name"]


@REQUIRES_DB
@pytest.mark.asyncio
async def test_directory_search_with_geo_filters(
    client: AsyncClient, admin_auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/search",
        params={
            "province": "กรุงเทพมหานคร",
            "district": "เขตราชเทวี",
            "agency": "สพฐ.",
        },
        headers=admin_auth_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] >= 1
    for i in body["items"]:
        assert i["province_name"] == "กรุงเทพมหานคร"
        assert i["district_name"] == "เขตราชเทวี"
        assert i["agency_name"] == "สพฐ."


@REQUIRES_DB
@pytest.mark.asyncio
async def test_directory_exact_code_lookup(
    client: AsyncClient, admin_auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/schools/1010720001",
        headers=admin_auth_headers,
    )
    assert resp.status_code == 200, resp.text
    s = resp.json()
    assert s["school_code"] == "1010720001"
    assert s["school_name"] == "พญาไท"
    assert s["agency_name"] == "สพฐ."


@REQUIRES_DB
@pytest.mark.asyncio
async def test_directory_exact_code_not_found(
    client: AsyncClient, admin_auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/schools/9999999999",
        headers=admin_auth_headers,
    )
    assert resp.status_code == 404


@REQUIRES_DB
@pytest.mark.asyncio
async def test_directory_filters_shape(
    client: AsyncClient, admin_auth_headers: dict
):
    resp = await client.get(
        "/api/v1/admin/school-directory/filters", headers=admin_auth_headers
    )
    assert resp.status_code == 200, resp.text
    f = resp.json()
    assert len(f["provinces"]) == 77
    assert "สพฐ." in f["agencies"]

    resp = await client.get(
        "/api/v1/admin/school-directory/filters",
        params={"province": "กรุงเทพมหานคร"},
        headers=admin_auth_headers,
    )
    assert "เขตราชเทวี" in resp.json()["districts"]
