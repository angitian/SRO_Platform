"""
GovDoc extraction engine (M4 basics — PLAN_V2_MVP_BUILD.md).

Deterministic-first (ADR-0002): heuristic anchors + regex → canonical JSON.
The API layer runs HITL confirmation; an LLM enrich pass (via services/llm/)
is attempted only when a provider is configured and the deterministic
confidence is low.

Anchors (official Thai documents): ด้วย / ตามที่ / ในการนี้ / จึงเรียนมาเพื่อ
โปรดพิจารณา / ขออนุมัติ / มีคำสั่งดังต่อไปนี้ ...
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .thai_locale import THAI_MONTHS_FULL, THAI_MONTHS_SHORT, parse_thai_date

# ── anchors ──────────────────────────────────────────────────────────────────
CONTEXT_ANCHORS = ["ตามที่", "ด้วย", "เนื่องจาก"]
OBJECTIVE_ANCHORS = ["ในการนี้", "จึงขอ", "ขออนุมัติ", "จึงเรียนมา", "จึงมีความประสงค์"]
CONCLUSION_ANCHORS = ["จึงเรียนมาเพื่อโปรดพิจารณา", "จึงเรียนมาเพื่อทราบ", "จึงขออนุมัติ"]

DOC_NUMBER_RE = re.compile(r"(?:เลขที่|ที่)\s*([\u0E00-\u0E7F]{0,4}\s*\d{3,5}/\s*\u0E27?\s*\d+)")
ORDER_NUMBER_RE = re.compile(r"(?:คำสั่ง(?:ที่)?|ที่)\s*(\d{1,3})\s*/\s*(\d{3,4})")
TITLE_RE = re.compile(r"เรื่อง\s*[:：]?\s*(.+)")

# Anchored on REAL Thai month names (full + abbreviated, dot optional) so the
# date regex cannot false-positive on "วันที่" etc.
_MONTH_ALT = "|".join(sorted(
    set(THAI_MONTHS_FULL + [m.rstrip(".") for m in THAI_MONTHS_SHORT]),
    key=len, reverse=True,
))
DATE_RE = re.compile(r"(\d{1,2})\s*(?:เดือน)?\s*(" + _MONTH_ALT + r")\.?\s*(\d{2,4})")
AMOUNT_RE = re.compile(r"(\d[\d,]*)\s*(?:บาท|บ.)")
DEADLINE_RE = re.compile(
    r"(?:ภายใน|ไม่เกิน|ก่อน|ภายในวันที่|ภายในวัน)\s*"
    r"(\d{1,2})\s*(?:เดือน)?\s*(" + _MONTH_ALT + r")\.?\s*(\d{2,4})"
)
SCHEDULE_HEADER_RE = re.compile(r"(กำหนดการ|กำหนดการจัดกิจกรรม)")


def _strip(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _split_sections(text: str) -> Dict[str, str]:
    """narrative → context / objective / conclusion via anchors."""
    sections = {"context": "", "objective": "", "conclusion": ""}
    # find anchor positions
    positions = []
    for anchor in CONTEXT_ANCHORS:
        idx = text.find(anchor)
        if idx >= 0:
            positions.append((idx, "context", len(anchor)))
    for anchor in OBJECTIVE_ANCHORS:
        idx = text.find(anchor)
        if idx >= 0:
            positions.append((idx, "objective", len(anchor)))
    for anchor in CONCLUSION_ANCHORS:
        idx = text.find(anchor)
        if idx >= 0:
            positions.append((idx, "conclusion", len(anchor)))

    # Dedupe by index: the LONGEST anchor wins (e.g. "จึงเรียนมาเพื่อโปรดพิจารณา"
    # also starts with objective anchor "จึงเรียนมา" — conclusion must win).
    _PRIORITY = {"conclusion": 3, "objective": 2, "context": 1}
    best: Dict[int, tuple] = {}
    for idx, kind, length in positions:
        prev = best.get(idx)
        if prev is None or (length, _PRIORITY[kind]) > (prev[1], _PRIORITY[prev[0]]):
            best[idx] = (kind, length)
    ordered = sorted(best.items())

    if not ordered:
        sections["context"] = text[:200]
        return sections
    for i, (idx, (kind, _length)) in enumerate(ordered):
        end = ordered[i + 1][0] if i + 1 < len(ordered) else len(text)
        chunk = text[idx:end].strip()
        if kind == "context" and not sections["context"]:
            sections["context"] = chunk
        elif kind == "objective" and not sections["objective"]:
            sections["objective"] = chunk
        elif kind == "conclusion":
            sections["conclusion"] = max(sections["conclusion"], chunk, key=len)
    return sections


def _extract_deadlines(text: str) -> List[Dict]:
    """'ส่ง ปพ.5 ภายใน 18 ตุลาคม 2569' → [{task, due_date_iso, category}]."""
    deadlines = []
    for m in DEADLINE_RE.finditer(text):
        day, month_txt, year_txt = m.group(1), m.group(2), m.group(3)
        d = parse_thai_date(f"{day} {month_txt} {year_txt}")
        if not d:
            continue
        before = text[max(0, m.start() - 80):m.start()]
        task = _strip(before)[-60:] or "ภาระงาน"
        # task category guess by keyword
        category = "DUTY"
        if "ปพ" in task:
            category = "PP5_SUBMISSION"
        elif "สอบ" in task:
            category = "EXAM_PREP"
        elif "รายงาน" in task or "โครงงาน" in task:
            category = "PROJECT_REPORT"
        deadlines.append({
            "task": task,
            "due_date_iso": d.isoformat(),
            "category": category,
        })
    return deadlines


def _extract_schedule(text: str) -> List[Dict]:
    """กำหนดการ block → schedule_activities (date_iso + location + activities)."""
    activities = []
    m = SCHEDULE_HEADER_RE.search(text)
    if not m:
        return activities
    block = text[m.end():m.end() + 1500]
    # find every date row in the schedule block (the text may be one long line)
    for dm in DATE_RE.finditer(block):
        d = parse_thai_date(f"{dm.group(1)} {dm.group(2)} {dm.group(3)}")
        if not d:
            continue
        before = block[max(0, dm.start() - 60):dm.start()]
        # skip deadline-context dates ("ภายใน 18 พฤศจิกายน 2569" is a task, not a schedule day)
        if re.search(r"(?:ภายใน|ไม่เกิน|ก่อน|ภายในวันที่)", before):
            continue
        detail = _strip(before)[-60:] + " " + dm.group(0)
        activities.append({
            "day_sequence": len(activities) + 1,
            "date_iso": d.isoformat(),
            "location": _strip(block[dm.end():dm.end() + 40]),
            "activities": [{"time_range": "", "detail": detail[:120]}],
        })
    return activities


def extract_govdoc(text: str) -> Dict:
    """Deterministic canonical JSON from raw document text."""
    text = text or ""
    clean = _strip(text)

    header: Dict = {}
    m = DOC_NUMBER_RE.search(clean)
    if m:
        header["doc_number"] = m.group(1).replace(" ", "").replace("\u00a0", "")
    m = ORDER_NUMBER_RE.search(clean)
    if m:
        header["order_number"] = f"{m.group(1)}/{m.group(2)}"
    m = TITLE_RE.search(clean)
    if m:
        title = _strip(m.group(1))
        if title:
            header["title"] = title
    if "title" not in header:
        # fallback: first meaningful line
        first_lines = [l for l in (clean.split("\n")) if _strip(l)]
        if first_lines:
            header["title"] = _strip(first_lines[0])[:200]

    dm = DATE_RE.search(clean)
    if dm:
        d = parse_thai_date(f"{dm.group(1)} {dm.group(2)} {dm.group(3)}")
        if d:
            header["doc_date_raw"] = f"{dm.group(1)} {dm.group(2)} {dm.group(3)}"
            header["doc_date_iso"] = d.isoformat()

    sections = _split_sections(clean)
    deadlines = _extract_deadlines(clean)
    schedule = _extract_schedule(clean)

    amounts = [float(a.replace(",", "")) for a in AMOUNT_RE.findall(clean)]
    financial = {"total_amount": sum(amounts)} if amounts else {}

    # confidence: how many signal fields were found
    signals = sum([
        bool(header.get("doc_number") or header.get("order_number")),
        bool(header.get("doc_date_iso")),
        bool(header.get("title")),
        bool(sections["objective"] or sections["conclusion"]),
        bool(deadlines),
        bool(schedule),
    ])
    confidence = min(1.0, signals / 4.0)

    return {
        "meta": {
            "template_type": "official_memo",
            "parser_version": "govdoc-v1.0.0",
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "confidence": confidence,
        },
        "header": header,
        "narrative": sections,
        "financial": financial,
        "schedule_activities": schedule,
        "deadlines": deadlines,
    }
