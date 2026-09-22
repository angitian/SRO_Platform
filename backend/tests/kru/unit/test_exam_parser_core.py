# -*- coding: utf-8 -*-
"""Golden tests for the Phase-3 deterministic exam-parsing core.

Locks the tag-stripping and question/choice segmentation behavior so the
token-reduction refactor (spatial graph / docx payloads -> lean prompts)
cannot drift.
"""
import pytest

from plugins.kru.exam_parser_core import (
    count_question_numbers,
    segment_exam,
    strip_grid_tags,
)


class TestStripGridTags:
    def test_removes_grid_prefixes(self):
        stream = "[R1C1] [HEADER] 1. The snake is tall.\n[R2C1] [QUESTION_AREA] a. yes"
        assert strip_grid_tags(stream) == "1. The snake is tall.\na. yes"

    def test_multicolumn_rows(self):
        stream = "[R1C1] [HEADER] 1. Q\n[R1C2] [HEADER] 2. R\n[R2C1] [QUESTION_AREA] a. x"
        assert strip_grid_tags(stream) == "1. Q\n2. R\na. x"

    def test_plain_text_unchanged(self):
        assert strip_grid_tags("hello\nworld") == "hello\nworld"

    def test_empty(self):
        assert strip_grid_tags("") == ""


class TestCountQuestionNumbers:
    def test_english_numbered(self):
        assert count_question_numbers("1. a\n2. b\n3. c") == 3

    def test_thai_numbered(self):
        assert count_question_numbers("ข้อ 1. ก\nข้อ 2. ข") == 2

    def test_no_questions(self):
        assert count_question_numbers("intro\noutro") == 0


class TestSegmentExam:
    def test_simple_question_choices(self):
        stream = (
            "1. What is 2+2?\n"
            "a. 3\n"
            "b. 4\n"
            "c. 5\n"
            "2. What is 1+1?\n"
            "a. 1\n"
            "b. 2\n"
        )
        seg = segment_exam(stream)
        assert len(seg["questions"]) == 2
        assert seg["questions"][0]["number"] == 1
        assert seg["questions"][0]["body"] == "What is 2+2?"
        assert seg["questions"][0]["choices"] == ["a. 3", "b. 4", "c. 5"]
        assert seg["coverage"] == 1.0

    def test_multiline_question_body(self):
        stream = (
            "1. The snake is\n   taller than the dog.\n"
            "a. more dangerous\nb. most dangerous\n"
            "2. Next question?\n"
        )
        seg = segment_exam(stream)
        assert len(seg["questions"]) == 2
        assert "taller" in seg["questions"][0]["body"]
        assert seg["questions"][0]["choices"] == ["a. more dangerous", "b. most dangerous"]

    def test_part_markers(self):
        stream = (
            "Part 1\n1. First?\na. x\nb. y\n"
            "ตอนที่ 2\n2. Second?\na. z\nb. w\n"
        )
        seg = segment_exam(stream)
        assert seg["parts"] == ["Part 1", "ตอนที่ 2"]
        assert len(seg["questions"]) == 2

    def test_thai_choices(self):
        stream = "1. คำถาม?\nก. หนึ่ง\nข. สอง\nค. สาม"
        seg = segment_exam(stream)
        assert len(seg["questions"]) == 1
        assert seg["questions"][0]["choices"] == ["ก. หนึ่ง", "ข. สอง", "ค. สาม"]

    def test_empty_stream(self):
        seg = segment_exam("")
        assert seg["questions"] == []
        assert seg["coverage"] == 1.0  # nothing to group

    def test_unparsed_lines_recorded(self):
        seg = segment_exam("some random header line\n1. Q?\na. x\n")
        assert "some random header line" in seg["unparsed_lines"]
