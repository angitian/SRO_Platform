"""Unit tests for P12d B1: _fetch_latest_run_errors must return the error
of the *latest* run per document, not be overwritten by older runs.

Bug: the previous implementation used `or latest_by_doc[key] is None` which
let an older run with a non-null error_message overwrite a newer successful
run's null error — causing stale "สกัดไม่ครบ" badges on the lesson-plan list.
"""

import uuid
from datetime import datetime, timezone, timedelta

import pytest
from sqlalchemy import select

from app.models.extraction_run import ExtractionRun, ExtractionStatus, PluginType
from app.api.v1.kru._assessment_lesson import _fetch_latest_run_errors


pytestmark = pytest.mark.asyncio


class TestFetchLatestRunErrors:
    async def test_newer_successful_run_overrides_older_error(self, db_session):
        """A newer run with error_message=None must NOT inherit the older
        run's error_message — that's the stale-error-leak bug (P12d B1)."""
        doc_id = uuid.uuid4()

        # Older run — failed with an error
        old_run = ExtractionRun(
            document_id=doc_id,
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.FAILED,
            error_message="สกัดได้ไม่ครบ: ขาด assessments",
            created_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        db_session.add(old_run)
        await db_session.flush()

        # Newer run — succeeded (no error)
        new_run = ExtractionRun(
            document_id=doc_id,
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.COMPLETED,
            error_message=None,
            created_at=datetime.now(timezone.utc),
        )
        db_session.add(new_run)
        await db_session.flush()

        result = await _fetch_latest_run_errors(db_session, [doc_id])
        key = str(doc_id)
        assert key in result, "document_id must be present in the result map"
        assert result[key] is None, (
            f"Latest run has no error but got stale error from older run: {result[key]!r}"
        )

    async def test_newer_failed_run_error_returned(self, db_session):
        """If the latest run failed, its error_message must be returned."""
        doc_id = uuid.uuid4()

        old_run = ExtractionRun(
            document_id=doc_id,
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.COMPLETED,
            error_message=None,
            created_at=datetime.now(timezone.utc) - timedelta(hours=2),
        )
        db_session.add(old_run)

        new_run = ExtractionRun(
            document_id=doc_id,
            plugin_type=PluginType.KRU,
            provider="gemini",
            model="gemini-2.5-flash-lite",
            status=ExtractionStatus.FAILED,
            error_message="LLM timeout",
            created_at=datetime.now(timezone.utc),
        )
        db_session.add(new_run)
        await db_session.flush()

        result = await _fetch_latest_run_errors(db_session, [doc_id])
        assert result[str(doc_id)] == "LLM timeout"

    async def test_no_runs_returns_none(self, db_session):
        """A document with no extraction runs must map to None."""
        doc_id = uuid.uuid4()
        result = await _fetch_latest_run_errors(db_session, [doc_id])
        assert result[str(doc_id)] is None

    async def test_empty_input_returns_empty_map(self, db_session):
        """No document_ids → empty result map."""
        result = await _fetch_latest_run_errors(db_session, [])
        assert result == {}
