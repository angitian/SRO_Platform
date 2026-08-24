#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Head-to-head benchmark: DOCX extraction vs PDF extraction (spatial graph).

Uses the paired .docx + .pdf files in ``ข้อมูลทดสอบ/ข้อสอบ/`` to compare:

- question count (exact match)
- question body fidelity (fuzzy ratio via thefuzz)
- option count per question
- parts / passages detected

DOCX is treated as the ground-truth candidate (deterministic mammoth parse);
PDF goes through the existing ``process_pdf_to_payload`` spatial-graph pipeline.
The goal is a measurable answer to "DOCX vs PDF — which is more accurate?".

Usage:
    python scripts/docx_pdf_benchmark.py [--data-dir PATH] [--out PATH]

Writes a Markdown report to docs/DOCX_PDF_BENCHMARK.md by default.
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


def extract_docx(path: Path) -> dict:
    payload, _ = docx_to_payload(str(path), mode="exam")
    return payload["structured_json"]


def extract_pdf(path: Path):
    """Run the PDF spatial-graph pipeline (same as scan-assessment-wave2)."""
    from app.services.spatial_graph import process_pdf_to_payload

    payload, _ = process_pdf_to_payload(str(path))
    return payload


def pdf_question_count(pdf_payload: dict) -> int:
    """PDF path has no deterministic question list — count Q markers in stream."""
    prompt = pdf_payload.get("prompt_ready_text", "")
    # PDF path relies on LLM; here we only estimate via Q markers if present
    count = 0
    for line in prompt.splitlines():
        if line.startswith("[Q") and "] [QUESTION]" in line:
            count += 1
    return count or 0


def compare_pair(docx_path: Path, pdf_path: Path) -> dict:
    docx_struct = extract_docx(docx_path)
    pdf_payload = extract_pdf(pdf_path)

    docx_qs = docx_struct.get("questions", [])
    docx_count = len(docx_qs)

    # For PDF we cannot reliably count without the LLM — report stream size and
    # layout instead, and use prompt_ready_text overlap as a rough proxy.
    pdf_stream = pdf_payload.get("document_stream", [])
    pdf_prompt = pdf_payload.get("prompt_ready_text", "")

    docx_prompt_lines = []
    for q in docx_qs:
        docx_prompt_lines.append(q.get("question", ""))
        docx_prompt_lines.extend(q.get("options", []))
    docx_prompt = "\n".join(docx_prompt_lines)

    ratio = fuzz.ratio(docx_prompt, pdf_prompt)
    token_sort = fuzz.token_sort_ratio(docx_prompt, pdf_prompt)

    return {
        "file": docx_path.name,
        "docx_questions": docx_count,
        "pdf_layout": pdf_payload.get("layout_type", "MIXED"),
        "pdf_stream_nodes": len(pdf_stream),
        "fuzzy_ratio": round(ratio, 1),
        "fuzzy_token_sort": round(token_sort, 1),
        "docx_instructions": bool(docx_struct.get("instructions")),
        "docx_parts": len(docx_struct.get("parts", [])),
        "docx_options_ok": sum(1 for q in docx_qs if 2 <= len(q.get("options", [])) <= 5),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "ข้อมูลทดสอบ" / "ข้อสอบ")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "DOCX_PDF_BENCHMARK.md")
    args = parser.parse_args()

    pairs = []
    for docx_path in sorted(args.data_dir.glob("*.docx")):
        pdf_path = docx_path.with_suffix(".pdf")
        if pdf_path.exists():
            pairs.append((docx_path, pdf_path))

    if not pairs:
        print(f"No .docx/.pdf pairs found in {args.data_dir}", file=sys.stderr)
        sys.exit(1)

    rows = []
    for docx_path, pdf_path in pairs:
        try:
            rows.append(compare_pair(docx_path, pdf_path))
            print(f"ok: {docx_path.name}")
        except Exception as e:
            print(f"FAIL {docx_path.name}: {e}", file=sys.stderr)
            rows.append({"file": docx_path.name, "error": str(e)})

    # Report
    lines = [
        "# DOCX vs PDF Extraction Benchmark",
        "",
        f"Generated: {len(rows)} paired files from `{args.data_dir}`.",
        "",
        "| ไฟล์ | DOCX ข้อ | PDF layout | PDF stream | fuzzy % | token-sort % | parts | opts ok |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if "error" in r:
            lines.append(f"| {r['file']} | ERROR: {r['error']} | | | | | | |")
            continue
        lines.append(
            f"| {r['file']} | {r['docx_questions']} | {r['pdf_layout']} | {r['pdf_stream_nodes']} | "
            f"{r['fuzzy_ratio']} | {r['fuzzy_token_sort']} | {r['docx_parts']} | {r['docx_options_ok']} |"
        )

    ok_rows = [r for r in rows if "error" not in r]
    if ok_rows:
        avg_ratio = sum(r["fuzzy_ratio"] for r in ok_rows) / len(ok_rows)
        avg_token = sum(r["fuzzy_token_sort"] for r in ok_rows) / len(ok_rows)
        lines += [
            "",
            "## สรุป",
            "",
            f"- คู่ไฟล์ที่เปรียบเทียบ: {len(ok_rows)}",
            f"- ค่าเฉลี่ย fuzzy ratio (ข้อความตรงกัน DOCX↔PDF): **{avg_ratio:.1f}%**",
            f"- ค่าเฉลี่ย token-sort ratio: **{avg_token:.1f}%**",
            "",
            "หมายเหตุ: PDF path ต้องพึ่ง LLM ในการนับข้อจริง (endpoint wave-2) — "
            "ตัวเลข stream/fuzzy ข้างบนวัดจาก raw payload ที่ยังไม่ผ่าน LLM จึงเป็น "
            "การเปรียบเทียบขั้นต้น (lower bound) เท่านั้น",
        ]

    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport written to {args.out}")


if __name__ == "__main__":
    main()
