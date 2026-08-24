# -*- coding: utf-8 -*-
"""Render cleaned .docx output from extracted exam items (P5).

Port of ``renderToDocx`` from the `sro exam` POC (JS `docx` lib) to
python-docx: title, instructions, parts with passages/context tables, and
per-question body + options (rendered in a borderless 2-column table),
matching the POC's clean output format.

Used by:
- POST /kru/exam-items/export-docx — export extracted items from the DB
- the docx round-trip flow (teacher edits in Word → re-import → merge)
"""

from __future__ import annotations

import base64
import io
import logging
from typing import Any, Dict, List, Optional

from docx.shared import Inches, Pt

logger = logging.getLogger(__name__)

FONT_NAME = "TH Sarabun PSK"


def _add_image(doc, b64_or_url: Optional[str], width_px: int = 250, height_px: int = 180) -> None:
    """Add an image paragraph from base64 data (or skip gracefully)."""
    if not b64_or_url:
        return
    try:
        import fitz  # only needed for URL/path images
    except ImportError:
        fitz = None
    try:
        data = None
        if isinstance(b64_or_url, str) and b64_or_url.startswith("data:"):
            header, _, b64 = b64_or_url.partition(",")
            data = base64.b64decode(b64)
        elif isinstance(b64_or_url, str) and b64_or_url.startswith("http"):
            if fitz is None:
                logger.warning("PyMuPDF not installed; cannot fetch remote image")
                return
            import urllib.request
            data = urllib.request.urlopen(b64_or_url, timeout=15).read()
        if data is None:
            return
        doc.add_picture(io.BytesIO(data), width=Inches(width_px / 96.0))
        doc.paragraphs[-1].alignment = 1  # CENTER
    except Exception as e:
        logger.warning("Could not render image: %s", e)


def _add_options_table(doc, options: List[str]) -> None:
    """Render options in a borderless 2-column table (POC style)."""
    if not options:
        return
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn

    rows = []
    for i in range(0, len(options), 2):
        rows.append([options[i], options[i + 1] if i + 1 < len(options) else ""])

    table = doc.add_table(rows=len(rows), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(rows):
        for ci, text in enumerate(row):
            cell = table.cell(ri, ci)
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(text)
            run.font.name = FONT_NAME
            run.font.size = Pt(12)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            # borderless
            tc_pr = cell._tc.get_or_add_tcPr()
            borders = tc_pr.makeelement(qn("w:tcBorders"), {})
            for side in ("top", "left", "bottom", "right"):
                el = tc_pr.makeelement(qn(f"w:{side}"), {"val": "nil"})
                borders.append(el)
            tc_pr.append(borders)


def _render_question(doc, qno, question: str, images: List[str], options: List[str]) -> None:
    """Render one question: bold number + body, images, options table."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(5)
    run_no = p.add_run(f"{qno}. ")
    run_no.bold = True
    run_no.font.name = FONT_NAME
    run_no.font.size = Pt(13)
    run_body = p.add_run(question or "")
    run_body.font.name = FONT_NAME
    run_body.font.size = Pt(13)

    for img in images[:3]:
        _add_image(doc, img)

    if options:
        _add_options_table(doc, options)


def export_exam_docx(
    title: str = "ชุดข้อสอบ",
    instructions: str = "",
    parts: Optional[List[Dict[str, Any]]] = None,
    questions: Optional[List[Dict[str, Any]]] = None,
) -> bytes:
    """Build a clean .docx and return its bytes.

    Args:
        title: exam title.
        instructions: ข้อชี้แจง (rubric) text.
        parts: structured parts [{part_no, part_title, instructions,
               passage_or_context, context_table, questions:[...]}].
        questions: flat questions [{no, question_body, choices, images}]
                   used when parts is None.

    Returns the .docx file bytes (ready to send as a download).
    """
    from docx import Document

    doc = Document()
    # A4-ish margins
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Title
    if title:
        p = doc.add_paragraph()
        p.alignment = 1  # CENTER
        run = p.add_run(title)
        run.bold = True
        run.font.name = FONT_NAME
        run.font.size = Pt(16)

    # Instructions
    if instructions:
        p = doc.add_paragraph()
        run = p.add_run(instructions)
        run.italic = True
        run.font.name = FONT_NAME
        run.font.size = Pt(12)

    # Parts (POC structure) or flat questions
    if parts:
        for part in parts:
            header = part.get("part_title") or f"Part {part.get('part_no')}"
            if part.get("instructions"):
                header = f"{header} : {part['instructions']}"
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(15)
            run = p.add_run(header)
            run.bold = True
            run.font.name = FONT_NAME
            run.font.size = Pt(14)

            passage = part.get("passage_or_context")
            if passage:
                for line in passage.split("\n"):
                    p = doc.add_paragraph()
                    run = p.add_run(line)
                    run.italic = True
                    run.font.name = FONT_NAME
                    run.font.size = Pt(12)

            ctx_table = part.get("context_table")
            if ctx_table:
                rows = len(ctx_table)
                cols = max((len(r) for r in ctx_table), default=1)
                table = doc.add_table(rows=rows, cols=cols)
                table.style = "Table Grid"
                for ri, row in enumerate(ctx_table):
                    for ci, text in enumerate(row):
                        cell = table.cell(ri, ci)
                        cell.text = ""
                        p = cell.paragraphs[0]
                        run = p.add_run(text)
                        run.font.name = FONT_NAME
                        run.font.size = Pt(12)
                        if ri == 0:
                            run.bold = True

            for q in part.get("questions", []):
                _render_question(
                    doc,
                    q.get("part_q_no") or q.get("no"),
                    q.get("question") or q.get("question_body"),
                    q.get("images") or ([q["image_base64"]] if q.get("image_base64") else []),
                    q.get("options") or q.get("choices") or [],
                )
    else:
        for q in questions or []:
            _render_question(
                doc,
                q.get("no") or q.get("question_no"),
                q.get("question") or q.get("question_body"),
                q.get("images") or ([q["image_base64"]] if q.get("image_base64") else []),
                q.get("options") or q.get("choices") or [],
            )

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
