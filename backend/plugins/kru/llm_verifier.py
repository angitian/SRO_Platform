# -*- coding: utf-8 -*-
"""Layer-2 LLM verifier for extracted exam/lesson-plan content.

Design (plan-92aded7d932311d8, Layer 2):
- Layer 1 (deterministic, free) runs first — see extraction_validator.py.
- The LLM verifier is invoked only for content Layer 1 flagged, or for the
  known-fragile fields (instructions/rubric). It compares the structured
  extraction against the source-derived reference and returns either
  ``{"verified": true}`` (use as-is) or ``{"verified": false, "issues": [...]}``
  with corrected values.

Corrections are NEVER auto-applied — they are shown to the human reviewer for
confirmation before commit (HITL principle).
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from .extraction_validator import validate_exam_structure, validate_lesson_plan_sections

logger = logging.getLogger(__name__)

VERIFIER_SYSTEM_PROMPT = """You are a strict extraction-quality verifier for a Thai education platform.

You receive:
1. REFERENCE — raw text extracted from the source document (may contain
   layout noise, but is the ground truth for content).
2. EXTRACTED — a structured representation produced by a parser (JSON).

Your job: check whether the EXTRACTED content faithfully preserves the
REFERENCE content — no missing questions/options, no truncated or garbled
sentences, no corrupted rubric/instructions text.

Respond with STRICT JSON only, one of:

{"verified": true}

or

{"verified": false, "issues": [
  {"field": "questions[3].question_body", "path": "questions.3.question_body",
   "corrected_value": "the corrected text", "reason": "ข้อความถูกตัดกลางประโยค"}
]}

Rules:
- verified=true ONLY if every question, choice, passage, and the
  instructions/rubric are complete and faithful.
- Do NOT correct grammar or spelling that is faithfully copied from the
  source. Only report content that is LOST, TRUNCATED, or GARBLED.
- For each issue give the exact corrected_value so a human can review.
- Never invent content that is not in the REFERENCE.
"""


def _build_verifier_prompt(structured: Dict[str, Any], raw_text: str) -> str:
    """Compact prompt: reference text + extracted structure as JSON."""
    reference = (raw_text or "")[:12000]
    extracted_json = json.dumps(structured, ensure_ascii=False)[:12000]
    return (
        "REFERENCE (raw source text):\n"
        f"{reference}\n\n"
        "EXTRACTED (structured JSON):\n"
        f"{extracted_json}\n\n"
        "Check fidelity and return the verifier JSON per the system prompt."
    )


def parse_verifier_response(raw: str) -> Dict[str, Any]:
    """Parse the LLM verifier response (strips markdown fences)."""
    text = (raw or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to salvage a JSON object from the first { to the last }
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
        logger.warning("LLM verifier returned unparseable response: %.200s", text)
        return {"verified": False, "parse_error": True}


async def verify_extraction(
    llm,
    structured: Dict[str, Any],
    raw_text: str,
    *,
    max_issues: int = 20,
) -> Dict[str, Any]:
    """Run the LLM verifier against parsed content.

    Args:
        llm: provider instance with .chat(messages, ...) (same as wave-2).
        structured: the deterministic structured exam JSON (structured_json).
        raw_text: raw text extracted from the source (ground truth reference).

    Returns a verification_report dict:
        {verifier: "llm", verified, issues, score, checks: [...]}
    """
    prompt = _build_verifier_prompt(structured, raw_text)
    raw = await llm.chat(
        messages=[
            {"role": "system", "content": VERIFIER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        timeout=60.0,
        max_output_tokens=3000,
        temperature=0.0,
    )
    result = parse_verifier_response(raw)
    issues = result.get("issues") or []
    if result.get("parse_error"):
        issues = [{"field": "*", "path": "*", "corrected_value": None,
                   "reason": "LLM verifier response could not be parsed"}]

    verified = bool(result.get("verified"))
    score = round(1.0 if verified and not issues else max(0.0, 1.0 - len(issues) * 0.2), 3)
    return {
        "verifier": "llm",
        "verified": verified,
        "issues": issues[:max_issues],
        "score": score,
        "checks": [{"field": i.get("field", "*"), "status": "fail" if not verified else "ok",
                    "message": i.get("reason", "")} for i in issues[:max_issues]],
    }


async def verify_exam_with_gate(llm, structured: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """Layer 1 (deterministic) first; LLM only if deterministic flags it.

    Returns {verifier: "deterministic"|"llm", verified, score, issues, checks}.
    """
    layer1 = validate_exam_structure(structured)
    if layer1["passed"] and layer1["score"] >= 0.9:
        return {
            "verifier": "deterministic",
            "verified": True,
            "issues": [],
            "score": layer1["score"],
            "checks": layer1["checks"],
        }
    # Layer 1 flagged → ask LLM for precise repair list
    llm_report = await verify_extraction(llm, structured, raw_text)
    llm_report["checks"] = (layer1["checks"] or []) + (llm_report.get("checks") or [])
    return llm_report


async def verify_lesson_plan_with_gate(llm, sections, plan_meta, raw_text) -> Dict[str, Any]:
    """Layer 1 for lesson plans; LLM only when sections are missing/fragile."""
    layer1 = validate_lesson_plan_sections(sections or [], plan_meta or {})
    if layer1["passed"]:
        return {
            "verifier": "deterministic",
            "verified": True,
            "issues": [],
            "score": layer1["score"],
            "checks": layer1["checks"],
        }
    structured = {"sections": sections or [], "plan_meta": plan_meta or {}}
    llm_report = await verify_extraction(llm, structured, raw_text)
    llm_report["checks"] = (layer1["checks"] or []) + (llm_report.get("checks") or [])
    return llm_report
