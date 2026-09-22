# -*- coding: utf-8 -*-
"""Phase-2 golden tests: single-source subject map + consolidated OBEC queries.

- Both subject-area normalizers (LLM-path canonicalize + DB-lookup exact map)
  must agree and must NOT over-collapse distinct subjects (e.g.
  "คณิตศาสตร์เพิ่มเติม" stays as-is for DB lookups).
- The three indicator lookup functions (get_indicators /
  get_indicator_by_group_ids / get_indicator_by_codes) now share one
  parameterized query — their results must stay consistent with each other.

DB-dependent tests skip when obec/obec_curriculum.db is absent (e.g. CI).
"""
import os

import pytest

from plugins.kru._lesson_plan_metadata import normalize_subject_area_to_canonical
from plugins.kru.obec_db import (
    DB_PATH,
    _map_subject_area,
    get_indicator_by_codes,
    get_indicator_by_group_ids,
    get_indicators,
    get_strands,
)

# Codes that MUST resolve identically through both normalizers.
AGREEMENT_CASES = [
    ("math", "คณิตศาสตร์"),
    ("mathematics", "คณิตศาสตร์"),
    ("science", "วิทยาศาสตร์และเทคโนโลยี"),
    ("technology", "วิทยาศาสตร์และเทคโนโลยี"),
    ("music", "ศิลปะ"),
    ("arts", "ศิลปะ"),
    ("thai", "ภาษาไทย"),
    ("language_arts", "ภาษาไทย"),
    ("eng", "ภาษาต่างประเทศ"),
    ("foreign_language", "ภาษาต่างประเทศ"),
    ("social_studies", "สังคมศึกษา ศาสนา และวัฒนธรรม"),
    ("health_physical", "สุขศึกษาและพลศึกษา"),
    ("career_technology", "การงานอาชีพ"),
    ("geo", "ภูมิศาสตร์"),
]


class TestSingleSourceSubjectMap:
    def test_both_normalizers_agree(self):
        for code, expected in AGREEMENT_CASES:
            assert _map_subject_area(code) == expected, f"map({code})"
            assert normalize_subject_area_to_canonical(code) == expected, f"norm({code})"

    def test_case_insensitive_db_map(self):
        # DB lookups lowercase inputs; Thai canonical names are unaffected.
        assert _map_subject_area("MATHEMATICS") == "คณิตศาสตร์"
        assert _map_subject_area("Math") == "คณิตศาสตร์"
        assert _map_subject_area("ภาษาไทย") == "ภาษาไทย"

    def test_db_map_does_not_over_collapse(self):
        # Exact match only — distinct subjects must never be merged for lookups.
        assert _map_subject_area("คณิตศาสตร์เพิ่มเติม") == "คณิตศาสตร์เพิ่มเติม"
        assert _map_subject_area("วิทยาศาสตร์เพิ่มเติม") == "วิทยาศาสตร์เพิ่มเติม"

    def test_canonicalize_thai_forms(self):
        assert normalize_subject_area_to_canonical("ดนตรี") == "ศิลปะ"
        assert normalize_subject_area_to_canonical("ภาษาอังกฤษ") == "ภาษาต่างประเทศ"
        assert normalize_subject_area_to_canonical("พละ") == "สุขศึกษาและพลศึกษา"
        assert normalize_subject_area_to_canonical("คณิตศาสตร์") == "คณิตศาสตร์"
        # Partial Thai name must NOT be collapsed by the canonicalizer either.
        assert normalize_subject_area_to_canonical("คณิตศาสตร์ประยุกต์") == "คณิตศาสตร์ประยุกต์"

    def test_unknown_passthrough(self):
        assert _map_subject_area("ฟิสิกส์") == "ฟิสิกส์"
        assert normalize_subject_area_to_canonical("ฟิสิกส์") == "ฟิสิกส์"


@pytest.fixture(scope="module")
def has_obec_db():
    return os.path.exists(DB_PATH)


@pytest.mark.skipif(not os.path.exists(DB_PATH), reason="obec/obec_curriculum.db not present")
class TestConsolidatedQueries:
    def test_group_ids_roundtrip_consistent_with_indicators(self):
        rows = get_indicators(subject_area="คณิตศาสตร์", grade_level="ป.4")
        assert len(rows) >= 1
        ids = [r["indicator_group_id"] for r in rows[:3]]
        by_ids = get_indicator_by_group_ids(ids)
        assert len(by_ids) == len(ids)
        # Same rows as the filtered query for those ids.
        filtered = get_indicators(subject_area="คณิตศาสตร์", grade_level="ป.4")
        assert {r["indicator_group_id"] for r in filtered} >= {r["indicator_group_id"] for r in by_ids}
        # Shared SELECT exposes has_content on every path (additive).
        assert all("has_content" in r for r in by_ids)

    def test_codes_lookup_returns_matching_numbers(self):
        rows = get_indicators(subject_area="คณิตศาสตร์", grade_level="ป.4", standard_code="ค1.1")
        assert rows
        codes = [r["indicator_number"] for r in rows[:2]]
        by_codes = get_indicator_by_codes(codes)
        got = {r["indicator_number"] for r in by_codes}
        assert set(codes) <= got

    def test_strands_and_year(self):
        strands = get_strands(subject_area="คณิตศาสตร์", grade_level="ป.4")
        assert "จำนวนและพีชคณิต" in strands
