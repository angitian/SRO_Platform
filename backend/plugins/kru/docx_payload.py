# -*- coding: utf-8 -*-
"""DOCX → structured payload for the KRU extraction pipeline.

Ported from the standalone POC at ``sro exam/docx_exam_poc.ts`` (mammoth → HTML
→ cheerio) into Python (mammoth → HTML → BeautifulSoup) so DOCX inputs can flow
through the same Wave-2 / lesson-plan pipeline as PDFs.

The payload contract returned by :func:`docx_to_payload` matches
``process_pdf_to_payload`` from ``app/services/spatial_graph.py``::

    {
        "source_file": str,
        "layout_type": "TABLE_GRID" | "SINGLE_LINE" | "MIXED",
        "prompt_ready_text": str,
        "document_stream": List[Dict],
        "description": str,
        "metadata_schema_version": "1.2-core",
        "structured_json": Dict | None,   # exam mode only (Decision A1)
        "sections": List[Dict] | None,    # lesson_plan mode only (Decision B1)
    }

Design notes:
- mammoth handles textbox/table/image extraction deterministically (no LLM
  cost) and exposes base64 images inline — better fidelity than python-docx
  paragraph-only reads (the legacy ``_process_docx`` path).
- Header detection is improved over the POC: the POC fell back to default
  "ชุดข้อสอบ" when no header text preceded the first part marker. We now scan
  the first non-empty text blocks regardless of part markers and treat any
  instruction-like line ("คำชี้แจง", "Instructions", "Directions") as the
  instructions block.
- Lesson-plan mode groups blocks into ``sections`` using the same
  ``SectionType`` patterns already defined in ``lesson_plan_parser`` so the
  downstream LLM/HITL pipeline can edit per-section (Decision B1).
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

DOCX_PARSER_VERSION = "docx-parser-v1.0.0"

# Regex patterns (kept in sync with the POC) ─────────────────────────────────
PART_RE = re.compile(r"^\s*(?:Part\s*\d+|ตอนที่\s*\d+)", re.IGNORECASE)
QUESTION_NUM_RE = re.compile(r"^(?:ข้อ\s*|Question\s*)?(\d+)[\.\)\:]\s*(.*)", re.IGNORECASE)
LETTER_PREFIX_RE = re.compile(r"^\(?([a-z1-9ก-งA-Z])\s*[\.\)\:]\s*(.*)", re.IGNORECASE)
FILL_BLANK_RE = re.compile(r"…|\.{3,}|_{3,}|\u2026")
ONLY_DOTS_RE = re.compile(r"^[\s\.\…\_\-\u2026]+$")

# Inline option splitter: "a. foo b. bar" → ["a. foo", "b. bar"]
# P14: allow optional whitespace before the separator so "b .How much" parses
# as an option (was previously promoted to a pseudo-question).
INLINE_OPTION_RE = re.compile(r"(?:^|\s+|\t+)(\(?([a-dA-Dก-ง1-4])\s*[\.\)\:]\s*)")

# Instruction-like header lines (improved over POC default fallback)
INSTRUCTION_RE = re.compile(
    r"(คำชี้แจง|คำอธิบาย|Instructions|Directions|Read\s+each|Choose\s+the\s+(?:best|correct)|"
    r"เลือกคำตอบ|จงเลือก|จงทำ|Answer\s+all)",
    re.IGNORECASE,
)

# P15: header lines that are clearly exam metadata, not a question stem.
# Used by ``_looks_like_question_stem`` to avoid promoting school names,
# subject lines, candidate-info lines, and instruction lines into Q1.
_HEADER_META_RE = re.compile(
    r"(school|college|university|สถาบัน|โรงเรียน|มหาวิทยาลัย|"
    r"subject|วิชา|examination|แบบทดสอบ|ชุดข้อสอบ|"
    r"name\s*:|class\s*:|no\.?\s*:|ชื่อ\s*:|ชั้น\s*:|เลขที่\s*:|"
    r"score\s*:|คะแนน\s*:|time\s*:|เวลา\s*:|date\s*:|วันที่\s*:|"
    r"semester\s*:|ภาคเรียน\s*:|year\s*:|ปีการศึกษา\s*:|"
    r"teacher\s*:|ผู้สอน\s*:|instructor\s*:)\s*",
    re.IGNORECASE,
)


def _looks_like_question_stem(text: str) -> bool:
    """Heuristic: does this header line look like an unnumbered question stem?

    Used by the P15 unnumbered-first-question recovery in
    ``parse_exam_structure``. Returns True only when the line ends with a
    question mark (``?``) AND is not clearly exam metadata (school name,
    subject line, candidate info, or an instruction line).

    Conservative by design — fill-blank markers alone (``…``) are NOT
    accepted because they also appear in student-info lines such as
    "Name…Class…Number…". When uncertain, returns False so genuine headers
    are preserved.
    """
    if not text:
        return False
    stripped = text.strip()
    if not stripped:
        return False
    # Require a question mark — this is the strong signal that a line is a
    # question stem, not a title/instruction/student-info line.
    if "?" not in stripped:
        return False
    # Must not be clearly metadata
    if _HEADER_META_RE.search(stripped):
        return False
    if INSTRUCTION_RE.search(stripped):
        return False
    return True

# Lesson-plan section patterns (mirror SectionType in _lesson_plan_models.py)
LESSON_PLAN_SECTION_PATTERNS: Dict[str, List[re.Pattern]] = {
    "objectives": [re.compile(p, re.IGNORECASE) for p in (
        r"(วัตถุประสงค์|เป้าหมาย|learning\s+objectives|objectives|learning\s+outcomes|goals|targets)[:\s]*",
        r"(ผลการเรียนรู้ที่คาดหวัง|expected\s+learning\s+outcomes)[:\s]*",
        r"(ความคาดหวัง|expectations|intentions)[:\s]*",
    )],
    "activities": [re.compile(p, re.IGNORECASE) for p in (
        r"(กิจกรรม|activities|learning\s+activities|teaching\s+activities)[:\s]*",
        r"(การสอน|teaching|instruction|learning\s+process)[:\s]*",
        r"(ขั้นตอนการสอน|teaching\s+steps|procedure)[:\s]*",
    )],
    "assessment": [re.compile(p, re.IGNORECASE) for p in (
        r"(การประเมิน|assessment|evaluation|testing)[:\s]*",
        r"(การวัดผล|measurement|evaluation\s+methods)[:\s]*",
        r"(แบบทดสอบ|quiz|exam|test|assessment)[:\s]*",
    )],
    "resources": [re.compile(p, re.IGNORECASE) for p in (
        r"(แหล่งเรียนรู้|resources|materials|teaching\s+materials)[:\s]*",
        r"(สื่อการสอน|media|teaching\s+aids|tools)[:\s]*",
        r"(อุปกรณ์|equipment|materials|supplies)[:\s]*",
    )],
    "timeline": [re.compile(p, re.IGNORECASE) for p in (
        r"(กำหนดเวลา|timeline|schedule|time\s+allocation)[:\s]*",
        r"(ระยะเวลา|duration|time\s+management)[:\s]*",
    )],
    # NOTE: "ขั้นนำ/ขั้นสอน/ขั้นสรุป" (the standard Thai lesson phases) are
    # intentionally NOT treated as section headers — they are steps *inside*
    # the activities section. Handled separately as step markers below.
    "introduction": [re.compile(p, re.IGNORECASE) for p in (
        r"(บทนำ|introduction|opening|warm-up)[:\s]*",
        r"(การเริ่มต้น|beginning|start|lead-in)[:\s]*",
    )],
    "conclusion": [re.compile(p, re.IGNORECASE) for p in (
        r"(สรุป|conclusion|summary|wrap-up)[:\s]*",
        r"(การปิดท้าย|closing|end)[:\s]*",
    )],
    "homework": [re.compile(p, re.IGNORECASE) for p in (
        r"(การบ้าน|homework|assignment|take-home)[:\s]*",
        r"(งานที่มอบหมาย|assigned\s+work|practice)[:\s]*",
    )],
    "differentiation": [re.compile(p, re.IGNORECASE) for p in (
        r"(การจัดการเรียนรู้แบบ|การจัดการเรียนรู้ที่แตกต่าง|differentiation|individualized)[:\s]*",
        r"(ความต่าง|differences|adaptation|modification)[:\s]*",
    )],
}


def _asset_src(src: str) -> Optional[str]:
    """Classify an ``<img src>`` value as an asset we should attach to a
    question.

    Returns the src unchanged when it is:
    - a ``data:image/...;base64,...`` URI (default mammoth handler), or
    - a relative path under ``uploads/images/`` (the Pillow-optimizing
      handler from ``image_assets.build_optimized_image_handler``), or
    - any other non-empty relative path that is not an external http(s) URL.

    Returns None for external http(s)/ftp URLs and empty strings so they are
    not mistakenly recorded as owned assets.
    """
    if not src:
        return None
    if src.startswith("data:image"):
        return src
    if src.startswith(("http://", "https://", "ftp://", "//")):
        return None
    # Relative path (e.g. ``uploads/images/<doc>-<hash>.webp``) — owned asset.
    return src


# ── 1. DOCX → HTML ──────────────────────────────────────────────────────────

def docx_to_html(file_path: str, image_handler: Optional[Any] = None) -> Tuple[str, str]:
    """Convert a .docx file to (raw_html_with_image_srcs, raw_text).

    Mirrors ``extractDocx`` in the POC. By default mammoth embeds images as
    ``data:<mime>;base64,...`` URIs directly in the HTML. When
    ``image_handler`` is provided (e.g. the Pillow-optimizing handler from
    ``plugins.kru.image_assets.build_optimized_image_handler``), mammoth
    instead writes optimized files to disk and embeds ``<img src="path">``
    so downstream parsers store a path instead of a multi-MB base64 blob.
    """
    try:
        import mammoth  # type: ignore
    except ImportError as e:  # pragma: no cover - import guarded by caller
        raise RuntimeError("mammoth not installed. pip install mammoth") from e

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    convert_image = image_handler if image_handler is not None else mammoth.images.data_uri
    with open(path, "rb") as fh:
        html_result = mammoth.convert_to_html(fh, convert_image=convert_image)
    # raw text — re-open because mammoth consumes the stream
    with open(path, "rb") as fh:
        text_result = mammoth.extract_raw_text(fh)
    return html_result.value, text_result.value


# ── 2. Exam structure parser (port of parseToExamJSON) ──────────────────────

def _split_inline_options(text: str) -> List[str]:
    """Split inline options like "a. foo b. bar" into separate items."""
    matches: List[Tuple[int, str]] = []
    for m in INLINE_OPTION_RE.finditer(text):
        prefix = m.group(1)
        if not prefix:
            continue
        idx = m.start() + (len(m.group(0)) - len(prefix))
        matches.append((idx, prefix.strip()))

    if len(matches) <= 1:
        return [text.strip()]

    result: List[str] = []
    leading = text[: matches[0][0]].strip()
    if leading:
        result.append(leading)
    for i, (start, _) in enumerate(matches):
        end = matches[i + 1][0] if i + 1 < len(matches) else len(text)
        chunk = text[start:end].strip()
        if chunk:
            result.append(chunk)
    return result


def parse_exam_structure(raw_html: str) -> Dict[str, Any]:
    """Parse mammoth HTML into structured exam JSON.

    Returns the same shape as the POC ``ExamJSON`` plus a ``structured_json``
    blob suitable for storing on ``ExamBatch.structured_json`` (Decision A1).
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw_html, "html.parser")

    title = "ชุดข้อสอบ"
    instructions = ""
    parts: List[Dict[str, Any]] = []
    all_questions: List[Dict[str, Any]] = []

    current_part: Optional[Dict[str, Any]] = None
    current_question: Optional[Dict[str, Any]] = None
    is_header_phase = True
    header_texts: List[str] = []
    global_q = 1
    part_q = 1

    # Collect top-level blocks (skip elements nested inside tables)
    blocks: List[Any] = []
    for el in soup.find_all(["p", "table", "li", "img", "h1", "h2", "h3", "h4"]):
        if el.find_parent("table") is not None:
            continue
        # standalone img inside p/li handled by parent
        if el.name == "img" and el.find_parent(["p", "li"]) is not None:
            continue
        # paragraph that only wraps images → unpack each img
        if el.name == "p":
            imgs = el.find_all("img")
            text_only = el.get_text().strip()
            if imgs and not text_only:
                for img in imgs:
                    blocks.append(img)
                continue
        blocks.append(el)

    def _ensure_part(part_title: str = "Part 1", instr: str = "") -> Dict[str, Any]:
        nonlocal current_part, part_q
        if current_part is None:
            current_part = {
                "part_no": len(parts) + 1,
                "part_title": part_title,
                "instructions": instr,
                "passage_or_context": None,
                "context_table": None,
                "questions": [],
            }
            part_q = 1
        return current_part

    def _push_question() -> None:
        nonlocal current_question
        if current_question and current_part:
            current_part["questions"].append(current_question)
            all_questions.append(current_question)
        current_question = None

    def _push_part() -> None:
        nonlocal current_part
        _push_question()
        if current_part and (
            current_part["questions"]
            or current_part["passage_or_context"]
            or current_part["context_table"]
        ):
            parts.append(current_part)
        current_part = None

    def _img_src(node) -> Optional[str]:
        """Return the image ``src`` for a node, or None.

        Accepts both ``data:image/...;base64,...`` URIs (default mammoth
        handler) and ``uploads/images/...`` paths (the Pillow-optimizing
        handler from ``image_assets.build_optimized_image_handler``).
        External http(s) URLs are ignored — they are not assets we own.
        """
        if node.name == "img":
            src = node.get("src") or ""
            return _asset_src(src)
        img = node.find("img")
        if img is not None:
            src = img.get("src") or ""
            return _asset_src(src)
        return None

    for el in blocks:
        text = el.get_text().strip()

        # Table → context_table
        if el.name == "table":
            is_header_phase = False
            _ensure_part()
            rows: List[List[str]] = []
            for tr in el.find_all("tr"):
                cells = [td.get_text().strip() for td in tr.find_all(["td", "th"])]
                if cells:
                    rows.append(cells)
            if rows:
                current_part["context_table"] = rows
            continue

        img_src = _img_src(el)

        # Header phase: collect title/instructions until first part/question
        if is_header_phase:
            if PART_RE.search(text) or QUESTION_NUM_RE.match(text):
                is_header_phase = False
                if header_texts:
                    # improved: first non-empty line is title, instruction-like
                    # lines (or remaining lines) become instructions
                    title = header_texts[0]
                    instr_lines = [t for t in header_texts[1:] if t]
                    if instr_lines:
                        instructions = " ".join(instr_lines)
            else:
                if img_src and not text and not header_texts:
                    # leading logo before any text → skip
                    continue
                # P15: unnumbered-first-question recovery. When the first
                # question in the document has no numeric prefix (e.g. copied
                # text missing the "1." leading dot), the deterministic parser
                # would otherwise swallow the question stem into ``title`` and
                # its options into ``instructions``. Detect this by checking
                # whether the current line is a letter-prefixed option (a./b./
                # c./d.) AND the last collected header line looks like a
                # question stem (contains "?" or fill-blank markers). If so,
                # promote the last header line into Q1 and start the option
                # list with the current line. Genuine instruction lines such
                # as "A : Choose the correct answer" are NOT promoted because
                # the preceding header line (e.g. a school name) does not look
                # like a question stem.
                l_match_hdr = LETTER_PREFIX_RE.match(text)
                if (
                    l_match_hdr
                    and header_texts
                    and _looks_like_question_stem(header_texts[-1])
                ):
                    is_header_phase = False
                    q_stem = header_texts.pop()
                    if header_texts:
                        title = header_texts[0]
                        instr_lines = [t for t in header_texts[1:] if t]
                        if instr_lines:
                            instructions = " ".join(instr_lines)
                    _ensure_part()
                    # Split inline options on the same line (e.g.
                    # "a. ostrich\tb. lions\tc. tiger\td. cheetah") so Q1's
                    # options are consistent with the rest of the exam.
                    inline_opts = _split_inline_options(text)
                    if len(inline_opts) > 1:
                        opts = [p for p in inline_opts if p.strip()]
                    else:
                        opts = [text]
                    current_question = {
                        "no": global_q, "part_q_no": part_q, "global_q": global_q,
                        "question": q_stem, "has_image": bool(img_src),
                        "image_base64": img_src, "images": [img_src] if img_src else [],
                        "options": opts,
                    }
                    global_q += 1
                    part_q += 1
                    continue
                if text:
                    header_texts.append(text)
                    continue

        # Image-only block
        if img_src and not text:
            _ensure_part()
            if current_question:
                if not current_question.get("images"):
                    current_question["images"] = []
                if img_src not in current_question["images"]:
                    current_question["images"].append(img_src)
                current_question["has_image"] = True
                current_question["image_base64"] = current_question["images"][0]
                continue
            # standalone image question
            _push_question()
            current_question = {
                "no": global_q, "part_q_no": part_q, "global_q": global_q,
                "question": "[รูปภาพประกอบข้อสอบ]",
                "has_image": True, "image_base64": img_src, "images": [img_src], "options": [],
            }
            global_q += 1
            part_q += 1
            _push_question()
            continue

        if not text and not img_src:
            continue

        # Part header
        if PART_RE.search(text):
            is_header_phase = False
            p_title, p_instr = text, ""
            colon = text.find(":")
            if colon != -1:
                p_title, p_instr = text[:colon].strip(), text[colon + 1 :].strip()
            m = re.search(r"Part\s*(\d+)|ตอนที่\s*(\d+)", p_title, re.IGNORECASE)
            p_no = int(m.group(1) or m.group(2)) if m else len(parts) + 1
            if current_part and not current_part["questions"] and not current_part["passage_or_context"] and not current_part["context_table"]:
                current_part["part_no"] = p_no
                current_part["part_title"] = p_title
                current_part["instructions"] = p_instr
            else:
                _push_part()
                current_part = {
                    "part_no": p_no, "part_title": p_title, "instructions": p_instr,
                    "passage_or_context": None, "context_table": None, "questions": [],
                }
            part_q = 1
            continue

        # Standalone dots line → append to current question body
        if ONLY_DOTS_RE.match(text):
            if current_question:
                current_question["question"] += " " + text
            continue

        q_match = QUESTION_NUM_RE.match(text)
        l_match = LETTER_PREFIX_RE.match(text)
        is_fill = bool(FILL_BLANK_RE.search(text)) or "?" in text

        # Case 1: line starts with question number
        if q_match:
            is_header_phase = False
            _push_question()
            _ensure_part()
            parsed_q = int(q_match.group(1))
            q_text = (q_match.group(2) or text).strip()
            parts_arr = _split_inline_options(q_text)
            extracted_opts: List[str] = []
            if len(parts_arr) > 1 and LETTER_PREFIX_RE.match(parts_arr[1]) and not is_fill:
                q_text = parts_arr[0]
                extracted_opts = parts_arr[1:]
            cur_q_no = parsed_q if not (parsed_q == 0) else part_q
            part_q = cur_q_no + 1
            current_question = {
                "no": global_q, "part_q_no": cur_q_no, "global_q": global_q,
                "question": q_text, "has_image": bool(img_src),
                "image_base64": img_src, "images": [img_src] if img_src else [],
                "options": extracted_opts,
            }
            global_q += 1
            continue

        # Case 2: letter-prefixed option or <li>
        if l_match or el.name == "li":
            is_header_phase = False
            _ensure_part()
            # P14: a letter-prefixed line (a./b./c./d.) is ALWAYS an option,
            # even when it contains "?" (dialogue MC like "a. Blue whale?").
            # Only <li> without a letter prefix and with fill-blank markers
            # (Part 3 fill-in-the-blank) becomes a new question.
            is_letter_prefixed = l_match is not None
            is_li_fill = el.name == "li" and not is_letter_prefixed and is_fill
            if current_question is None or is_li_fill:
                _push_question()
                current_question = {
                    "no": global_q, "part_q_no": part_q, "global_q": global_q,
                    "question": text, "has_image": bool(img_src),
                    "image_base64": img_src, "images": [img_src] if img_src else [], "options": [],
                }
                global_q += 1
                part_q += 1
                continue
            # otherwise: option for current question
            # P14: strip dialogue labels (A: / B:) from option text — these
            # belong in the question stem, not as option prefixes. The label
            # is appended to the stem so no context is lost.
            DIALOGUE_LABEL_RE = re.compile(r"^([A-Za-zก-ฮ])\s*:\s*(.*)")
            for part in _split_inline_options(text):
                dl = DIALOGUE_LABEL_RE.match(part)
                if dl:
                    # Dialogue label: append speaker turn to the stem, not as option
                    label, rest = dl.group(1), dl.group(2)
                    if rest and rest not in current_question["question"]:
                        current_question["question"] += f" {label}: {rest}"
                    continue
                if LETTER_PREFIX_RE.match(part) or el.name == "li":
                    current_question["options"].append(part)
                elif part not in current_question["question"]:
                    current_question["question"] += " " + part
            if img_src and not current_question.get("has_image"):
                current_question["has_image"] = True
                current_question["image_base64"] = img_src
                if not current_question.get("images"):
                    current_question["images"] = []
                if img_src not in current_question["images"]:
                    current_question["images"].append(img_src)
            continue

        # Header phase leftover
        if is_header_phase:
            if text:
                header_texts.append(text)
        elif current_question:
            if img_src and not current_question.get("has_image"):
                current_question["has_image"] = True
                current_question["image_base64"] = img_src
                if not current_question.get("images"):
                    current_question["images"] = []
                if img_src not in current_question["images"]:
                    current_question["images"].append(img_src)
            elif text:
                if is_fill and text not in current_question["question"]:
                    if current_question["options"] or len(current_question["question"]) > 80:
                        _push_question()
                        current_question = {
                            "no": global_q, "part_q_no": part_q, "global_q": global_q,
                            "question": text, "has_image": bool(img_src),
                            "image_base64": img_src, "images": [img_src] if img_src else [], "options": [],
                        }
                        global_q += 1
                        part_q += 1
                    else:
                        current_question["question"] += " " + text
                else:
                    current_question["question"] += " " + text
        else:
            # passage/context between header and first question
            _ensure_part()
            if text:
                prev = current_part["passage_or_context"]
                current_part["passage_or_context"] = (prev + "\n" if prev else "") + text

    _push_part()

    # Final header fallback (improved): if title still default but headers exist
    if title == "ชุดข้อสอบ" and header_texts:
        title = header_texts[0]
        rest = [t for t in header_texts[1:] if t]
        if rest and not instructions:
            instructions = " ".join(rest)
    # If instructions still empty but an instruction-like line was captured as a
    # header text, promote it.
    if not instructions and header_texts:
        for t in header_texts[1:]:
            if INSTRUCTION_RE.search(t):
                instructions = t
                break

    return {
        "title": title,
        "instructions": instructions,
        "parts": parts,
        "questions": all_questions,
    }


