# -*- coding: utf-8 -*-
"""Heuristic and regex helper functions for KRU extraction."""

import re
import json
import logging
import hashlib
from typing import Dict, Any, Optional, List

from plugins.kru.obec_db import get_indicators as get_obec_indicators
from plugins.kru.schemas import CurriculumAlignmentItem
from plugins.kru._lesson_plan_models import MetadataResult

from ._helpers import _parse_llm_json

logger = logging.getLogger(__name__)


_EXAM_QUESTION_PATTERNS = [
    re.compile(r'^\s*(\d+)\.\s', re.MULTILINE),       # 1. 2. 3.
    re.compile(r'ข้อ\s*(\d+)', re.IGNORECASE),          # ข้อ 1 ข้อ 2
    re.compile(r'Question\s*(\d+)', re.IGNORECASE),     # Question 1
    re.compile(r'\(\s*(\d+)\s*\)'),                     # (1) (2)
]

_EXAM_TITLE_PATTERNS = [
    re.compile(r'(แบบทดสอบ[^;\n]{0,200})'),
    re.compile(r'(ชุดข้อสอบ[^;\n]{0,200})'),
    re.compile(r'(Examination[^;\n]{0,200})', re.IGNORECASE),
    re.compile(r'(Test\s*Paper[^;\n]{0,200})', re.IGNORECASE),
    re.compile(r'(Quiz[^;\n]{0,200})', re.IGNORECASE),
]

def _count_exam_questions(text: str) -> int:
    """Count exam questions using multiple regex patterns. Returns absolute max."""
    max_num = 0
    for pattern in _EXAM_QUESTION_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            nums = [int(m) for m in matches if m.isdigit()]
            if nums:
                max_num = max(max_num, max(nums), len(nums))
    return max_num

def _extract_exam_title(text: str) -> Optional[str]:
    """Extract exam title from text using regex patterns."""
    for pattern in _EXAM_TITLE_PATTERNS:
        m = pattern.search(text)
        if m:
            title = m.group(1).strip()
            if len(title) > 5:
                return title[:300]
    return None

def _detect_is_exam(text: str, total_items: int) -> bool:
    """Heuristic check whether the file is actually an exam/assessment document."""
    text_lower = text.lower()
    strong_exam_markers = [
        "แบบทดสอบ", "ข้อสอบ", "คำชี้แจง", "ให้นักเรียนเลือกคำตอบ",
        "ให้นักเรียนเลือก", "คะแนนเต็ม",
        "choose the correct", "multiple choice", "fill in the blank",
        "choose the best", "circle the correct",
    ]
    for marker in strong_exam_markers:
        if marker in text_lower:
            return True
    non_exam_markers = [
        "แผนการจัดการเรียนรู้", "แผนการสอน",
        "บันทึกหลังสอน", "กิจกรรมการเรียนรู้", "สื่อการเรียนรู้",
        "lesson plan", "unit plan", "lesson planning",
    ]
    for marker in non_exam_markers:
        if marker in text_lower:
            return False
    if total_items >= 3:
        return True
    exam_keywords = [
        "เลือกคำตอบ", "ถูก", "ผิด", "เติม",
        "Answer the question", "Write the answer", "Match the",
    ]
    for kw in exam_keywords:
        if kw.lower() in text_lower:
            return True
    question_marks = text.count("?") + text.count("?")
    if question_marks >= 3:
        return True
    return False

def _build_curriculum_alignment(result: "MetadataResult", subject_th: str) -> Optional[CurriculumAlignmentItem]:
    """Look up OBEC DB using extracted standard code and filter by suggested indicator numbers."""
    if not result.suggested_standard_codes:
        return None
    std_code = result.suggested_standard_codes[0]
    grade = result.grade_label
    if not grade:
        return None
    try:
        inds = get_obec_indicators(subject_area=subject_th, grade_level=grade, standard_code=std_code)
        if not inds:
            return None
        matched = [i for i in inds if i['indicator_number'] in (result.suggested_indicator_numbers or [])]
        if not matched:
            matched = inds
        # Fallback strand: first non-null strand_name in the indicator list
        strand_name = inds[0].get('strand_name')
        if not strand_name:
            strand_name = next((i.get('strand_name') for i in inds if i.get('strand_name')), None)
        if not strand_name:
            logger.warning(
                "_build_curriculum_alignment: strand_name is None for std=%s subject=%s grade=%s",
                std_code, subject_th, grade,
            )
        curriculum_year = inds[0].get('curriculum_year')
        return CurriculumAlignmentItem(
            strand=strand_name,
            standard_code=std_code,
            standard_title=None,
            curriculum_year=curriculum_year,
            indicator_ids=[i['indicator_group_id'] for i in matched],
            indicator_texts=[i.get('indicator_description', '') for i in matched],
        )
    except Exception as e:
        logger.warning("_build_curriculum_alignment failed: %s", e)
        return None

