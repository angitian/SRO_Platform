# -*- coding: utf-8 -*-
"""P14 LLM exam verifier — structural validation of extracted exam items.

This module implements the third layer of the P14 three-layer extraction
pipeline. It is invoked AFTER the deterministic parser (Layer 1) and the
metadata regex (Layer 2) have produced ``structured_questions`` and
``declared_meta``. The verifier asks an LLM to validate the structure of
the deterministic questions and return a bounded set of actions
(``ok`` / ``fix`` / ``merge`` / ``split``) keyed by the original question
number. The backend then applies those actions deterministically in
``_apply_verifier_actions`` — the LLM is NEVER allowed to renumber
questions directly.

Design rules (from plan-92aded7d932311d8.md):

1. **qno-invariant**: the LLM references the original ``qno`` from the
   deterministic parser. Renumbering 1..N happens once, at the end, in
   backend code.
2. **Bounded action vocabulary**: only ``ok`` / ``fix`` / ``merge`` /
   ``split``. Free-form question rewriting is rejected.
3. **Non-fatal**: if the LLM call fails, returns invalid JSON, or produces
   a LOW-confidence verdict, the caller falls back to the deterministic
   output and marks the extraction ``needs_review``.
4. **Image preservation**: merged questions union their image lists;
   split questions inherit the parent's images.
5. **Deterministic canonical authority**: the deterministic parser output
   is the source of truth for question identity and numbering. The
   verifier only proposes structural corrections.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# ── Verifier system prompt ─────────────────────────────────────────────────

VERIFIER_SYSTEM_PROMPT = """You are an exam-structure verifier. You receive a list of deterministic-parsed exam questions (each with a qno, question text, and options) plus optional declared metadata (declared_total_items, total_score, duration_minutes).

Your job is to VALIDATE the structure — NOT to re-extract or renumber. You must reference each question by its existing qno. You must NEVER propose new question numbers.

Return a STRICT JSON object only (no markdown fences, no extra text):
{
  "confidence": "HIGH" | "MEDIUM" | "LOW",
  "verifications": [
    {
      "qno": <int>,
      "verdict": "ok" | "fix" | "merge" | "split",
      "reason": "<short reason>",
      "merge_with": [<int>, ...],
      "fixed_question": "<corrected question text, only for verdict=fix>",
      "fixed_options": ["a. ...", "b. ...", ...]
    }
  ],
  "notes": "<optional summary>"
}

