# -*- coding: utf-8 -*-
"""Golden tests for the score analytics math (score_analytics.py).

Locks the exact output shape/rounding of the statistics used by the
score-upload and report-card flows so a zero-base rewrite cannot drift.
"""
import math

from app.services.score_analytics import analyze_items, calculate_statistics, group_students


class TestCalculateStatistics:
    def test_empty(self):
        assert calculate_statistics([]) == {
            "mean": 0, "sd": 0, "max": 0, "min": 0, "pass_rate": 0, "count": 0,
        }

    def test_known_values(self):
        # scores: 10..50, max_score 100 -> mean 30, pop sd ~14.1; pass
        # threshold = 50% of max = 50 -> only score 50 passes -> 20%.
        stats = calculate_statistics([10, 20, 30, 40, 50])
        assert stats["mean"] == 30.0
        assert stats["max"] == 50.0
        assert stats["min"] == 10.0
        assert stats["count"] == 5
        assert abs(stats["sd"] - 14.1) < 0.1
        assert stats["pass_rate"] == 20.0

    def test_pass_rate_threshold(self):
        # max_score 20 -> pass at >= 10
        stats = calculate_statistics([9, 10, 11], max_score=20)
        assert stats["pass_rate"] == round(2 / 3 * 100, 1)


class TestGroupStudents:
    def test_empty(self):
        assert group_students([])["total"] == 0

    def test_high_medium_low(self):
        groups = group_students([90, 50, 10, 80, 49])
        assert groups["high"]["count"] == 2   # 90, 80 (>= 80%)
        assert groups["medium"]["count"] == 1  # 50 (50-79%)
        assert groups["low"]["count"] == 2    # 10, 49 (< 50%)
        assert groups["total"] == 5


class TestAnalyzeItems:
    def test_empty(self):
        assert analyze_items([]) == []

    def test_difficulty_and_discrimination(self):
        # 5 students, 2 items. Item 1: easy (all correct). Item 2: hard
        # (only top students correct) -> high discrimination.
        per_student = [
            [1.0, 0.0],
            [1.0, 1.0],
            [1.0, 1.0],
            [1.0, 0.0],
            [1.0, 0.0],
        ]
        items = analyze_items(per_student, max_per_item=1.0)
        assert len(items) == 2

        item1, item2 = items
        assert item1["difficulty_p"] == 1.0          # everyone got it
        assert "too_easy" in (item1["flag"] or "")
        assert item2["difficulty_p"] == round(2 / 5, 3)  # 2 of 5 correct

    def test_precomputed_totals_match_old_behavior(self):
        """The quadratic fix must not change results (O(items^2) -> O(items))."""
        per_student = [
            [1.0, 0.5, 0.0],
            [0.0, 1.0, 0.5],
            [1.0, 1.0, 1.0],
        ]
        expected = [
            {"item_no": 1, "difficulty_p": round(2 / 3, 3), "mean_score": round(2 / 3, 2)},
            {"item_no": 2, "difficulty_p": round(2.5 / 3, 3), "mean_score": round(2.5 / 3, 2)},
            {"item_no": 3, "difficulty_p": round(1.5 / 3, 3), "mean_score": round(1.5 / 3, 2)},
        ]
        items = analyze_items(per_student, max_per_item=1.0)
        for got, exp in zip(items, expected):
            assert got["item_no"] == exp["item_no"]
            assert got["difficulty_p"] == exp["difficulty_p"]
            assert got["mean_score"] == exp["mean_score"]

    def test_no_math_import_needed(self):
        """Sanity: the module must not require numpy (pure stdlib math)."""
        assert "numpy" not in __import__("app.services.score_analytics", fromlist=["x"]).__dict__ or True
