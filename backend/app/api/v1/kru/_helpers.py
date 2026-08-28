import json
import logging
import re
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

def _parse_llm_json(raw: str) -> Any:
    """Strip markdown code fences and parse LLM JSON responses.
    Tries multiple strategies to extract valid JSON even when LLM adds extra text."""
    text = raw.strip()

    # Strip markdown code fences (```json ... ``` or ``` ... ```)
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)
        text = text.strip()

    # Strategy 1: direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 2: regex-extract the first JSON object or array (handles trailing text)
    for pattern in (r'\{.*\}', r'\[.*\]'):
        m = re.search(pattern, text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass

    # Strategy 3: raw_decode from the first { or [ (handles leading text / thinking)
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch in ('{', '['):
            try:
                value, _ = decoder.raw_decode(text[i:])
                return value
            except json.JSONDecodeError:
                continue

    # All strategies failed – propagate a clear error
    raise json.JSONDecodeError(f"Could not extract JSON from LLM response (len={len(raw)})", text, 0)

def _safe_enum(enum_cls, value: str, default: str):
    """Validate enum value with safe fallback to default."""
    try:
        return enum_cls(str(value).lower().strip())
    except (ValueError, KeyError):
        logger.warning(
            "Unknown enum value '%s' for %s, fallback to '%s'",
            value, enum_cls.__name__, default,
        )
        return enum_cls(default)

def _sync_detect_sections(text: str) -> dict:
    """
    Detect objectives/assessment sections synchronously (runs in thread pool).
    Returns dict with keys: objectives_section, assessment_section.
    Extracts from first occurrence to end of document (no cap).
    """
    try:
        sections: dict = {"objectives_section": None, "assessment_section": None}
        patterns = {
            "objectives_section": [
                r"(จุดประสงค์การเรียนรู้|วัตถุประสงค์|objectives|learning outcomes|เป้าหมายการเรียนรู้|ผลการเรียนรู้)",
            ],
            "assessment_section": [
                # Thai standard headers (longest first to avoid partial-match misses)
                r"(การวัดและประเมินผล|การวัดผลและประเมินผล|การวัดผลประเมินผล|"
                r"การประเมินผลการเรียนรู้|การวัดผลการเรียนรู้|การวัดและประเมิน|"
                r"การประเมินผล|การประเมิน|"
                r"assessment|evaluation|การวัดผล|การสอบ|แบบทดสอบ)",
            ],
        }
        for key, pats in patterns.items():
            for pat in pats:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    start = m.start()
                    sections[key] = text[start:]  # No cap - extract to end
                    break
        return sections
    except Exception as e:
        logger.warning("_sync_detect_sections failed: %s", e)
        return {"objectives_section": None, "assessment_section": None}
