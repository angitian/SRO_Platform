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

    def test_parts_detected_with_titles_and_instructions(self):
        """A multi-part exam (Part 1 : Choose the correct answer. / Part 2 :
        Write the word / Part 3 : จงเติม ...) must produce one entry per part
        in structured_json.parts, each carrying part_no, part_title, and
        instructions. Questions must be grouped under their part.
        """
        html = (
            "<p>โรงเรียน X</p>"
            "<p>Part 1 : Choose the correct answer.</p>"
            "<p>1. Q1</p><p>a. x</p><p>b. y</p>"
            "<p>2. Q2</p><p>a. x</p><p>b. y</p>"
            "<p>Part 2 : Write the word</p>"
            "<p>journalist accountant</p>"
            "<p>3. Q3</p>"
            "<p>Part 3 : จงเติม is, am, are</p>"
            "<p>4. Q4</p>"
        )
        structured = parse_exam_structure(html)
        assert len(structured["parts"]) == 3
        p1, p2, p3 = structured["parts"]
        assert p1["part_no"] == 1
        assert p1["part_title"] == "Part 1"
        assert p1["instructions"] == "Choose the correct answer."
        assert len(p1["questions"]) == 2
        assert p2["part_no"] == 2
        assert p2["part_title"] == "Part 2"
        assert p2["instructions"] == "Write the word"
        assert p3["part_no"] == 3
        assert "จงเติม" in p3["instructions"]
        # All 4 questions are present in the flat list too
        assert len(structured["questions"]) == 4

    def test_image_path_attached_to_question(self):
        """When the optimized image handler emits ``<img src="uploads/images/...">``
        (a relative path, not a data URI), the parser must record it on the
        question's ``images`` list and set ``has_image=True``.

        Regression for the bug where ``_img_base64`` only accepted
        ``data:image`` URIs and silently dropped path-based assets, leaving
        ``document_assets`` empty and the frontend unable to render images.
        """
        html = (
            '<p>1. Look at the picture.</p>'
            '<p><img src="uploads/images/abc123-xyz.webp" /></p>'
            '<p>a. cat</p><p>b. dog</p><p>c. fish</p><p>d. bird</p>'
        )
        structured = parse_exam_structure(html)
        assert len(structured["questions"]) == 1
        q = structured["questions"][0]
        assert q["has_image"] is True
        assert q["images"] == ["uploads/images/abc123-xyz.webp"]
        assert q["image_base64"] == "uploads/images/abc123-xyz.webp"

    def test_standalone_image_question_with_path(self):
        """An image-only block (no text) creates a standalone question whose
        ``images`` contains the path."""
        html = (
            '<p>1. First question?</p><p>a. x</p><p>b. y</p>'
            '<p><img src="uploads/images/standalone.webp" /></p>'
        )
        structured = parse_exam_structure(html)
        # The standalone image becomes its own question
        img_qs = [q for q in structured["questions"] if q.get("images")]
        assert len(img_qs) >= 1
        assert any("uploads/images/standalone.webp" in q["images"] for q in img_qs)

    def test_external_http_url_ignored(self):
        """External http(s) image URLs are not owned assets and must be ignored."""
        html = (
            '<p>1. Question?</p>'
            '<p><img src="https://example.com/external.png" /></p>'
            '<p>a. x</p><p>b. y</p>'
        )
        structured = parse_exam_structure(html)
        q = structured["questions"][0]
        assert q["has_image"] is False
        assert q["images"] == []


# ── P14: parser fixes (dialogue MC, "b ." spacing, dialogue labels) ─────────

