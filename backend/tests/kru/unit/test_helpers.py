"""Unit tests for KRU router helper functions."""

import pytest

from app.api.v1.kru._helpers import _parse_llm_json, _safe_enum, _sync_detect_sections

from plugins.kru.models import LearningOutcomeLevel


class TestParseLLMJson:
    def test_parse_llm_json_plain(self):
        raw = '{"title":"test"}'
        result = _parse_llm_json(raw)
        assert result == {"title": "test"}

    def test_parse_llm_json_fenced(self):
        raw = '```json\n{"title":"fenced"}\n```'
        result = _parse_llm_json(raw)
        assert result == {"title": "fenced"}

    def test_parse_llm_json_list_fenced(self):
        raw = "```json\n[1, 2, 3]\n```"
        result = _parse_llm_json(raw)
        assert result == [1, 2, 3]


class TestSafeEnum:
    def test_safe_enum_valid(self):
        assert _safe_enum(LearningOutcomeLevel, "understand", "remember") == LearningOutcomeLevel.UNDERSTAND

    def test_safe_enum_fallback(self):
        assert _safe_enum(LearningOutcomeLevel, "nonexistent", "remember") == LearningOutcomeLevel.REMEMBER

    def test_safe_enum_casing(self):
        assert _safe_enum(LearningOutcomeLevel, "UNDERSTAND", "remember") == LearningOutcomeLevel.UNDERSTAND


class TestDetectSections:
    def test_detect_sections_objectives(self):
        text = "วัตถุประสงค์\n1. Understand addition\n2. Apply subtraction"
        result = _sync_detect_sections(text)
        assert result["objectives_section"] is not None
        assert "Understand addition" in result["objectives_section"]
        assert result["assessment_section"] is None

    def test_detect_sections_assessment(self):
        text = "การประเมิน\n- Quiz 1\n- Final test"
        result = _sync_detect_sections(text)
        assert result["assessment_section"] is not None
        assert "Quiz 1" in result["assessment_section"]
        assert result["objectives_section"] is None

    def test_detect_sections_empty(self):
        result = _sync_detect_sections("")
        assert result["objectives_section"] is None
        assert result["assessment_section"] is None

    def test_detect_sections_both(self):
        text = "วัตถุประสงค์\n1. Learn\n\nการประเมิน\n- Quiz"
        result = _sync_detect_sections(text)
        assert result["objectives_section"] is not None
        assert result["assessment_section"] is not None