# ── 3. Lesson-plan section grouping (Decision B1) ───────────────────────────

# Thai lesson-plan step markers: ขั้นนำ / ขั้นสอน / ขั้นสรุป / ขั้นที่ N are
# steps *inside* the activities section, not standalone sections.
_STEP_MARKER_RE = re.compile(r"^\s*(ขั้น(นำ|สอน|สรุป|ที่\s*\d+)|Warm[- ]?up|Presentation|Practice|Production|Lead[- ]?in)")

# Standalone section headers that use the same words as step markers.
_STEP_LIKE_SECTION_RE = re.compile(r"^\s*(ขั้นตอนการจัดการเรียนรู้|ขั้นตอนการสอน|Teaching\s+Steps|Procedure|Learning\s+Process)", re.IGNORECASE)


def _detect_section_key(text: str, current_key: Optional[str] = None) -> Optional[str]:
    # Step markers belong to the activities section. If activities is already
    # active, they are content; if not, they start it.
    if _STEP_MARKER_RE.match(text) and not _STEP_LIKE_SECTION_RE.match(text):
        if current_key == "activities":
            return None  # content of the current activities section
        return "activities"
    for key, patterns in LESSON_PLAN_SECTION_PATTERNS.items():
        for p in patterns:
            if p.search(text):
                # A repeated header of the *same* section (e.g. "การประเมิน"
                # followed by "แบบทดสอบ") is a sub-header/content of the
                # current section — not a new empty section.
                if key == current_key:
                    return None
                return key
    return None


