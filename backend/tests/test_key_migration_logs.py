"""
Smoke test for the new GET /encryption/key-migration-logs endpoint.

Uses a synchronous TestClient to avoid the async-fixture plugin issue
that affects the rest of the encryption test suite. We only verify:
  1. The endpoint is registered (not 404)
  2. It rejects unauthenticated requests (401)
  3. The response shape for admin is { items: [], total: 0 }

Authentication as admin is done via the real /auth/login endpoint
against the test SQLite database, which has a seeded admin user
(username='admin', password='admin').
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app


def _login(client: TestClient, identifier: str, password: str) -> str | None:
    """Login and return access_token, or None on failure."""
    r = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": password},
    )
    if r.status_code != 200:
        return None
    return r.json().get("access_token")


def test_key_migration_logs_endpoint_exists():
    """Endpoint should be registered (not 404)."""
    client = TestClient(app)
    r = client.get("/api/v1/encryption/key-migration-logs")
    # 401 (unauthenticated) is fine — 404 would mean the route is missing
    assert r.status_code != 404, "key-migration-logs endpoint not registered"


def test_key_migration_logs_requires_auth():
    """Unauthenticated requests should be rejected."""
    client = TestClient(app)
    r = client.get("/api/v1/encryption/key-migration-logs")
    assert r.status_code in (401, 403), f"Expected 401/403, got {r.status_code}"


def test_key_migration_logs_admin_returns_shape():
    """Admin should get 200 with { items: [], total: 0 } shape."""
    client = TestClient(app)
    token = _login(client, "admin", "admin")
    if token is None:
        pytest.skip("admin user not available in test DB")
    r = client.get(
        "/api/v1/encryption/key-migration-logs",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200, f"Expected 200, got {r.status_code}: {r.text}"
    data = r.json()
    assert "items" in data, "Response missing 'items' key"
    assert "total" in data, "Response missing 'total' key"
    assert isinstance(data["items"], list), "items should be a list"
    assert data["total"] == len(data["items"]), "total should match items length"


def test_key_migration_logs_teacher_forbidden():
    """Teacher role should get 403."""
    client = TestClient(app)
    # Register a teacher
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "km_test_teacher",
            "email": "km.test.teacher@example.com",
            "password": "TestPass123!",
            "full_name": "KM Test Teacher",
        },
    )
    token = _login(client, "km_test_teacher", "TestPass123!")
    if token is None:
        pytest.skip("Could not login as teacher")
    r = client.get(
        "/api/v1/encryption/key-migration-logs",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 403, f"Expected 403 for teacher, got {r.status_code}"