Rules:
- verdict "ok": the question is correctly structured. Do not include fixed_question/fixed_options.
- verdict "fix": the question text or options are malformed (e.g. dialogue label leaked into options, option prefix missing). Provide fixed_question and/or fixed_options. Keep the SAME qno.
- verdict "merge": this qno should be merged with the qnos listed in merge_with. The FIRST qno in the merge group (sorted ascending) becomes the canonical qno; the others are dropped. Union their options and images.
- verdict "split": this qno contains multiple questions jammed together. List the split as separate entries with the SAME qno but different fixed_question/fixed_options. The backend will assign new qnos sequentially after the parent.
- You MUST NOT invent new qnos. Only reference existing qnos from the input.
- If declared_total_items is provided and the final count after your actions would not match, set confidence to "MEDIUM" or "LOW" and explain in notes.
- If the structure looks correct, return confidence "HIGH" with verdict "ok" for every question.
"""


# ── Prompt builder ─────────────────────────────────────────────────────────

def _build_verifier_prompt(
    structured_questions: List[Dict[str, Any]],
    declared_meta: Optional[Dict[str, Any]] = None,
) -> str:
    """Build the user prompt for the verifier LLM call.

    Serializes each structured question as ``qno | question | options``
    so the LLM can reference qnos without ambiguity.
    """
    lines: List[str] = []
    if declared_meta:
        lines.append(
            f"Declared metadata: "
            f"declared_total_items={declared_meta.get('declared_total_items')}, "
            f"total_score={declared_meta.get('total_score')}, "
            f"duration_minutes={declared_meta.get('duration_minutes')}"
        )
        lines.append("")
    lines.append("Questions (deterministic parser output):")
    for sq in structured_questions:
        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
        qtext = (sq.get("question") or sq.get("question_text") or "").strip()
        opts = sq.get("options") or []
        opts_str = " | ".join(str(o) for o in opts) if opts else "(no options)"
        lines.append(f"qno={qno}: {qtext[:200]} || options: {opts_str}")
    lines.append("")
    lines.append("Return the JSON verification object now.")
    return "\n".join(lines)


# ── Action applier (pure deterministic, fully testable) ────────────────────

def _apply_verifier_actions(
    structured_questions: List[Dict[str, Any]],
    verifications: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Apply bounded verifier actions to structured questions.

    Returns ``(canonical_questions, summary)`` where:
    - ``canonical_questions`` is the new ordered list with qnos renumbered 1..N
    - ``summary`` contains ``{confidence, final_count, actions_applied, notes}``

    The LLM is never trusted to renumber — this function owns numbering.
    """
    # Index structured questions by qno (prefer ``no``, then ``part_q_no``,
    # then ``global_q``).
    by_qno: Dict[Any, Dict[str, Any]] = {}
    ordered_qnos: List[Any] = []
    for sq in structured_questions:
        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
        if qno is None:
            continue
        if qno not in by_qno:
            by_qno[qno] = sq
            ordered_qnos.append(qno)

    # Group verifications by verdict
    merges: Dict[Any, List[Any]] = {}  # qno -> [qno, ...] to merge into it
    drop_qnos: set = set()
    fixes: Dict[Any, Dict[str, Any]] = {}
    splits: Dict[Any, List[Dict[str, Any]]] = {}
    confidence = "HIGH"
    notes = ""

    for v in verifications or []:
        qno = v.get("qno")
        verdict = v.get("verdict", "ok")
        if qno is None:
            continue
        if verdict == "merge":
            merge_with = v.get("merge_with") or []
            if merge_with:
                # The canonical qno is the smallest in the group (qno + merge_with)
                group = sorted([qno] + list(merge_with))
                canonical = group[0]
                merges[canonical] = group
                for dropped in group[1:]:
                    drop_qnos.add(dropped)
        elif verdict == "fix":
            fixes[qno] = v
        elif verdict == "split":
            splits.setdefault(qno, []).append(v)

    # Build the canonical list in original qno order
    result: List[Dict[str, Any]] = []
    actions_applied = 0

    for qno in ordered_qnos:
        if qno in drop_qnos:
            actions_applied += 1
            continue
        sq = dict(by_qno.get(qno) or {})  # shallow copy

        # Apply fix
        if qno in fixes:
            fx = fixes[qno]
            if fx.get("fixed_question"):
                sq["question"] = fx["fixed_question"]
                actions_applied += 1
            if fx.get("fixed_options"):
                sq["options"] = list(fx["fixed_options"])
                actions_applied += 1

        # Apply merge: union options + images from merged qnos
        if qno in merges:
            group = merges[qno]
            union_opts = list(sq.get("options") or [])
            union_imgs = list(sq.get("images") or [])
            for other in group:
                if other == qno:
                    continue
                other_sq = by_qno.get(other)
                if not other_sq:
                    continue
                for o in other_sq.get("options") or []:
                    if o not in union_opts:
                        union_opts.append(o)
                for img in other_sq.get("images") or []:
                    if img not in union_imgs:
                        union_imgs.append(img)
                # Append the other question's text to the stem
                other_text = (other_sq.get("question") or "").strip()
                if other_text and other_text not in (sq.get("question") or ""):
                    sq["question"] = (sq.get("question") or "") + " " + other_text
            sq["options"] = union_opts
            sq["images"] = union_imgs
            if sq.get("images"):
                sq["has_image"] = True
            actions_applied += 1

        result.append(sq)

        # Apply split: insert split questions right after the parent
        if qno in splits:
            for sp in splits[qno]:
                new_sq = dict(sq)  # inherit images from parent
                if sp.get("fixed_question"):
                    new_sq["question"] = sp["fixed_question"]
                if sp.get("fixed_options"):
                    new_sq["options"] = list(sp["fixed_options"])
                result.append(new_sq)
                actions_applied += 1

    # Renumber 1..N (backend owns numbering — LLM never does this)
    for i, sq in enumerate(result):
        sq["no"] = i + 1
        sq["part_q_no"] = i + 1
        sq["global_q"] = i + 1

    summary = {
        "confidence": confidence,
        "final_count": len(result),
        "actions_applied": actions_applied,
        "notes": notes,
    }
    return result, summary


