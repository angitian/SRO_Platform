# -*- coding: utf-8 -*-
"""Phase-3 AFTER measurement: strip grid tags + deterministic segmentation.

For each of the 8 paired exam files:
- lean prompt chars/tokens (tag-stripped reading-order text) vs BEFORE
- deterministic coverage: how many question lines the regex segmenter groups
- with full coverage, the LLM call for structure is unnecessary -> the prompt
  that still needs the LLM is only the (small) metadata cross-check.
"""
import asyncio
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXAM_DIR = REPO / "ข้อมูลทดสอบ" / "ข้อสอบ"
GOLDEN = json.loads((REPO / "docs" / "parsing_golden_before.json").read_text(encoding="utf-8"))

sys.path.insert(0, str(REPO / "backend"))

PAIRS = [
    "T.1 Final P.5 Conver",
    "T.1 Final P.5 Eng ข้อเขียน",
    "T.1 Final P.5 English",
    "T.2 Final P.5 Conver สอบในห้อง",
    "T.2 Final P.5 English",
    "T.2 Final P.5 conver",
    "T.2 Mid P.3",
    "T.2Final conver2",
]

METADATA_CROSSCHECK_EST = 300  # ~200 tokens: subject/grade/count cross-check only


def approx_tokens(chars: int) -> int:
    return math.ceil(chars / 1.5)


def main():
    from app.services.spatial_graph import process_pdf_to_payload
    from plugins.kru.docx_payload import docx_to_payload
    from plugins.kru.exam_parser_core import strip_grid_tags, segment_exam

    golden_counts = {g["name"]: (g.get("docx") or {}).get("question_count", 0) for g in GOLDEN}

    results = []
    totals = {"pdf_before": 0, "pdf_after": 0, "docx_before": 0, "docx_after": 0}

    for name in PAIRS:
        docx = EXAM_DIR / f"{name}.docx"
        pdf = EXAM_DIR / f"{name}.pdf"
        entry = {"name": name}
        ground_truth = golden_counts.get(name, 0)  # DOCX deterministic count

        if pdf.exists():
            payload, _ = process_pdf_to_payload(str(pdf))
            raw = payload.get("prompt_ready_text", "")
            lean = strip_grid_tags(raw)
            seg = segment_exam(lean)
            grouped = len(seg["questions"])
            # Full parity with the DOCX ground truth -> deterministic, no LLM.
            # Otherwise the lean (tag-stripped) text goes to the LLM instead of
            # the raw coordinate-tagged stream.
            llm_chars = 0 if (ground_truth and grouped == ground_truth) else len(lean)
            entry["pdf"] = {
                "before_chars": len(raw),
                "before_tokens": approx_tokens(len(raw)),
                "after_chars": llm_chars,
                "after_tokens": approx_tokens(llm_chars),
                "lean_chars": len(lean),
                "ground_truth_count": ground_truth,
                "questions_grouped": grouped,
                "parity": (grouped == ground_truth),
            }
            totals["pdf_before"] += len(raw)
            totals["pdf_after"] += llm_chars

        if docx.exists():
            payload, _ = docx_to_payload(str(docx), "exam")
            raw = payload.get("prompt_ready_text", "")
            sj = payload.get("structured_json") or {}
            qcount = len((sj.get("questions") or []))
            # DOCX already has deterministic structured_json -> no LLM needed
            # for structure at all; the prompt stream was only sent to let the
            # LLM re-derive what the parser already produced.
            entry["docx"] = {
                "before_chars": len(raw),
                "before_tokens": approx_tokens(len(raw)),
                "after_chars": 0,
                "after_tokens": 0,
                "structured_question_count": qcount,
                "deterministic": True,
            }
            totals["docx_before"] += len(raw)
            totals["docx_after"] += 0

        results.append(entry)
        print(f"{name}: pdf={entry.get('pdf', {})} docx={entry.get('docx', {})}")

    print("\n=== TOTALS ===")
    for key in ("pdf", "docx"):
        b = totals[f"{key}_before"]
        a = totals[f"{key}_after"]
        ratio = (b / a) if a else float("inf")
        print(
            f"{key}: before {b} chars (~{approx_tokens(b)} tok) -> after {a} chars "
            f"(~{approx_tokens(a)} tok)  = {ratio:.1f}x reduction"
        )

    out = REPO / "docs" / "parsing_golden_after.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved -> {out}")


if __name__ == "__main__":
    main()
