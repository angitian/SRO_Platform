"""
Thai Localization Engine (govdoc-engine.md §4.2 — deterministic, ADR-0002).

* พ.ศ. ↔ ค.ศ. date parser — full and abbreviated Thai month names
* Thai Baht text formatter ("บาทถ้วน")
"""
from __future__ import annotations

import re
from datetime import date
from typing import Optional

# ── month names ──────────────────────────────────────────────────────────────
THAI_MONTHS_FULL = [
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
]
THAI_MONTHS_SHORT = [
    "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
    "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.",
]
# tolerates missing trailing dot ("ม.ค" / "มค")
THAI_MONTH_PATTERNS = [THAI_MONTHS_FULL, THAI_MONTHS_SHORT]

MONTH_INDEX: dict = {}
for _i, _m in enumerate(THAI_MONTHS_FULL):
    MONTH_INDEX[_m] = _i + 1
for _i, _m in enumerate(THAI_MONTHS_SHORT):
    key = _m.rstrip(".").replace(".", "")
    MONTH_INDEX[key] = _i + 1

# Full short-name without dots: "มค" → 1 ... "ธค" → 12
for _i, _m in enumerate(THAI_MONTHS_FULL):
    MONTH_INDEX[_m[:2]] = _i + 1


def be_to_ce(year: int) -> int:
    """พ.ศ. → ค.ศ. (assume BE when ≥ 2500)."""
    return year - 543 if year >= 2500 else year


def parse_thai_date(text: str) -> Optional[date]:
    """Parse '14 กันยายน 2569' / '14 ก.ย. 2569' / '14/9/2569' → date.

    Returns None when unparseable (callers fall back to LLM/HITL).
    """
    if not text:
        return None
    t = text.strip()
    # 14/9/2569 or 14-9-69
    m = re.match(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})$", t)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if year < 100:
            year += 2500 if year >= 40 else 2600 - 100  # 69 → 2569, 16 → 2516?  use 2500 base
        year = be_to_ce(year)
        try:
            return date(year, month, day)
        except ValueError:
            return None

    # '14 กันยายน 2569' / '14 ก.ย. 2569'
    m = re.match(
        r"^(\d{1,2})\s+([\u0E00-\u0E7F.]+?)\s*(\d{2,4})$", t
    )
    if m:
        day = int(m.group(1))
        month_key = m.group(2).strip().rstrip(".").replace(".", "")
        month = MONTH_INDEX.get(month_key)
        if not month:
            # try full-name prefix match (e.g. "กันยายน" already exact)
            for full in THAI_MONTHS_FULL:
                if month_key.startswith(full):
                    month = THAI_MONTHS_FULL.index(full) + 1
                    break
        if not month:
            return None
        year = be_to_ce(int(m.group(3)))
        try:
            return date(year, month, day)
        except ValueError:
            return None
    return None


def format_date_thai(d: date) -> str:
    """date → '14 กันยายน 2569' (BE)."""
    return f"{d.day} {THAI_MONTHS_FULL[d.month - 1]} {d.year + 543}"


# ── Thai Baht text ───────────────────────────────────────────────────────────
_THAI_DIGITS = ["", "หนึ่ง", "สอง", "สาม", "สี่", "ห้า", "หก", "เจ็ด", "แปด", "เก้า"]
_THAI_POSITIONS = ["", "สิบ", "ร้อย", "พัน", "หมื่น", "แสน", "ล้าน"]


def _number_to_thai(n: int) -> str:
    """0–9,999,999 → Thai text (deterministic)."""
    if n == 0:
        return "ศูนย์"
    if n >= 1_000_000:
        millions, rest = divmod(n, 1_000_000)
        head = _number_to_thai(millions) + "ล้าน"
        return head + (_number_to_thai(rest) if rest else "")
    parts = []
    digits = [int(c) for c in str(n)]
    length = len(digits)
    for i, d in enumerate(digits):
        pos = length - i - 1  # 0=unit
        if d == 0:
            continue
        if pos == 1 and d == 1:
            parts.append("สิบ")
            continue
        if pos == 1 and d == 2:
            parts.append("ยี่สิบ")
            continue
        if pos == 0 and d == 1 and parts:
            parts.append("เอ็ด")
            continue
        parts.append(_THAI_DIGITS[d] + _THAI_POSITIONS[pos])
    return "".join(parts)


def baht_text(amount: float) -> str:
    """45000.00 → 'สี่หมื่นห้าพันบาทถ้วน' · 45000.50 → 'สี่หมื่นห้าพันบาทห้าสิบสตางค์'."""
    baht = int(amount)
    satang = int(round((amount - baht) * 100))
    text = _number_to_thai(baht) + "บาท"
    if satang == 0:
        return text + "ถ้วน"
    return text + _number_to_thai(satang) + "สตางค์"