class TestP14ParserFixes:
    """Tests for the P14 deterministic parser fixes that reduce
    pseudo-question splits on dialogue/broken-choice exams."""

    def test_dialogue_option_with_question_mark_merges(self):
        """A letter-prefixed option containing '?' (dialogue MC like
        'a. Blue whale?') must merge as an option, NOT become a new
        question. Before P14, ``is_fill`` (triggered by '?') promoted
        these to pseudo-questions, inflating the count."""
        html = (
            '<p>5. A: …… B: I\'ve got a fever.</p>'
            '<p>a. Blue whale?</p>'
            '<p>b. I have a headache?</p>'
            '<p>c. She is tired?</p>'
            '<p>d. help us learn?</p>'
        )
        structured = parse_exam_structure(html)
        assert len(structured["questions"]) == 1
        q = structured["questions"][0]
        assert len(q["options"]) == 4
        assert q["options"][0] == "a. Blue whale?"

    def test_space_before_dot_option_parsed(self):
        """'b .How much' (space before dot) must be recognized as an
        option via the updated ``INLINE_OPTION_RE``/``LETTER_PREFIX_RE``."""
        from plugins.kru.docx_payload import LETTER_PREFIX_RE, _split_inline_options
        # LETTER_PREFIX_RE now allows \s* before the separator
        assert LETTER_PREFIX_RE.match("b .How much") is not None
        # Inline split should catch it too
        parts = _split_inline_options("a. cat b .How much c. dog")
        assert len(parts) == 3

    def test_dialogue_label_stripped_from_option(self):
        """Dialogue labels like 'A: ……' / 'B: I've got a fever' inside an
        option block are appended to the question stem, not recorded as
        options. This prevents the dialogue stem from being split into
        pseudo-questions."""
        html = (
            '<p>5. A: …… B: I\'ve got a fever.</p>'
            '<p>A: What\'s the matter?</p>'
            '<p>B: I have a headache.</p>'
            '<p>a. Go to bed.</p>'
            '<p>b. See a doctor.</p>'
            '<p>c. Take medicine.</p>'
            '<p>d. Drink water.</p>'
        )
        structured = parse_exam_structure(html)
        # Should be 1 question with 4 options — the A:/B: lines merge into stem
        assert len(structured["questions"]) == 1
        q = structured["questions"][0]
        assert len(q["options"]) == 4
        # The dialogue content should appear in the question stem
        assert "fever" in q["question"] or "headache" in q["question"]

    def test_li_fill_blank_creates_new_question(self):
        """A ``<li>`` without a letter prefix and with fill-blank markers
        (Part 3 fill-in-the-blank) must still create a new question."""
        html = (
            '<p>21. Fill in the blank.</p>'
            '<ul><li>The ___ is blue.</li></ul>'
            '<ul><li>The ___ is red.</li></ul>'
        )
        structured = parse_exam_structure(html)
        # Q21 + 2 fill-blank items
        assert len(structured["questions"]) >= 2

    def test_dialogue_exam_40_questions(self):
        """Reproduces the T.2 Final P.5 Conver structure: a dialogue MC
        exam where Q5 has a dialogue stem + 4 options with '?'. Before P14
        the parser split this into 4 pseudo-questions (44 total); after P14
        it should be 1 question with 4 options (40 total)."""
        # Build a minimal 5-question exam with a dialogue Q5
        parts = ["<p>1. Q1</p><p>a. x</p><p>b. y</p><p>c. z</p><p>d. w</p>"]
        for n in range(2, 6):
            parts.append(f"<p>{n}. Q{n}</p><p>a. x</p><p>b. y</p><p>c. z</p><p>d. w</p>")
        # Q5 is dialogue-style
        parts[4] = (
            '<p>5. A: …… B: I\'ve got a fever.</p>'
            '<p>a. Blue whale?</p>'
            '<p>b. I have a headache?</p>'
            '<p>c. She is tired?</p>'
            '<p>d. help us learn?</p>'
        )
        html = "".join(parts)
        structured = parse_exam_structure(html)
        assert len(structured["questions"]) == 5
        q5 = structured["questions"][4]
        assert len(q5["options"]) == 4


