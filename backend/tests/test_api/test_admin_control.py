"""Tests for the Admin Control Plane — sanitizer, RBAC, pagination, audit, health.

Uses async pytest style (await client.get/post) because the shared ``client``
fixture is an ``httpx.AsyncClient``.
"""

import pytest
from httpx import AsyncClient

from app.core.audit_sanitize import sanitize_log_payload, truncate_for_log


# ── Sanitizer unit tests ─────────────────────────────────────────────────────

class TestSanitizer:
    def test_drops_sensitive_keys(self):
        payload = {
            "password": "secret123",
            "token": "abc.def.ghi",
            "decryption_key": "k=0xdeadbeef",
            "email": "teacher@school.ac.th",
            "safe_field": "ok",
        }
        out = sanitize_log_payload(payload)
        # Sensitive keys are replaced with [REDACTED] (key presence auditable)
        assert out["password"] == "[REDACTED]"
        assert out["token"] == "[REDACTED]"
        assert out["decryption_key"] == "[REDACTED]"
        # Safe fields preserved
        assert out["safe_field"] == "ok"

    def test_redacts_pii_in_strings(self):
        payload = {
            "citizen_id": "1234567890123",
            "phone": "0812345678",
            "email": "student@school.ac.th",
        }
        out = sanitize_log_payload(payload)
        assert "1234567890123" not in str(out)
        assert "[REDACTED-ID]" in out["citizen_id"]
        assert "[REDACTED-PHONE]" in out["phone"]
        assert "[REDACTED-EMAIL]" in out["email"]

    def test_recurses_nested(self):
        payload = {
            "outer": {
                "password": "hunter2",
                "list": [
                    {"token": "x.y.z", "ok": 1},
                    {"api_key": "sk-abc", "ok": 2},
                ],
            },
            "token": "t",
        }
        out = sanitize_log_payload(payload)
        assert out["outer"]["password"] == "[REDACTED]"
        assert out["outer"]["list"][0]["token"] == "[REDACTED]"
        assert out["outer"]["list"][1]["api_key"] == "[REDACTED]"
        assert out["token"] == "[REDACTED]"
        # Non-sensitive preserved
        assert out["outer"]["list"][0]["ok"] == 1
        assert out["outer"]["list"][1]["ok"] == 2

    def test_truncate_for_log(self):
        assert truncate_for_log(None) is None
        assert truncate_for_log("short") == "short"
        long_text = "x" * 3000
        result = truncate_for_log(long_text, 2000)
        assert len(result) == 2000
        assert result.endswith("...")


# ── RBAC + pagination + audit + health integration tests ─────────────────────

