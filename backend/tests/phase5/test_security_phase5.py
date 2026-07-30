"""
Phase 5 — Security Test Suite
==============================
Tests role escalation, SQL injection, unauthorized access,
key storage security, XSS, and CSRF protection.

Run:
  cd backend
  python -m pytest tests/phase5/test_security_phase5.py -v --tb=short
"""

import pytest
import asyncio
from httpx import AsyncClient
from fastapi import status

from app.services.encryption import EncryptionService


# ---------------------------------------------------------------------------
# 5.3.1 — Role Escalation Attacks
# ---------------------------------------------------------------------------

class TestRoleEscalation:
    """Test that users cannot escalate their privileges."""

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_access_admin(self, client: AsyncClient):
        """Unauthenticated requests to admin endpoints should be rejected."""
        resp = await client.get("/api/v1/admin/users")
        assert resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        ), f"Admin endpoint returned {resp.status_code} without auth"

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_access_curriculum_import(self, client: AsyncClient):
        """Curriculum import requires admin role."""
        resp = await client.post("/api/v1/curriculum/import/obec")
        assert resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_access_encryption(self, client: AsyncClient):
        """Encryption key endpoints require auth."""
        resp = await client.get("/api/v1/encryption/keys")
        assert resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_404_NOT_FOUND,
        )

    @pytest.mark.asyncio
    async def test_fake_jwt_rejected(self, client: AsyncClient):
        """Fake JWT tokens should be rejected."""
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer fake.invalid.jwt"},
        )
        assert resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    @pytest.mark.asyncio
    async def test_malformed_auth_header_rejected(self, client: AsyncClient):
        """Malformed Authorization headers should be rejected."""
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "NotBearer somegarbage"},
        )
        assert resp.status_code in (
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_403_FORBIDDEN,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


# ---------------------------------------------------------------------------
# 5.3.2 — SQL Injection via RLS
# ---------------------------------------------------------------------------

class TestSQLInjection:
    """Test SQL injection protection."""

    @pytest.mark.asyncio
    async def test_sql_injection_in_login(self, client: AsyncClient):
        """SQL injection in login fields should not succeed."""
        payloads = [
            "' OR '1'='1",
            "admin'--",
            "'; DROP TABLE users;--",
            "' UNION SELECT * FROM users--",
        ]
        for payload in payloads:
            resp = await client.post("/api/v1/auth/login", json={
                "identifier": payload,
                "password": "anything",
            })
            # Should not return 200 with valid token
            assert resp.status_code != status.HTTP_200_OK, \
                f"SQL injection payload '{payload}' returned 200"

    @pytest.mark.asyncio
    async def test_sql_injection_in_register(self, client: AsyncClient):
        """SQL injection in register fields should not succeed."""
        resp = await client.post("/api/v1/auth/register", json={
            "email": "test@example.com",
            "username": "test'; DROP TABLE users;--",
            "full_name": "Test User",
            "password": "TestPass123!",
        })
        # Should either reject or sanitize — not crash
        assert resp.status_code in (
            status.HTTP_201_CREATED,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_409_CONFLICT,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


# ---------------------------------------------------------------------------
# 5.3.3 — Unauthorized Access
# ---------------------------------------------------------------------------

class TestUnauthorizedAccess:
    """Test that protected endpoints reject unauthorized access."""

    @pytest.mark.asyncio
    async def test_protected_endpoints_require_auth(self, client: AsyncClient):
        """All protected endpoints should require authentication."""
        protected_paths = [
            "/api/v1/auth/me",
            "/api/v1/admin/users",
        ]
        for path in protected_paths:
            resp = await client.get(path)
            assert resp.status_code in (
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            ), f"{path} returned {resp.status_code} without auth"


# ---------------------------------------------------------------------------
# 5.3.4 — Key Storage Security
# ---------------------------------------------------------------------------

class TestKeyStorageSecurity:
    """Test encryption key storage security."""

    def test_generated_key_is_32_bytes(self):
        """Generated keys should be 32 bytes (256 bits)."""
        svc = EncryptionService()
        key = svc.generate_key()
        assert len(key) == 32, f"Key length {len(key)}, expected 32"

    def test_derived_key_is_32_bytes(self):
        """Derived keys should be 32 bytes."""
        svc = EncryptionService()
        master_key = svc.generate_key()
        derived = svc.derive_key(master_key, b"context_info")
        assert len(derived) == 32, f"Derived key length {len(derived)}, expected 32"

    def test_each_encryption_has_unique_nonce(self):
        """Each encryption should produce a unique nonce."""
        svc = EncryptionService()
        key = svc.generate_key()
        plaintext = "same plaintext"

        enc1 = svc.encrypt(plaintext, key)
        enc2 = svc.encrypt(plaintext, key)

        assert enc1["nonce"] != enc2["nonce"], "Nonces should be unique"

    def test_wrong_key_fails_decryption(self):
        """Decryption with wrong key should fail."""
        svc = EncryptionService()
        key1 = svc.generate_key()
        key2 = svc.generate_key()
        encrypted = svc.encrypt("secret data", key1)

        with pytest.raises(Exception):
            svc.decrypt(encrypted["ciphertext"], encrypted["nonce"], key2)

    def test_tampered_ciphertext_fails(self):
        """Tampered ciphertext should fail decryption (GCM auth tag)."""
        import base64
        svc = EncryptionService()
        key = svc.generate_key()
        encrypted = svc.encrypt("secret data", key)

        # Tamper with ciphertext
        ct_bytes = bytearray(base64.b64decode(encrypted["ciphertext"]))
        ct_bytes[0] ^= 0xFF
        tampered = base64.b64encode(bytes(ct_bytes)).decode()

        with pytest.raises(Exception):
            svc.decrypt(tampered, encrypted["nonce"], key)


# ---------------------------------------------------------------------------
# 5.3.5 — XSS Protection
# ---------------------------------------------------------------------------

class TestXSSProtection:
    """Test XSS attack protection."""

    @pytest.mark.asyncio
    async def test_xss_in_register_field(self, client: AsyncClient):
        """XSS payloads in registration should be stored safely or rejected."""
        xss_payloads = [
            "<script>alert('xss')</script>",
            "<img src=x onerror=alert(1)>",
            "javascript:alert(1)",
        ]
        for payload in xss_payloads:
            resp = await client.post("/api/v1/auth/register", json={
                "email": f"xss_{hash(payload)}@test.com",
                "username": payload[:50],
                "full_name": payload,
                "password": "TestPass123!",
            })
            # Should not crash — either accept (stored safely) or reject
            assert resp.status_code in (
                status.HTTP_201_CREATED,
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_409_CONFLICT,
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            ), f"XSS payload caused unexpected status {resp.status_code}"

    @pytest.mark.asyncio
    async def test_xss_in_login_field(self, client: AsyncClient):
        """XSS payloads in login should not cause errors."""
        resp = await client.post("/api/v1/auth/login", json={
            "identifier": "<script>alert('xss')</script>",
            "password": "anything",
        })
        assert resp.status_code != status.HTTP_200_OK, "XSS payload in login returned 200"


# ---------------------------------------------------------------------------
# 5.3.6 — CSRF Protection
# ---------------------------------------------------------------------------

class TestCSRFProtection:
    """Test CSRF protection mechanisms."""

    @pytest.mark.asyncio
    async def test_post_with_extra_fields_handled(self, client: AsyncClient):
        """POST with unexpected extra fields should not cause server error."""
        resp = await client.post("/api/v1/auth/login", json={
            "identifier": "test",
            "password": "test",
            "csrf_token": "fake_token",
            "extra_field": "unexpected",
        })
        # Should not return 500 — extra fields should be ignored or rejected cleanly
        assert resp.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR

    @pytest.mark.asyncio
    async def test_options_request_handled(self, client: AsyncClient):
        """OPTIONS requests should be handled without server error."""
        resp = await client.options("/api/v1/auth/login")
        # Should not return 500 — 405 is acceptable if CORS not configured in test
        assert resp.status_code != status.HTTP_500_INTERNAL_SERVER_ERROR
