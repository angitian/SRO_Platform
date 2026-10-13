"""
GovDoc extraction tests (M4 — PLAN_V2_MVP_BUILD.md benchmark: real Thai
official documents → canonical JSON).

Sample documents are representative หนังสือราชการ/คำสั่ง school circulars.
"""
import pytest

from plugins.govdoc.extraction import extract_govdoc

SAMPLE_ORDER = """คำสั่งโรงเรียนสาธิตพัฒนา
ที่ 45/2569
เรื่อง แต่งตั้งคณะกรรมการจัดกิจกรรมค่ายวิทยาศาสตร์
------------------------------------------------------------------

ด้วย โรงเรียนสาธิตพัฒนา กำหนดจัดกิจกรรมค่ายวิทยาศาสตร์ ประจำปีการศึกษา 2569
ในการนี้ จึงขออนุมัติแต่งตั้งคณะกรรมการดำเนินงานดังนี้
1. นายสมชาย ใจดี ประธานกรรมการ
2. นางสาวสมหญิง รักเรียน กรรมการและเลขานุการ

กำหนดการจัดกิจกรรม
วันแรก 14 ตุลาคม 2569 ณ ศูนย์เรียนรู้ธรรมชาติ
วันที่สอง 15 ตุลาคม 2569 ณ ทุ่งนาเรียนรู้

จึงเรียนมาเพื่อโปรดพิจารณาอนุมัติ
ส่งรายงานผลการดำเนินงานภายใน 18 พฤศจิกายน 2569
"""

SAMPLE_MEMO = """บันทึกข้อความ
ส่วนราชการ กลุ่มสาระการเรียนรู้วิทยาศาสตร์
ที่ ศธ 04001/ว 123 วันที่ 10 กันยายน 2569
เรื่อง ขออนุมัติจัดกิจกรรมและใช้ยานพาหนะ

ตามที่กลุ่มสาระการเรียนรู้วิทยาศาสตร์กำหนดจัดกิจกรรมค่ายวิทยาศาสตร์
ในการนี้ จึงมีความประสงค์ขออนุมัติจัดกิจกรรมและใช้งบประมาณ 45,000 บาท
จึงเรียนมาเพื่อโปรดพิจารณาอนุมัติ
"""


def test_extract_order_document():
    result = extract_govdoc(SAMPLE_ORDER)
    header = result["header"]
    assert header["order_number"] == "45/2569"
    assert "ค่ายวิทยาศาสตร์" in header["title"]
    assert result["narrative"]["conclusion"]
    assert result["narrative"]["objective"]

    # schedule_activities from กำหนดการ
    schedule = result["schedule_activities"]
    assert len(schedule) >= 2
    assert schedule[0]["date_iso"] == "2026-10-14"

    # deadline extraction
    deadlines = result["deadlines"]
    assert any(d["due_date_iso"] == "2026-11-18" for d in deadlines)


def test_extract_memo_document():
    result = extract_govdoc(SAMPLE_MEMO)
    header = result["header"]
    assert header["doc_number"] == "ศธ04001/ว123" or "04001" in header["doc_number"]
    assert header["doc_date_iso"] == "2026-09-10"
    assert "ยานพาหนะ" in header["title"]
    assert result["financial"]["total_amount"] == 45000.0
    assert "ตามที่" in result["narrative"]["context"]


def test_extract_empty_text():
    result = extract_govdoc("")
    assert result["header"] == {}
    assert result["meta"]["confidence"] == 0.0
