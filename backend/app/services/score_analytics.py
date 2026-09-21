# -*- coding: utf-8 -*-
"""Score Analytics Engine: Basic statistics, student grouping, and item analysis."""

import logging
import math
from io import BytesIO
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def calculate_statistics(scores: List[float], max_score: float = 100.0) -> Dict[str, Any]:
    """Calculate basic statistics for a list of scores.

    Args:
        scores: List of raw scores (not percentages).
        max_score: Maximum possible score.

    Returns:
        Dict with mean, sd, max, min, pass_rate.
    """
    if not scores:
        return {"mean": 0, "sd": 0, "max": 0, "min": 0, "pass_rate": 0, "count": 0}

    n = len(scores)
    mean = sum(scores) / n
    variance = sum((s - mean) ** 2 for s in scores) / n  # population SD
    sd = math.sqrt(variance)
    mx = max(scores)
    mn = min(scores)

    # Pass rate: percentage of students scoring >= 50% of max_score
    pass_threshold = max_score * 0.5
    pass_count = sum(1 for s in scores if s >= pass_threshold)
    pass_rate = round((pass_count / n) * 100, 1)

    return {
        "mean": round(mean, 1),
        "sd": round(sd, 1),
        "max": round(mx, 1),
        "min": round(mn, 1),
        "pass_rate": pass_rate,
        "count": n,
    }


def group_students(scores: List[float], max_score: float = 100.0) -> Dict[str, Any]:
    """Group students into High/Medium/Low based on percentage thresholds.

    - High (เก่ง): >= 80% of max_score
    - Medium (กลาง): 50% <= score < 80%
    - Low (อ่อน): < 50%

    Returns:
        Dict with counts and percentages for each group.
    """
    if not scores:
        return {
            "high": {"count": 0, "pct": 0},
            "medium": {"count": 0, "pct": 0},
            "low": {"count": 0, "pct": 0},
            "total": 0,
        }

    n = len(scores)
    high_threshold = max_score * 0.8
    mid_threshold = max_score * 0.5

    high_count = sum(1 for s in scores if s >= high_threshold)
    medium_count = sum(1 for s in scores if mid_threshold <= s < high_threshold)
    low_count = sum(1 for s in scores if s < mid_threshold)

    return {
        "high": {"count": high_count, "pct": round((high_count / n) * 100, 1)},
        "medium": {"count": medium_count, "pct": round((medium_count / n) * 100, 1)},
        "low": {"count": low_count, "pct": round((low_count / n) * 100, 1)},
        "total": n,
    }


def analyze_items(
    per_student_scores: List[List[float]],
    max_per_item: float = 1.0,
) -> List[Dict[str, Any]]:
    """Perform item analysis on per-student, per-item scores.

    Args:
        per_student_scores: List of lists, where each inner list is one student's scores per item.
        max_per_item: Maximum score per item (default 1.0).

    Returns:
        List of dicts per item with difficulty (p), discrimination (r), and flag.
    """
    if not per_student_scores:
        return []

    n_students = len(per_student_scores)
    n_items = len(per_student_scores[0]) if per_student_scores else 0

    # Precompute each student's total ONCE (O(students x items)) instead of
    # inside the per-item loop (was O(items^2 x students)).
    student_totals = [sum(student_scores) for student_scores in per_student_scores]

    results: List[Dict[str, Any]] = []

    for item_idx in range(n_items):
        item_scores = []

        for student_scores in per_student_scores:
            if item_idx < len(student_scores):
                item_scores.append(student_scores[item_idx])
            else:
                item_scores.append(0.0)

        # Difficulty (p): mean item score / max item score
        mean_item = sum(item_scores) / n_students if n_students > 0 else 0
        p = mean_item / max_per_item if max_per_item > 0 else 0
        p = round(p, 3)

        # Discrimination (r): point-biserial approximation using upper/lower 27%
        # Sort students by total score
        sorted_pairs = sorted(zip(item_scores, student_totals), key=lambda x: x[1])
        lower_count = max(1, int(n_students * 0.27))
        upper_count = max(1, int(n_students * 0.27))

        lower_scores = [p[0] for p in sorted_pairs[:lower_count]]
        upper_scores = [p[0] for p in sorted_pairs[-upper_count:]]

        lower_mean = sum(lower_scores) / len(lower_scores) if lower_scores else 0
        upper_mean = sum(upper_scores) / len(upper_scores) if upper_scores else 0

        r = (upper_mean - lower_mean) / max_per_item if max_per_item > 0 else 0
        r = round(r, 3)

        # Flags
        flags = []
        if p < 0.3:
            flags.append("too_hard")
        if p > 0.9:
            flags.append("too_easy")
        if r < 0.2:
            flags.append("poor_discrimination")

        results.append({
            "item_no": item_idx + 1,
            "difficulty_p": p,
            "discrimination_r": r,
            "mean_score": round(mean_item, 2),
            "flag": ", ".join(flags) if flags else None,
        })

    return results