def _extract_teaching_details_regex(text: str) -> Dict[str, Any]:
    """Extract teaching methods, materials and resources using regex patterns."""
    import re as _re
    result = {"teaching_methods": [], "teaching_materials": [], "resources_needed": []}
    text_lower = text.lower()
    
    # 1. Methods
    method_keywords = {
        "บรรยาย": "Lecture (บรรยาย)", "lecture": "Lecture (บรรยาย)",
        "อภิปราย": "Discussion (อภิปรายกลุ่ม)", "discussion": "Discussion (อภิปรายกลุ่ม)",
        "สาธิต": "Demonstration (สาธิต)", "demonstration": "Demonstration (สาธิต)",
        "ทดลอง": "Experiment (ทดลอง/ปฏิบัติการ)", "experiment": "Experiment (ทดลอง/ปฏิบัติการ)",
        "เกม": "Game-based (เกมการเรียนรู้)", "game": "Game-based (เกมการเรียนรู้)",
        "บทบาทสมมติ": "Roleplay (บทบาทสมมติ)", "roleplay": "Roleplay (บทบาทสมมติ)",
        "กรณีศึกษา": "Case Study (กรณีศึกษา)", "case study": "Case Study (กรณีศึกษา)",
        "โครงงาน": "Project-based (โครงงาน)", "project": "Project-based (โครงงาน)",
    }
    for kw, val in method_keywords.items():
        if kw in text_lower:
            result["teaching_methods"].append(val)
            
    # 2. Materials
    material_keywords = ["สื่อ", "สไลด์", "ppt", "powerpoint", "ใบงาน", "ใบความรู้", "วีดีโอ", "video", "youtube", "รูปภาพ"]
    for kw in material_keywords:
        matches = _re.findall(r"([^\\n.]{5,50}" + kw + r"[^\\n.]{0,50})", text_lower)
        for m in matches:
            result["teaching_materials"].append(m.strip())
            
    # 3. Resources
    resource_keywords = ["อุปกรณ์", "เครื่องมือ", "คอมพิวเตอร์", "โปรเจคเตอร์", "กระดาษ", "ดินสอ", "ปากกา", "สี"]
    for kw in resource_keywords:
        matches = _re.findall(r"([^\\n.]{5,50}" + kw + r"[^\\n.]{0,50})", text_lower)
        for m in matches:
            result["resources_needed"].append(m.strip())

    for k in result:
        result[k] = list(dict.fromkeys(result[k]))
    return result