class TestP15UnnumberedFirstQuestion:
    """Tests for the P15 parser fix: recover an unnumbered first question
    that the deterministic parser would otherwise swallow into title/
    instructions. Reproduces the T.1 Final P.5 Conver.docx defect where a
    20-question exam was extracted as 19 because Q1 had no "1." prefix."""

    def test_unnumbered_first_question_with_options_becomes_q1(self):
        """First line is a question stem with '?' (no number prefix), followed
        by a./b./c./d. options, then '2.' through 'N.' — the unnumbered stem
        must become Q1, not title/instructions."""
        # Reproduce T.1 Final P.5 Conver structure: Q1 has no number, Q2-Q5
        # are numbered. Options for Q1 are on a single tab-separated line.
        html = (
            '<p>What is the fastest animal in the world?</p>'
            '<p>a. ostrich\t\tb. lions\t\tc. tiger\t\t\td. cheetah</p>'
            '<p>2. What is the highest mountain in the world?</p>'
            '<p>a. Everest</p><p>b. Alph</p><p>c. Inthanon</p><p>d. Fuji</p>'
            '<p>3. What is the highest mountain in Thailand?</p>'
            '<p>a. Chiang Dao</p><p>b. Phu Chee Fah</p>'
            '<p>c. Inthanon</p><p>d. Pha Hom Pok</p>'
        )
        structured = parse_exam_structure(html)
        qs = structured["questions"]
        assert len(qs) == 3, f"expected 3 questions, got {len(qs)}"
        # Q1 is the unnumbered stem
        assert qs[0]["part_q_no"] == 1
        assert "fastest animal" in qs[0]["question"]
        assert len(qs[0]["options"]) == 4
        assert "ostrich" in qs[0]["options"][0]
        # Q2/Q3 are the numbered questions
        assert qs[1]["part_q_no"] == 2
        assert "highest mountain in the world" in qs[1]["question"]
        assert qs[2]["part_q_no"] == 3

    def test_unnumbered_first_question_preserves_real_title(self):
        """When there is a real title before the unnumbered Q1, the title
        must be preserved and only the question-like line promoted."""
        html = (
            '<p>Sridonchai Municipal School</p>'
            '<p>Final Exam P.5</p>'
            '<p>What is the fastest animal in the world?</p>'
            '<p>a. ostrich</p><p>b. lions</p>'
            '<p>c. tiger</p><p>d. cheetah</p>'
            '<p>2. What is the highest mountain?</p>'
            '<p>a. Everest</p><p>b. K2</p><p>c. Fuji</p><p>d. Alp</p>'
        )
        structured = parse_exam_structure(html)
        # Title preserved
        assert "Sridonchai" in structured["title"]
        # Instructions contain the "Final Exam P.5" line
        assert "Final Exam" in (structured["instructions"] or "")
        # Q1 is the unnumbered question
        qs = structured["questions"]
        assert len(qs) == 2
        assert "fastest animal" in qs[0]["question"]
        assert len(qs[0]["options"]) == 4

    def test_school_name_header_not_promoted_to_question(self):
        """Regression guard: a school name + "A : Choose the correct answer"
        instruction (T.2 Mid P.3 structure) must NOT be promoted to a
        question — the school name has no '?' and the instruction line is
        recognized as an instruction, not an option for a question."""
        html = (
            '<p>Sridonchai Municipal School</p>'
            '<p>Subject : English    Exam – Pratom 3</p>'
            '<p>Name……………Class……………Number…………</p>'
            '<p>A : Choose the correct answer</p>'
            '<p>1. When does she walk the dog?</p>'
            '<p>a. in the park</p><p>b. after school</p>'
            '<p>c. before school</p><p>d. at night</p>'
        )
        structured = parse_exam_structure(html)
        # Title is the school name, NOT a question stem
        assert "Sridonchai" in structured["title"]
        # The "Name…Class…Number…" line must NOT become a question
        qs = structured["questions"]
        # Only the numbered question should be extracted
        for q in qs:
            assert "Name" not in q["question"], (
                "student-info line was wrongly promoted to a question"
            )

    def test_fill_blank_header_not_promoted(self):
        """A fill-blank student-info line (no '?') must NOT be promoted to
        a question even when followed by a letter-prefixed line. P15 only
        accepts '?' as the question-stem signal, not fill-blank markers."""
        html = (
            '<p>Name……………Class……………Number…………</p>'
            '<p>A : Choose the correct answer</p>'
            '<p>1. What is your name?</p>'
            '<p>a. Tom</p><p>b. Bob</p><p>c. Jim</p><p>d. Sam</p>'
        )
        structured = parse_exam_structure(html)
        qs = structured["questions"]
        # Only the numbered question
        assert all("Name" not in q["question"] for q in qs), (
            "fill-blank student-info line was wrongly promoted"
        )

    def test_unnumbered_question_without_options_stays_header(self):
        """A question-like line with '?' but NOT followed by option lines
        should remain in the header (no option evidence → uncertain)."""
        html = (
            '<p>What is this exam about?</p>'
            '<p>1. What is the capital of Thailand?</p>'
            '<p>a. Bangkok</p><p>b. Chiang Mai</p>'
            '<p>c. Phuket</p><p>d. Pattaya</p>'
        )
        structured = parse_exam_structure(html)
        # The unnumbered '?' line stays as title/instructions, NOT a question
        qs = structured["questions"]
        for q in qs:
            assert "What is this exam about" not in q["question"], (
                "unnumbered line without option evidence was wrongly promoted"
            )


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
