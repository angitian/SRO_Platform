# -*- coding: utf-8 -*-
"""Metadata extractor for lesson plan headers (Wave 1 of Adaptive Chunking Pipeline)."""

import logging
import re
from typing import Dict, List, Optional, Tuple

from ._lesson_plan_models import MetadataResult

logger = logging.getLogger(__name__)


# ── OBEC Canonical Standards ────────────────────────────────────────────────
# Official OBEC indicator code format:
#   [Thai consonant] [standard].[sub-standard] [grade]/[indicator#]
# Examples: "ต 1.1 ป.3/2", "ค 1.1 ม.4-6/2"
OBEC_INDICATOR_FORMAT = re.compile(
    r'^[ก-ฮ]\s?\d\.\d\s?(ป|ม)\.(\d|\d-\d)\/\d+$'
)


def validate_obec_indicator_code(code: str) -> bool:
    """Validate an OBEC indicator code against the official format.

    Examples:
        >>> validate_obec_indicator_code("ต 1.1 ป.3/2")
        True
        >>> validate_obec_indicator_code("ค 1.1 ม.4-6/2")
        True
        >>> validate_obec_indicator_code("ต1.2")
        False
    """
    if not code:
        return False
    return bool(OBEC_INDICATOR_FORMAT.match(code.strip()))


# ── OBEC canonical subjects — SINGLE SOURCE OF TRUTH ─────────────────────────
# Every subject code / alias / Thai form maps to the OBEC canonical Thai name.
# Consumed by BOTH normalize_subject_area_to_canonical (LLM-extracted text)
# and plugins.kru.obec_db._map_subject_area (DB lookups). Never maintain two
# copies — they drifted in the past (music→ศิลปะ existed in one, not the other).
OBEC_SUBJECT_ALIASES: Dict[str, str] = {
    # canonical English enum codes (8 core subjects per สพฐ.)
    "language_arts": "ภาษาไทย",
    "mathematics": "คณิตศาสตร์",
    "science": "วิทยาศาสตร์และเทคโนโลยี",
    "social_studies": "สังคมศึกษา ศาสนา และวัฒนธรรม",
    "health_physical": "สุขศึกษาและพลศึกษา",
    "arts": "ศิลปะ",
    "career": "การงานอาชีพ",
    "foreign_language": "ภาษาต่างประเทศ",
    # short codes
    "math": "คณิตศาสตร์",
    "thai": "ภาษาไทย",
    "eng": "ภาษาต่างประเทศ",
    "geo": "ภูมิศาสตร์",
    "sport": "สุขศึกษาและพลศึกษา",
    "art": "ศิลปะ",
    "legion": "สังคมศึกษา ศาสนา และวัฒนธรรม",
    "stem": "การงานอาชีพ",
    # legacy English enums
    "music": "ศิลปะ",                        # music → arts
    "geography": "ภูมิศาสตร์",
    "physical_education": "สุขศึกษาและพลศึกษา",
    "career_technology": "การงานอาชีพ",       # merged → career only
    "technology": "วิทยาศาสตร์และเทคโนโลยี",   # tech → science+tech
    # Thai aliases
    "วิทยาศาสตร์": "วิทยาศาสตร์และเทคโนโลยี",
    "สังคมศึกษา": "สังคมศึกษา ศาสนา และวัฒนธรรม",
    "สังคม": "สังคมศึกษา ศาสนา และวัฒนธรรม",
    "พลศึกษา": "สุขศึกษาและพลศึกษา",
    "สุขศึกษา": "สุขศึกษาและพลศึกษา",
    "พละ": "สุขศึกษาและพลศึกษา",
    "ดนตรี": "ศิลปะ",
    "เทคโนโลยี": "วิทยาศาสตร์และเทคโนโลยี",
    "การงานอาชีพ": "การงานอาชีพ",
    "ภาษาต่างประเทศ": "ภาษาต่างประเทศ",
    "ภาษาอังกฤษ": "ภาษาต่างประเทศ",
    # canonical Thai names (identity entries — keep exact matches stable)
    "ภาษาไทย": "ภาษาไทย",
    "คณิตศาสตร์": "คณิตศาสตร์",
    "วิทยาศาสตร์และเทคโนโลยี": "วิทยาศาสตร์และเทคโนโลยี",
    "สังคมศึกษา ศาสนา และวัฒนธรรม": "สังคมศึกษา ศาสนา และวัฒนธรรม",
    "สุขศึกษาและพลศึกษา": "สุขศึกษาและพลศึกษา",
    "ศิลปะ": "ศิลปะ",
    "ภูมิศาสตร์": "ภูมิศาสตร์",
}


