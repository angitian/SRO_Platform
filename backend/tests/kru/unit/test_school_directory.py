# -*- coding: utf-8 -*-
"""Unit tests for the Ministry school directory connector.

Covers plugins/kru/school_directory.py — read-only lookups over
powerbi/master_edu.db (58k-school catalog from ศูนย์ ICT สป.ศธ.).
DB-dependent tests skip when the file is absent (e.g. CI without the mount).
"""
import os

import pytest

from plugins.kru.school_directory import (
    DB_PATH,
    get_filters,
    get_school,
    search_schools,
)

pytestmark = pytest.mark.skipif(
    not os.path.exists(DB_PATH),
    reason="powerbi/master_edu.db not present",
)


class TestGetSchool:
    def test_exact_code_returns_full_row(self):
        s = get_school("1010720001")
        assert s is not None
        assert s["school_code"] == "1010720001"
        assert s["school_name"] == "พญาไท"
        assert s["province_name"] == "กรุงเทพมหานคร"
        assert s["district_name"] == "เขตราชเทวี"
        assert s["agency_name"] == "สพฐ."

    def test_unknown_code_returns_none(self):
        assert get_school("9999999999") is None

    def test_non_numeric_code_returns_none(self):
        assert get_school("STU0001") is None


class TestSearchSchools:
    def test_code_prefix_search(self):
        r = search_schools(q="1010720001", limit=5)
        assert r["total"] >= 1
        assert any(i["school_code"] == "1010720001" for i in r["items"])

    def test_name_substring_search(self):
        r = search_schools(q="ราชวินิต", limit=10)
        assert r["total"] >= 1
        assert any("ราชวินิต" in i["school_name"] for i in r["items"])

    def test_province_district_agency_filters(self):
        r = search_schools(
            province="ขอนแก่น", district="เมืองขอนแก่น", agency="สพฐ.", limit=100
        )
        assert r["total"] > 0
        for i in r["items"]:
            assert i["province_name"] == "ขอนแก่น"
            assert i["district_name"] == "เมืองขอนแก่น"
            assert i["agency_name"] == "สพฐ."

    def test_limit_caps_results(self):
        r = search_schools(province="กรุงเทพมหานคร", limit=5)
        assert len(r["items"]) == 5
        assert r["total"] > 5
        assert r["truncated"] is True

    def test_no_match_returns_empty(self):
        r = search_schools(q="โรงเรียนที่ไม่มีอยู่จริงzzzz")
        assert r["total"] == 0
        assert r["items"] == []


class TestGetFilters:
    def test_provinces_and_agencies(self):
        f = get_filters()
        assert len(f["provinces"]) == 77
        assert "สพฐ." in f["agencies"]
        assert "districts" not in f

    def test_districts_for_province(self):
        f = get_filters(province="กรุงเทพมหานคร")
        assert len(f["districts"]) == 50
        assert "เขตราชเทวี" in f["districts"]

    def test_missing_db_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            get_filters(db_path=str(tmp_path / "missing.db"))
