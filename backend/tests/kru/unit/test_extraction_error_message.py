"""Unit tests for P11: extraction error_message exposure in lesson-plan list.

Covers:
- _fetch_latest_run_errors returns the latest run's error_message per document
- Returns empty dict when no document_ids given
- Returns None for documents with no runs
- Picks the latest run when multiple runs exist for the same document
"""

import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.v1.kru._assessment_lesson import _fetch_latest_run_errors


def _make_row(doc_id, err_msg, created):
    """Simulate a SQLAlchemy row tuple from select()."""
    return (doc_id, err_msg, created)


class TestFetchLatestRunErrors:
    """P11: batch-fetch latest extraction run error_message per document."""

    @pytest.mark.asyncio
    async def test_empty_input_returns_empty(self):
        db = MagicMock()
        result = await _fetch_latest_run_errors(db, [])
        assert result == {}

    @pytest.mark.asyncio
    async def test_no_runs_returns_none_per_doc(self):
        doc1_id = uuid.uuid4()
        doc2_id = uuid.uuid4()
        db = MagicMock()
        db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=[])))
        result = await _fetch_latest_run_errors(db, [doc1_id, doc2_id])
        assert result[str(doc1_id)] is None
        assert result[str(doc2_id)] is None

    @pytest.mark.asyncio
    async def test_returns_error_message_for_latest_run(self):
        doc1_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        # Simulate rows ordered by created_at desc — newest first
        rows = [
            _make_row(doc1_id, "สกัดได้ไม่ครบ: ขาด รายการประเมิน", now),
            _make_row(doc1_id, "old failure", now - timedelta(hours=2)),
        ]
        db = MagicMock()
        db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=rows)))
        result = await _fetch_latest_run_errors(db, [doc1_id])
        # Should pick the NEW run (first row = latest due to desc ordering)
        assert result[str(doc1_id)] == "สกัดได้ไม่ครบ: ขาด รายการประเมิน"

    @pytest.mark.asyncio
    async def test_mixed_runs_across_documents(self):
        doc1_id = uuid.uuid4()
        doc2_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        rows = [
            _make_row(doc1_id, None, now),
            _make_row(doc2_id, "สกัดได้ไม่ครบ: ขาด วัตถุประสงค์การเรียนรู้", now),
        ]
        db = MagicMock()
        db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=rows)))
        result = await _fetch_latest_run_errors(db, [doc1_id, doc2_id])
        assert result[str(doc1_id)] is None
        assert result[str(doc2_id)] == "สกัดได้ไม่ครบ: ขาด วัตถุประสงค์การเรียนรู้"

    @pytest.mark.asyncio
    async def test_picks_latest_when_multiple_runs_same_doc(self):
        doc_id = uuid.uuid4()
        now = datetime.now(timezone.utc)
        # Three runs, newest first — helper should pick the first one only
        rows = [
            _make_row(doc_id, "third run error", now),
            _make_row(doc_id, "second run error", now - timedelta(hours=1)),
            _make_row(doc_id, "first run error", now - timedelta(hours=3)),
        ]
        db = MagicMock()
        db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=rows)))
        result = await _fetch_latest_run_errors(db, [doc_id])
        assert result[str(doc_id)] == "third run error"
        assert len(result) == 1
