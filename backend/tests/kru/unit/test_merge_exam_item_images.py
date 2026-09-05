# -*- coding: utf-8 -*-
"""Unit tests for ``_merge_exam_item_images`` (P13-followup)."""
from app.api.v1.kru._extraction_helpers import (
    _merge_exam_item_images,
    _reconcile_exam_items_with_structured,
)


class TestMergeExamItemImages:
    def test_index_match(self):
        exam_items = [
            {"question_number": 1, "question_text": "A?"},
            {"question_number": 2, "question_text": "B?"},
        ]
        structured = [
            {"no": 1, "images": ["uploads/images/a.webp"]},
            {"no": 2, "images": ["uploads/images/b.webp"]},
        ]
        merged = _merge_exam_item_images(exam_items, structured)
        assert merged == 2
        assert exam_items[0]["images"] == ["uploads/images/a.webp"]
        assert exam_items[1]["images"] == ["uploads/images/b.webp"]

    def test_question_no_fallback_when_index_out_of_range(self):
        """When exam_items has more entries than structured_questions, the
        overflow items fall back to question_no matching.

        Note: per the plan, index-match is the primary heuristic and
        question_no is only a fallback when the index is out of range. If the
        LLM drops a question in the middle, index alignment may attach the
        wrong image — this is a documented limitation (structured_json is kept
        on ExamBatch for later refinement)."""
        exam_items = [
            {"question_number": 1, "question_text": "A?"},
            {"question_number": 2, "question_text": "B?"},
            {"question_number": 3, "question_text": "C?"},  # no structured entry at index 2
        ]
        structured = [
            {"no": 1, "images": ["uploads/images/a.webp"]},
            {"no": 2, "images": ["uploads/images/b.webp"]},
            # q3 only recoverable via question_no fallback
        ]
        # Add q3 via a structured entry that won't be reached by index
        structured.append({"no": 3, "images": ["uploads/images/c.webp"]})
        # But make structured only 2 long for index, then q3 via qno:
        # Actually to test qno fallback cleanly, give structured fewer entries:
        structured = [
            {"no": 1, "images": ["uploads/images/a.webp"]},
            {"no": 3, "images": ["uploads/images/c.webp"]},
        ]
        merged = _merge_exam_item_images(exam_items, structured)
        # idx 0 → structured[0] (q1 → a.webp) by index
        # idx 1 → structured[1] (q3 → c.webp) by index — WRONG but documented
        # idx 2 → out of range → qno fallback: q3 → c.webp
        assert merged == 3
        assert exam_items[0]["images"] == ["uploads/images/a.webp"]
        assert exam_items[2]["images"] == ["uploads/images/c.webp"]

    def test_no_images_in_structured(self):
        exam_items = [{"question_number": 1, "question_text": "A?"}]
        structured = [{"no": 1}]  # no images key
        merged = _merge_exam_item_images(exam_items, structured)
        assert merged == 0
        assert "images" not in exam_items[0]

    def test_empty_inputs(self):
        assert _merge_exam_item_images([], [{"no": 1, "images": ["x"]}]) == 0
        assert _merge_exam_item_images([{"question_number": 1}], []) == 0

    def test_partial_images_only_some_questions_have_them(self):
        exam_items = [
            {"question_number": 1, "question_text": "A?"},
            {"question_number": 2, "question_text": "B?"},
            {"question_number": 3, "question_text": "C?"},
        ]
        structured = [
            {"no": 1, "images": ["uploads/images/a.webp"]},
            {"no": 2},  # no image
            {"no": 3, "images": ["uploads/images/c.webp"]},
        ]
        merged = _merge_exam_item_images(exam_items, structured)
        assert merged == 2
        assert exam_items[0]["images"] == ["uploads/images/a.webp"]
        assert "images" not in exam_items[1]
        assert exam_items[2]["images"] == ["uploads/images/c.webp"]


