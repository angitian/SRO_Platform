# -*- coding: utf-8 -*-
"""Deterministic exam-parsing core — Phase 3 zero-base rewrite.

First-principles replacement for the coordinate-tagged prompt stream that the
spatial-graph / docx payloads currently send to the LLM. The old
``[R1C1] [HEADER] text`` prefix on every line is noise: the grid coordinate
and block type are reconstructed trivially (row = line index, type = inferred
from content) and the LLM is told to ignore them. Stripping them cuts prompt
tokens immediately with zero behavior change, and the same reading-order text
feeds a deterministic regex segmenter so more exams never need the LLM for
structure at all.

Core functions (pure, no I/O):
- strip_grid_tags: remove ``[R#C#] [TYPE] `` prefixes -> clean reading order.
- count_question_numbers: how many numbered questions the regex sees.
- segment_exam: group the stream into part/question/choice records.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

# matches the per-line prefix emitted by spatial_graph.filter_payloads and
# docx_payload: "[R1C1] [HEADER] text" (grid position + block type + space)
_GRID_TAG_RE = re.compile(r"^\[R\d+C\d+\]\s*\[[A-Z_]+\]\s*")

# question-number line: "1. ", "1) ", "ข้อ 1. ", "Question 1: " (Thai or EN)
_QUESTION_RE = re.compile(
    r"^\s*(?:ข้อ\s*|Question\s*|Q\.?\s*)?(\d+)\s*[\.\)\:]\s*(.*)", re.IGNORECASE
)
# choice line: "a. ", "ก. ", "1. " inside a question block (single letter/digit)
_CHOICE_RE = re.compile(r"^\s*\(?([a-eก-ง1-4])[\.\)\:]\s*(.*)", re.IGNORECASE)
# part marker: "ตอนที่ 1", "Part 1", "Directions"
_PART_RE = re.compile(r"^\s*(?:Part\s*\d+|ตอนที่\s*\d+|Part\s*[IVX]+)", re.IGNORECASE)


def strip_grid_tags(stream: str) -> str:
    """Remove ``[R#C#] [TYPE] `` prefixes, keeping the reading order intact.

    >>> strip_grid_tags("[R1C1] [HEADER] 1. hello\\n[R2C1] [QUESTION_AREA] a. x")
    '1. hello\\na. x'
    """
    out = []
    for line in stream.split("\n"):
        stripped = _GRID_TAG_RE.sub("", line)
        out.append(stripped)
    return "\n".join(out)


def count_question_numbers(stream: str) -> int:
    """Count distinct question numbers seen in the (tag-stripped) stream."""
    nums = set()
    for line in stream.split("\n"):
        m = _QUESTION_RE.match(line.strip())
        if m:
            nums.add(int(m.group(1)))
    return len(nums)


def segment_exam(stream: str) -> Dict[str, Any]:
    """Deterministic grouping of the reading-order stream.

    Returns:
        {
          "parts": [...],                 # part markers found (titles)
          "questions": [{"number", "body", "choices"}],  # best-effort grouping
          "unparsed_lines": [...],        # lines not consumed by any group
          "coverage": float,              # fraction of question lines grouped
        }
    """
    lines = [ln.rstrip() for ln in stream.split("\n") if ln.strip()]
    parts: List[str] = []
    questions: List[Dict[str, Any]] = []
    unparsed: List[str] = []
    current: Dict[str, Any] | None = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if _PART_RE.match(line):
            if current and (current.get("body") or current.get("choices")):
                questions.append(current)
            parts.append(line)
            current = None
            continue
        qm = _QUESTION_RE.match(line)
        if qm:
            if current and (current.get("body") or current.get("choices")):
                questions.append(current)
            current = {"number": int(qm.group(1)), "body": qm.group(2).strip(), "choices": []}
            continue
        cm = _CHOICE_RE.match(line)
        if cm and current is not None:
            current["choices"].append(line.strip())
            continue
        if current is not None and len(current.get("choices", [])) == 0:
            # continuation of the current question body
            current["body"] = (current.get("body", "") + " " + line).strip()
            continue
        unparsed.append(line)

    if current and (current.get("body") or current.get("choices")):
        questions.append(current)

    question_lines = sum(
        1 for ln in lines if _QUESTION_RE.match(ln.strip())
    )
    grouped = len(questions)
    coverage = (grouped / question_lines) if question_lines else 1.0

    return {
        "parts": parts,
        "questions": questions,
        "unparsed_lines": unparsed,
        "coverage": round(coverage, 3),
    }
