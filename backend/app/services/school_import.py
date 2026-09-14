"""
School master-data import helpers (MOE/OBEC school catalog).

Pure functions only (no I/O) so they can be unit-tested without the xlsx file.

Source file: ``docs/v2/school68.xlsx`` — "สถานศึกษาตามสังกัดของประเทศไทย 2568"
(catalog.moe.go.th, ศูนย์ข้อมูลการศึกษา กระทรวงศึกษาธิการ).
License: Open Data Common (ข้อมูลสาธารณะ) — reusable with attribution.
School names/codes are organisational data, not personal data (PDPA not applicable).

Column layout of school68.xlsx (0-based):
    0  รหัสสังกัด          1  ชื่อสังกัด          2  รหัสสถานศึกษา
    3  ชื่อสถานศึกษา       4  ตำบล               5  อำเภอ
    6  จังหวัด             7  รหัสไปรษณีย์        8  เลขรหัสประจำบ้าน
    9  เลขที่บ้าน          10 หมู่ที่             11 ชื่อตรอก
    12 ชื่อซอย             13 ชื่อถนน            14 โทรศัพท์ 1
    15 โทรศัพท์ 2          16 โทรสาร             17 อีเมล
    18 เว็บไซต์            19 Latitude           20 Longitude
"""

from __future__ import annotations

from typing import Any, Optional

# Column indexes (0-based) into school68.xlsx rows
COL_DEPARTMENT_CODE = 0
COL_DEPARTMENT_NAME = 1
COL_SCHOOL_CODE = 2
COL_SCHOOL_NAME = 3
COL_SUB_DISTRICT = 4
COL_DISTRICT = 5
COL_PROVINCE = 6
COL_POSTCODE = 7
COL_PHONE = 14
COL_EMAIL = 17
COL_WEBSITE = 18
COL_LATITUDE = 19
COL_LONGITUDE = 20

DATA_SOURCE = "MOE catalog school68"
DATA_YEAR = "2568"

# สังกัด codes: 10 = สพฐ. (public), 30 = สช./เอกชน (private)
DEPARTMENT_PUBLIC = "10"
DEPARTMENT_PRIVATE = "30"


def clean_str(value: Any) -> Optional[str]:
    """Strip whitespace; empty / placeholder values become None."""
    if value is None:
        return None
    s = str(value).strip()
    if not s or s in {"-", "None", "nan", "N/A", "n/a"}:
        return None
    return s


def parse_float(value: Any) -> Optional[float]:
    """Parse a coordinate; invalid/empty values become None."""
    s = clean_str(value)
    if s is None:
        return None
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def is_valid_school_code(value: Any) -> bool:
    """A valid SMIS school code is exactly 10 digits."""
    s = clean_str(value)
    return bool(s and s.isdigit() and len(s) == 10)


def _school_type(department_code: Optional[str]) -> Optional[str]:
    """Map สังกัด code to the School.school_type vocabulary."""
    if department_code == DEPARTMENT_PUBLIC:
        return "public"
    if department_code == DEPARTMENT_PRIVATE:
        return "private"
    return None


def _address(sub_district: Optional[str], district: Optional[str], province: Optional[str]) -> Optional[str]:
    """Compose a human-readable address from ตำบล/อำเภอ/จังหวัด parts."""
    parts = [p for p in (sub_district, district, province) if p]
    return " ".join(parts) if parts else None


def map_row(row: tuple) -> Optional[dict]:
    """Map one xlsx row (tuple) to a dict of ``School`` column values.

    Returns None for rows without a valid 10-digit code or a name (skipped).
    """
    code = clean_str(row[COL_SCHOOL_CODE])
    name = clean_str(row[COL_SCHOOL_NAME])
    if not is_valid_school_code(code) or not name:
        return None

    department_code = clean_str(row[COL_DEPARTMENT_CODE])
    sub_district = clean_str(row[COL_SUB_DISTRICT])
    district = clean_str(row[COL_DISTRICT])
    province = clean_str(row[COL_PROVINCE])

    return {
        "code": code,
        "name": name,
        "department_code": department_code,
        "department_name": clean_str(row[COL_DEPARTMENT_NAME]),
        "sub_district": sub_district,
        "district": district,
        "province": province,
        "postcode": clean_str(row[COL_POSTCODE]),
        "address": _address(sub_district, district, province),
        "school_type": _school_type(department_code),
        "contact_phone": clean_str(row[COL_PHONE]),
        "contact_email": clean_str(row[COL_EMAIL]),
        "website": clean_str(row[COL_WEBSITE]),
        "latitude": parse_float(row[COL_LATITUDE]),
        "longitude": parse_float(row[COL_LONGITUDE]),
        "data_source": DATA_SOURCE,
        "data_year": DATA_YEAR,
    }
