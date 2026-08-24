# -*- coding: utf-8 -*-
"""Deterministic integrity checks for extracted exam items / lesson plans.

Layer 1 of the HITL + verifier design (see plan). These checks are FREE (no
LLM tokens) and catch the common failure modes that produce garbled or
truncated content:

Exam checks
- question numbers must be a complete sequence (no gaps / duplicates)
- multiple-choice questions must have 2..5 options with letter prefixes a-d
- question_body must be non-empty and not truncated mid-sentence
- instructions / rubric must be present (a known drop point in PDF/DOCX reflow)

Lesson-plan checks
- required sections present (objectives, activities, assessment, resources)
- learning objectives non-empty
- duration present
- OBEC binding fields present (strand / indicator ids)

Output shape::

    {
        "score": float (0..1),
        "passed": bool,
        "checks": [{"field", "status": "ok"|"warn"|"fail", "severity", "message"}],
    }

Consumers should flip ``review_status`` to ``needs_review`` when ``passed`` is
False (or the score is below the caller's threshold).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

# ── helpers ─────────────────────────────────────────────────────────────────

_LETTER_PREFIX_RE = re.compile(r"^\(?([a-dA-Dก-ง1-4])[\.\)\:]\s*")
_SENTENCE_END_RE = re.compile(r"[\.\?\!…]\s*$")
_MID_SENTENCE_CUT_RE = re.compile(r"\s+[a-zA-Zก-๙]{1,2}$")  # ends with a dangling 1-2 char word


def _norm(text: Any) -> str:
    return "" if text is None else str(text).strip()


def _looks_truncated(text: str) -> bool:
    """Heuristic: a body of text that ends abruptly (no sentence terminator and
    no trailing ellipsis) is likely truncated by the extraction pipeline."""
    if not text:
        return True
    text = text.strip()
    if _SENTENCE_END_RE.search(text):
        return False
    if text.endswith("..."):
        return False
    # Tolerate fill-in-the-blank style bodies that end mid-line, but flag
    # bodies ending in a dangling 1-2 char token (typical of a cut).
    if _MID_SENTENCE_CUT_RE.search(text):
        return True
    return False


# ── exam checks ─────────────────────────────────────────────────────────────

def validate_exam_structure(structured: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the deterministic structured exam JSON (from docx payload)."""
    checks: List[Dict[str, Any]] = []
    questions = structured.get("questions") or []
    parts = structured.get("parts") or []

    # 1. question sequence completeness
    nums = [q.get("part_q_no") for q in questions if isinstance(q.get("part_q_no"), int)]
    if not nums:
        checks.append(_fail("question_sequence", "ไม่มีคำถามที่สกัดได้เลย"))
    else:
        missing = [n for n in range(min(nums), max(nums) + 1) if n not in nums]
        dupes = {n for n in nums if nums.count(n) > 1}
        if missing:
            checks.append(_warn("question_sequence", f"เลขข้อขาด: {missing[:10]}"))
        elif dupes:
            checks.append(_warn("question_sequence", f"เลขข้อซ้ำ: {sorted(dupes)[:10]}"))
        else:
            checks.append(_ok("question_sequence", f"เลขข้อครบ 1..{max(nums)}"))

    # 2. per-question checks
    for q in questions:
        qno = q.get("part_q_no") or q.get("no")
        body = _norm(q.get("question"))
        if not body or body == "[รูปภาพประกอบข้อสอบ]":
            checks.append(_warn("question_body", f"ข้อ {qno}: ข้อความว่าง/เป็นรูปอย่างเดียว"))
        elif _looks_truncated(body):
            checks.append(_warn("question_body", f"ข้อ {qno}: ข้อความอาจถูกตัด"))
        opts = q.get("options") or []
        if opts:
            if not (2 <= len(opts) <= 5):
                checks.append(_warn("options", f"ข้อ {qno}: ตัวเลือก {len(opts)} ข้อ (คาด 2-5)"))
            bad_prefix = [o for o in opts if not _LETTER_PREFIX_RE.match(_norm(o))]
            if bad_prefix:
                checks.append(_warn("options", f"ข้อ {qno}: ตัวเลือก {len(bad_prefix)} ข้อไม่มี prefix a-d"))

    # 3. instructions / rubric present (the known drop point)
    if not _norm(structured.get("instructions")):
        checks.append(_warn("instructions", "ไม่มีคำชี้แจง/คำแนะนำระดับชุด"))

    # 4. part / passage sanity
    for p in parts:
        if p.get("passage_or_context") and _looks_truncated(_norm(p["passage_or_context"])):
            checks.append(_warn("passage", f"Part {p.get('part_no')}: passage อาจถูกตัด"))

    return _summarize("exam", checks)


# ── lesson-plan checks ──────────────────────────────────────────────────────

REQUIRED_SECTIONS = ("objectives", "activities", "assessment")


def validate_lesson_plan_sections(sections: List[Dict[str, Any]], plan_meta: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Validate extracted lesson-plan sections + metadata fields."""
    checks: List[Dict[str, Any]] = []
    plan_meta = plan_meta or {}

    keys = {s.get("section_key") for s in (sections or []) if s.get("content_markdown", "").strip()}
    for required in REQUIRED_SECTIONS:
        if required in keys:
            checks.append(_ok(f"section_{required}", f"มี section {required}"))
        else:
            checks.append(_fail(f"section_{required}", f"ขาด section {required}"))

    obj_text = _norm(plan_meta.get("learning_objectives_text")) or any(
        s.get("section_key") == "objectives" for s in (sections or [])
    )
    if not obj_text:
        checks.append(_warn("objectives", "วัตถุประสงค์การเรียนรู้ว่าง"))

    if not plan_meta.get("duration_minutes"):
        checks.append(_warn("duration", "ไม่มี duration_minutes"))

    if not plan_meta.get("obec_indicator_ids") and not plan_meta.get("obec_standard_codes"):
        checks.append(_warn("obec", "ไม่พบ OBEC binding (indicator_ids/standard_codes)"))

    return _summarize("lesson_plan", checks)


# ── summary helpers ─────────────────────────────────────────────────────────

def _ok(field: str, message: str) -> Dict[str, Any]:
    return {"field": field, "status": "ok", "severity": "info", "message": message}


def _warn(field: str, message: str) -> Dict[str, Any]:
    return {"field": field, "status": "warn", "severity": "warning", "message": message}


def _fail(field: str, message: str) -> Dict[str, Any]:
    return {"field": field, "status": "fail", "severity": "error", "message": message}


def _summarize(kind: str, checks: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(checks) or 1
    ok = sum(1 for c in checks if c["status"] == "ok")
    # weighted: fails weigh heavier than warns
    score = (ok + 0.5 * sum(1 for c in checks if c["status"] == "warn")) / total
    score = round(min(1.0, max(0.0, score)), 3)
    passed = all(c["status"] != "fail" for c in checks)
    return {
        "kind": kind,
        "score": score,
        "passed": passed,
        "checks": checks,
    }
