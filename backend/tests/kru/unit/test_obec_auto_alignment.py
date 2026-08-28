"""Unit tests for P12b OBEC auto-alignment + assessment section detection.

Covers the two regressions introduced when wave-1 scanning was removed in P12:
1. Assessment section detection missed the standard Thai header
   "การวัดและประเมินผล" (regex only matched "การประเมิน").
2. OBEC strand/standard/indicator binding was never populated by the
   single-pass background pipeline because the LLM metadata prompt has no
   OBEC fields. The deterministic `_build_obec_alignment` helper
   (regex MetadataExtractor + OBEC DB lookup, zero LLM cost) restores that
   behaviour.
"""

import pytest

from app.api.v1.kru._helpers import _sync_detect_sections
from app.api.v1.kru._extraction_pipeline import _build_obec_alignment
from plugins.kru.models import LessonPlan


# ---------------------------------------------------------------------------
# A. Assessment section detection — standard Thai headers
# ---------------------------------------------------------------------------

class TestAssessmentSectionDetection:
    """P12b §A: detect "การวัดและประเมินผล" and other standard Thai headers."""

    @pytest.mark.parametrize("header", [
        "การวัดและประเมินผล",
        "การประเมินผล",
        "การวัดผลและประเมินผล",
        "การวัดผลประเมินผล",
        "การประเมินผลการเรียนรู้",
        "การวัดผลการเรียนรู้",
        "การวัดและประเมิน",
    ])
    def test_finds_standard_thai_assessment_header(self, header):
        text = f"แผนการสอน\nจุดประสงค์การเรียนรู้\n...\n{header}\nแบบสังเกต"
        detected = _sync_detect_sections(text)
        assert detected["assessment_section"] is not None
        assert header in detected["assessment_section"]

    def test_finds_english_assessment_header(self):
        text = "Lesson plan\nObjectives\n...\nAssessment\nQuiz 1"
        detected = _sync_detect_sections(text)
        assert detected["assessment_section"] is not None

    def test_returns_none_when_no_assessment_header(self):
        text = "แผนการสอน\nจุดประสงค์การเรียนรู้\nสาระการเรียนรู้\nกิจกรรม"
        detected = _sync_detect_sections(text)
        assert detected["assessment_section"] is None


# ---------------------------------------------------------------------------
# C. OBEC auto-alignment — deterministic, zero LLM cost
# ---------------------------------------------------------------------------

class TestObecAutoAlignment:
    """P12b §C: `_build_obec_alignment` restores wave-1 OBEC binding."""

    def test_foreign_language_m1(self):
        """Sample foreign-language lesson plan with ต1.1 + ม.1/1 → alignment populated."""
        text = (
            "แผนการสอน กลุ่มสาระการเรียนรู้ภาษาต่างประเทศ "
            "ระดับชั้นมัธยมศึกษาปีที่ 1 มาตรฐาน ต 1.1 ตัวชี้วัด ม.1/1"
        )
        lp = LessonPlan(grade_level=7)
        result = _build_obec_alignment(text, lp)
        assert result is not None
        assert result["strand_name"]
        assert result["standard_codes"] == ["ต1.1"]
        assert result["indicator_ids"]
        assert result["curriculum_year"] is not None

    def test_none_without_standard_code(self):
        """No standard code in text → returns None (no crash)."""
        text = "แผนการสอน ไม่มีมาตรฐานในเอกสาร"
        lp = LessonPlan(grade_level=7)
        result = _build_obec_alignment(text, lp)
        assert result is None

    def test_grade_fallback_from_lesson_plan(self):
        """Regex grade not found but lesson_plan.grade_level=7 → normalize to ม.1."""
        # No explicit grade label in text, but standard code + indicator present.
        text = (
            "กลุ่มสาระการเรียนรู้ภาษาต่างประเทศ "
            "มาตรฐาน ต 1.1 ตัวชี้วัด ม.1/1"
        )
        lp = LessonPlan(grade_level=7)
        result = _build_obec_alignment(text, lp)
        assert result is not None
        assert result["standard_codes"] == ["ต1.1"]
        assert result["indicator_ids"]

    def test_none_when_grade_unresolvable(self):
        """No regex grade AND no lesson_plan.grade_level → None (no crash)."""
        # Standard code present but no grade label and no indicator-style "ม.1/1".
        text = "กลุ่มสาระการเรียนรู้ภาษาต่างประเทศ มาตรฐาน ต 1.1"
        lp = LessonPlan(grade_level=None)
        result = _build_obec_alignment(text, lp)
        # grade_label cannot be resolved → alignment None
        assert result is None