def run_full_analytics(
    records: List[Dict[str, Any]],
    per_item: bool = False,
) -> Dict[str, Any]:
    """Run the complete analytics pipeline on extracted score records.

    Args:
        records: List of record dicts from score_extractor.extract_scores_with_overrides.
                 Each record has: total_score, max_score, scores (list), etc.
        per_item: Whether to include item analysis (requires per-item scores).

    Returns:
        Dict with statistics, grouping, and optionally item_analysis.
    """
    total_scores = [r["total_score"] for r in records]
    max_score = records[0]["max_score"] if records else 100.0

    stats = calculate_statistics(total_scores, max_score)
    grouping = group_students(total_scores, max_score)

    result: Dict[str, Any] = {
        "statistics": stats,
        "grouping": grouping,
    }

    if per_item and records:
        per_student_scores = [r["scores"] for r in records]
        # Determine max per item from the first record
        max_per_item = 1.0
        if records[0].get("scores"):
            # If total max_score = n_items * max_per_item, then max_per_item = max_score / n_items
            n_items = len(records[0]["scores"])
            if n_items > 0:
                max_per_item = max_score / n_items

        result["item_analysis"] = analyze_items(per_student_scores, max_per_item)

    return result


def generate_excel_report(
    records: List[Dict[str, Any]],
    statistics: Dict[str, Any],
    grouping: Dict[str, Any],
    item_analysis: Optional[List[Dict[str, Any]]] = None,
    exam_title: str = "รายงานผลสัมฤทธิ์ทางการเรียน",
    ai_diagnostic: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generate an Excel report with scores and statistics.

    Returns:
        Excel file bytes.
    """
    import pandas as pd
    from io import BytesIO

    # Student scores sheet
    student_rows = []
    for r in records:
        row = {
            "เลขที่": r.get("anonymized_id", ""),
            "ชื่อ-นามสกุล": r.get("student_name", ""),
            "ห้อง": r.get("classroom", ""),
            "คะแนนรวม": r["total_score"],
            "คะแนนเต็ม": r["max_score"],
            "ร้อยละ": round((r["total_score"] / r["max_score"] * 100) if r["max_score"] > 0 else 0, 1),
        }
        # Add per-item scores if available
        for i, s in enumerate(r.get("scores", [])):
            row[f"ข้อ {i+1}"] = s
        student_rows.append(row)

    df_students = pd.DataFrame(student_rows)

    # Statistics sheet
    stats_rows = [
        {"ตัวชี้วัด": "ค่าเฉลี่ย (Mean)", "ค่า": statistics.get("mean", "-")},
        {"ตัวชี้วัด": "ส่วนเบี่ยงเบนมาตรฐาน (SD)", "ค่า": statistics.get("sd", "-")},
        {"ตัวชี้วัด": "คะแนนสูงสุด (Max)", "ค่า": statistics.get("max", "-")},
        {"ตัวชี้วัด": "คะแนนต่ำสุด (Min)", "ค่า": statistics.get("min", "-")},
        {"ตัวชี้วัด": "อัตราการผ่าน (Pass Rate %)", "ค่า": statistics.get("pass_rate", "-")},
        {"ตัวชี้วัด": "จำนวนนักเรียน", "ค่า": statistics.get("count", "-")},
    ]
    df_stats = pd.DataFrame(stats_rows)

    # Grouping sheet
    group_rows = [
        {"กลุ่ม": "กลุ่มเก่ง (≥80%)", "จำนวน": grouping.get("high", {}).get("count", 0), "ร้อยละ": grouping.get("high", {}).get("pct", 0)},
        {"กลุ่ม": "กลุ่มกลาง (60-79%)", "จำนวน": grouping.get("medium", {}).get("count", 0), "ร้อยละ": grouping.get("medium", {}).get("pct", 0)},
        {"กลุ่ม": "กลุ่มต้องปรับปรุง (<60%)", "จำนวน": grouping.get("low", {}).get("count", 0), "ร้อยละ": grouping.get("low", {}).get("pct", 0)},
    ]
    df_group = pd.DataFrame(group_rows)

    # Write to Excel
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if records:
            df_students.to_excel(writer, sheet_name="คะแนนนักเรียน", index=False)
        df_stats.to_excel(writer, sheet_name="สถิติ", index=False)
        df_group.to_excel(writer, sheet_name="กลุ่มผลสัมฤทธิ์", index=False)

        if item_analysis:
            df_items = pd.DataFrame(item_analysis)
            df_items.to_excel(writer, sheet_name="วิเคราะห์รายข้อ", index=False)

        # AI Diagnostic sheets
        if ai_diagnostic:
            insight_text = ai_diagnostic.get("classroom_overview_insight") or ai_diagnostic.get("classroom_learning_profile") or ""
            ai_insight_rows = [{"หัวข้อ": "บทวิเคราะห์ภาพรวมห้องเรียน", "เนื้อหา": insight_text}]

            wpa = ai_diagnostic.get("wpa_teaching_adjustments") or {}
            if isinstance(wpa, dict):
                if wpa.get("activity_tuning"):
                    ai_insight_rows.append({"หัวข้อ": "WPA: ปรับกิจกรรม", "เนื้อหา": wpa["activity_tuning"]})
                if wpa.get("peer_matching"):
                    ai_insight_rows.append({"หัวข้อ": "WPA: จับคู่เพื่อนช่วยเพื่อน", "เนื้อหา": wpa["peer_matching"]})
                if wpa.get("remediation_strategy"):
                    ai_insight_rows.append({"หัวข้อ": "WPA: กลยุทธ์ซ่อมเสริม", "เนื้อหา": wpa["remediation_strategy"]})

            df_ai_insight = pd.DataFrame(ai_insight_rows)
            df_ai_insight.to_excel(writer, sheet_name="AI วิเคราะห์ห้องเรียน", index=False)

            student_diagnostics = ai_diagnostic.get("student_diagnostics", [])
            if student_diagnostics:
                diag_rows = []
                for sd in student_diagnostics:
                    strengths = sd.get("behavioral_strength") or ", ".join(sd.get("strengths", []))
                    weaknesses = sd.get("behavioral_weakness") or ", ".join(sd.get("weaknesses", []))
                    remediation = sd.get("wpa_individual_plan") or sd.get("remediation_plan") or "-"
                    diag_rows.append({
                        "#": sd.get("student_index", ""),
                        "รหัสนักเรียน": sd.get("anonymized_id", ""),
                        "จุดแข็ง": strengths or "-",
                        "จุดที่ต้องพัฒนา": weaknesses or "-",
                        "แผนซ่อมเสริม": remediation,
                    })
                df_diag = pd.DataFrame(diag_rows)
                df_diag.to_excel(writer, sheet_name="AI วินิจฉัยรายบุคคล", index=False)

    return output.getvalue()


def generate_pdf_report(
    records: List[Dict[str, Any]],
    statistics: Dict[str, Any],
    grouping: Dict[str, Any],
    item_analysis: Optional[List[Dict[str, Any]]] = None,
    exam_title: str = "รายงานผลสัมฤทธิ์ทางการเรียน",
    ai_diagnostic: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generate a PDF report with scores and statistics.

    Returns:
        PDF file bytes.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import os

    # Register a Thai-capable font (fallback to Helvetica if not available)
    font_name = "Helvetica"
    thai_font_paths = [
        "/usr/share/fonts/truetype/tlwg/Garuda.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/THSarabunNew.ttf",
    ]
    for fp in thai_font_paths:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont("ThaiFont", fp))
                font_name = "ThaiFont"
                break
            except Exception:
                continue

    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, topMargin=20 * mm, bottomMargin=20 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CustomTitle", parent=styles["Title"], fontName=font_name, fontSize=16)
    heading_style = ParagraphStyle("CustomHeading", parent=styles["Heading2"], fontName=font_name, fontSize=13)
    normal_style = ParagraphStyle("CustomNormal", parent=styles["Normal"], fontName=font_name, fontSize=10)

    elements: List[Any] = []

    # Title
    elements.append(Paragraph(exam_title, title_style))
    elements.append(Spacer(1, 10 * mm))

    # Statistics section
    elements.append(Paragraph("สถิติภาพรวม", heading_style))
    elements.append(Spacer(1, 5 * mm))
    stats_data = [
        ["ตัวชี้วัด", "ค่า"],
        ["ค่าเฉลี่ย (Mean)", str(statistics["mean"])],
        ["ส่วนเบี่ยงเบนมาตรฐาน (SD)", str(statistics["sd"])],
        ["คะแนนสูงสุด (Max)", str(statistics["max"])],
        ["คะแนนต่ำสุด (Min)", str(statistics["min"])],
        ["อัตราการผ่าน (Pass Rate)", f"{statistics['pass_rate']}%"],
        ["จำนวนนักเรียน", str(statistics["count"])],
    ]
    stats_table = Table(stats_data, colWidths=[100 * mm, 50 * mm])
    stats_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
    ]))
    elements.append(stats_table)
    elements.append(Spacer(1, 10 * mm))

    # Grouping section
    elements.append(Paragraph("กลุ่มผลสัมฤทธิ์", heading_style))
    elements.append(Spacer(1, 5 * mm))
    group_data = [
        ["กลุ่ม", "จำนวน", "ร้อยละ"],
        ["กลุ่มเก่ง (≥80%)", str(grouping["high"]["count"]), f"{grouping['high']['pct']}%"],
        ["กลุ่มกลาง (50-79%)", str(grouping["medium"]["count"]), f"{grouping['medium']['pct']}%"],
        ["กลุ่มอ่อน (<50%)", str(grouping["low"]["count"]), f"{grouping['low']['pct']}%"],
    ]
    group_table = Table(group_data, colWidths=[70 * mm, 40 * mm, 40 * mm])
    group_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10b981")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
    ]))
    elements.append(group_table)
    elements.append(Spacer(1, 10 * mm))

    # Student scores table (first page)
    elements.append(Paragraph("รายชื่อและคะแนนนักเรียน", heading_style))
    elements.append(Spacer(1, 5 * mm))
    student_header = ["เลขที่", "ชื่อ", "คะแนน", "ร้อยละ"]
    student_rows = [student_header]
    for r in records:
        pct = round((r["total_score"] / r["max_score"] * 100) if r["max_score"] > 0 else 0, 1)
        student_rows.append([
            r.get("anonymized_id", ""),
            r.get("student_name", "")[:30],
            str(r["total_score"]),
            f"{pct}%",
        ])

    student_table = Table(student_rows, colWidths=[30 * mm, 70 * mm, 25 * mm, 25 * mm])
    student_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
    ]))
    elements.append(student_table)

    # Item analysis section
    if item_analysis:
        elements.append(PageBreak())
        elements.append(Paragraph("การวิเคราะห์รายข้อ (Item Analysis)", heading_style))
        elements.append(Spacer(1, 5 * mm))
        item_header = ["ข้อที่", "ความยาก (p)", "อำนาจจำแนก (r)", "ค่าเฉลี่ย", "สถานะ"]
        item_rows = [item_header]
        for item in item_analysis:
            item_rows.append([
                str(item["item_no"]),
                str(item["difficulty_p"]),
                str(item["discrimination_r"]),
                str(item["mean_score"]),
                item.get("flag") or "-",
            ])

        item_table = Table(item_rows, colWidths=[25 * mm, 35 * mm, 35 * mm, 25 * mm, 45 * mm])
        item_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8b5cf6")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
        ]))
        elements.append(item_table)

    # AI Diagnostic section
    insight_text = (ai_diagnostic or {}).get("classroom_overview_insight") or (ai_diagnostic or {}).get("classroom_learning_profile") or ""
    if ai_diagnostic and insight_text:
        elements.append(PageBreak())
        elements.append(Paragraph("บทวิเคราะห์เชิงลึกจาก AI (AI Classroom Insight)", heading_style))
        elements.append(Spacer(1, 5 * mm))
        insight_style = ParagraphStyle("AIInsight", parent=normal_style, fontSize=10, leading=14, textColor=colors.HexColor("#4c1d95"))
        elements.append(Paragraph(insight_text.replace("\n", "<br/>"), insight_style))
        elements.append(Spacer(1, 10 * mm))

        # WPA teaching adjustments
        wpa = ai_diagnostic.get("wpa_teaching_adjustments") or {}
        if isinstance(wpa, dict) and (wpa.get("activity_tuning") or wpa.get("peer_matching") or wpa.get("remediation_strategy")):
            elements.append(Paragraph("ข้อเสนอแนะการปรับการสอนสำหรับ วPA", heading_style))
            elements.append(Spacer(1, 5 * mm))
            wpa_lines = []
            if wpa.get("activity_tuning"):
                wpa_lines.append(f"1. ปรับกิจกรรม: {wpa['activity_tuning']}")
            if wpa.get("peer_matching"):
                wpa_lines.append(f"2. จับคู่เพื่อนช่วยเพื่อน: {wpa['peer_matching']}")
            if wpa.get("remediation_strategy"):
                wpa_lines.append(f"3. กลยุทธ์ซ่อมเสริม: {wpa['remediation_strategy']}")
            for line in wpa_lines:
                elements.append(Paragraph(line, normal_style))
            elements.append(Spacer(1, 10 * mm))

        # Per-student diagnostics
        student_diagnostics = ai_diagnostic.get("student_diagnostics", [])
        if student_diagnostics:
            elements.append(Paragraph("การวินิจฉัยรายบุคคลและแผนซ่อมเสริม", heading_style))
            elements.append(Spacer(1, 5 * mm))
            diag_header = ["#", "จุดแข็ง", "จุดที่ต้องพัฒนา", "แผนซ่อมเสริม"]
            diag_rows = [diag_header]
            for sd in student_diagnostics:
                strengths = (sd.get("behavioral_strength") or ", ".join(sd.get("strengths", [])))[:80]
                weaknesses = (sd.get("behavioral_weakness") or ", ".join(sd.get("weaknesses", [])))[:80]
                remediation = (sd.get("wpa_individual_plan") or sd.get("remediation_plan") or "")[:120]
                diag_rows.append([
                    str(sd.get("student_index", "")),
                    strengths or "-",
                    weaknesses or "-",
                    remediation or "-",
                ])
            diag_table = Table(diag_rows, colWidths=[12 * mm, 45 * mm, 45 * mm, 68 * mm])
            diag_table.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7c3aed")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f3ff")]),
            ]))
            elements.append(diag_table)

    doc.build(elements)
    return output.getvalue()


def _docx_setup_thai_font(doc):
    """Set default Thai font for the document."""
    from docx.shared import Pt
    from docx.oxml.ns import qn

    style = doc.styles["Normal"]
    font = style.font
    font.name = "TH Sarabun New"
    font.size = Pt(16)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        from docx.oxml import OxmlElement
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), "TH Sarabun New")


def _docx_add_table(doc, rows_data: list, col_count: int, font_size: int = 14):
    """Add a styled table to the document."""
    from docx.shared import Pt
    from docx.enum.table import WD_TABLE_ALIGNMENT

    table = doc.add_table(rows=len(rows_data), cols=col_count)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row_data in enumerate(rows_data):
        for j, cell_text in enumerate(row_data):
            cell = table.cell(i, j)
            cell.text = str(cell_text)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.name = "TH Sarabun New"
                    run.font.size = Pt(font_size)
                    if i == 0:
                        run.bold = True
    return table


def _docx_add_section_header(doc, text: str):
    """Add a bold section header paragraph."""
    from docx.shared import Pt
    h = doc.add_paragraph()
    run = h.add_run(text)
    run.bold = True
    run.font.size = Pt(18)


def _docx_add_stats_table(doc, statistics: dict):
    """Add statistics summary table."""
    stats_data = [
        ["ตัวชี้วัด", "ค่า"],
        ["ค่าเฉลี่ย (Mean)", str(statistics.get("mean", "-"))],
        ["ส่วนเบี่ยงเบนมาตรฐาน (SD)", str(statistics.get("sd", "-"))],
        ["คะแนนสูงสุด (Max)", str(statistics.get("max", "-"))],
        ["คะแนนต่ำสุด (Min)", str(statistics.get("min", "-"))],
        ["อัตราการผ่าน (Pass Rate)", f"{statistics.get('pass_rate', 0)}%"],
        ["จำนวนนักเรียน", str(statistics.get("count", 0))],
    ]
    _docx_add_table(doc, stats_data, 2, font_size=14)


def _docx_add_grouping_table(doc, grouping: dict):
    """Add grouping distribution table."""
    group_data = [
        ["กลุ่ม", "จำนวน", "ร้อยละ"],
        ["กลุ่มเก่ง (≥80%)", str(grouping.get("high", {}).get("count", 0)), f"{grouping.get('high', {}).get('pct', 0)}%"],
        ["กลุ่มกลาง (60-79%)", str(grouping.get("medium", {}).get("count", 0)), f"{grouping.get('medium', {}).get('pct', 0)}%"],
        ["กลุ่มต้องปรับปรุง (<60%)", str(grouping.get("low", {}).get("count", 0)), f"{grouping.get('low', {}).get('pct', 0)}%"],
    ]
    _docx_add_table(doc, group_data, 3, font_size=14)


def _docx_add_item_analysis_table(doc, item_analysis: list):
    """Add item analysis quality table."""
    ia_header = ["ข้อที่", "ความยาก (p)", "อำนาจจำแนก (r)", "คะแนนเต็ม", "สถานะ"]
    ia_rows = [ia_header]
    for item in item_analysis:
        p_val = item.get("difficulty_p", "-")
        r_val = item.get("discrimination_r", "-")
        max_pts = item.get("max_points", "-")
        flags = []
        if isinstance(p_val, (int, float)):
            if p_val < 0.3:
                flags.append("ยากเกินเกณฑ์")
            elif p_val > 0.8:
                flags.append("ง่ายเกินเกณฑ์")
        if isinstance(r_val, (int, float)) and r_val < 0.2:
            flags.append("อำนาจจำแนกต่ำ")
        status = ", ".join(flags) if flags else "ปกติ"
        ia_rows.append([
            str(item.get("item_no", "")),
            f"{p_val:.3f}" if isinstance(p_val, (int, float)) else str(p_val),
            f"{r_val:.3f}" if isinstance(r_val, (int, float)) else str(r_val),
            str(max_pts),
            status,
        ])
    _docx_add_table(doc, ia_rows, len(ia_header), font_size=12)


def _docx_add_ai_diagnostics_table(doc, student_diagnostics: list):
    """Add per-student AI diagnostics table."""
    diag_header = ["#", "จุดแข็ง", "จุดที่ต้องพัฒนา", "แผนซ่อมเสริม"]
    diag_rows = [diag_header]
    for sd in student_diagnostics:
        strengths = sd.get("behavioral_strength") or ", ".join(sd.get("strengths", []))
        weaknesses = sd.get("behavioral_weakness") or ", ".join(sd.get("weaknesses", []))
        remediation = sd.get("wpa_individual_plan") or sd.get("remediation_plan") or "-"
        diag_rows.append([
            str(sd.get("student_index", "")),
            strengths or "-",
            weaknesses or "-",
            remediation,
        ])
    _docx_add_table(doc, diag_rows, len(diag_header), font_size=12)


def _docx_add_raw_scores_table(doc, records: list):
    """Add raw scores table."""
    score_header = ["เลขที่", "ชื่อ-นามสกุล", "คะแนนรวม", "คะแนนเต็ม", "ร้อยละ"]
    score_rows = [score_header]
    for r in records:
        pct = round((r["total_score"] / r["max_score"] * 100) if r["max_score"] > 0 else 0, 1)
        score_rows.append([
            r.get("anonymized_id", ""),
            r.get("student_name", ""),
            str(r["total_score"]),
            str(r["max_score"]),
            f"{pct}%",
        ])
    _docx_add_table(doc, score_rows, len(score_header), font_size=12)


def _docx_add_footer(doc):
    """Add footer with signature line."""
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc.add_paragraph()
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("ลงลายมือชื่อ ____________________").font.name = "TH Sarabun New"
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run("(ผู้สอน)")
    run.font.name = "TH Sarabun New"
    run.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("✨ วิเคราะห์โดยระบบ KRÜ AI · สำหรับใช้ในการจัดทำรายงานประจำชุดสอบ")
    run.font.name = "TH Sarabun New"
    run.font.size = Pt(11)
    run.italic = True


def generate_docx_report(
    records: List[Dict[str, Any]],
    statistics: Dict[str, Any],
    grouping: Dict[str, Any],
    item_analysis: Optional[List[Dict[str, Any]]] = None,
    exam_title: str = "รายงานผลสัมฤทธิ์ทางการเรียน",
    ai_diagnostic: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generate a Word (.docx) report — บันทึกข้อความสรุปผลการประเมินทางการเรียนประจำชุดสอบรายครั้ง.

    Returns:
        DOCX file bytes.
    """
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    _docx_setup_thai_font(doc)

    # ── Header ──
    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run("บันทึกข้อความ")
    run.bold = True
    run.font.size = Pt(20)
    run.font.name = "TH Sarabun New"

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.add_run("เรื่อง  ").bold = True
    p.add_run("สรุปผลการประเมินทางการเรียนประจำชุดสอบรายครั้ง")

    p = doc.add_paragraph()
    p.add_run("เรียน  ").bold = True
    p.add_run("ผู้บริหารสถานศึกษา / หัวหน้ากลุ่มสาระการเรียนรู้")

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.add_run(f"ชื่อชุดสอบ: ").bold = True
    p.add_run(exam_title)

    if statistics:
        p = doc.add_paragraph()
        p.add_run(f"จำนวนนักเรียนที่เข้าสอบ: ").bold = True
        p.add_run(f"{statistics.get('count', 0)} คน")

    # ── Section 1: Statistics ──
    if statistics:
        doc.add_paragraph()
        _docx_add_section_header(doc, "ส่วนที่ 1: สรุปเมทริกซ์สถิติตัวเลขและคุณภาพข้อสอบ")
        _docx_add_stats_table(doc, statistics)

        if grouping:
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run("การกระจายผลสัมฤทธิ์:").bold = True
            _docx_add_grouping_table(doc, grouping)

        if item_analysis:
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run("การวิเคราะห์คุณภาพข้อสอบรายข้อ (Item Analysis):").bold = True
            _docx_add_item_analysis_table(doc, item_analysis)

    # ── Section 2: AI Diagnostic ──
    insight = (ai_diagnostic or {}).get("classroom_overview_insight") or (ai_diagnostic or {}).get("classroom_learning_profile") or ""
    if ai_diagnostic and insight:
        doc.add_page_break()
        _docx_add_section_header(doc, "ส่วนที่ 2: บทวิเคราะห์เชิงลึกภาพรวมประจำชุดสอบด้วย AI")

        p = doc.add_paragraph()
        run = p.add_run(insight)
        run.font.name = "TH Sarabun New"
        run.font.size = Pt(15)

        # WPA teaching adjustments
        wpa = ai_diagnostic.get("wpa_teaching_adjustments") or {}
        if isinstance(wpa, dict) and (wpa.get("activity_tuning") or wpa.get("peer_matching") or wpa.get("remediation_strategy")):
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run("ข้อเสนอแนะการปรับการสอนสำหรับ วPA:").bold = True
            wpa_lines = []
            if wpa.get("activity_tuning"):
                wpa_lines.append(f"1. ปรับกิจกรรม: {wpa['activity_tuning']}")
            if wpa.get("peer_matching"):
                wpa_lines.append(f"2. จับคู่เพื่อนช่วยเพื่อน: {wpa['peer_matching']}")
            if wpa.get("remediation_strategy"):
                wpa_lines.append(f"3. กลยุทธ์ซ่อมเสริม: {wpa['remediation_strategy']}")
            for line in wpa_lines:
                p = doc.add_paragraph()
                run = p.add_run(line)
                run.font.name = "TH Sarabun New"
                run.font.size = Pt(14)

        student_diagnostics = ai_diagnostic.get("student_diagnostics", [])
        if student_diagnostics:
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run("การวินิจฉัยรายบุคคลและแผนซ่อมเสริม:").bold = True
            _docx_add_ai_diagnostics_table(doc, student_diagnostics)

    # ── Section 3: Raw Scores ──
    if records:
        doc.add_page_break()
        _docx_add_section_header(doc, "ส่วนที่ 3: ตารางคะแนนดิบและศูนย์วินิจฉัยรายบุคคล")
        _docx_add_raw_scores_table(doc, records)

    # ── Footer ──
    _docx_add_footer(doc)

    output = BytesIO()
    doc.save(output)
    return output.getvalue()
