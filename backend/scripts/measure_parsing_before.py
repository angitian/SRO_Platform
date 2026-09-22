# -*- coding: utf-8 -*-
"""Phase-3 BEFORE measurement: run the CURRENT parsing pipeline over the
8 paired DOCX/PDF exam files and record golden output + prompt size.

Output: backend/../docs/parsing_golden_before.json (chars + token estimate
per file, plus DOCX structured_json question hashes for parity tests).

Token estimate is a heuristic: ceil(chars / 1.5) — Thai text averages roughly
1 token per 1.5 chars on Gemini tokenizers; the exact ratio differs per
model, but the before/after comparison is what matters.
"""
import asyncio
import hashlib
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXAM_DIR = REPO / "ข้อมูลทดสอบ" / "ข้อสอบ"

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


def approx_tokens(chars: int) -> int:
    return math.ceil(chars / 1.5)


def main():
    from app.services.spatial_graph import process_pdf_to_payload
    from plugins.kru.docx_payload import docx_to_payload

    results = []

    for name in PAIRS:
        docx = EXAM_DIR / f"{name}.docx"
        pdf = EXAM_DIR / f"{name}.pdf"
        entry = {"name": name}

        # PDF path (current: spatial graph -> prompt for LLM)
        if pdf.exists():
            payload, _ = process_pdf_to_payload(str(pdf))
            text = payload.get("prompt_ready_text", "")
            entry["pdf"] = {
                "prompt_chars": len(text),
                "prompt_tokens_est": approx_tokens(len(text)),
                "layout_type": payload.get("layout_type"),
                "nodes": len(payload.get("document_stream", [])),
                "structured_json_present": bool(payload.get("structured_json")),
            }

        # DOCX path (current: deterministic mammoth parser)
        if docx.exists():
            payload, _ = docx_to_payload(str(docx), "exam")
            text = payload.get("prompt_ready_text", "")
            structured = payload.get("structured_json") or {}
            questions = structured.get("questions") or []
            hashes = []
            numbers = []
            for q in questions:
                # docx_to_payload emits the POC shape: question/no/global_q.
                body = str(q.get("question") or q.get("question_body") or "").strip()
                hashes.append(hashlib.sha256(body.encode("utf-8")).hexdigest())
                numbers.append(q.get("no") or q.get("global_q") or q.get("question_number"))
            entry["docx"] = {
                "prompt_chars": len(text),
                "prompt_tokens_est": approx_tokens(len(text)),
                "layout_type": payload.get("layout_type"),
                "question_count": len(questions),
                "question_numbers": numbers,
                "question_body_hashes": hashes,
                "image_question_count": sum(1 for q in questions if q.get("has_image")),
            }
        results.append(entry)
        print(f"{name}: pdf={entry.get('pdf', {})} docx={entry.get('docx', {})}")

    out = REPO / "docs" / "parsing_golden_before.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    total_pdf_chars = sum(e.get("pdf", {}).get("prompt_chars", 0) for e in results)
    total_docx_chars = sum(e.get("docx", {}).get("prompt_chars", 0) for e in results)
    print(f"\nTOTAL pdf prompt chars: {total_pdf_chars} (~{approx_tokens(total_pdf_chars)} tokens est)")
    print(f"TOTAL docx prompt chars: {total_docx_chars} (~{approx_tokens(total_docx_chars)} tokens est)")
    print(f"Saved -> {out}")


if __name__ == "__main__":
    main()
