"""
Phase 5 — Performance Test Suite
================================
Tests query performance, encryption/decryption throughput,
bulk import performance, and dashboard loading performance.

Run:
  cd backend
  python -m pytest tests/phase5/test_performance_phase5.py -v --tb=short
"""

import time
import pytest
import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any

from app.services.encryption import EncryptionService


# ---------------------------------------------------------------------------
# 5.2.1 — Query Performance (RLS-aware)
# ---------------------------------------------------------------------------

class TestQueryPerformance:
    """Test query performance after RLS policies."""

    @pytest.mark.asyncio
    async def test_simple_select_under_100ms(self, db_session):
        """Simple SELECT should complete in < 100ms."""
        from sqlalchemy import text
        start = time.perf_counter()
        await db_session.execute(text("SELECT 1"))
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 100, f"Simple SELECT took {elapsed:.1f}ms, expected < 100ms"

    @pytest.mark.asyncio
    async def test_student_count_query_under_500ms(self, db_session):
        """COUNT query on students should complete in < 500ms."""
        from sqlalchemy import text
        start = time.perf_counter()
        await db_session.execute(text("SELECT COUNT(*) FROM students"))
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 500, f"COUNT query took {elapsed:.1f}ms, expected < 500ms"

    @pytest.mark.asyncio
    async def test_concurrent_queries_no_deadlock(self, db_session):
        """10 concurrent queries should not deadlock."""
        from sqlalchemy import text

        async def single_query():
            await db_session.execute(text("SELECT 1"))

        start = time.perf_counter()
        await asyncio.gather(*[single_query() for _ in range(10)])
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 2000, f"10 concurrent queries took {elapsed:.1f}ms, expected < 2000ms"


# ---------------------------------------------------------------------------
# 5.2.2 — Encryption/Decryption Performance
# ---------------------------------------------------------------------------

class TestEncryptionPerformance:
    """Test AES-256-GCM encryption/decryption speed."""

    def test_single_encrypt_under_5ms(self):
        """Single encryption should complete in < 5ms."""
        svc = EncryptionService()
        key = svc.generate_key()
        plaintext = "สมหญิง ใจดี"

        start = time.perf_counter()
        svc.encrypt(plaintext, key)
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 5, f"Encryption took {elapsed:.2f}ms, expected < 5ms"

    def test_single_decrypt_under_5ms(self):
        """Single decryption should complete in < 5ms."""
        svc = EncryptionService()
        key = svc.generate_key()
        encrypted = svc.encrypt("สมหญิง ใจดี", key)

        start = time.perf_counter()
        svc.decrypt(encrypted["ciphertext"], encrypted["nonce"], key)
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 5, f"Decryption took {elapsed:.2f}ms, expected < 5ms"

    def test_batch_encrypt_100_under_500ms(self):
        """Batch encrypt 100 records should complete in < 500ms."""
        svc = EncryptionService()
        key = svc.generate_key()
        names = [f"นักเรียน_{i:03d}" for i in range(100)]

        start = time.perf_counter()
        for name in names:
            svc.encrypt(name, key)
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 500, f"Batch encrypt 100 took {elapsed:.1f}ms, expected < 500ms"

    def test_encrypt_decrypt_roundtrip_integrity(self):
        """Encrypted then decrypted data should match original."""
        svc = EncryptionService()
        key = svc.generate_key()
        original = "นักเรียน ทดสอบ ระบบเข้ารหัส"

        encrypted = svc.encrypt(original, key)
        decrypted = svc.decrypt(encrypted["ciphertext"], encrypted["nonce"], key)

        assert decrypted == original, "Roundtrip integrity failed"


# ---------------------------------------------------------------------------
# 5.2.3 — Bulk Import Performance
# ---------------------------------------------------------------------------

class TestBulkImportPerformance:
    """Test bulk import performance for curriculum standards."""

    def test_metadata_extraction_100_records_under_1s(self):
        """MetadataExtractor should process 100 records in < 1s."""
        from plugins.kru.lesson_plan_parser import MetadataExtractor

        extractor = MetadataExtractor()
        samples = [
            f"กลุ่มสาระการเรียนรู้: คณิตศาสตร์ ป.{i} ปีการศึกษา 2567 ภาคเรียนที่ 1"
            for i in range(1, 101)
        ]

        start = time.perf_counter()
        for text in samples:
            extractor.extract(text)
        elapsed = time.perf_counter() - start
        assert elapsed < 1.0, f"100 metadata extractions took {elapsed:.2f}s, expected < 1s"

    def test_lesson_plan_parser_under_2s(self):
        """LessonPlanParser should parse a sample plan in < 2s."""
        from plugins.kru.lesson_plan_parser import LessonPlanParser

        parser = LessonPlanParser()
        sample = """
        วัตถุประสงค์: นักเรียนสามารถบอกความหมายของเศษส่วนได้
        กิจกรรม: ครูอธิบายเศษส่วน 30 นาที นักเรียนทำแบบฝึกหัด 20 นาที
        การประเมิน: แบบทดสอบวัดความเข้าใจ
        แหล่งเรียนรู้: หนังสือเรียน, กระดาษ, ปากกา
        กำหนดเวลา: 50 นาที
        """

        async def run():
            return await parser.parse_lesson_plan(sample)

        start = time.perf_counter()
        asyncio.get_event_loop().run_until_complete(run())
        elapsed = time.perf_counter() - start
        assert elapsed < 2.0, f"Lesson plan parse took {elapsed:.2f}s, expected < 2s"


# ---------------------------------------------------------------------------
# 5.2.4 — Dashboard Loading Performance
# ---------------------------------------------------------------------------

class TestDashboardPerformance:
    """Test dashboard endpoint response times."""

    @pytest.mark.asyncio
    async def test_health_endpoint_under_50ms(self, client):
        """Health endpoint should respond in < 50ms."""
        start = time.perf_counter()
        resp = await client.get("/api/v1/health")
        elapsed = (time.perf_counter() - start) * 1000
        assert resp.status_code in (200, 404), f"Health endpoint returned {resp.status_code}"
        assert elapsed < 50, f"Health endpoint took {elapsed:.1f}ms, expected < 50ms"

    @pytest.mark.asyncio
    async def test_auth_login_response_under_500ms(self, client):
        """Login endpoint should respond in < 500ms."""
        start = time.perf_counter()
        await client.post("/api/v1/auth/login", json={
            "identifier": "nonexistent@test.com",
            "password": "wrong",
        })
        elapsed = (time.perf_counter() - start) * 1000
        assert elapsed < 500, f"Login endpoint took {elapsed:.1f}ms, expected < 500ms"
