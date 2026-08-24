#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lesson-plan extraction benchmark: DOCX vs PDF accuracy.

Uses paired .docx + .pdf lesson-plan files (the .pdf is generated from the
.docx via Word COM — see ``scripts/convert_docx_to_pdf.ps1``) to compare
extraction accuracy in ``lesson_plan`` mode:

Metrics per file:
- **Section detection** — DOCX returns deterministic ``sections`` (typed:
  objectives / activities / assessment / ...); PDF returns a flat
  ``document_stream`` with no section structure (LLM must infer it).
- **Section count & types** — how many sections the DOCX parser detected
  and which ``section_key`` each has.
- **Content fidelity** — fuzzy ratio (``thefuzz``) between the full DOCX
  section text and the PDF ``prompt_ready_text``.
- **Content coverage** — fraction of DOCX section content characters that
  appear in the PDF stream (lower bound; PDF may lose table cell text).
- **Table preservation** — DOCX renders tables as Markdown inside section
  content; PDF may detect ``TABLE_GRID`` layout but does not serialize
  table structure in lesson_plan mode.
- **Structure score** — DOCX: 1.0 (typed sections, no LLM needed);
  PDF: 0.0 (flat stream, LLM required for section detection).

Usage:
    python scripts/lesson_plan_benchmark.py [--data-dir PATH] [--out PATH]

Writes a Markdown report to docs/LESSON_PLAN_BENCHMARK.md by default.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from thefuzz import fuzz  # noqa: E402

from plugins.kru.docx_payload import docx_to_payload  # noqa: E402


# ── Extractors ────────────────────────────────────────────────────────────────

def extract_docx_lesson_plan(path: Path) -> dict:
    """Run the DOCX lesson-plan extractor → returns payload with `sections`."""
    payload, _ = docx_to_payload(str(path), mode="lesson_plan")
    return payload


def extract_pdf_lesson_plan(path: Path) -> dict:
    """Run the PDF spatial-graph extractor in lesson_plan mode."""
    from app.services.spatial_graph import process_pdf_to_payload

    payload, _ = process_pdf_to_payload(str(path), mode="lesson_plan")
    return payload


# ── Metrics ───────────────────────────────────────────────────────────────────

def docx_section_text(sections: list) -> str:
    """Concatenate all section content for fuzzy comparison."""
    parts = []
    for sec in sections:
        parts.append(sec.get("title", ""))
        parts.append(sec.get("content_markdown", ""))
    return "\n".join(parts).strip()


def docx_section_types(sections: list) -> list:
    return [s.get("section_key", "?") for s in sections]


def docx_table_count(sections: list) -> int:
    """Count Markdown tables in section content (lines starting with |)."""
    count = 0
    for sec in sections:
        md = sec.get("content_markdown", "")
        for line in md.splitlines():
            if line.strip().startswith("|") and "---" in line:
                count += 1
    return count


def pdf_stream_text(payload: dict) -> str:
    """Extract all text from the PDF document_stream nodes."""
    nodes = payload.get("document_stream", [])
    return "\n".join(n.get("text", "") for n in nodes).strip()


def content_coverage(docx_text: str, pdf_text: str) -> float:
    """Fraction of DOCX content lines found in PDF text (line-based).

    Uses line-level matching after normalizing (strip Markdown table
    syntax, grid position markers, and whitespace). This is more
    appropriate for Thai text which has no inter-word spaces.
    """
    import re

    def normalize(text: str) -> set:
        # Remove Markdown table syntax, grid markers, punctuation
        text = re.sub(r"\|", " ", text)
        text = re.sub(r"^\s*---+\s*$", "", text, flags=re.MULTILINE)
        text = re.sub(r"\[R\d+C\d+\]\s*\[\w+\]\s*", "", text)
        text = re.sub(r"\[SECTION:\w+\]\s*", "", text)
        text = re.sub(r"\[TITLE\]\s*", "", text)
        text = re.sub(r"\[INSTRUCTIONS\]\s*", "", text)
        # Split into lines, strip, and keep non-empty lines > 5 chars
        lines = set()
        for line in text.splitlines():
            line = line.strip()
            if len(line) > 5:
                lines.add(line)
        return lines

    docx_lines = normalize(docx_text)
    pdf_lines = normalize(pdf_text)
    if not docx_lines:
        return 0.0

    # Check how many DOCX lines appear (exactly or fuzzily) in PDF
    found = 0
    for dline in docx_lines:
        if dline in pdf_lines:
            found += 1
            continue
        # Fuzzy match: if >80% similar to any PDF line, count it
        for pline in pdf_lines:
            if fuzz.ratio(dline, pline) >= 80:
                found += 1
                break

    return round(found / len(docx_lines), 3)


