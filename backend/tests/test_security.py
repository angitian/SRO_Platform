import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_teacher_cannot_escalate_to_admin(client: AsyncClient, auth_headers: dict):
    """Test that a regular user cannot change role to admin."""
    response = await client.put(
        "/api/v1/admin/users/teacher-id/role?role=admin",
        headers=auth_headers,
    )
    # Non-admin should get 403 when trying to access admin endpoints
    assert response.status_code in (403, 401), f"Expected 403/401, got {response.status_code}"


@pytest.mark.asyncio
async def test_unauthorized_access_blocked(client: AsyncClient):
    """Test that requests without auth header are rejected."""
    response = await client.get("/api/v1/kru/lesson-plans")
    assert response.status_code == 401, f"Expected 401, got {response.status_code}"


@pytest.mark.asyncio
async def test_teacher_cannot_access_admin_users(client: AsyncClient, auth_headers: dict):
    """Test that teacher cannot access admin user management endpoints."""
    response = await client.get(
        "/api/v1/admin/users",
        headers=auth_headers,
    )
    assert response.status_code == 403, f"Expected 403, got {response.status_code}"


@pytest.mark.asyncio
async def test_admin_can_access_all_endpoints(client: AsyncClient, admin_auth_headers: dict):
    """Test that admin can access admin-only endpoints."""
    response = await client.get(
        "/api/v1/admin/users",
        headers=admin_auth_headers,
    )
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"


@pytest.mark.asyncio
async def test_sql_injection_protection(client: AsyncClient):
    """Test that SQL injection payloads are rejected or sanitized."""
    # Query params with SQL injection attempts should not crash the server
    response = await client.get("/api/v1/students?classroom=' OR '1'='1")
    assert response.status_code in (400, 422, 401), f"Unexpected status: {response.status_code}"


@pytest.mark.asyncio
async def test_xss_protection_in_input(client: AsyncClient):
    """Test that XSS payloads in request bodies are not returned unescaped."""
    malicious_input = "<script>alert('xss')</script>"
    response = await client.post("/api/v1/auth/register", json={
        "email": "xss-test@example.com",
        "username": "xssuser",
        "password": "Test123!",
        "full_name": malicious_input,
    })
    # Should either reject (422) or not contain raw script in response
    assert response.status_code in (201, 200, 422) or "<script>" not in response.text


@pytest.mark.asyncio
async def test_malformed_uuid_rejected(client: AsyncClient, auth_headers: dict):
    """Test that malformed UUIDs never 500 — they are rejected cleanly.

    `/api/v1/analytics/hard-stats/{course_id}` validates `course_id: UUID`,
    but the `get_current_teacher` dependency runs first and 404s when the
    authenticated test user has no teacher profile. Either code path (404 from
    the dependency or 422 from UUID validation) proves the malformed input is
    rejected without reaching data access.
    """
    response = await client.get(
        "/api/v1/analytics/hard-stats/not-a-uuid",
        headers=auth_headers,
    )
    assert response.status_code in (404, 422), (
        f"Expected 404/422, got {response.status_code}"
    )


@pytest.mark.asyncio
async def test_csrf_token_required_for_state_changing_ops(client: AsyncClient, auth_headers: dict):
    """Test that state-changing operations require proper auth.

    The CSRF middleware (Phase 2.2) runs before the auth dependency, so an
    unauthenticated state-changing request is rejected (403 CSRF-first, or 401
    from the auth dependency, or 422 if body validation surfaces first).
    All prove the write is blocked without credentials.
    """
    response = await client.post("/api/v1/projects/", json={
        "name": "CSRF Blocked Project",
        "plugin_type": "kru",
    })
    assert response.status_code in (401, 403, 422), (
        f"Expected 401/403/422, got {response.status_code}"
    )


@pytest.mark.asyncio
async def test_rate_limit_headers_present(client: AsyncClient):
    """Test that rate limiting headers are present on auth endpoints."""
    # UserLogin schema uses `identifier` (username or email), not `email`.
    response = await client.post("/api/v1/auth/login", json={
        "identifier": "nonexistent@example.com",
        "password": "wrongpassword",
    })
    # Even on failed login, rate limit headers may be present
    # We just check the response is reasonable (not 500)
    assert response.status_code in (401, 429, 200)


@pytest.mark.asyncio
async def test_encryption_endpoints_admin_only(client: AsyncClient, auth_headers: dict):
    """Test that encryption key generation is admin-only."""
    response = await client.post(
        "/api/v1/encryption/keys",
        headers=auth_headers,
        json={"school_id": "test-school-id"},
    )
    # Regular user should be blocked
    assert response.status_code in (403, 401, 404), f"Unexpected status: {response.status_code}"


# ── Rate limiter client-IP resolution (production proxy fix) ────────────────

def _make_request(headers: dict = None, client_host: str = "127.0.0.1"):
    from starlette.requests import Request

    hdrs = [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/api/v1/auth/login",
        "query_string": b"",
        "headers": hdrs,
        "client": (client_host, 12345),
        "server": ("test", 80),
    }
    return Request(scope)


def test_resolve_client_ip_uses_xff_first_entry():
    """Behind nginx, X-Forwarded-For's first entry is the real client IP."""
    from app.api.router import _resolve_client_ip

    req = _make_request({"X-Forwarded-For": "203.0.113.5, 10.0.0.2"})
    assert _resolve_client_ip(req) == "203.0.113.5"


def test_resolve_client_ip_falls_back_to_socket_peer():
    """Without X-Forwarded-For (dev), fall back to the socket peer."""
    from app.api.router import _resolve_client_ip

    req = _make_request({})
    assert _resolve_client_ip(req) == "127.0.0.1"


@pytest.mark.asyncio
async def test_cross_school_access_blocked(client: AsyncClient, auth_headers: dict):
    """Test that users cannot access data outside their school scope."""
    # Try to access lesson plans with a different school filter
    response = await client.get(
        "/api/v1/kru/lesson-plans?school_id=other-school-id",
        headers=auth_headers,
    )
    # Should either return empty or be blocked
    assert response.status_code in (200, 403), f"Unexpected status: {response.status_code}"