def normalize_subject_area_to_canonical(subject: str) -> str:
    """Normalize a subject area code/name to the OBEC canonical Thai name.

    Accepts legacy codes (e.g. "technology", "music"), short Thai forms
    (e.g. "วิทยาศาสตร์"), or canonical Thai names. Returns the canonical
    Thai name per OBEC 8 core subjects.
    """
    if not subject:
        return subject
    trimmed = subject.strip()
    # Direct alias/code lookup
    if trimmed in OBEC_SUBJECT_ALIASES:
        return OBEC_SUBJECT_ALIASES[trimmed]
    # Fuzzy: check if input contains a known non-identity alias (identity
    # entries like "คณิตศาสตร์" → "คณิตศาสตร์" are skipped so partial Thai
    # names such as "คณิตศาสตร์ประยุกต์" are NOT collapsed).
    for alias, canon in OBEC_SUBJECT_ALIASES.items():
        if alias == canon:
            continue
        if trimmed in alias or alias in trimmed:
            return canon
    return trimmed  # Unknown — return as-is


class MetadataExtractor:
    """
    Extract lesson plan metadata (subject, grade, year, semester, unit, lesson)
    from the first pages of a Thai educational document using regex.

    This is Wave 1 of the Adaptive Chunking Pipeline (zero LLM cost).
    """

    # OBEC standard Thai academic document patterns → canonical subject
    # These are tried FIRST before generic keyword matching (higher confidence)
    OBEC_SUBJECT_PATTERNS: List[Tuple[str, str]] = [
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ประวัติศาสตร์', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภูมิศาสตร์', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ดนตรี', "music"),
        # FIX: "การงานอาชีพ" is a standalone OBEC core subject (CAREER), NOT "technology"
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*การงานอาชีพ', "career"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
        # OBEC canonical additions: Health & Physical Education (สุขศึกษาและพลศึกษา)
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*สุขศึกษา', "health_physical"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*สุขศึกษาและพลศึกษา', "health_physical"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*สุขศึกษา', "health_physical"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ดนตรี', "music"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*การงานอาชีพ', "career"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
        # Common Thai lesson plan header variations
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*สุขศึกษา', "health_physical"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ดนตรี', "music"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*การงานอาชีพ', "career"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
    ]

    # Subject area keyword → canonical value
    SUBJECT_KEYWORDS: Dict[str, str] = {
        # Mathematics
        "คณิต": "mathematics",
        "คณิตศาสตร์": "mathematics",
        "เลข": "mathematics",
        "เลขคณิต": "mathematics",
        "math": "mathematics",
        "mathematics": "mathematics",
        # Science
        "วิทย": "science",
        "วิทยาศาสตร์": "science",
        "science": "science",
        "ฟิสิกส์": "science",
        "เคมี": "science",
        "ชีวะ": "science",
        "ชีววิทยา": "science",
        # Language Arts (Thai)
        "ภาษาไทย": "language_arts",
        "ไทย": "language_arts",
        "thai": "language_arts",
        "language arts": "language_arts",
        # Social Studies
        "สังคม": "social_studies",
        "สังคมศึกษา": "social_studies",
        "social": "social_studies",
        "social studies": "social_studies",
        "history": "social_studies",
        "geography": "social_studies",
        # Physical Education
        "พลศึกษา": "physical_education",
        "พละ": "physical_education",
        "pe": "physical_education",
        "physical education": "physical_education",
        # Arts
        "ศิลปะ": "arts",
        "arts": "arts",
        "art": "arts",
        # Music
        "ดนตรี": "music",
        "music": "music",
        # Technology
        "เทคโนโลยี": "technology",
        "คอมพิวเตอร์": "technology",
        "technology": "technology",
        "ict": "technology",
        # Career (OBEC canonical — การงานอาชีพ is a standalone core subject)
        "การงานอาชีพ": "career",
        "การงาน": "career",
        "อาชีพ": "career",
        "career": "career",
        "career_technology": "career",  # legacy merged → career only
        # Health & Physical Education (OBEC canonical — สุขศึกษาและพลศึกษา)
        "สุขศึกษา": "health_physical",
        "สุขศึกษาและพลศึกษา": "health_physical",
        "health_physical": "health_physical",
        "health": "health_physical",
        # Foreign Language
        "ภาษาอังกฤษ": "foreign_language",
        "english": "foreign_language",
        "ภาษาต่างประเทศ": "foreign_language",
        "foreign language": "foreign_language",
        "ภาษาจีน": "foreign_language",
        "ภาษาญี่ปุ่น": "foreign_language",
    }

    # Grade pattern → (label, grade_level, academic_level)
    GRADE_PATTERNS: List[Tuple[str, str, int, str]] = [
        # Upper secondary
        (r'ม\.\s*6', "ม.6", 12, "upper_secondary"),
        (r'ม\.\s*5', "ม.5", 11, "upper_secondary"),
        (r'ม\.\s*4', "ม.4", 10, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*6', "ม.6", 12, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*5', "ม.5", 11, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*4', "ม.4", 10, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*6', "ม.6", 12, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*5', "ม.5", 11, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*4', "ม.4", 10, "upper_secondary"),
        # Lower secondary
        (r'ม\.\s*3', "ม.3", 9, "lower_secondary"),
        (r'ม\.\s*2', "ม.2", 8, "lower_secondary"),
        (r'ม\.\s*1', "ม.1", 7, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*3', "ม.3", 9, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*2', "ม.2", 8, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*1', "ม.1", 7, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*3', "ม.3", 9, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*2', "ม.2", 8, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*1', "ม.1", 7, "lower_secondary"),
        # Primary
        (r'ป\.\s*6', "ป.6", 6, "primary"),
        (r'ป\.\s*5', "ป.5", 5, "primary"),
        (r'ป\.\s*4', "ป.4", 4, "primary"),
        (r'ป\.\s*3', "ป.3", 3, "primary"),
        (r'ป\.\s*2', "ป.2", 2, "primary"),
        (r'ป\.\s*1', "ป.1", 1, "primary"),
        (r'ประถมศึกษาปีที่\s*6', "ป.6", 6, "primary"),
        (r'ประถมศึกษาปีที่\s*5', "ป.5", 5, "primary"),
        (r'ประถมศึกษาปีที่\s*4', "ป.4", 4, "primary"),
        (r'ประถมศึกษาปีที่\s*3', "ป.3", 3, "primary"),
        (r'ประถมศึกษาปีที่\s*2', "ป.2", 2, "primary"),
        (r'ประถมศึกษาปีที่\s*1', "ป.1", 1, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*6', "ป.6", 6, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*5', "ป.5", 5, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*4', "ป.4", 4, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*3', "ป.3", 3, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*2', "ป.2", 2, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*1', "ป.1", 1, "primary"),
        # Kindergarten
        (r'อ\.\s*3', "อ.3", 3, "kindergarten"),
        (r'อ\.\s*2', "อ.2", 2, "kindergarten"),
        (r'อ\.\s*1', "อ.1", 1, "kindergarten"),
        (r'อนุบาล\s*3', "อ.3", 3, "kindergarten"),
        (r'อนุบาล\s*2', "อ.2", 2, "kindergarten"),
        (r'อนุบาล\s*1', "อ.1", 1, "kindergarten"),
    ]

    # Regex patterns for academic year
    YEAR_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:ปีการศึกษา|พ\.ศ\.|ป\.พ\.ศ\.|ปี\s*พ\.ศ\.)\s*(25\d{2})', 1),  # capture group 1 = year
        (r'(?:ปีการศึกษา|ปี)\s*(\d{4})', 1),
        (r'ป\.ศ\.\s*(25\d{2})', 1),
        (r'ค\.ศ\.\s*(20\d{2})', 1),  # Western year → convert to BE
    ]

    # Regex patterns for semester
    SEMESTER_PATTERNS: List[Tuple[str, int]] = [
        (r'ภาคเรียนที่\s*([12])', 1),
        (r'เทอม\s*([12])', 1),
        (r'(?:semester|term)\s*([12])', 1),
        (r'ภาค\s*(?:ต้น|ปลาย)', 0),  # special: ต้น=1, ปลาย=2
    ]

    # Unit / lesson number patterns
    UNIT_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:หน่วยที่|หน่วย\s*ที่|unit\s*#?)\s*(\d+)', 1),
        (r'(?:หน่วยการเรียนรู้ที่|หน่วยการเรียนที่)\s*(\d+)', 1),
    ]

    LESSON_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:แผนที่|แผน\s*ที่|lesson\s*#?)\s*(\d+)', 1),
        (r'(?:คาบที่|คาบ\s*ที่|period\s*#?)\s*(\d+)', 1),
        (r'(?:ครั้งที่|ครั้ง\s*ที่)\s*(\d+)', 1),
    ]

    # Unit title text patterns → capture group index
    UNIT_TITLE_PATTERNS: List[Tuple[str, int]] = [
        (r'ชื่อหน่วย(?:การเรียนรู้|การเรียน)?\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
        (r'หน่วยการ(?:เรียนรู้|เรียน)\s*(?:ที่\s*\d+)?\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
        (r'หน่วยที่\s*\d+\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
    ]

    # Lesson title text patterns → capture group index
    # Fix: removed ? so qualifier is NON-optional; added stop terms to prevent body-text capture
    LESSON_TITLE_PATTERNS: List[Tuple[str, int]] = [
        (r'ชื่อ(?:แผนการจัดการเรียนรู้|แผนการสอน|เรื่อง|บทเรียน)\s*[:\-\s]*\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
        (r'แผนการ(?:จัดการเรียนรู้|สอน)\s*(?:ที่\s*\d+)?\s*เรื่อง\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
        (r'(?:^|\n) *เรื่อง\s*[:\-\s]*\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
    ]

    # OBEC standard code patterns → canonical form "ต 1.2", "ค 3.4", "ส 2.1"
    # group_idx=0 → full match; we extract consonant+number from inside it
    OBEC_STANDARD_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:มาตรฐาน|ตัวชี้วัด|ผลการเรียนรู้)\s*[:\-\s]*\s*([ก-ฮ])\s*[:\-\s]*\s*(\d+(?:\.\d+)?)', 0),
        (r'(?:มาตรฐาน|ตัวชี้วัด|ผลการเรียนรู้)\s*([ก-ฮ])\s*(\d+(?:\.\d+)?)', 0),
        (r'สาระ\s*[:\-\s]*\s*([ก-ฮ])\s*[:\-\s]*\s*(\d+(?:\.\d+)?)', 0),
        (r'(?:^|\s)([ก-ฮ])\s*(\d+(?:\.\d+)?)(?:\s|$)', 0),  # \b doesn't work for Thai chars
    ]

    # OBEC indicator number patterns → extract just the number (e.g., "1" from "ป.2/1") to match API format
    OBEC_INDICATOR_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*[ก-ฮ]\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*ป\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*ม\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*อ\.\d+/(\d+)', 1),
        (r'(?:^|\s)ป\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)ม\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)อ\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)[ก-ฮ]\.\d+/(\d+)(?:\s|$)', 1),
    ]

    def __init__(self):
        self.logger = logging.getLogger(__name__ + ".MetadataExtractor")

    def extract(self, text: str) -> MetadataResult:
        """
        Extract metadata from raw text (first 2 pages of document).
        Returns MetadataResult with confidence scores for each field.
        """
        result = MetadataResult(raw_text=text[:2000])

        # Normalize: keep Thai text clean but preserve numbers
        normalized = self._normalize(text)
        # Case-preserving variant for title extraction only. English titles like
        # "Where is the English book?" must keep their original capitalization;
        # running title regex on the lowercased `normalized` text would yield
        # "where is the english book?". Other fields still use `normalized`
        # because lowercase matching is fine for them.
        normalized_preserve_case = self._normalize_preserve_case(text)

        # 1. Extract subject area
        subject, subject_conf = self._extract_subject(normalized)
        result.subject_area = subject
        result.confidence.subject_area = subject_conf

        # 2. Extract grade
        grade_label, grade_level, academic_level, grade_conf = self._extract_grade(normalized)
        result.grade_label = grade_label
        result.grade_level = grade_level
        result.academic_level = academic_level
        result.confidence.grade_label = grade_conf
        result.confidence.grade_level = grade_conf
        result.confidence.academic_level = grade_conf

        # 3. Extract academic year
        year, year_conf = self._extract_year(normalized)
        result.academic_year = year
        result.confidence.academic_year = year_conf

        # 4. Extract semester
        semester, sem_conf = self._extract_semester(normalized)
        result.semester = semester
        result.confidence.semester = sem_conf

        # 5. Extract unit number
        unit, unit_conf = self._extract_number(normalized, self.UNIT_PATTERNS)
        result.unit_number = unit
        result.confidence.unit_number = unit_conf

        # 6. Extract lesson number
        lesson, lesson_conf = self._extract_number(normalized, self.LESSON_PATTERNS)
        result.lesson_number = lesson
        result.confidence.lesson_number = lesson_conf

        # 7. Extract unit title (case-preserving for English titles)
        unit_title, unit_title_conf = self._extract_title_text(normalized_preserve_case, self.UNIT_TITLE_PATTERNS)
        result.unit_title = unit_title
        result.confidence.unit_title = unit_title_conf

        # 8. Extract lesson title (case-preserving for English titles)
        lesson_title, lesson_title_conf = self._extract_title_text(normalized_preserve_case, self.LESSON_TITLE_PATTERNS)
        result.lesson_title = lesson_title
        result.confidence.lesson_title = lesson_title_conf

        # 9. Extract OBEC standard codes & indicator numbers
        result.suggested_standard_codes, result.suggested_indicator_numbers = self._extract_obec_codes(normalized)

        result.wave_used = 1
        self.logger.info(
            "Wave-1 metadata extraction: subject=%s grade=%s year=%s sem=%s unit=%s lesson=%s unit_title=%s lesson_title=%s conf=%.2f",
            result.subject_area, result.grade_label, result.academic_year,
            result.semester, result.unit_number, result.lesson_number,
            result.unit_title, result.lesson_title,
            result.overall_confidence,
        )
        return result

    # ── Internal helpers ──

    def _normalize(self, text: str) -> str:
        """Normalize text for matching: lower-case, collapse spaces, keep Thai, preserve line breaks."""
        text = text.replace('\u00a0', ' ')  # non-breaking space
        text = re.sub(r'[ \t]+', ' ', text)          # collapse horizontal whitespace only
        text = re.sub(r'\n[ \t]*\n', '\n', text)    # collapse blank lines
        return text.lower()

    def _normalize_preserve_case(self, text: str) -> str:
        """Same as _normalize but keeps original letter case.

        Used for title extraction so English titles such as
        "Where is the English book?" retain their capitalization.
        """
        text = text.replace('\u00a0', ' ')
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n[ \t]*\n', '\n', text)
        return text

    def _extract_subject(self, text: str) -> Tuple[Optional[str], float]:
        """Return (canonical_subject, confidence).

        Priority:
        1. OBEC standard patterns (e.g. 'กลุ่มสาระการเรียนรู้: ภาษาต่างประเทศ') → 0.97
        2. Generic keyword boundary match → 0.50-0.95
        3. Simple substring fallback → 0.40-0.70
        """
        # ── Wave 1-A: OBEC standard document patterns ──
        for pattern, canonical in self.OBEC_SUBJECT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return canonical, 0.97

        # ── Wave 1-B: Generic keyword boundary match ──
        best_match = None
        best_len = 0
        best_conf = 0.0

        for keyword, canonical in self.SUBJECT_KEYWORDS.items():
            # Word-boundary-ish search to avoid partial matches
            pattern = r'(?:^|[\s\(\)\[\]\/])' + re.escape(keyword) + r'(?:$|[\s\(\)\[\]\/])'
            for m in re.finditer(pattern, text, re.IGNORECASE):
                match_len = len(keyword)
                # Longer keyword match = higher confidence (e.g. "คณิตศาสตร์" > "คณิต")
                conf = min(0.95, 0.5 + match_len * 0.05)
                if match_len > best_len or (match_len == best_len and conf > best_conf):
                    best_match = canonical
                    best_len = match_len
                    best_conf = conf

        # ── Fallback: simple substring if no boundary match ──
        if not best_match:
            for keyword, canonical in self.SUBJECT_KEYWORDS.items():
                if keyword in text:
                    conf = min(0.70, 0.40 + len(keyword) * 0.03)
                    if conf > best_conf:
                        best_match = canonical
                        best_conf = conf

        return best_match, round(best_conf, 2)

    def _extract_grade(self, text: str) -> Tuple[Optional[str], Optional[int], Optional[str], float]:
        """Return (grade_label, grade_level, academic_level, confidence)."""
        for pattern, label, level, acad_level in self.GRADE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                # Confidence based on specificity: "ชั้นประถมศึกษาปีที่ 4" > "ป.4"
                conf = 0.95 if len(pattern) > 15 else 0.90
                return label, level, acad_level, conf
        return None, None, None, 0.0

    def _extract_year(self, text: str) -> Tuple[Optional[str], float]:
        """Return (year_BE_string, confidence)."""
        for pattern, group_idx in self.YEAR_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                raw = m.group(group_idx)
                # Convert CE to BE if needed
                if raw.startswith("20") and len(raw) == 4:
                    year_be = str(int(raw) + 543)
                else:
                    year_be = raw
                # Validate reasonable range
                if 2540 <= int(year_be) <= 2600:
                    conf = 0.95 if "พ.ศ." in pattern or "ปีการศึกษา" in pattern else 0.80
                    return year_be, conf
        return None, 0.0

    def _extract_semester(self, text: str) -> Tuple[Optional[str], float]:
        """Return ("1" or "2", confidence)."""
        for pattern, group_idx in self.SEMESTER_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                if group_idx == 0:
                    # Special pattern: ต้น=1, ปลาย=2
                    matched_text = m.group(0)
                    if "ต้น" in matched_text:
                        return "1", 0.90
                    elif "ปลาย" in matched_text:
                        return "2", 0.90
                else:
                    val = m.group(group_idx)
                    if val in ("1", "2"):
                        conf = 0.95 if "ภาคเรียนที่" in pattern else 0.85
                        return val, conf
        return None, 0.0

    def _extract_number(
        self,
        text: str,
        patterns: List[Tuple[str, int]]
    ) -> Tuple[Optional[int], float]:
        """Extract first numeric match from patterns."""
        for pattern, group_idx in patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                try:
                    val = int(m.group(group_idx))
                    if 1 <= val <= 100:
                        conf = 0.90 if "หน่วยที่" in pattern or "แผนที่" in pattern else 0.75
                        return val, conf
                except (ValueError, IndexError):
                    continue
        return None, 0.0

    def _extract_obec_codes(self, text: str) -> Tuple[List[str], List[str]]:
        """Extract OBEC standard codes (e.g. 'ต1.2') and indicator numbers (e.g. '1')."""
        standards = set()
        indicators = set()

        for pattern, group_idx in self.OBEC_STANDARD_PATTERNS:
            for m in re.finditer(pattern, text, re.IGNORECASE):
                try:
                    raw = m.group(group_idx).strip()
                    # Extract just consonant + number from the matched text
                    sub = re.search(r'([ก-ฮ])\s*[.\-:\s]*\s*(\d+(?:\.\d+)?)', raw)
                    if sub:
                        # Match API format: no space (e.g., "ต1.2")
                        cleaned = f"{sub.group(1)}{sub.group(2)}"
                        if re.match(r'^[ก-ฮ]\d+(?:\.\d+)?$', cleaned):
                            standards.add(cleaned)
                except (ValueError, IndexError):
                    continue

        for pattern, group_idx in self.OBEC_INDICATOR_PATTERNS:
            for m in re.finditer(pattern, text, re.IGNORECASE):
                try:
                    raw = m.group(group_idx).strip()
                    # Accept just the number (e.g., "1") to match API format
                    if re.match(r'^\d+$', raw):
                        indicators.add(raw)
                except (ValueError, IndexError):
                    continue

        std_list = sorted(standards)
        ind_list = sorted(indicators)
        return std_list, ind_list

    def _extract_title_text(
        self,
        text: str,
        patterns: List[Tuple[str, int]]
    ) -> Tuple[Optional[str], float]:
        """Extract first textual title match from patterns and clean it."""
        for pattern, group_idx in patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                try:
                    raw = m.group(group_idx).strip()
                    # Clean: remove trailing colons, numbers-only artifacts, extra spaces
                    cleaned = re.sub(r'[:\-\s]+$', '', raw)
                    cleaned = re.sub(r'^[:\-\s]+', '', cleaned)
                    # Collapse any internal whitespace runs (e.g. from line wraps)
                    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
                    # Drop if result is just a number or empty
                    if cleaned and not re.match(r'^\d+$', cleaned):
                        # Safety cap: max 150 characters
                        cleaned = cleaned[:150]
                        # Confidence based on pattern specificity
                        conf = 0.95 if "ชื่อ" in pattern else 0.85
                        return cleaned, conf
                except (ValueError, IndexError):
                    continue
        return None, 0.0