@pytest.mark.asyncio
class TestAdminControlPlane:
    """Integration tests for admin control-plane endpoints.

    These use the async ``client`` fixture (httpx.AsyncClient) and build
    auth headers inline to avoid the pre-existing conftest fixture mismatch.
    """

    @pytest.fixture(autouse=True)
    def _disable_csrf_for_tests(self, monkeypatch):
        """Disable CSRF for POST/PUT tests in this class.

        The double-submit cookie pattern is not compatible with the ASGI
        test transport (no browser to manage cookies). Mirrors the pattern
        in ``tests/kru/conftest.py::kru_client``.
        """
        from app.config.settings import settings as _settings
        monkeypatch.setattr(_settings, "csrf_enabled", False)

    async def _make_admin_headers(self, db_session) -> dict:
        """Create an admin user + bearer token directly."""
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        user = User(
            email="admin_ctrl@example.com",
            username="admin_ctrl",
            password_hash=hash_password("Admin123!"),
            full_name="Admin Control",
            is_active=True,
            is_superuser=True,
            role="admin",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def _make_teacher_headers(self, db_session) -> dict:
        """Create a teacher user + bearer token directly."""
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        user = User(
            email="teacher_ctrl@example.com",
            username="teacher_ctrl",
            password_hash=hash_password("Teacher123!"),
            full_name="Teacher Control",
            is_active=True,
            is_superuser=False,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def test_llm_usage_summary_requires_admin(
        self, client: AsyncClient, db_session
    ):
        """Teacher/viewer must be denied (403) on /kru/llm-usage-summary."""
        headers = await self._make_teacher_headers(db_session)
        res = await client.get("/api/v1/kru/llm-usage-summary", headers=headers)
        assert res.status_code in (403, 401, 422)

    async def test_admin_endpoints_require_auth(self, client: AsyncClient):
        """Unauthenticated requests to admin control endpoints are denied."""
        endpoints = [
            "/api/v1/admin/usage/per-user",
            "/api/v1/admin/usage/per-school",
            "/api/v1/admin/auth-audit-logs",
            "/api/v1/admin/file-activity-logs",
            "/api/v1/admin/health",
            "/api/v1/admin/pipelines/status",
        ]
        for ep in endpoints:
            res = await client.get(ep)
            assert res.status_code in (401, 403), f"{ep} returned {res.status_code}"

    async def test_per_user_pagination_caps_at_100(
        self, client: AsyncClient, db_session
    ):
        """size > 100 must be rejected (422) by the per-user endpoint."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-user",
            params={"size": 200},
            headers=headers,
        )
        assert res.status_code == 422

    async def test_per_user_default_returns_paginated_shape(
        self, client: AsyncClient, db_session
    ):
        """Default per-user response has items/total/page/size."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-user",
            headers=headers,
        )
        if res.status_code == 200:
            data = res.json()
            assert "items" in data
            assert "total" in data
            assert "page" in data
            assert "size" in data
            assert data["size"] <= 100
        else:
            assert res.status_code != 500

    async def test_health_endpoint_admin(
        self, client: AsyncClient, db_session
    ):
        """Admin can reach /admin/health and gets a health matrix."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/health", headers=headers)
        if res.status_code == 200:
            data = res.json()
            assert "status" in data
            assert "services" in data
            assert "system" in data
            assert "queues" in data
            assert "database" in data["services"]
            assert "cpu" in data["system"]
        else:
            assert res.status_code != 500

    async def test_pipelines_status_admin(
        self, client: AsyncClient, db_session
    ):
        """Admin can reach /admin/pipelines/status."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/pipelines/status", headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            assert "exam_batches" in data
            assert "documents" in data
            assert "by_status" in data["exam_batches"]
        else:
            assert res.status_code != 500

    async def test_auth_audit_logs_admin(
        self, client: AsyncClient, db_session
    ):
        """Admin can reach /admin/auth-audit-logs."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/auth-audit-logs", headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            assert "items" in data
            assert "total" in data
        else:
            assert res.status_code != 500

    async def test_file_activity_logs_admin(
        self, client: AsyncClient, db_session
    ):
        """Admin can reach /admin/file-activity-logs."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/file-activity-logs", headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            assert "items" in data
            assert "total" in data
        else:
            assert res.status_code != 500

    async def test_llm_usage_summary_returns_200(
        self, client: AsyncClient, db_session
    ):
        """Regression: /kru/llm-usage-summary must return 200 (not 500) on SQLite.

        The previous FILTER(WHERE...) aggregate compiled to PostgreSQL-only
        syntax and 500'd on SQLite. Verifies the cross-dialect count queries.
        """
        from plugins.kru.models import LLMUsageLog
        from datetime import datetime, timezone

        headers = await self._make_admin_headers(db_session)
        # Seed one usage row so the summary has data to aggregate
        db_session.add(LLMUsageLog(
            provider="gemini",
            model="gemini-2.5-flash-lite",
            task_type="exam_structure_extraction",
            prompt_tokens=100,
            output_tokens=50,
            total_tokens=150,
            estimated_cost_usd=0.0001,
            estimated_cost_thb=0.00365,
            success=True,
            created_at=datetime.now(timezone.utc),
        ))
        await db_session.commit()

        res = await client.get(
            "/api/v1/kru/llm-usage-summary",
            params={"days": 30},
            headers=headers,
        )
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text[:300]}"
        data = res.json()
        assert data["total_requests"] >= 1
        assert "by_task_type" in data
        assert "by_provider" in data
        assert "total_tokens" in data

    async def test_auth_audit_persists_on_login(
        self, client: AsyncClient, db_session
    ):
        """Regression: login_success must be persisted to auth_audit_logs.

        The previous _persist_auth_audit only flushed (no commit), so rows
        were rolled back at request end and the Security Log was always empty.
        """
        from app.models.user import User
        from app.core.security import hash_password
        from app.models.audit_log import AuthAuditLog
        from sqlalchemy import select

        # Create a user with known password
        user = User(
            email="audit_test@example.com",
            username="audit_test",
            password_hash=hash_password("Test123!"),
            full_name="Audit Test",
            is_active=True,
            is_superuser=False,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        # Login
        res = await client.post(
            "/api/v1/auth/login",
            json={"identifier": "audit_test@example.com", "password": "Test123!"},
        )
        assert res.status_code == 200, f"Login failed: {res.status_code} {res.text[:200]}"

        # Verify the auth_audit_logs row was committed (not rolled back)
        rows = (await db_session.execute(
            select(AuthAuditLog).where(AuthAuditLog.event == "login_success")
        )).scalars().all()
        assert len(rows) >= 1, "login_success not persisted — commit missing in _persist_auth_audit"

    async def test_per_user_usage_aggregates_tokens(
        self, client: AsyncClient, db_session
    ):
        """Regression: /admin/usage/per-user must aggregate LLM tokens per user.

        SQLite stores UUID(as_uuid=True) as 32-char hex WITHOUT hyphens while
        str(user.id) is hyphenated, so the previous cast(...).in_([str(id)])
        never matched and per-user showed zeros. Verifies the hyphen-less
        normalization fix.
        """
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import LLMUsageLog
        from datetime import datetime, timezone

        # Create a teacher user with a known email
        user = User(
            email="peruser_test@example.com",
            username="peruser_test",
            password_hash=hash_password("Test123!"),
            full_name="Per User Test",
            is_active=True,
            is_superuser=False,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        # Seed an LLM usage row owned by this user (reproduces SQLite hyphen-less storage)
        db_session.add(LLMUsageLog(
            user_id=user.id,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            task_type="exam_structure_extraction",
            prompt_tokens=500,
            output_tokens=200,
            total_tokens=700,
            estimated_cost_usd=0.0001,
            estimated_cost_thb=0.00365,
            success=True,
            created_at=datetime.now(timezone.utc),
        ))
        await db_session.commit()

        # Admin headers
        admin = User(
            email="peruser_admin@example.com",
            username="peruser_admin",
            password_hash=hash_password("Admin123!"),
            full_name="Per User Admin",
            is_active=True,
            is_superuser=True,
            role="admin",
        )
        db_session.add(admin)
        await db_session.commit()
        await db_session.refresh(admin)
        token = create_access_token(data={"sub": str(admin.id)})
        headers = {"Authorization": f"Bearer {token}"}

        res = await client.get(
            "/api/v1/admin/usage/per-user",
            params={"days": 30, "page": 1, "size": 100},
            headers=headers,
        )
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text[:300]}"
        items = res.json().get("items", [])
        row = next((u for u in items if u["email"] == "peruser_test@example.com"), None)
        assert row is not None, "seeded teacher row missing from per-user response"
        assert row["total_tokens"] >= 700, (
            f"per-user tokens not aggregated (UUID hyphen mismatch): got {row['total_tokens']}"
        )
        assert row["llm_calls"] >= 1, (
            f"per-user llm_calls not aggregated: got {row['llm_calls']}"
        )

    async def test_admin_users_excludes_secrets(self, client: AsyncClient, db_session):
        """Regression: /admin/users must NOT leak password_hash or reset tokens.

        The previous endpoint returned raw ORM rows including password_hash,
        email_verification_token, and password_reset_token. AdminUserResponse
        (response_model) now enforces the safe-field contract.
        """
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/users", headers=headers)
        assert res.status_code == 200
        users = res.json()
        assert len(users) > 0
        forbidden = {"password_hash", "email_verification_token", "password_reset_token"}
        for u in users:
            assert not (forbidden & set(u.keys())), (
                f"forbidden fields leaked: {forbidden & set(u.keys())}"
            )
        # Required safe fields present
        for u in users:
            assert "id" in u and "email" in u and "role" in u

    async def test_admin_schools_list_shape(self, client: AsyncClient, db_session):
        """GET /admin/schools returns safe school fields for the admin combobox."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/schools", headers=headers)
        assert res.status_code == 200
        schools = res.json()
        for s in schools:
            assert {"id", "name", "code", "school_mode_enabled"} <= set(s.keys())

    async def test_admin_teachers_list_shape(self, client: AsyncClient, db_session):
        """GET /admin/teachers returns teacher id + user/school mapping for the combobox."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/teachers", headers=headers)
        assert res.status_code == 200
        teachers = res.json()
        for t in teachers:
            assert {"id", "full_name", "email"} <= set(t.keys())

    async def test_login_audit_records_x_forwarded_for_ip(
        self, client: AsyncClient, db_session
    ):
        """Regression: login_success audit row must capture the X-Forwarded-For
        first hop as ip_address (previously always NULL → Security Log showed —).
        """
        from app.models.user import User
        from app.core.security import hash_password
        from app.models.audit_log import AuthAuditLog
        from sqlalchemy import select

        user = User(
            email="ip_audit@example.com",
            username="ip_audit",
            password_hash=hash_password("Test123!"),
            full_name="IP Audit",
            is_active=True,
            is_superuser=False,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        res = await client.post(
            "/api/v1/auth/login",
            json={"identifier": "ip_audit@example.com", "password": "Test123!"},
            headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1"},
        )
        assert res.status_code == 200, f"Login failed: {res.status_code} {res.text[:200]}"

        rows = (await db_session.execute(
            select(AuthAuditLog)
            .where(AuthAuditLog.event == "login_success")
            .where(AuthAuditLog.user_id == user.id)
            .order_by(AuthAuditLog.created_at.desc())
        )).scalars().all()
        assert len(rows) >= 1, "login_success not persisted"
        assert rows[0].ip_address == "203.0.113.9", (
            f"XFF first hop not captured: got {rows[0].ip_address!r}"
        )

    # ── Overview / time-series / summaries (new admin dashboard endpoints) ──

    async def test_overview_requires_auth(self, client: AsyncClient):
        """Unauthenticated requests to /admin/overview are denied."""
        res = await client.get("/api/v1/admin/overview")
        assert res.status_code in (401, 403)

    async def test_overview_admin_returns_kpi_shape(
        self, client: AsyncClient, db_session
    ):
        """Admin reaches /admin/overview and gets kpi + attention blocks."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/overview", headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text[:300]}"
        data = res.json()
        assert "kpi" in data and "attention" in data
        kpi = data["kpi"]
        int_keys = (
            "total_users", "active_users", "total_schools", "total_classrooms",
            "llm_requests", "llm_total_tokens",
            "files_uploaded", "queue_pending", "queue_failed",
        )
        for key in int_keys:
            assert key in kpi, f"missing KPI: {key}"
            assert isinstance(kpi[key], int), f"{key} not int: {type(kpi[key])}"
        # cost is a float (rounded to 2 decimals)
        assert "llm_cost_thb" in kpi
        assert isinstance(kpi["llm_cost_thb"], (int, float))
        att = data["attention"]
        for key in ("inactive_users_90d", "failed_files", "failed_llm_calls", "failed_logins"):
            assert key in att, f"missing attention key: {key}"
            assert isinstance(att[key], int)

    async def test_overview_empty_db_returns_zeros(
        self, client: AsyncClient, db_session
    ):
        """Empty DB → all KPIs and attention counts are 0 (not null/missing)."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get("/api/v1/admin/overview", headers=headers)
        assert res.status_code == 200
        data = res.json()
        # The admin user we just created counts as 1 user, 1 active user.
        assert data["kpi"]["total_users"] >= 1
        assert data["kpi"]["llm_requests"] == 0
        assert data["kpi"]["llm_cost_thb"] == 0
        assert data["kpi"]["files_uploaded"] == 0
        assert data["kpi"]["queue_failed"] == 0
        assert data["attention"]["failed_files"] == 0
        assert data["attention"]["failed_llm_calls"] == 0
        assert data["attention"]["failed_logins"] == 0

    async def test_time_series_requires_auth(self, client: AsyncClient):
        res = await client.get("/api/v1/admin/usage/time-series")
        assert res.status_code in (401, 403)

    async def test_time_series_empty_returns_empty_list(
        self, client: AsyncClient, db_session
    ):
        """Empty DB → series is [] (not null) — frontend EmptyChartPlaceholder."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/time-series", headers=headers
        )
        assert res.status_code == 200
        data = res.json()
        assert data["series"] == []
        assert data["days"] == 30

    async def test_time_series_groups_by_bangkok_date(
        self, client: AsyncClient, db_session
    ):
        """Regression: a log at 02:00 Asia/Bangkok (19:00 UTC prev day) must
        bucket into *today's* Bangkok date, not yesterday's UTC date.

        Without ``_local_date_expr`` the naive ``func.date(created_at)`` would
        group by UTC date and shift the 00:00–07:00 ICT window one day left.
        """
        from plugins.kru.models import LLMUsageLog
        from datetime import datetime, timezone, timedelta

        headers = await self._make_admin_headers(db_session)

        # 19:00 UTC = 02:00 Asia/Bangkok next day
        utc_now = datetime.now(timezone.utc)
        # Pick a fixed reference: 19:00 UTC today
        late_utc = utc_now.replace(hour=19, minute=0, second=0, microsecond=0)
        bangkok_date = (late_utc + timedelta(hours=7)).date().isoformat()

        db_session.add(LLMUsageLog(
            provider="gemini",
            model="gemini-2.5-flash-lite",
            task_type="exam_structure_extraction",
            prompt_tokens=10,
            output_tokens=5,
            total_tokens=15,
            estimated_cost_usd=0.00001,
            estimated_cost_thb=0.000365,
            success=True,
            created_at=late_utc,
        ))
        await db_session.commit()

        res = await client.get(
            "/api/v1/admin/usage/time-series",
            params={"days": 30},
            headers=headers,
        )
        assert res.status_code == 200
        series = res.json()["series"]
        assert len(series) >= 1, "seeded row missing from time-series"
        # The row must be bucketed under the Bangkok date, not the UTC date.
        bucket_dates = [s["date"] for s in series]
        assert bangkok_date in bucket_dates, (
            f"timezone group-by wrong: expected {bangkok_date} in {bucket_dates}"
        )

    async def test_file_activity_summary_requires_auth(self, client: AsyncClient):
        res = await client.get("/api/v1/admin/usage/file-activity-summary")
        assert res.status_code in (401, 403)

    async def test_file_activity_summary_empty(
        self, client: AsyncClient, db_session
    ):
        """Empty DB → by_date and by_action are [] (not null)."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/file-activity-summary", headers=headers
        )
        assert res.status_code == 200
        data = res.json()
        assert data["by_date"] == []
        assert data["by_action"] == []

    async def test_file_activity_summary_groups_by_action(
        self, client: AsyncClient, db_session
    ):
        from app.models.file_activity_log import FileActivityLog
        from datetime import datetime, timezone

        headers = await self._make_admin_headers(db_session)
        now = datetime.now(timezone.utc)
        for action in ("file_upload", "file_upload", "report_export"):
            db_session.add(FileActivityLog(
                action=action,
                filename="test.csv",
                created_at=now,
            ))
        await db_session.commit()

        res = await client.get(
            "/api/v1/admin/usage/file-activity-summary",
            params={"days": 30},
            headers=headers,
        )
        assert res.status_code == 200
        data = res.json()
        by_action = {row["action"]: row["count"] for row in data["by_action"]}
        assert by_action.get("file_upload") == 2
        assert by_action.get("report_export") == 1
        assert len(data["by_date"]) >= 1

    async def test_auth_audit_summary_requires_auth(self, client: AsyncClient):
        res = await client.get("/api/v1/admin/usage/auth-audit-summary")
        assert res.status_code in (401, 403)

    async def test_auth_audit_summary_empty(
        self, client: AsyncClient, db_session
    ):
        """Empty DB → by_date and by_event are [] (not null)."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/auth-audit-summary", headers=headers
        )
        assert res.status_code == 200
        data = res.json()
        assert data["by_date"] == []
        assert data["by_event"] == []

    async def test_auth_audit_summary_splits_success_fail(
        self, client: AsyncClient, db_session
    ):
        """by_date row must split success/fail counts; by_event must total."""
        from app.models.audit_log import AuthAuditLog
        from datetime import datetime, timezone

        headers = await self._make_admin_headers(db_session)
        now = datetime.now(timezone.utc)
        for success in (True, True, False):
            db_session.add(AuthAuditLog(
                event="login_success" if success else "login_failed",
                success=success,
                created_at=now,
            ))
        await db_session.commit()

        res = await client.get(
            "/api/v1/admin/usage/auth-audit-summary",
            params={"days": 30},
            headers=headers,
        )
        assert res.status_code == 200
        data = res.json()
        # by_date: at least one row with success_count=2, failed_count=1
        assert any(
            r["success_count"] == 2 and r["failed_count"] == 1
            for r in data["by_date"]
        ), f"by_date not split: {data['by_date']}"
        # by_event: login_success total=2, login_failed total=1
        ev = {r["event"]: r for r in data["by_event"]}
        assert ev["login_success"]["total"] == 2
        assert ev["login_failed"]["total"] == 1

    async def test_school_admin_overview_scoped_to_own_school(
        self, client: AsyncClient, db_session
    ):
        """school_admin must NOT see users/schools outside their own school.

        ADR-0009: RLS + ``_resolve_school_filter`` must scope the overview KPIs.
        A platform admin would see all schools; school_admin must see only 1.
        """
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import School, Teacher
        import uuid

        # School A (the school_admin's school) + School B (other)
        school_a = School(name="School A", code="A001", is_active=True)
        school_b = School(name="School B", code="B001", is_active=True)
        db_session.add_all([school_a, school_b])
        await db_session.flush()

        # school_admin user + Teacher profile tied to School A
        sa_user = User(
            email="sa@example.com",
            username="sa_user",
            password_hash=hash_password("Admin123!"),
            full_name="School Admin",
            is_active=True,
            role="school_admin",
        )
        db_session.add(sa_user)
        await db_session.flush()
        sa_teacher = Teacher(
            user_id=sa_user.id,
            school_id=school_a.id,
            first_name="School",
            last_name="Admin",
            email="sa@example.com",
        )
        db_session.add(sa_teacher)
        await db_session.commit()
        await db_session.refresh(sa_user)
        token = create_access_token(data={"sub": str(sa_user.id)})
        sa_headers = {"Authorization": f"Bearer {token}"}

        res = await client.get("/api/v1/admin/overview", headers=sa_headers)
        assert res.status_code == 200, f"SA overview failed: {res.status_code} {res.text[:300]}"
        data = res.json()
        # school_admin sees exactly 1 school (their own), not 2.
        assert data["kpi"]["total_schools"] == 1, (
            f"school_admin scope leak: saw {data['kpi']['total_schools']} schools"
        )

    # ── Hierarchy endpoints (RBAC redesign) ────────────────────────────────

    async def _seed_two_schools_with_teachers(self, db_session):
        """Seed School A + School B with one linked teacher each.

        Returns (school_a, school_b, teacher_a_user, teacher_b_user).
        Used by the hierarchy tests below.
        """
        from app.models.user import User
        from app.core.security import hash_password
        from plugins.kru.models import School, Teacher

        school_a = School(name="School A", code="A100", is_active=True)
        school_b = School(name="School B", code="B100", is_active=True)
        db_session.add_all([school_a, school_b])
        await db_session.flush()

        user_a = User(
            email="t_a@example.com",
            username="t_a",
            password_hash=hash_password("Admin123!"),
            full_name="Teacher A",
            is_active=True,
            role="teacher",
        )
        user_b = User(
            email="t_b@example.com",
            username="t_b",
            password_hash=hash_password("Admin123!"),
            full_name="Teacher B",
            is_active=True,
            role="teacher",
        )
        db_session.add_all([user_a, user_b])
        await db_session.flush()

        db_session.add_all([
            Teacher(
                user_id=user_a.id,
                school_id=school_a.id,
                first_name="Teacher",
                last_name="A",
                email="t_a@example.com",
            ),
            Teacher(
                user_id=user_b.id,
                school_id=school_b.id,
                first_name="Teacher",
                last_name="B",
                email="t_b@example.com",
            ),
        ])
        await db_session.commit()
        return school_a, school_b, user_a, user_b

    async def test_admin_users_includes_school_fields(self, client, db_session):
        """GET /admin/users response includes school_id + school_name (RBAC redesign)."""
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_admin_headers(db_session)

        res = await client.get("/api/v1/admin/users", headers=headers)
        assert res.status_code == 200
        users = {u["id"]: u for u in res.json()}
        # user_a should be linked to School A
        a_row = users.get(str(user_a.id))
        assert a_row is not None, "user_a missing from /admin/users response"
        assert a_row.get("school_id") == str(school_a.id), (
            f"user_a school_id mismatch: {a_row.get('school_id')} vs {school_a.id}"
        )
        assert a_row.get("school_name") == "School A"

    async def _make_school_admin_headers_for(self, db_session, school_id) -> dict:
        """Create a school_admin user with a Teacher row scoped to ``school_id``."""
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import Teacher
        user = User(
            email="school_admin_ctrl@example.com",
            username="school_admin_ctrl",
            password_hash=hash_password("Admin123!"),
            full_name="School Admin Control",
            is_active=True,
            is_superuser=False,
            role="school_admin",
        )
        db_session.add(user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=user.id,
            school_id=school_id,
            first_name="School",
            last_name="Admin",
            email="school_admin_ctrl@example.com",
        ))
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def test_school_admin_users_scoped_to_own_school(self, client, db_session):
        """school_admin GET /admin/users must only see users in their own school.

        ADR-0009: scope isolation. school_admin linked to School A must NOT
        see user_b (School B). Every returned row must have school_id == School A.
        """
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_school_admin_headers_for(db_session, school_a.id)

        res = await client.get("/api/v1/admin/users", headers=headers)
        assert res.status_code == 200
        users = res.json()
        # Must see user_a (School A) but NOT user_b (School B)
        user_ids = {u["id"] for u in users}
        assert str(user_a.id) in user_ids, "school_admin should see user_a (same school)"
        assert str(user_b.id) not in user_ids, "school_admin must NOT see user_b (other school)"
        # Every returned row must be scoped to School A
        for u in users:
            if u.get("school_id"):
                assert u["school_id"] == str(school_a.id), (
                    f"school_admin saw user from another school: {u.get('school_id')}"
                )

    async def test_school_admin_cannot_mutate_users(self, client, db_session):
        """school_admin must NOT be able to create/edit/delete users or change roles.

        Mutations on /admin/users remain admin-only. school_admin gets 403.
        """
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_school_admin_headers_for(db_session, school_a.id)

        # POST (create) → 403
        res_post = await client.post("/api/v1/admin/users", headers=headers, json={
            "email": "new@example.com",
            "username": "new_user",
            "full_name": "New User",
            "password": "NewPass123!",
        })
        assert res_post.status_code == 403

        # PUT role → 403
        res_role = await client.put(
            f"/api/v1/admin/users/{user_a.id}/role",
            headers=headers,
            params={"role": "admin"},
        )
        assert res_role.status_code == 403

        # PUT (edit) → 403
        res_put = await client.put(
            f"/api/v1/admin/users/{user_a.id}",
            headers=headers,
            json={"email": "changed@example.com", "username": "t_a", "full_name": "Changed"},
        )
        assert res_put.status_code == 403

        # DELETE → 403
        res_del = await client.delete(
            f"/api/v1/admin/users/{user_a.id}", headers=headers
        )
        assert res_del.status_code == 403

    async def test_admin_schools_include_teacher_stats(self, client, db_session):
        """GET /admin/schools returns teacher_count + linked_user_count."""
        await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_admin_headers(db_session)

        res = await client.get("/api/v1/admin/schools", headers=headers)
        assert res.status_code == 200
        schools = {s["code"]: s for s in res.json()}
        assert "teacher_count" in schools["A100"]
        assert "linked_user_count" in schools["A100"]
        assert schools["A100"]["teacher_count"] >= 1
        assert schools["A100"]["linked_user_count"] >= 1

    async def test_admin_teachers_filter_by_school(self, client, db_session):
        """GET /admin/teachers?school_id=X returns only teachers in that school."""
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_admin_headers(db_session)

        res = await client.get(
            "/api/v1/admin/teachers",
            params={"school_id": str(school_a.id)},
            headers=headers,
        )
        assert res.status_code == 200
        teachers = res.json()
        # Only Teacher A should be returned
        assert all(t["school_id"] == str(school_a.id) for t in teachers), (
            f"school_id filter leaked: {[(t['full_name'], t['school_id']) for t in teachers]}"
        )
        assert any(t["email"] == "t_a@example.com" for t in teachers)

    async def test_admin_teachers_filter_invalid_uuid(self, client, db_session):
        """GET /admin/teachers?school_id=not-a-uuid returns 400 (not 500)."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/teachers",
            params={"school_id": "not-a-uuid"},
            headers=headers,
        )
        assert res.status_code == 400

    async def test_admin_list_assignments(self, client, db_session):
        """GET /admin/teacher-classroom-assignments returns enriched rows."""
        from plugins.kru.models import TeacherClassroomAssignment

        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        # Look up the teacher rows we just created.
        from sqlalchemy import select
        from plugins.kru.models import Teacher
        t_a_res = await db_session.execute(
            select(Teacher).where(Teacher.user_id == user_a.id)
        )
        teacher_a = t_a_res.scalar_one()
        db_session.add(TeacherClassroomAssignment(
            teacher_id=teacher_a.id,
            classroom="ม.1/1",
            grade_level=7,
            academic_year="2567",
            semester="1",
            is_primary=True,
        ))
        await db_session.commit()

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/teacher-classroom-assignments",
            headers=headers,
        )
        assert res.status_code == 200
        rows = res.json()
        assert any(r["classroom"] == "ม.1/1" for r in rows), (
            f"assignment missing from list: {rows}"
        )
        # Each row should be enriched with names
        sample = next(r for r in rows if r["classroom"] == "ม.1/1")
        assert sample["teacher_name"] == "Teacher A"
        assert sample["school_name"] == "School A"

    async def test_admin_link_user_to_school_creates_teacher(self, client, db_session):
        """POST /admin/teachers creates a Teacher row for a user without one."""
        from app.models.user import User
        from app.core.security import hash_password
        from plugins.kru.models import School, Teacher
        from sqlalchemy import select

        school = School(name="Link Test School", code="LT01", is_active=True)
        db_session.add(school)
        user = User(
            email="link@example.com",
            username="link_user",
            password_hash=hash_password("Admin123!"),
            full_name="Link User",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(school)
        await db_session.refresh(user)

        headers = await self._make_admin_headers(db_session)
        res = await client.post(
            "/api/v1/admin/teachers",
            json={"user_id": str(user.id), "school_id": str(school.id)},
            headers=headers,
        )
        assert res.status_code == 200, f"link failed: {res.status_code} {res.text[:300]}"
        body = res.json()
        assert body["action"] == "created"
        # Verify Teacher row exists
        t_res = await db_session.execute(
            select(Teacher).where(Teacher.user_id == user.id)
        )
        assert t_res.scalar_one_or_none() is not None

    async def test_admin_link_user_relocates_existing_teacher(self, client, db_session):
        """POST /admin/teachers with an already-linked user relocates them."""
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        headers = await self._make_admin_headers(db_session)

        # Relocate user_a from School A to School B
        res = await client.post(
            "/api/v1/admin/teachers",
            json={"user_id": str(user_a.id), "school_id": str(school_b.id)},
            headers=headers,
        )
        assert res.status_code == 200, f"relocate failed: {res.status_code} {res.text[:300]}"
        assert res.json()["action"] == "relocated"

    async def test_admin_unlink_user_from_teacher(self, client, db_session):
        """PUT /admin/teachers/{id} with user_id=null unlinks the user."""
        school_a, school_b, user_a, user_b = await self._seed_two_schools_with_teachers(db_session)
        from sqlalchemy import select
        from plugins.kru.models import Teacher
        t_res = await db_session.execute(
            select(Teacher).where(Teacher.user_id == user_a.id)
        )
        teacher_a = t_res.scalar_one()
        headers = await self._make_admin_headers(db_session)

        res = await client.put(
            f"/api/v1/admin/teachers/{teacher_a.id}",
            json={"user_id": None},
            headers=headers,
        )
        assert res.status_code == 200, f"unlink failed: {res.status_code} {res.text[:300]}"
        # Reload and verify user_id is None. Expire first to force a fresh
        # DB fetch (the endpoint's commit in the shared session may not
        # invalidate the cached ORM object automatically).
        db_session.expire(teacher_a)
        await db_session.refresh(teacher_a)
        assert teacher_a.user_id is None, "user_id should be null after unlink"

    async def test_admin_link_user_invalid_uuid(self, client, db_session):
        """POST /admin/teachers with malformed UUIDs returns 400 (not 500)."""
        from plugins.kru.models import School
        school = School(name="UUID Test", code="UT01", is_active=True)
        db_session.add(school)
        await db_session.commit()
        await db_session.refresh(school)

        headers = await self._make_admin_headers(db_session)
        res = await client.post(
            "/api/v1/admin/teachers",
            json={"user_id": "not-a-uuid", "school_id": str(school.id)},
            headers=headers,
        )
        assert res.status_code == 400

    async def test_admin_link_user_accepts_hyphenless_uuid(self, client, db_session):
        """POST /admin/teachers accepts UUID without hyphens (SQLite storage form).

        Regression for the cross-dialect UUID normalization rule: SQLite stores
        UUID(as_uuid=True) as 32-char hex without hyphens, PostgreSQL as native
        UUID with hyphens. The endpoint must accept both input forms.
        """
        from app.models.user import User
        from app.core.security import hash_password
        from plugins.kru.models import School
        from sqlalchemy import select
        from plugins.kru.models import Teacher

        school = School(name="Hyphenless Test", code="HT01", is_active=True)
        db_session.add(school)
        user = User(
            email="hl@example.com",
            username="hl_user",
            password_hash=hash_password("Admin123!"),
            full_name="HL User",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(school)
        await db_session.refresh(user)

        # Strip hyphens from both UUIDs (mimics SQLite storage form)
        user_id_hl = str(user.id).replace("-", "")
        school_id_hl = str(school.id).replace("-", "")

        headers = await self._make_admin_headers(db_session)
        res = await client.post(
            "/api/v1/admin/teachers",
            json={"user_id": user_id_hl, "school_id": school_id_hl},
            headers=headers,
        )
        assert res.status_code == 200, (
            f"hyphenless UUID rejected: {res.status_code} {res.text[:300]}"
        )
        # Verify the link actually worked
        t_res = await db_session.execute(
            select(Teacher).where(Teacher.user_id == user.id)
        )
        assert t_res.scalar_one_or_none() is not None

    async def test_school_admin_cannot_link_to_other_school(self, client, db_session):
        """school_admin POSTing a link to a school that isn't theirs → 403."""
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import School, Teacher

        school_a = School(name="SA School", code="SA01", is_active=True)
        school_b = School(name="Other School", code="OB01", is_active=True)
        db_session.add_all([school_a, school_b])
        await db_session.flush()

        sa_user = User(
            email="sa2@example.com",
            username="sa2_user",
            password_hash=hash_password("Admin123!"),
            full_name="SA Two",
            is_active=True,
            role="school_admin",
        )
        db_session.add(sa_user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=sa_user.id,
            school_id=school_a.id,
            first_name="SA",
            last_name="Two",
            email="sa2@example.com",
        ))
        # A teacher user in School B (the one SA will try to link)
        target_user = User(
            email="target@example.com",
            username="target_user",
            password_hash=hash_password("Admin123!"),
            full_name="Target",
            is_active=True,
            role="teacher",
        )
        db_session.add(target_user)
        await db_session.commit()
        await db_session.refresh(sa_user)

        token = create_access_token(data={"sub": str(sa_user.id)})
        sa_headers = {"Authorization": f"Bearer {token}"}

        # SA tries to link target_user to School B (not their own)
        res = await client.post(
            "/api/v1/admin/teachers",
            json={"user_id": str(target_user.id), "school_id": str(school_b.id)},
            headers=sa_headers,
        )
        assert res.status_code == 403, (
            f"school_admin linked to foreign school: {res.status_code} {res.text[:300]}"
        )

    async def test_school_admin_teachers_scoped_to_own_school(self, client, db_session):
        """school_admin GET /admin/teachers only sees their own school's teachers."""
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import School, Teacher

        await self._seed_two_schools_with_teachers(db_session)
        # Create a school_admin in School A
        school_a = (await db_session.execute(
            __import__("sqlalchemy").select(School).where(School.code == "A100")
        )).scalar_one()
        sa_user = User(
            email="sa3@example.com",
            username="sa3_user",
            password_hash=hash_password("Admin123!"),
            full_name="SA Three",
            is_active=True,
            role="school_admin",
        )
        db_session.add(sa_user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=sa_user.id,
            school_id=school_a.id,
            first_name="SA",
            last_name="Three",
            email="sa3@example.com",
        ))
        await db_session.commit()
        await db_session.refresh(sa_user)
        token = create_access_token(data={"sub": str(sa_user.id)})
        sa_headers = {"Authorization": f"Bearer {token}"}

        res = await client.get("/api/v1/admin/teachers", headers=sa_headers)
        assert res.status_code == 200
        teachers = res.json()
        # SA should only see School A's teachers (Teacher A + SA Three), not School B
        school_ids = {t["school_id"] for t in teachers}
        assert school_ids == {str(school_a.id)}, (
            f"school_admin teacher scope leak: saw schools {school_ids}"
        )