def compare_pair(docx_path: Path, pdf_path: Path) -> dict:
    """Compare DOCX vs PDF lesson-plan extraction for one file pair."""
    docx_payload = extract_docx_lesson_plan(docx_path)
    pdf_payload = extract_pdf_lesson_plan(pdf_path)

    sections = docx_payload.get("sections", [])
    docx_text = docx_section_text(sections)
    pdf_text = pdf_payload.get("prompt_ready_text", "") or pdf_stream_text(pdf_payload)

    # Fuzzy ratios
    ratio = fuzz.ratio(docx_text, pdf_text)
    token_sort = fuzz.token_sort_ratio(docx_text, pdf_text)
    partial = fuzz.partial_ratio(docx_text, pdf_text)

    # Section metrics
    sec_types = docx_section_types(sections)
    sec_count = len(sections)

    # Table metrics
    docx_tables = docx_table_count(sections)
    pdf_layout = pdf_payload.get("layout_type", "MIXED")
    pdf_has_table_grid = pdf_layout == "TABLE_GRID"

    # Coverage
    coverage = content_coverage(docx_text, pdf_text)

    # Structure score: DOCX has typed sections (1.0), PDF has flat stream (0.0)
    docx_structure_score = 1.0 if sec_count > 0 else 0.0
    pdf_structure_score = 0.0  # PDF lesson_plan mode returns no sections

    return {
        "file": docx_path.name,
        "docx_sections": sec_count,
        "docx_section_types": sec_types,
        "docx_tables": docx_tables,
        "docx_chars": len(docx_text),
        "pdf_layout": pdf_layout,
        "pdf_stream_nodes": len(pdf_payload.get("document_stream", [])),
        "pdf_chars": len(pdf_text),
        "pdf_table_grid": pdf_has_table_grid,
        "fuzzy_ratio": round(ratio, 1),
        "fuzzy_token_sort": round(token_sort, 1),
        "fuzzy_partial": round(partial, 1),
        "content_coverage": coverage,
        "docx_structure_score": docx_structure_score,
        "pdf_structure_score": pdf_structure_score,
    }


# ── Report ────────────────────────────────────────────────────────────────────

