"""
Thai locale engine tests (M4 — govdoc-engine.md §4.2 benchmark G1).
"""
import pytest

from plugins.govdoc.thai_locale import baht_text, format_date_thai, parse_thai_date


@pytest.mark.parametrize("raw,expected", [
    ("14 กันยายน 2569", "2026-09-14"),
    ("14 ก.ย. 2569", "2026-09-14"),
    ("1 มกราคม 2567", "2024-01-01"),
    ("31 ธันวาคม 2568", "2025-12-31"),
    ("5/10/2569", "2026-10-05"),
    ("5-10-69", "2026-10-05"),
])
def test_parse_thai_date(raw, expected):
    d = parse_thai_date(raw)
    assert d is not None, f"failed to parse {raw}"
    assert d.isoformat() == expected


def test_parse_thai_date_invalid():
    assert parse_thai_date("ไม่ใช่วันที่") is None
    assert parse_thai_date("") is None
    assert parse_thai_date("32 เดือน 2569") is None


def test_format_date_thai_be():
    from datetime import date
    assert format_date_thai(date(2026, 9, 14)) == "14 กันยายน 2569"


@pytest.mark.parametrize("amount,expected", [
    (45000.00, "สี่หมื่นห้าพันบาทถ้วน"),
    (0.00, "ศูนย์บาทถ้วน"),
    (1.00, "หนึ่งบาทถ้วน"),
    (21.00, "ยี่สิบเอ็ดบาทถ้วน"),
    (10.00, "สิบบาทถ้วน"),
    (11.00, "สิบเอ็ดบาทถ้วน"),
    (45000.50, "สี่หมื่นห้าพันบาทห้าสิบสตางค์"),
    (1000000.00, "หนึ่งล้านบาทถ้วน"),
    (2500000.25, "สองล้านห้าแสนบาทยี่สิบห้าสตางค์"),
])
def test_baht_text(amount, expected):
    assert baht_text(amount) == expected
