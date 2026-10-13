"""
GovDoc plugin (M4 basics — PLAN_V2_MVP_BUILD.md).

Ownership: Thai official-document extraction (heuristic anchors + regex →
canonical JSON) + the school_documents archive. The SmartDoc connector that
maps extracted_data into events/tasks lives in plugins/kru/mission_control/
(consumer side). Full GovDoc engine (BYOT templates, teacher_duties, free
tier) is a later round.
"""
from .models import SchoolDocument
from .thai_locale import baht_text, format_date_thai, parse_thai_date
from .extraction import extract_govdoc

__all__ = [
    "SchoolDocument",
    "baht_text",
    "format_date_thai",
    "parse_thai_date",
    "extract_govdoc",
]
