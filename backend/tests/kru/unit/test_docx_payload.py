"""Unit tests for the DOCX → payload extraction module (port of sro exam POC)."""

import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # backend/

from plugins.kru.docx_payload import (
    docx_to_payload,
    parse_exam_structure,
    parse_lesson_plan_sections,
    _split_inline_options,
    DOCX_PARSER_VERSION,
)
from plugins.kru.extraction_validator import (
    validate_exam_structure,
    validate_lesson_plan_sections,
)


# ── fixtures: build small .docx files in-memory with python-docx ────────────

@pytest.fixture
def exam_docx_path(tmp_path: Path) -> Path:
    from docx import Document

    doc = Document()
    doc.add_paragraph("ชุดข้อสอบวิชาภาษาอังกฤษ ชั้น ป.5")
    doc.add_paragraph("คำชี้แจง: จงเลือกคำตอบที่ถูกต้องที่สุดเพียงข้อเดียว")
    doc.add_paragraph("1. The snake is ______________ than the dog.")
    doc.add_paragraph("a. more dangerous")
    doc.add_paragraph("b. most dangerous")
    doc.add_paragraph("c. dangerouser")
    doc.add_paragraph("d. dangerousier")
    doc.add_paragraph("2. Which sentence uses the adjective 'tall' correctly?")
    doc.add_paragraph("a. My grandfather is the tallest in my family.")
    doc.add_paragraph("b. The giraffe is a most tall animal.")
    doc.add_paragraph("c. My father is tallest than my uncle.")
    doc.add_paragraph("d. My brother is the tall than my sister.")
    path = tmp_path / "exam.docx"
    doc.save(str(path))
    return path


@pytest.fixture
def lesson_plan_docx_path(tmp_path: Path) -> Path:
    from docx import Document

    doc = Document()
    doc.add_paragraph("แผนการจัดการเรียนรู้ที่ 1")
    doc.add_paragraph("เป้าหมายการเรียนรู้")
    doc.add_paragraph("1. อธิบายความหมายของคำศัพท์ได้")
    doc.add_paragraph("กิจกรรมการเรียนรู้")
    doc.add_paragraph("ขั้นนำ: ทักทายนักเรียน")
    doc.add_paragraph("ขั้นสอน: สอนคำศัพท์ใหม่ 10 คำ")
    table = doc.add_table(rows=2, cols=3)
    table.rows[0].cells[0].text = "สิ่งที่ต้องการวัด"
    table.rows[0].cells[1].text = "วิธีการวัด"
    table.rows[0].cells[2].text = "เกณฑ์"
    table.rows[1].cells[0].text = "การพูด"
    table.rows[1].cells[1].text = "สังเกต"
    table.rows[1].cells[2].text = "ผ่านร้อยละ 80"
    doc.add_paragraph("การประเมิน")
    doc.add_paragraph("แบบสังเกตพฤติกรรม")
    path = tmp_path / "plan.docx"
    doc.save(str(path))
    return path


# ── splitInlineOptions port ─────────────────────────────────────────────────

class TestSplitInlineOptions:
    def test_splits_multiple_options(self):
        parts = _split_inline_options("a. more dangerous b. most dangerous c. dangerouser")
        assert len(parts) == 3
        assert parts[0] == "a. more dangerous"

    def test_single_option_returns_whole(self):
        assert _split_inline_options("a. only one") == ["a. only one"]

    def test_thai_prefix(self):
        parts = _split_inline_options("ก. ก ข. ข ค. ค")
        assert len(parts) == 3
        assert parts[1] == "ข. ข"


# ── exam mode ───────────────────────────────────────────────────────────────

class TestExamPayload:
    def test_payload_contract(self, exam_docx_path):
        payload, filtered = docx_to_payload(str(exam_docx_path), mode="exam")
        for key in ("source_file", "layout_type", "prompt_ready_text", "document_stream",
                    "description", "metadata_schema_version"):
            assert key in payload, f"missing {key}"
        assert payload["metadata_schema_version"] == "1.2-core"
        assert payload["parser_version"] == DOCX_PARSER_VERSION
        assert isinstance(filtered, dict)

    def test_structured_json(self, exam_docx_path):
        payload, _ = docx_to_payload(str(exam_docx_path), mode="exam")
        structured = payload["structured_json"]
        assert len(structured["questions"]) == 2
        assert structured["title"] == "ชุดข้อสอบวิชาภาษาอังกฤษ ชั้น ป.5"
        assert "คำชี้แจง" in structured["instructions"]
        q1 = structured["questions"][0]
        assert q1["question"].startswith("The snake is")
        assert len(q1["options"]) == 4

    def test_parse_html_direct(self):
        html = (
            "<p>1. What is 2+2?</p><p>a. 3</p><p>b. 4</p><p>c. 5</p><p>d. 6</p>"
        )
        structured = parse_exam_structure(html)
        assert len(structured["questions"]) == 1
        assert structured["questions"][0]["options"] == ["a. 3", "b. 4", "c. 5", "d. 6"]


# ── lesson-plan mode ────────────────────────────────────────────────────────

class TestLessonPlanPayload:
    def test_sections_extracted(self, lesson_plan_docx_path):
        payload, _ = docx_to_payload(str(lesson_plan_docx_path), mode="lesson_plan")
        sections = payload["sections"]
        keys = {s["section_key"] for s in sections}
        assert "objectives" in keys
        assert "activities" in keys
        assert "assessment" in keys
        assert any(s["section_key"] == "activities" and "|" in s["content_markdown"]
                   for s in sections), "table should be preserved as markdown"

    def test_parse_sections_direct(self):
        html = (
            "<p>เป้าหมายการเรียนรู้</p><p>1. เข้าใจ</p>"
            "<p>กิจกรรมการเรียนรู้</p><p>ขั้นนำ</p>"
            "<p>การประเมิน</p><p>แบบทดสอบ</p>"
        )
        sections = parse_lesson_plan_sections(html)
        keys = {s["section_key"] for s in sections}
        assert {"objectives", "activities", "assessment"} <= keys


# ── validator (Layer 1) ─────────────────────────────────────────────────────

class TestValidator:
    def test_exam_valid_passes(self, exam_docx_path):
        payload, _ = docx_to_payload(str(exam_docx_path), mode="exam")
        report = validate_exam_structure(payload["structured_json"])
        assert report["passed"] is True
        assert report["score"] >= 0.9

    def test_exam_missing_question_flagged(self):
        structured = {
            "title": "T", "instructions": "คำชี้แจง",
            "parts": [], "questions": [],
        }
        report = validate_exam_structure(structured)
        assert report["passed"] is False
        assert any(c["field"] == "question_sequence" for c in report["checks"])

    def test_lesson_plan_missing_sections_flagged(self):
        report = validate_lesson_plan_sections([], plan_meta={})
        assert report["passed"] is False
        fields = {c["field"] for c in report["checks"]}
        assert "section_objectives" in fields
        assert "section_activities" in fields