def _extract_duration_regex(text: str) -> Optional[int]:
    """Extract exact total duration in minutes from Thai lesson plan text."""
    try:
        import re as _re
        header_patterns = [
            r"แผนการจัดการเรียนรู้ที่[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*ชั่วโมง",
            r"แผนการจัดการเรียนรู้ที่[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*นาที",
            r"เรื่อง[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*ชั่วโมง",
            r"เรื่อง[^\d]{0,50}?เวลา[^\d]{0,10}?(\d+)\s*นาที",
            r"ระยะเวลาการสอน[^\d]{0,30}?(\d+)\s*นาที",
            r"ระยะเวลาเรียนรู้[^\d]{0,30}?(\d+)\s*นาที",
            r"เวลาเรียน[^\d]{0,30}?(\d+)\s*นาที",
            r"ใช้เวลา[^\d]{0,30}?(\d+)\s*นาที",
            r"duration[^\d]{0,30}?(\d+)\s*นาที",
            r"จำนวนชั่วโมง[^\d]{0,30}?(\d+)\s*นาที",
            r"ระยะเวลาการสอน[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"ระยะเวลาเรียนรู้[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"เวลาเรียน[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"ใช้เวลา[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"duration[^\d]{0,30}?(\d+)\s*ชั่วโมง",
            r"เวลา[^\d]{0,30}?(\d+)\s*ชั่วโมง",
        ]
        for pat in header_patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [int(m.group(1)) for m in matches]
                if "ชั่วโมง" in pat:
                    values = [v * 60 for v in values]
                if "เรื่อง" in pat:
                    selected = min(values)
                else:
                    selected = max(values)
                return selected

        summary_patterns = [
            r"รวม[^\d]{0,10}?(\d+)\s*นาที",
            r"สรุป[^\d]{0,10}?(\d+)\s*นาที",
        ]
        for pat in summary_patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [int(m.group(1)) for m in matches]
                return max(values)

        matches = list(_re.finditer(r"(\d+)\s*นาที", text, _re.IGNORECASE))
        if matches:
            candidates = [int(m.group(1)) for m in matches if int(m.group(1)) >= 30]
            if candidates:
                return max(candidates)
            candidates = [int(m.group(1)) for m in matches if int(m.group(1)) >= 10]
            if candidates:
                return max(candidates)
        return None
    except Exception as e:
        logger.warning("_extract_duration_regex failed: %s", e)
        return None


# ── P14: exam-header metadata extraction ────────────────────────────────────
# These read the exam header (e.g. "จำนวน 40 ข้อ คะแนนเต็ม 40 คะแนน เวลา 40 นาที")
# and return the declared values. Used as a cross-check signal — the displayed
# count is always the actual extracted item count; declared values flag
# mismatches for HITL review.

def _extract_declared_total_items(text: str) -> Optional[int]:
    """Extract the declared total item count from an exam header.

    Matches ``จำนวน 40 ข้อ`` / ``จำนวนข้อ 40`` / ``40 ข้อ`` (Thai) and
    ``40 items`` / ``40 questions`` (English).
    Returns ``None`` if not found.
    """
    try:
        import re as _re
        patterns = [
            r"จำนวน\s*(?:ข้อ)?\s*(\d+)\s*ข้อ",
            r"จำนวนข้อ\s*(\d+)",
            r"(\d+)\s*ข้อ",
            r"(\d+)\s*(?:items|questions)",
        ]
        for pat in patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [int(m.group(1)) for m in matches]
                return max(values)
        return None
    except Exception as e:
        logger.warning("_extract_declared_total_items failed: %s", e)
        return None


def _extract_total_score(text: str) -> Optional[float]:
    """Extract the declared total score from an exam header.

    Matches ``คะแนนเต็ม 40 คะแนน`` / ``เต็ม 40 คะแนน`` / ``40 คะแนน`` (Thai)
    and ``total 40 points`` / ``40 points`` (English).
    Returns ``None`` if not found.
    """
    try:
        import re as _re
        patterns = [
            r"คะแนนเต็ม\s*(\d+(?:\.\d+)?)\s*คะแนน",
            r"เต็ม\s*(\d+(?:\.\d+)?)\s*คะแนน",
            r"คะแนนเต็ม\s*(\d+(?:\.\d+)?)",
            r"(\d+(?:\.\d+)?)\s*คะแนน",
            r"total\s*(\d+(?:\.\d+)?)\s*points",
            r"(\d+(?:\.\d+)?)\s*points",
        ]
        for pat in patterns:
            matches = list(_re.finditer(pat, text, _re.IGNORECASE))
            if matches:
                values = [float(m.group(1)) for m in matches]
                return max(values)
        return None
    except Exception as e:
        logger.warning("_extract_total_score failed: %s", e)
        return None


def _normalize_choices(choices_val) -> dict:
    """Normalize choices from list or dict to dict format."""
    if isinstance(choices_val, list):
        choice_keys = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
        return {choice_keys[i]: v for i, v in enumerate(choices_val) if i < len(choice_keys)} if choices_val else {}
    if not isinstance(choices_val, dict):
        return {}
    return choices_val


def _safe_parse_int(value) -> Optional[int]:
    """Parse an integer from various formats: 1, '1', '1.', 'ข้อ 1', etc."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    # Extract first integer from string
    m = re.search(r'\d+', str(value))
    return int(m.group()) if m else None


def _build_exam_items(questions: list) -> list:
    """Build exam item dicts from LLM-parsed questions."""
    exam_items = []
    for idx, q in enumerate(questions):
        try:
            q_body = str(q.get("question_body", ""))
            q_hash = hashlib.sha256(q_body.strip().encode("utf-8")).hexdigest() if q_body else None
            choices_val = _normalize_choices(q.get("choices"))
            q_no_value = q.get("question_no") or q.get("question_number")
            q_no_int = _safe_parse_int(q_no_value)
            exam_items.append({
                "question_number": q_no_int if q_no_int is not None else (idx + 1),
                "question_text": q_body,
                "question_body": q_body,
                "question_body_hash": q_hash,
                "choices": choices_val,
                "choices_reference": q.get("choices_reference"),
                "correct_answer": q.get("correct_answer"),
                "question_type": str(q.get("question_type", "multiple_choice")),
                "max_score": 1.0,
                "bloom_level": q.get("bloom_level"),
                "difficulty_level": q.get("difficulty_level"),
                "suggested_indicators": [],
                "associated_objects": q.get("associated_objects", []),
                "confidence": q.get("confidence", "MEDIUM"),
            })
        except Exception as e:
            logger.warning(
                "KRU: _build_exam_items dropped question idx=%d: %s | raw_q=%s",
                idx, e, json.dumps(q, ensure_ascii=False)[:300]
            )
    if len(exam_items) == 0 and len(questions) > 0:
        logger.warning(
            "KRU: _build_exam_items produced 0 items from %d questions — all dropped",
            len(questions)
        )
    return exam_items


def _merge_exam_item_images(
    exam_items: List[Dict[str, Any]],
    structured_questions: List[Dict[str, Any]],
) -> int:
    """Merge deterministic parser images into LLM-built exam_items in place.

    The LLM may drop or reorder questions, so we match by index first, then
    fall back to ``question_no`` (``no`` / ``part_q_no`` / ``global_q`` on the
    structured side). Images come from
    ``structured_json.questions[].images`` (paths under ``uploads/images/``).

    Returns the number of items that received images.
    """
    if not structured_questions or not exam_items:
        return 0
    src_by_qno: Dict[Any, Dict[str, Any]] = {}
    for sq in structured_questions:
        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
        if qno is not None and qno not in src_by_qno:
            src_by_qno[qno] = sq
    merged = 0
    for idx, it in enumerate(exam_items):
        src = structured_questions[idx] if idx < len(structured_questions) else None
        if not src:
            qno = it.get("question_number")
            src = src_by_qno.get(qno) if qno is not None else None
        if not src:
            continue
        imgs = src.get("images") or []
        if imgs:
            it["images"] = imgs
            merged += 1
    return merged


def _reconcile_exam_items_with_structured(
    exam_items: List[Dict[str, Any]],
    structured_questions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Reconcile LLM-extracted exam_items with the deterministic parser output.

    The LLM may drop questions (returning fewer than the deterministic parser)
    or duplicate a question number. This helper:

    1. De-duplicates exam_items by ``question_number`` (keeps the first
       occurrence; later duplicates are dropped).
    2. For every structured question whose number (``no`` /
       ``part_q_no`` / ``global_q``) is missing from exam_items, builds a
       fallback item from the structured question (text + options + images).
       These fallback items have ``question_type="multiple_choice"`` and no
       ``correct_answer`` (the LLM did not extract one).
    3. Re-numbers ``question_number`` sequentially 1..N to match the final
       ordered list, and sorts by the original structured ``no``.

    Returns a new list (does not mutate the input). When
    ``structured_questions`` is empty or None, returns ``exam_items``
    unchanged.
    """
    if not structured_questions:
        return list(exam_items or [])

    # Index structured questions by their question number (prefer ``no``,
    # then ``part_q_no``, then ``global_q``).
    structured_by_qno: Dict[Any, Dict[str, Any]] = {}
    ordered_qnos: List[Any] = []
    for sq in structured_questions:
        qno = sq.get("no") or sq.get("part_q_no") or sq.get("global_q")
        if qno is None:
            continue
        if qno not in structured_by_qno:
            structured_by_qno[qno] = sq
            ordered_qnos.append(qno)

    # 1. De-duplicate exam_items by question_number (keep first).
    seen_qnos: set = set()
    deduped: List[Dict[str, Any]] = []
    for it in exam_items:
        qno = it.get("question_number")
        if qno is not None and qno in seen_qnos:
            logger.warning(
                "KRU: reconcile dropped duplicate exam item qno=%s", qno
            )
            continue
        deduped.append(it)
        if qno is not None:
            seen_qnos.add(qno)

    # 2. Add fallback items for structured questions missing from exam_items.
    for qno in ordered_qnos:
        if qno in seen_qnos:
            continue
        sq = structured_by_qno[qno]
        q_body = sq.get("question") or sq.get("question_text") or ""
        opts = sq.get("options") or []
        # Normalize options to dict {A: ..., B: ...} like _build_exam_items.
        choices: Dict[str, str] = {}
        if isinstance(opts, list):
            keys = ["A", "B", "C", "D", "E", "F", "G", "H"]
            for i, opt in enumerate(opts):
                if i >= len(keys):
                    break
                # Strip leading "a. " / "b. " prefixes from the parser.
                clean = re.sub(r"^\s*[a-zA-Z]\s*[\.\)]\s*", "", str(opt))
                choices[keys[i]] = clean
        elif isinstance(opts, dict):
            choices = {str(k): str(v) for k, v in opts.items()}
        q_hash = hashlib.sha256(q_body.strip().encode("utf-8")).hexdigest() if q_body else None
        imgs = sq.get("images") or []
        fallback = {
            "question_number": qno,
            "question_text": q_body,
            "question_body": q_body,
            "question_body_hash": q_hash,
            "choices": choices,
            "choices_reference": sq.get("choices_reference"),
            "correct_answer": None,  # LLM did not extract this
            "question_type": "multiple_choice",
            "max_score": 1.0,
            "bloom_level": None,
            "difficulty_level": None,
            "suggested_indicators": [],
            "associated_objects": sq.get("associated_objects", []),
            "confidence": "LOW",  # fallback item — lower confidence
            "images": imgs,
            "_reconciled_fallback": True,
        }
        deduped.append(fallback)
        seen_qnos.add(qno)
        logger.info(
            "KRU: reconcile added fallback item for missing qno=%s (text=%r)",
            qno, q_body[:60],
        )

    # 3. Sort by the structured question number where possible, then
    # re-number sequentially 1..N.
    def _sort_key(it: Dict[str, Any]) -> tuple:
        qno = it.get("question_number")
        try:
            return (0, int(qno))
        except (TypeError, ValueError):
            return (1, 0)

    deduped.sort(key=_sort_key)
    for i, it in enumerate(deduped):
        it["question_number"] = i + 1

    return deduped


def _parse_indicator_ids(obec_indicator_ids: str) -> list:
    """Parse OBEC indicator IDs from JSON string."""
    if not obec_indicator_ids:
        return []
    try:
        parsed = json.loads(obec_indicator_ids)
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except Exception:
        pass
    return []


async def _map_indicators_to_items(llm, exam_items: list, obec_indicators: list) -> None:
    """Use LLM to map exam items to OBEC indicators. Mutates exam_items in-place."""
    if not exam_items or not obec_indicators:
        return
    try:
        indicator_list_short = "\n".join(
            f"- {ind['indicator_number']}: {ind['indicator_description'][:80]}"
            for ind in obec_indicators[:20]
        )
        items_summary = "\n".join(
            f"ข้อ {it['question_number']}: {it['question_text'][:100]}"
            for it in exam_items[:30]
        )
        mapping_prompt = (
            "คุณเป็นผู้เชี่ยวชาญด้านหลักสูตร OBEC\n"
            "จงจับคู่ข้อสอบแต่ละข้อกับตัวชี้วัดที่สอดคล้องที่สุด\n\n"
            f"=== ตัวชี้วัด OBEC ===\n{indicator_list_short}\n\n"
            f"=== ข้อสอบ ===\n{items_summary}\n\n"
            "ตอบกลับเป็น JSON object เท่านั้น:\n"
            '{ "mappings": [ { "question_number": 1, "indicators": ["i1", "i2"] } ] }'
        )
        raw_map = await llm.chat([
            {"role": "system", "content": "You are an expert Thai educational curriculum analyst. Respond only with valid JSON."},
            {"role": "user", "content": mapping_prompt},
        ])
        map_data = _parse_llm_json(raw_map)
        if isinstance(map_data, dict) and "mappings" in map_data:
            for m in map_data["mappings"]:
                qn = m.get("question_number")
                inds = m.get("indicators", [])
                if isinstance(inds, list):
                    for ei in exam_items:
                        if ei["question_number"] == qn:
                            ei["suggested_indicators"] = [str(x) for x in inds]
                            break
    except Exception as e:
        logger.warning("KRU: wave2 indicator mapping failed: %s", e)


def _build_obec_coverage(obec_indicators: list, exam_items: list) -> Optional[dict]:
    """Build OBEC coverage summary from indicators and exam items.

    Computes per-indicator status by checking whether any exam item's
    ``suggested_indicators`` references that indicator.  This replaces the
    previous behaviour which only listed indicators without a status, causing
    the frontend to render every indicator as ❌.
    """
    if not obec_indicators:
        return None

    # Collect every indicator identifier that at least one exam item maps to.
    matched_ids: set[str] = set()
    matched_questions: dict[str, list[str]] = {}
    for it in exam_items:
        inds = it.get("suggested_indicators") or []
        qn = str(it.get("question_number", "?"))
        for ref in inds:
            key = str(ref)
            matched_ids.add(key)
            matched_questions.setdefault(key, []).append(qn)

    result_indicators = []
    covered = 0
    missing = 0
    for ind in obec_indicators:
        ind_id = ind.get("indicator_group_id") or ind.get("id")
        ind_number = ind.get("indicator_number")
        # An indicator is "covered" if any exam item references it by id,
        # indicator_group_id, or indicator_number.
        is_covered = (
            str(ind_id) in matched_ids
            or str(ind_number) in matched_ids
        )
        status = "covered" if is_covered else "missing"
        if is_covered:
            covered += 1
        else:
            missing += 1

        matched_q = None
        if is_covered:
            qnums = (
                matched_questions.get(str(ind_id))
                or matched_questions.get(str(ind_number))
                or []
            )
            if qnums:
                matched_q = ", ".join(f"ข้อ {q}" for q in qnums)

        result_indicators.append({
            "id": ind_id,
            "indicator_group_id": ind.get("indicator_group_id"),
            "indicator_number": ind_number,
            "indicator_description": ind.get("indicator_description"),
            "standard_code": ind.get("standard_code"),
            "subject": ind.get("subject_area") or ind.get("subject"),
            "grade": ind.get("grade_level") or ind.get("grade"),
            "status": status,
            "matched_question": matched_q,
        })

    total = len(result_indicators)
    missing_list = [
        r for r in result_indicators if r["status"] == "missing"
    ]
    if missing_list:
        ai_suggestion = (
            f"ยังขาดข้อสอบที่วัดตัวชี้วัด {len(missing_list)} รายการ "
            f"({', '.join(r['indicator_number'] for r in missing_list[:5])}"
            f"{'…' if len(missing_list) > 5 else ''}) — "
            f"ควรเพิ่มข้อสอบเพื่อครอบคลุมตัวชี้วัดที่เหลือ"
        )
    else:
        ai_suggestion = "ข้อสอบครอบคลุมตัวชี้วัด OBEC ทั้งหมดแล้ว"

    return {
        "indicators": result_indicators,
        "total_indicators": total,
        "total": total,
        "covered": covered,
        "partial": 0,
        "missing": missing,
        "mapped_items": len([it for it in exam_items if it.get("suggested_indicators")]),
        "ai_suggestion": ai_suggestion,
    }
