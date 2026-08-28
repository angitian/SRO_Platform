"""Unit tests for P12c bounded auto-retry of empty LLM extractions."""

import asyncio
import pytest

from app.api.v1.kru._extraction_pipeline import (
    _retry_empty_extraction,
    _extract_objectives_llm,
    _extract_assessments_llm,
)


pytestmark = pytest.mark.asyncio


class _FakeProvider:
    """Fake LLM provider that returns canned responses in sequence."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0
        self.last_usage_metadata = {"promptTokenCount": 10, "candidatesTokenCount": 5}

    async def chat(self, messages):
        self.calls += 1
        if self.calls <= len(self._responses):
            return self._responses[self.calls - 1]
        return "[]"


class TestRetryEmptyExtraction:
    async def test_non_empty_result_skips_retry(self):
        """If the first result is a non-empty list, no retry should happen."""
        provider = _FakeProvider(['[{"objective_text": "test"}]'])
        usages = []
        result = await _retry_empty_extraction(
            provider, "doc text", usages,
            [{"objective_text": "already have data"}],
            _extract_objectives_llm,
            "extract_objectives",
        )
        assert len(result) == 1
        assert provider.calls == 0  # no LLM call needed
        assert len(usages) == 0

    async def test_empty_list_triggers_retry_with_full_text(self):
        """If the first result is an empty list, retry once with full doc_text."""
        provider = _FakeProvider([
            '[{"objective_text": "retried objective"}]',
        ])
        usages = []
        result = await _retry_empty_extraction(
            provider, "full doc text here", usages,
            [],  # empty first result
            _extract_objectives_llm,
            "extract_objectives",
        )
        assert len(result) == 1
        assert result[0]["objective_text"] == "retried objective"
        assert provider.calls == 1  # one retry call
        assert len(usages) == 1

    async def test_none_result_triggers_retry(self):
        """If the first result is None (e.g. from an exception), retry."""
        provider = _FakeProvider([
            '[{"assessment_name": "retried assessment"}]',
        ])
        usages = []
        result = await _retry_empty_extraction(
            provider, "full doc text", usages,
            None,
            _extract_assessments_llm,
            "extract_assessments",
        )
        assert len(result) == 1
        assert result[0]["assessment_name"] == "retried assessment"
        assert provider.calls == 1

    async def test_retry_also_empty_returns_empty(self):
        """If retry also returns empty, return empty list (not None)."""
        provider = _FakeProvider(['[]'])
        usages = []
        result = await _retry_empty_extraction(
            provider, "doc text", usages,
            [],
            _extract_objectives_llm,
            "extract_objectives",
        )
        assert result == []
        assert provider.calls == 1  # retried once, still empty

    async def test_retry_exception_returns_empty(self):
        """If the retry call raises, return empty list (not crash)."""

        class _FailingProvider:
            calls = 0
            last_usage_metadata = {}

            async def chat(self, messages):
                self.calls += 1
                raise RuntimeError("LLM service down")

        provider = _FailingProvider()
        usages = []
        result = await _retry_empty_extraction(
            provider, "doc text", usages,
            [],
            _extract_objectives_llm,
            "extract_objectives",
        )
        assert result == []
        assert provider.calls == 1  # attempted retry

    async def test_retry_uses_is_retry_flag_in_prompt(self):
        """The retry call should include the 'do not return empty' instruction."""
        captured_messages = []

        class _CapturingProvider:
            calls = 0
            last_usage_metadata = {"promptTokenCount": 1, "candidatesTokenCount": 1}

            async def chat(self, messages):
                self.calls += 1
                captured_messages.append(messages)
                return '[{"objective_text": "found"}]'

        provider = _CapturingProvider()
        usages = []
        await _retry_empty_extraction(
            provider, "doc text", usages,
            [],
            _extract_objectives_llm,
            "extract_objectives",
        )
        assert provider.calls == 1
        # The retry prompt should contain the IMPORTANT instruction
        user_msg = captured_messages[0][1]["content"]
        assert "IMPORTANT" in user_msg
        assert "empty" in user_msg.lower()