# ── LLM call wrapper ───────────────────────────────────────────────────────

def _parse_verifier_json(raw: str) -> Optional[Dict[str, Any]]:
    """Parse the verifier LLM response, stripping markdown fences if present."""
    if not raw:
        return None
    text = raw.strip()
    # Strip ```json ... ``` fences
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find the first { ... } block
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                return None
        return None


async def _run_exam_verification(
    llm,
    structured_questions: List[Dict[str, Any]],
    declared_meta: Optional[Dict[str, Any]] = None,
    timeout: float = 60.0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Run the LLM verifier and apply actions.

    Returns ``(canonical_questions, summary)``. On any failure (LLM error,
    invalid JSON, LOW confidence), falls back to the original
    ``structured_questions`` (renumbered 1..N) with ``confidence="LOW"`` and
    ``needs_review=True`` in the summary.

    The caller should check ``summary["confidence"]`` and set
    ``review_status="needs_review"`` when it is "LOW".
    """
    if not structured_questions:
        return [], {"confidence": "HIGH", "final_count": 0, "actions_applied": 0, "notes": "empty"}

    # Fallback: renumber the original structured questions 1..N
    def _fallback(reason: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        result = []
        for i, sq in enumerate(structured_questions):
            nsq = dict(sq)
            nsq["no"] = i + 1
            nsq["part_q_no"] = i + 1
            nsq["global_q"] = i + 1
            result.append(nsq)
        return result, {
            "confidence": "LOW",
            "final_count": len(result),
            "actions_applied": 0,
            "notes": f"verifier fallback: {reason}",
            "needs_review": True,
        }

    try:
        user_prompt = _build_verifier_prompt(structured_questions, declared_meta)
        raw = await llm.chat(
            messages=[
                {"role": "system", "content": VERIFIER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            timeout=timeout,
            max_output_tokens=4000,
            temperature=0.2,
        )
    except Exception as e:
        logger.warning("KRU: verifier LLM call failed (non-fatal): %s", e)
        return _fallback(f"LLM error: {e}")

    parsed = _parse_verifier_json(raw or "")
    if not parsed or not isinstance(parsed, dict):
        logger.warning("KRU: verifier returned invalid JSON (non-fatal)")
        return _fallback("invalid JSON")

    verifications = parsed.get("verifications") or []
    confidence = (parsed.get("confidence") or "LOW").upper()
    notes = parsed.get("notes") or ""

    # Validate qno set: every verification qno must exist in the input
    input_qnos = set()
    for sq in structured_questions:
        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
        if qno is not None:
            input_qnos.add(qno)
    for v in verifications:
        vq = v.get("qno")
        if vq is not None and vq not in input_qnos:
            logger.warning("KRU: verifier referenced unknown qno=%s — rejecting (non-fatal)", vq)
            return _fallback(f"unknown qno {vq} in verifier output")

    canonical, summary = _apply_verifier_actions(structured_questions, verifications)
    summary["confidence"] = confidence
    summary["notes"] = notes
    if confidence == "LOW":
        summary["needs_review"] = True

    logger.info(
        "KRU: verifier done - confidence=%s, final_count=%d, actions=%d, notes=%s",
        confidence, summary["final_count"], summary["actions_applied"], notes[:100],
    )
    return canonical, summary


# ── Align LLM items to canonical questions ─────────────────────────────────

def _align_items_to_canonical(
    llm_items: List[Dict[str, Any]],
    canonical_questions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Align LLM-extracted items to the verifier-canonical question list.

    The canonical questions (from Layer 1 + Layer 3) are authoritative for
    numbering and identity. For each canonical question, we look for a
    matching LLM item (by question number or text hash) and reuse its
    ``correct_answer`` / ``bloom_level`` / ``difficulty_level`` /
    ``suggested_indicators``. Canonical questions with no LLM match become
    fallback items (``correct_answer=None``, ``_reconciled_fallback=True``).

    This extends ``_reconcile_exam_items_with_structured`` to work with
    verifier-canonical questions instead of raw structured questions.
    """
    if not canonical_questions:
        return list(llm_items or [])

    # Index LLM items by question_number and by question_body_hash
    llm_by_qno: Dict[Any, Dict[str, Any]] = {}
    llm_by_hash: Dict[str, Dict[str, Any]] = {}
    for it in llm_items or []:
        qno = it.get("question_number")
        if qno is not None and qno not in llm_by_qno:
            llm_by_qno[qno] = it
        qhash = it.get("question_body_hash")
        if qhash:
            llm_by_hash[qhash] = it

    import hashlib

    result: List[Dict[str, Any]] = []
    for i, cq in enumerate(canonical_questions):
        qno = i + 1  # canonical numbering
        q_body = (cq.get("question") or cq.get("question_text") or "").strip()
        q_hash = hashlib.sha256(q_body.encode("utf-8")).hexdigest() if q_body else None
        opts = cq.get("options") or []
        choices: Dict[str, str] = {}
        if isinstance(opts, list):
            keys = ["A", "B", "C", "D", "E", "F", "G", "H"]
            for j, opt in enumerate(opts):
                if j >= len(keys):
                    break
                clean = re.sub(r"^\s*[a-zA-Z]\s*[\.\)]\s*", "", str(opt))
                choices[keys[j]] = clean
        elif isinstance(opts, dict):
            choices = {str(k): str(v) for k, v in opts.items()}

        imgs = cq.get("images") or []

        # Try to match an LLM item: by hash first (most reliable), then by
        # the original qno stored on the canonical question.
        matched = None
        if q_hash and q_hash in llm_by_hash:
            matched = llm_by_hash[q_hash]
        else:
            orig_qno = cq.get("no") or cq.get("part_q_no") or cq.get("global_q")
            if orig_qno is not None and orig_qno in llm_by_qno:
                matched = llm_by_qno[orig_qno]

        if matched:
            item = dict(matched)
            item["question_number"] = qno
            item["question_text"] = q_body
            item["question_body"] = q_body
            item["question_body_hash"] = q_hash
            item["choices"] = choices
            # Preserve images from canonical (union with LLM if any)
            item["images"] = list(set((matched.get("images") or []) + imgs))
            result.append(item)
        else:
            # Fallback: no LLM match → correct_answer=None, needs_review
            result.append({
                "question_number": qno,
                "question_text": q_body,
                "question_body": q_body,
                "question_body_hash": q_hash,
                "choices": choices,
                "choices_reference": cq.get("choices_reference"),
                "correct_answer": None,
                "question_type": "multiple_choice",
                "max_score": 1.0,
                "bloom_level": None,
                "difficulty_level": None,
                "suggested_indicators": [],
                "associated_objects": cq.get("associated_objects", []),
                "confidence": "LOW",
                "images": imgs,
                "_reconciled_fallback": True,
            })

    return result