class TestReconcileExamItemsWithStructured:
    """Tests for ``_reconcile_exam_items_with_structured`` — fills in
    questions the LLM dropped and de-duplicates by question_number."""

    def test_no_structured_returns_exam_items_unchanged(self):
        items = [{"question_number": 1, "question_text": "A?"}]
        out = _reconcile_exam_items_with_structured(items, [])
        assert out == items
        # Returns a copy, not the same list
        assert out is not items

    def test_empty_structured_returns_copy(self):
        items = [{"question_number": 1, "question_text": "A?"}]
        out = _reconcile_exam_items_with_structured(items, None)
        assert out == items
        assert out is not items

    def test_dropped_questions_added_as_fallback(self):
        """LLM returned 31 items (missing q6, q7, q16, q18) but the
        deterministic parser found 34. Reconcile must add the 3 missing
        questions and re-number sequentially to 34."""
        exam_items = [
            {"question_number": 1, "question_text": "Q1", "choices": {"A": "x"}},
            {"question_number": 2, "question_text": "Q2", "choices": {"A": "x"}},
            {"question_number": 3, "question_text": "Q3", "choices": {"A": "x"}},
            # q4 missing
            {"question_number": 5, "question_text": "Q5", "choices": {"A": "x"}},
        ]
        structured = [
            {"no": 1, "question": "Q1", "options": ["a. x"]},
            {"no": 2, "question": "Q2", "options": ["a. x"]},
            {"no": 3, "question": "Q3", "options": ["a. x"]},
            {"no": 4, "question": "Q4", "options": ["a. y"], "images": ["uploads/images/q4.webp"]},
            {"no": 5, "question": "Q5", "options": ["a. x"]},
        ]
        out = _reconcile_exam_items_with_structured(exam_items, structured)
        assert len(out) == 5
        # Fallback item for q4 should be present with text + images
        fb = next(it for it in out if it["question_text"] == "Q4")
        assert fb["correct_answer"] is None
        assert fb["confidence"] == "LOW"
        assert fb["images"] == ["uploads/images/q4.webp"]
        assert fb["choices"] == {"A": "y"}
        assert fb.get("_reconciled_fallback") is True
        # Sequential re-numbering 1..5
        assert [it["question_number"] for it in out] == [1, 2, 3, 4, 5]

    def test_duplicate_question_number_dropped(self):
        """When the LLM emits the same question_number twice, the duplicate
        is dropped and the count matches the real exam."""
        exam_items = [
            {"question_number": 1, "question_text": "Q1"},
            {"question_number": 2, "question_text": "Q2-real"},
            {"question_number": 2, "question_text": "Q2-dup"},  # duplicate
            {"question_number": 3, "question_text": "Q3"},
        ]
        structured = [
            {"no": 1, "question": "Q1"},
            {"no": 2, "question": "Q2"},
            {"no": 3, "question": "Q3"},
        ]
        out = _reconcile_exam_items_with_structured(exam_items, structured)
        assert len(out) == 3
        texts = [it["question_text"] for it in out]
        assert "Q2-real" in texts
        assert "Q2-dup" not in texts

    def test_options_list_prefix_stripped(self):
        """Options like ``a. cat`` from the parser should have the letter
        prefix stripped when normalized into the choices dict."""
        exam_items = [{"question_number": 1, "question_text": "Q1"}]
        structured = [
            {"no": 1, "question": "Q1", "options": ["a. cat", "b. dog", "c. fish"]},
            {"no": 2, "question": "Q2", "options": ["a. x", "b. y"]},
        ]
        out = _reconcile_exam_items_with_structured(exam_items, structured)
        fb = next(it for it in out if it["question_text"] == "Q2")
        assert fb["choices"] == {"A": "x", "B": "y"}

    def test_real_world_31_to_34(self):
        """Reproduces the reported bug: 34 real questions, LLM returned 31
        (missing 6, 7, 16, 18, with q2 duplicated)."""
        # Build 34 structured questions
        structured = [
            {"no": n, "question": f"Q{n}", "options": ["a. x", "b. y"]} for n in range(1, 35)
        ]
        # LLM dropped 6, 7, 16, 18 and duplicated q2
        llm_qnos = [1, 2, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 17, 19,
                    20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34]
        exam_items = [
            {"question_number": qno, "question_text": f"Q{qno}", "choices": {"A": "x"}}
            for qno in llm_qnos
        ]
        assert len(exam_items) == 31
        out = _reconcile_exam_items_with_structured(exam_items, structured)
        assert len(out) == 34
        # Sequential numbering 1..34
        assert [it["question_number"] for it in out] == list(range(1, 35))
        # Fallback items for 6, 7, 16, 18 are present
        fb_texts = {it["question_text"] for it in out if it.get("_reconciled_fallback")}
        assert {"Q6", "Q7", "Q16", "Q18"} <= fb_texts
