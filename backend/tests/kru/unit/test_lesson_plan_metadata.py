"""Unit tests for lesson-plan metadata extraction (P10).

Covers:
- English title case preservation (regression: was lowercased to
  "where is the english book?" because _normalize() lowercased all text
  before title regex ran).
- Thai title extraction still works.
- Whitespace cleaning in extracted titles.
- Unit title case preservation.
"""

import pytest

from plugins.kru._lesson_plan_metadata import MetadataExtractor


@pytest.fixture
def extractor():
    return MetadataExtractor()


class TestLessonTitleCasePreservation:
    """P10 §D: English lesson titles must keep original capitalization."""

    def test_english_title_preserves_case(self, extractor):
        text = "ชื่อแผนการสอน: Where is the English book?\nเวลา: 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title == "Where is the English book?"

    def test_english_title_with_เรื่อง_label(self, extractor):
        text = "ชื่อเรื่อง: Where is the English book?\nวัตถุประสงค์\n1. ..."
        result = extractor.extract(text)
        assert result.lesson_title == "Where is the English book?"

    def test_english_title_with_เรื่อง_prefix(self, extractor):
        text = "แผนการสอนที่ 3 เรื่อง Where is the English book?\nเวลา 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title == "Where is the English book?"

    def test_thai_title_still_works(self, extractor):
        text = "ชื่อแผนการสอน: การบวกเลขสองหลัก\nเวลา: 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title == "การบวกเลขสองหลัก"

    def test_title_not_lowercased(self, extractor):
        """Regression: the old code lowercased ALL text before title extraction,
        producing 'where is the english book?' instead of the original case."""
        text = "ชื่อแผนการสอน Where is the English book?\nเวลา 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title != "where is the english book?"
        assert "Where" in result.lesson_title
        assert "English" in result.lesson_title


class TestUnitTitleCasePreservation:
    """Unit titles should also preserve case."""

    def test_english_unit_title_preserves_case(self, extractor):
        text = "ชื่อหน่วยการเรียนรู้: My Daily Routine\nชื่อแผน: Greetings\nเวลา 50 นาที"
        result = extractor.extract(text)
        assert result.unit_title == "My Daily Routine"


class TestTitleWhitespaceCleaning:
    """Titles with extra whitespace from line wraps should be cleaned."""

    def test_collapses_internal_whitespace(self, extractor):
        text = "ชื่อแผนการสอน: การบวก   เลข\nเวลา 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title == "การบวก เลข"

    def test_strips_trailing_colon(self, extractor):
        text = "ชื่อแผนการสอน: การบวกเลข:\nเวลา 50 นาที"
        result = extractor.extract(text)
        assert result.lesson_title == "การบวกเลข"


class TestNormalizePreserveCase:
    """Directly test the case-preserving normalizer."""

    def test_preserves_english_case(self, extractor):
        text = "Where is the English Book?"
        result = extractor._normalize_preserve_case(text)
        assert result == "Where is the English Book?"

    def test_collapses_whitespace(self, extractor):
        text = "Hello   World\n\n\nFoo"
        result = extractor._normalize_preserve_case(text)
        assert "  " not in result

    def test_replaces_nonbreaking_space(self, extractor):
        text = "Hello\u00a0World"
        result = extractor._normalize_preserve_case(text)
        assert "\u00a0" not in result
        assert " " in result