def parse_lesson_plan_sections(raw_html: str) -> List[Dict[str, Any]]:
    """Group mammoth HTML blocks into lesson-plan sections.

    Returns ``[{section_key, section_type, title, content_markdown, order}]``
    suitable for ``lesson_plans.sections`` (Decision B1). Tables are rendered
    as Markdown (mirrors ``build_table_text`` from spatial_graph.py).
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw_html, "html.parser")
    sections: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    order = 0

    def _start_section(key: str, title: str) -> Dict[str, Any]:
        nonlocal order, current
        if current and current["content_markdown"].strip():
            sections.append(current)
        order += 1
        current = {
            "section_key": key,
            "section_type": key,
            "title": title,
            "content_markdown": "",
            "order": order,
        }
        return current

    # default "header" bucket for content before any section marker
    current = {
        "section_key": "header",
        "section_type": "header",
        "title": "ส่วนหัว",
        "content_markdown": "",
        "order": 0,
    }

    def _table_to_markdown(table_el) -> str:
        rows = []
        for tr in table_el.find_all("tr"):
            cells = [td.get_text().strip().replace("\n", " ") for td in tr.find_all(["td", "th"])]
            if cells:
                rows.append(cells)
        if not rows:
            return ""
        max_col = max(len(r) for r in rows)
        lines = []
        for i, r in enumerate(rows):
            r = r + [""] * (max_col - len(r))
            lines.append("| " + " | ".join(r) + " |")
            if i == 0:
                lines.append("| " + " | ".join(["---"] * max_col) + " |")
        return "\n".join(lines)

    for el in soup.find_all(["p", "table", "li", "h1", "h2", "h3", "h4"]):
        if el.find_parent("table") is not None:
            continue
        if el.name == "table":
            md = _table_to_markdown(el)
            if md and current:
                current["content_markdown"] += "\n\n" + md + "\n"
            continue
        text = el.get_text().strip()
        if not text:
            continue
        key = _detect_section_key(text, current["section_key"] if current else None)
        if key:
            _start_section(key, text)
            continue
        if current:
            current["content_markdown"] += text + "\n"

    if current and current["content_markdown"].strip():
        sections.append(current)
    return sections


# ── 4. Public entry: docx → payload (matches spatial_graph contract) ────────

def _detect_layout_type(structured: Dict[str, Any]) -> str:
    """Heuristic layout classification from the parsed structure."""
    parts = structured.get("parts") or []
    has_table = any(p.get("context_table") for p in parts)
    has_multi_col = has_table  # tables imply grid layout
    choice_indicators = 0
    for q in structured.get("questions", []):
        for opt in q.get("options", []):
            if LETTER_PREFIX_RE.match(opt):
                choice_indicators += 1
    if has_multi_col:
        return "TABLE_GRID"
    if choice_indicators > 3:
        return "BROKEN_CHOICE"
    return "SINGLE_LINE"


def _build_exam_prompt_text(structured: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]]]:
    """Serialize parsed exam structure into prompt-ready text + document_stream."""
    lines: List[str] = []
    stream: List[Dict[str, Any]] = []
    if structured.get("title"):
        lines.append(f"[TITLE] {structured['title']}")
        stream.append({"id": "title", "grid_pos": "R0C1", "type": "TITLE", "text": structured["title"]})
    if structured.get("instructions"):
        lines.append(f"[INSTRUCTIONS] {structured['instructions']}")
        stream.append({"id": "instructions", "grid_pos": "R1C1", "type": "INSTRUCTIONS", "text": structured["instructions"]})
    for part in structured.get("parts", []):
        lines.append(f"\n[PART {part['part_no']}] {part['part_title']}")
        if part.get("instructions"):
            lines.append(f"[PART_INSTRUCTIONS] {part['instructions']}")
        if part.get("passage_or_context"):
            lines.append(f"[PASSAGE] {part['passage_or_context']}")
        if part.get("context_table"):
            tbl = part["context_table"]
            md_rows = ["| " + " | ".join(r) + " |" for r in tbl]
            lines.append("[CONTEXT_TABLE]\n" + "\n".join(md_rows))
        for q in part.get("questions", []):
            qline = f"[Q{q['no']}] {q['question']}"
            lines.append(qline)
            stream.append({
                "id": f"q{q['no']}", "grid_pos": f"R{q['no']}C1", "type": "QUESTION",
                "text": q["question"], "question_no": q["part_q_no"],
            })
            for i, opt in enumerate(q.get("options", []), 1):
                lines.append(f"  [OPT] {opt}")
                stream.append({
                    "id": f"q{q['no']}_opt{i}", "grid_pos": f"R{q['no']}C{i+1}",
                    "type": "CHOICE", "text": opt,
                })
            if q.get("has_image"):
                lines.append("  [IMAGE]")
                stream.append({
                    "id": f"q{q['no']}_img", "grid_pos": f"R{q['no']}C0",
                    "type": "IMAGE", "text": "[[IMAGE:q{}_img]]".format(q["no"]),
                })
    return "\n".join(lines), stream


def _build_lesson_plan_prompt_text(sections: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]]]:
    lines: List[str] = []
    stream: List[Dict[str, Any]] = []
    for i, sec in enumerate(sections):
        header = f"[SECTION:{sec['section_key']}] {sec['title']}"
        lines.append(header)
        lines.append(sec["content_markdown"])
        stream.append({
            "id": f"sec{i}", "grid_pos": f"R{i}C1", "type": "SECTION",
            "text": sec["title"] + "\n" + sec["content_markdown"],
        })
    return "\n".join(lines), stream


def docx_to_payload(
    file_path: str,
    mode: str = "exam",
    image_handler: Optional[Any] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Convert a .docx file into the standard KRU payload contract.

    Returns ``(payload_to_llm, filtered_out_data)`` matching
    ``process_pdf_to_payload`` so the downstream LLM/OBEC/save pipeline does
    not need to know whether the source was PDF or DOCX.

    Extra keys (mode-dependent):
        - exam mode:        ``payload_to_llm["structured_json"]`` (Decision A1)
        - lesson_plan mode: ``payload_to_llm["sections"]`` (Decision B1)

    When ``image_handler`` is provided (e.g. from
    ``image_assets.build_optimized_image_handler``), images are written to
    disk as optimized files and the payload references them by path
    instead of embedding base64 blobs.
    """
    source_file = Path(file_path).name
    raw_html, raw_text = docx_to_html(file_path, image_handler=image_handler)

    if mode == "exam":
        structured = parse_exam_structure(raw_html)
        prompt_text, stream = _build_exam_prompt_text(structured)
        layout = _detect_layout_type(structured)
        payload = {
            "source_file": source_file,
            "layout_type": layout,
            "prompt_ready_text": prompt_text,
            "document_stream": stream,
            "description": "Cleaned DOCX ingestion stream payload for exam logical chunking by LLM.",
            "metadata_schema_version": "1.2-core",
            "structured_json": structured,  # Decision A1
            "parser_version": DOCX_PARSER_VERSION,
        }
    elif mode == "lesson_plan":
        sections = parse_lesson_plan_sections(raw_html)
        prompt_text, stream = _build_lesson_plan_prompt_text(sections)
        payload = {
            "source_file": source_file,
            "layout_type": "MIXED",
            "prompt_ready_text": prompt_text,
            "document_stream": stream,
            "description": "Cleaned DOCX ingestion stream payload for lesson plan parsing by LLM.",
            "metadata_schema_version": "1.2-core",
            "sections": sections,  # Decision B1
            "parser_version": DOCX_PARSER_VERSION,
        }
    else:
        raise ValueError(f"Unknown mode: {mode!r} (expected 'exam' or 'lesson_plan')")

    filtered_out = {
        "filtered_elements": [],
        "raw_telemetry": {},
        "embedded_objects_metadata": {},
        "raw_text": raw_text,
        "description": "DOCX raw text + mammoth HTML retained for diagnostics / round-trip.",
    }
    return payload, filtered_out