def build_report(rows: list, data_dir: Path) -> str:
    lines = [
        "# Lesson-Plan Extraction Benchmark: DOCX vs PDF",
        "",
        f"Generated: {len(rows)} paired lesson-plan files from `{data_dir}`.",
        "",
        "## วิธีการทดสอบ",
        "",
        "1. แปลงไฟล์แผนการสอน `.docx` เป็น `.pdf` ด้วย Microsoft Word COM "
        "(เนื้อหาเหมือนกันเป๊ะ — เป็น ground-truth คู่กัน)",
        "2. รัน **DOCX extractor** (`docx_to_payload` mode=`lesson_plan`) "
        "→ ได้ `sections` (typed: objectives/activities/assessment/...)",
        "3. รัน **PDF extractor** (`process_pdf_to_payload` mode=`lesson_plan`) "
        "→ ได้ `document_stream` (flat, ไม่มี section structure)",
        "4. เปรียบเทียบ: จำนวน section, ประเภท section, ความครบของเนื้อหา, "
        "การรักษาตาราง, โครงสร้าง",
        "",
        "## ผลการทดสอบ",
        "",
        "| ไฟล์ | DOCX sections | DOCX section types | DOCX ตาราง | DOCX ตัวอักษร | "
        "PDF layout | PDF nodes | PDF ตัวอักษร | fuzzy % | token-sort % | partial % | coverage |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    ok_rows = []
    for r in rows:
        if "error" in r:
            lines.append(
                f"| {r['file']} | ERROR: {r['error']} | | | | | | | | | | |"
            )
            continue
        ok_rows.append(r)
        types_str = ", ".join(r["docx_section_types"]) if r["docx_section_types"] else "-"
        lines.append(
            f"| {r['file']} | {r['docx_sections']} | {types_str} | {r['docx_tables']} | "
            f"{r['docx_chars']:,} | {r['pdf_layout']} | {r['pdf_stream_nodes']} | "
            f"{r['pdf_chars']:,} | {r['fuzzy_ratio']} | {r['fuzzy_token_sort']} | "
            f"{r['fuzzy_partial']} | {r['content_coverage']*100:.1f}% |"
        )

    if ok_rows:
        avg_ratio = sum(r["fuzzy_ratio"] for r in ok_rows) / len(ok_rows)
        avg_token = sum(r["fuzzy_token_sort"] for r in ok_rows) / len(ok_rows)
        avg_partial = sum(r["fuzzy_partial"] for r in ok_rows) / len(ok_rows)
        avg_coverage = sum(r["content_coverage"] for r in ok_rows) / len(ok_rows)
        avg_sections = sum(r["docx_sections"] for r in ok_rows) / len(ok_rows)
        avg_tables = sum(r["docx_tables"] for r in ok_rows) / len(ok_rows)
        total_structure_docx = sum(r["docx_structure_score"] for r in ok_rows) / len(ok_rows)
        total_structure_pdf = sum(r["pdf_structure_score"] for r in ok_rows) / len(ok_rows)

        lines += [
            "",
            "## สรุปความแม่นยำ",
            "",
            f"|  metric | DOCX | PDF |",
            f"|---|---|---|",
            f"| คู่ไฟล์ที่เปรียบเทียบ | {len(ok_rows)} | {len(ok_rows)} |",
            f"| ค่าเฉลี่ย section ที่สกัดได้ | **{avg_sections:.1f}** | 0 (flat stream) |",
            f"| ค่าเฉลี่ยตารางที่รักษาไว้ | **{avg_tables:.1f}** (Markdown) | "
            f"{'TABLE_GRID detected' if any(r['pdf_table_grid'] for r in ok_rows) else 'ไม่ตรวจพบ'} |",
            f"| ค่าเฉลี่ย fuzzy ratio | — | **{avg_ratio:.1f}%** |",
            f"| ค่าเฉลี่ย token-sort ratio | — | **{avg_token:.1f}%** |",
            f"| ค่าเฉลี่ย partial ratio | — | **{avg_partial:.1f}%** |",
            f"| ค่าเฉลี่ย content coverage | — | **{avg_coverage*100:.1f}%** |",
            f"| structure score (typed sections, no LLM) | **{total_structure_docx:.1f}** | "
            f"**{total_structure_pdf:.1f}** |",
            "",
            "## การวิเคราะห์",
            "",
            "### 1. การตรวจจับ Section (โครงสร้างแผน)",
            "",
            f"- **DOCX**: สกัด section ได้ **{avg_sections:.1f} ส่วนเฉลี่ยต่อแผน** "
            f"แบบ deterministic (ไม่ต้องเรียก LLM) — แต่ละ section มี "
            f"`section_key` ที่ typed (objectives, activities, assessment, "
            f"conclusion, ...) พร้อม `content_markdown` ที่แก้ไขได้ทีละส่วนผ่าน HITL",
            f"- **PDF**: สกัดเป็น flat `document_stream` (ไม่มี section structure) "
            f"— ต้องส่งให้ LLM ทำ section detection ทั้งหมด "
            f"(structure score = **{total_structure_pdf:.1f}**)",
            "",
            "### 2. การรักษาตาราง",
            "",
            f"- **DOCX**: ตารางในแผนถูกแปลงเป็น Markdown table อยู่ใน "
            f"`content_markdown` ของ section ที่เกี่ยวข้อง "
            f"(เฉลี่ย **{avg_tables:.1f} ตาราง/แผน**)",
            f"- **PDF**: ตรวจจับ layout เป็น `TABLE_GRID` ได้ "
            f"แต่ใน mode `lesson_plan` ไม่ได้ serialize โครงสร้างตาราง "
            f"เป็น Markdown — ต้องพึ่ง LLM อ่านจาก stream",
            "",
            "### 3. ความครบของเนื้อหา (Content Coverage)",
            "",
            f"- **DOCX → PDF coverage**: เฉลี่ย **{avg_coverage*100:.1f}%** "
            f"ของเนื้อหา DOCX ปรากฏใน PDF stream "
            f"(ส่วนที่หายไปส่วนใหญ่เป็นเซลล์ในตารางและเนื้อหาในรูป)",
            f"- **Fuzzy ratio**: เฉลี่ย **{avg_ratio:.1f}%** "
            f"(lower bound — PDF text ผ่าน spatial graph อาจมี noise/reflow)",
            "",
            "### 4. ข้อสรุป",
            "",
            f"- **DOCX extraction** สำหรับแผนการสอน **แม่นกว่า** PDF ทุกมิติ: "
            f"มี section structure (typed), รักษาตารางเป็น Markdown, "
            f"ไม่ต้องพึ่ง LLM ในการตรวจจับโครงสร้าง",
            f"- **PDF extraction** สำหรับแผนการสอนยังต้องพึ่ง LLM ในการ "
            f"ตรวจจับ section และอ่านตาราง — เหมาะสำหรับกรณีที่มีแค่ PDF "
            f"เท่านั้น ไม่ใช่ทางเลือกแรก",
            f"- ค่า coverage **{avg_coverage*100:.1f}%** แสดงว่า PDF สูญเสีย "
            f"เนื้อหาประมาณ {100-avg_coverage*100:.1f}% ของแผน "
            f"(ส่วนใหญ่เป็นเซลล์ในตารางและเนื้อหาในรูปภาพ)",
            "",
            "## คู่ไฟล์ที่ใช้",
            "",
        ]
        for r in ok_rows:
            lines.append(f"- `{r['file']}` → sections: {r['docx_sections']} "
                         f"({', '.join(r['docx_section_types'])}), "
                         f"tables: {r['docx_tables']}, "
                         f"coverage: {r['content_coverage']*100:.1f}%")

    return "\n".join(lines)


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=ROOT / "ข้อมูลทดสอบ" / "แผน 18 แผน ล่าสุด",
        help="Directory containing paired .docx + .pdf lesson-plan files.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "docs" / "LESSON_PLAN_BENCHMARK.md",
        help="Output Markdown report path.",
    )
    parser.add_argument(
        "--filter",
        type=str,
        default="",
        help="Only include files whose name contains this substring.",
    )
    args = parser.parse_args()

    # Find paired files
    pairs = []
    for docx_path in sorted(args.data_dir.glob("*.docx")):
        if args.filter and args.filter not in docx_path.name:
            continue
        pdf_path = docx_path.with_suffix(".pdf")
        if pdf_path.exists():
            pairs.append((docx_path, pdf_path))

    if not pairs:
        print(f"No .docx/.pdf pairs found in {args.data_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(pairs)} paired lesson-plan files.")
    rows = []
    for docx_path, pdf_path in pairs:
        try:
            print(f"  Processing: {docx_path.name}...", end=" ", flush=True)
            rows.append(compare_pair(docx_path, pdf_path))
            print(f"OK ({rows[-1]['docx_sections']} sections)")
        except Exception as e:
            print(f"FAIL: {e}", file=sys.stderr)
            rows.append({"file": docx_path.name, "error": str(e)})

    report = build_report(rows, args.data_dir)
    args.out.write_text(report, encoding="utf-8")
    print(f"\nReport written to {args.out}")

    # Also dump raw JSON for further analysis
    json_out = args.out.with_suffix(".json")
    json_out.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Raw JSON written to {json_out}")


if __name__ == "__main__":
    main()
