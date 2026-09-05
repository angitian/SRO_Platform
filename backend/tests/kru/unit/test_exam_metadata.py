# -*- coding: utf-8 -*-
"""Unit tests for P14 exam-header metadata extraction helpers."""
from app.api.v1.kru._extraction_helpers import (
    _extract_declared_total_items,
    _extract_total_score,
    _extract_duration_regex,
)


class TestExtractDeclaredTotalItems:
    def test_jamlan_n_kho(self):
        text = "จำนวน 40 ข้อ คะแนนเต็ม 40 คะแนน"
        assert _extract_declared_total_items(text) == 40

    def test_jamlan_kho_n(self):
        text = "จำนวนข้อ 30"
        assert _extract_declared_total_items(text) == 30

    def test_n_kho_only(self):
        text = "สอบ 25 ข้อ"
        assert _extract_declared_total_items(text) == 25

    def test_english_items(self):
        text = "Final Exam - 40 items"
        assert _extract_declared_total_items(text) == 40

    def test_english_questions(self):
        text = "Total: 50 questions"
        assert _extract_declared_total_items(text) == 50

    def test_not_found(self):
        text = "No count declared here"
        assert _extract_declared_total_items(text) is None

    def test_multiple_matches_takes_max(self):
        text = "จำนวน 30 ข้อ ... จำนวน 40 ข้อ"
        assert _extract_declared_total_items(text) == 40


class TestExtractTotalScore:
    def test_khanaten_tem_n_khanan(self):
        text = "จำนวน 40 ข้อ คะแนนเต็ม 40 คะแนน"
        assert _extract_total_score(text) == 40.0

    def test_tem_n_khanan(self):
        text = "เต็ม 100 คะแนน"
        assert _extract_total_score(text) == 100.0

    def test_khanaten_tem_n(self):
        text = "คะแนนเต็ม 40"
        assert _extract_total_score(text) == 40.0

    def test_decimal_score(self):
        text = "คะแนนเต็ม 40.5 คะแนน"
        assert _extract_total_score(text) == 40.5

    def test_n_khanan_only(self):
        text = "ได้ 30 คะแนน"
        assert _extract_total_score(text) == 30.0

    def test_english_points(self):
        text = "Total: 50 points"
        assert _extract_total_score(text) == 50.0

    def test_not_found(self):
        text = "No score declared"
        assert _extract_total_score(text) is None


class TestExtractDurationFromExamHeader:
    """The existing ``_extract_duration_regex`` should also catch
    ``เวลา 40 นาที`` from an exam header (not just lesson plans)."""

    def test_wela_n_nathi(self):
        text = "เวลา 40 นาที"
        assert _extract_duration_regex(text) == 40

    def test_wela_n_chamong(self):
        text = "เวลา 1 ชั่วโมง"
        assert _extract_duration_regex(text) == 60

    def test_not_found(self):
        text = "No duration declared"
        # The fallback regex might pick up any N นาที — test with clean text
        result = _extract_duration_regex("No duration here at all")
        assert result is None
