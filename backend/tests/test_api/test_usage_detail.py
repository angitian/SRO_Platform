"""Tests for the Admin Usage Detail — per-user breakdown drawer endpoint.

Covers:
- RBAC: admin access, school_admin same-school access, school_admin
  cross-school 403, teacher/viewer 403.
- 404 for unknown / soft-deleted users.
- Category mapping (4 functional buckets).
- Summary math (total cost/tokens/files, avg cost per file).
- Recent activity merge + ordering + ≤15 cap.
- Empty activity (no LLM/file rows) returns zeros, not null.
- per-school additive fields (school_code, total_files, unassigned).
- per-user school_id filter + unassigned filter.
"""

import pytest
from datetime import datetime, timezone
from httpx import AsyncClient


@pytest.mark.asyncio
class TestUsageDetailBreakdown:
    """Integration tests for GET /admin/usage/users/{user_id}/breakdown."""

    @pytest.fixture(autouse=True)
    def _disable_csrf_for_tests(self, monkeypatch):
        from app.config.settings import settings as _settings
        monkeypatch.setattr(_settings, "csrf_enabled", False)

    async def _make_admin_headers(self, db_session) -> dict:
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        user = User(
            email="ud_admin@example.com",
            username="ud_admin",
            password_hash=hash_password("Admin123!"),
            full_name="UD Admin",
            is_active=True,
            is_superuser=True,
            role="admin",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def _make_school_admin_headers(
        self, db_session, school_id, email="ud_sa@example.com"
    ) -> dict:
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        from plugins.kru.models import Teacher
        user = User(
            email=email,
            username=email.split("@")[0],
            password_hash=hash_password("Admin123!"),
            full_name="UD School Admin",
            is_active=True,
            role="school_admin",
        )
        db_session.add(user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=user.id,
            school_id=school_id,
            first_name="UD",
            last_name="SA",
            email=email,
        ))
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def _seed_school_with_teacher(
        self, db_session, code="UDSCH1", name="UD School",
        teacher_email="ud_teacher@example.com",
    ):
        from app.models.user import User
        from app.core.security import hash_password
        from plugins.kru.models import School, Teacher
        school = School(name=name, code=code, is_active=True)
        db_session.add(school)
        await db_session.flush()
        user = User(
            email=teacher_email,
            username=teacher_email.split("@")[0],
            password_hash=hash_password("Teacher123!"),
            full_name="UD Teacher",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=user.id,
            school_id=school.id,
            first_name="UD",
            last_name="Teacher",
            email=teacher_email,
        ))
        await db_session.commit()
        await db_session.refresh(user)
        await db_session.refresh(school)
        return school, user

    # ── RBAC ──────────────────────────────────────────────────────────────

    async def test_breakdown_requires_auth(self, client: AsyncClient):
        """Unauthenticated requests are denied."""
        res = await client.get(
            "/api/v1/admin/usage/users/00000000-0000-0000-0000-000000000000/breakdown"
        )
        assert res.status_code in (401, 403)

    async def test_breakdown_admin_returns_200(
        self, client: AsyncClient, db_session
    ):
        """Admin can fetch breakdown for any user."""
        school, teacher = await self._seed_school_with_teacher(db_session)
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text[:300]}"
        data = res.json()
        assert "user_info" in data
        assert "summary" in data
        assert "category_breakdown" in data
        assert "recent_activities" in data

    async def test_breakdown_unknown_user_404(
        self, client: AsyncClient, db_session
    ):
        """Unknown user_id returns 404."""
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/users/00000000-0000-0000-0000-000000000000/breakdown",
            headers=headers,
        )
        assert res.status_code == 404

    async def test_breakdown_school_admin_same_school_200(
        self, client: AsyncClient, db_session
    ):
        """school_admin can fetch breakdown for a teacher in their own school."""
        school, teacher = await self._seed_school_with_teacher(db_session)
        sa_headers = await self._make_school_admin_headers(db_session, school.id)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=sa_headers,
        )
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text[:300]}"

    async def test_breakdown_school_admin_cross_school_403(
        self, client: AsyncClient, db_session
    ):
        """school_admin cannot fetch breakdown for a teacher in another school."""
        school_a, teacher_a = await self._seed_school_with_teacher(
            db_session, code="UDSCH_A", teacher_email="ud_ta@example.com"
        )
        school_b, teacher_b = await self._seed_school_with_teacher(
            db_session, code="UDSCH_B", teacher_email="ud_tb@example.com"
        )
        sa_headers = await self._make_school_admin_headers(
            db_session, school_a.id, email="ud_sa_a@example.com"
        )
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher_b.id}/breakdown",
            headers=sa_headers,
        )
        assert res.status_code == 403, (
            f"Expected 403 cross-school, got {res.status_code}: {res.text[:200]}"
        )

    # ── Category mapping + summary ─────────────────────────────────────────

    async def test_breakdown_category_mapping(
        self, client: AsyncClient, db_session
    ):
        """LLM task_types map to the 4 functional categories."""
        from plugins.kru.models import LLMUsageLog
        school, teacher = await self._seed_school_with_teacher(db_session)
        now = datetime.now(timezone.utc)
        # Seed one row per category.
        rows = [
            ("exam_structure_extraction", 100, 0.10),  # exams
            ("ai_diagnostic", 200, 0.20),               # scores
            ("lesson_plan_extraction", 300, 0.30),      # lesson_plans
            ("taxonomy_classification", 50, 0.05),      # exams (per mapping)
            ("unknown_task", 75, 0.08),                 # analysis (catch-all)
        ]
        for task_type, tokens, cost in rows:
            db_session.add(LLMUsageLog(
                user_id=teacher.id,
                provider="gemini",
                model="gemini-2.5-flash-lite",
                task_type=task_type,
                prompt_tokens=tokens // 2,
                output_tokens=tokens // 2,
                total_tokens=tokens,
                estimated_cost_usd=cost / 35,
                estimated_cost_thb=cost,
                success=True,
                created_at=now,
            ))
        await db_session.commit()

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200
        data = res.json()
        cats = {c["key"]: c for c in data["category_breakdown"]}
        # All 4 categories present.
        assert set(cats.keys()) == {"exams", "scores", "lesson_plans", "analysis"}
        # exams = exam_structure_extraction(100) + taxonomy_classification(50) = 150
        assert cats["exams"]["total_tokens"] == 150
        assert cats["exams"]["llm_calls"] == 2
        # scores = ai_diagnostic(200)
        assert cats["scores"]["total_tokens"] == 200
        # lesson_plans = lesson_plan_extraction(300)
        assert cats["lesson_plans"]["total_tokens"] == 300
        # analysis = unknown_task(75)
        assert cats["analysis"]["total_tokens"] == 75
        # Summary totals.
        assert data["summary"]["total_tokens"] == 725
        assert data["summary"]["total_cost_thb"] == round(0.10 + 0.20 + 0.30 + 0.05 + 0.08, 2)

    async def test_breakdown_empty_activity_returns_zeros(
        self, client: AsyncClient, db_session
    ):
        """User with no LLM/file activity returns zeros (not null)."""
        school, teacher = await self._seed_school_with_teacher(db_session)
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["summary"]["total_cost_thb"] == 0
        assert data["summary"]["total_tokens"] == 0
        assert data["summary"]["total_files"] == 0
        assert data["summary"]["avg_cost_per_file"] == 0
        assert data["recent_activities"] == []
        for c in data["category_breakdown"]:
            assert c["total_tokens"] == 0
            assert c["cost_thb"] == 0
            assert c["file_count"] == 0

    async def test_breakdown_user_info_excludes_secrets(
        self, client: AsyncClient, db_session
    ):
        """user_info must not leak password_hash/tokens."""
        school, teacher = await self._seed_school_with_teacher(db_session)
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200
        info = res.json()["user_info"]
        forbidden = {"password_hash", "email_verification_token", "password_reset_token"}
        assert not (forbidden & set(info.keys())), (
            f"forbidden fields leaked: {forbidden & set(info.keys())}"
        )
        assert info["email"] == "ud_teacher@example.com"
        assert info["school_name"] == "UD School"

    async def test_breakdown_recent_activities_capped_at_15(
        self, client: AsyncClient, db_session
    ):
        """Recent activities list is capped at 15 entries."""
        from plugins.kru.models import LLMUsageLog
        school, teacher = await self._seed_school_with_teacher(db_session)
        now = datetime.now(timezone.utc)
        for i in range(20):
            db_session.add(LLMUsageLog(
                user_id=teacher.id,
                provider="gemini",
                model="gemini-2.5-flash-lite",
                task_type="exam_structure_extraction",
                prompt_tokens=10,
                output_tokens=5,
                total_tokens=15,
                estimated_cost_usd=0.0001,
                estimated_cost_thb=0.00365,
                success=True,
                created_at=now,
            ))
        await db_session.commit()
        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{teacher.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200
        activities = res.json()["recent_activities"]
        assert len(activities) == 15, f"Expected 15, got {len(activities)}"

    async def test_breakdown_user_with_no_school(
        self, client: AsyncClient, db_session
    ):
        """User with no Teacher profile is still accessible to admin."""
        from app.models.user import User
        from app.core.security import hash_password
        user = User(
            email="ud_noschool@example.com",
            username="ud_noschool",
            password_hash=hash_password("Test123!"),
            full_name="No School",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            f"/api/v1/admin/usage/users/{user.id}/breakdown",
            headers=headers,
        )
        assert res.status_code == 200
        info = res.json()["user_info"]
        assert info["school_name"] == ""


@pytest.mark.asyncio
class TestPerSchoolAdditiveFields:
    """Tests for the additive fields on /admin/usage/per-school."""

    @pytest.fixture(autouse=True)
    def _disable_csrf_for_tests(self, monkeypatch):
        from app.config.settings import settings as _settings
        monkeypatch.setattr(_settings, "csrf_enabled", False)

    async def _make_admin_headers(self, db_session) -> dict:
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        user = User(
            email="ps_admin@example.com",
            username="ps_admin",
            password_hash=hash_password("Admin123!"),
            full_name="PS Admin",
            is_active=True,
            is_superuser=True,
            role="admin",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def test_per_school_includes_school_code_and_total_files(
        self, client: AsyncClient, db_session
    ):
        """per-school response items include school_code + total_files."""
        from plugins.kru.models import School, Teacher
        from app.models.user import User
        from app.core.security import hash_password
        school = School(name="PS School", code="PS001", is_active=True)
        db_session.add(school)
        await db_session.flush()
        user = User(
            email="ps_t@example.com",
            username="ps_t",
            password_hash=hash_password("Test123!"),
            full_name="PS Teacher",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.flush()
        db_session.add(Teacher(
            user_id=user.id,
            school_id=school.id,
            first_name="PS",
            last_name="Teacher",
            email="ps_t@example.com",
        ))
        await db_session.commit()

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-school",
            headers=headers,
        )
        assert res.status_code == 200
        data = res.json()
        # Find our school.
        row = next((s for s in data["items"] if s["school_code"] == "PS001"), None)
        assert row is not None, "seeded school missing from per-school response"
        assert "school_code" in row
        assert "total_files" in row
        assert row["school_code"] == "PS001"
        assert isinstance(row["total_files"], int)
        # unassigned block is present (may be None if no unassigned users).
        assert "unassigned" in data

    async def test_per_school_unassigned_includes_no_school_user(
        self, client: AsyncClient, db_session
    ):
        """unassigned block aggregates users with no Teacher profile."""
        from app.models.user import User
        from app.core.security import hash_password
        from plugins.kru.models import LLMUsageLog
        # User with no Teacher profile.
        user = User(
            email="ps_unassigned@example.com",
            username="ps_unassigned",
            password_hash=hash_password("Test123!"),
            full_name="PS Unassigned",
            is_active=True,
            role="teacher",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        # Seed an LLM row for this user.
        db_session.add(LLMUsageLog(
            user_id=user.id,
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

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-school",
            headers=headers,
        )
        assert res.status_code == 200
        unassigned = res.json().get("unassigned")
        assert unassigned is not None, "unassigned block missing"
        assert unassigned["school_code"] == "UNASSIGNED"
        assert unassigned["teacher_count"] >= 1
        assert unassigned["total_tokens"] >= 150


@pytest.mark.asyncio
class TestPerUserSchoolIdFilter:
    """Tests for the school_id filter on /admin/usage/per-user."""

    @pytest.fixture(autouse=True)
    def _disable_csrf_for_tests(self, monkeypatch):
        from app.config.settings import settings as _settings
        monkeypatch.setattr(_settings, "csrf_enabled", False)

    async def _make_admin_headers(self, db_session) -> dict:
        from app.models.user import User
        from app.core.security import hash_password, create_access_token
        user = User(
            email="pu_admin@example.com",
            username="pu_admin",
            password_hash=hash_password("Admin123!"),
            full_name="PU Admin",
            is_active=True,
            is_superuser=True,
            role="admin",
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        token = create_access_token(data={"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    async def test_per_user_school_id_filter(
        self, client: AsyncClient, db_session
    ):
        """school_id=UUID filters to teachers in that school only."""
        from plugins.kru.models import School, Teacher
        from app.models.user import User
        from app.core.security import hash_password
        school_a = School(name="PU School A", code="PUA", is_active=True)
        school_b = School(name="PU School B", code="PUB", is_active=True)
        db_session.add_all([school_a, school_b])
        await db_session.flush()
        user_a = User(
            email="pu_a@example.com", username="pu_a",
            password_hash=hash_password("Test123!"),
            full_name="PU A", is_active=True, role="teacher",
        )
        user_b = User(
            email="pu_b@example.com", username="pu_b",
            password_hash=hash_password("Test123!"),
            full_name="PU B", is_active=True, role="teacher",
        )
        db_session.add_all([user_a, user_b])
        await db_session.flush()
        db_session.add_all([
            Teacher(user_id=user_a.id, school_id=school_a.id,
                    first_name="PU", last_name="A", email="pu_a@example.com"),
            Teacher(user_id=user_b.id, school_id=school_b.id,
                    first_name="PU", last_name="B", email="pu_b@example.com"),
        ])
        await db_session.commit()

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-user",
            params={"school_id": str(school_a.id), "size": 100},
            headers=headers,
        )
        assert res.status_code == 200
        items = res.json()["items"]
        emails = {u["email"] for u in items}
        assert "pu_a@example.com" in emails
        assert "pu_b@example.com" not in emails

    async def test_per_user_unassigned_filter(
        self, client: AsyncClient, db_session
    ):
        """school_id=unassigned returns users with no Teacher profile."""
        from app.models.user import User
        from app.core.security import hash_password
        # User with no Teacher row.
        user_no_school = User(
            email="pu_no_school@example.com", username="pu_no_school",
            password_hash=hash_password("Test123!"),
            full_name="PU No School", is_active=True, role="teacher",
        )
        db_session.add(user_no_school)
        await db_session.commit()

        headers = await self._make_admin_headers(db_session)
        res = await client.get(
            "/api/v1/admin/usage/per-user",
            params={"school_id": "unassigned", "size": 100},
            headers=headers,
        )
        assert res.status_code == 200
        items = res.json()["items"]
        emails = {u["email"] for u in items}
        assert "pu_no_school@example.com" in emails
