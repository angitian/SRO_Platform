# -*- coding: utf-8 -*-
"""AI Diagnostic Service: Uses Gemini LLM to generate classroom-level insights
and per-student diagnostic reports from score analysis data."""

import json
import logging
from typing import Any, Dict, List, Optional

from app.config.settings import settings
from app.services.llm.factory import get_provider

logger = logging.getLogger(__name__)


def _build_system_prompt() -> str:
    return (
        "คุณเป็นผู้เชี่ยวชาญด้านการวัดและประเมินผลการศึกษาของไทย "
        "มีความเชี่ยวชาญในการวิเคราะห์ผลสัมฤทธิ์ทางการเรียน การตีความค่า difficulty (p) "
        "และ discrimination index (r) รวมถึงการเขียนแผนซ่อมเสริมรายบุคคล "
        "เพื่อใช้ในการจัดทำรายงาน วPA (วิเทศฐานะ) ของครูผู้สอน\n\n"
        "หน้าที่ของคุณ:\n"
        "1. วิเคราะห์ภาพรวมของห้องเรียนจากสถิติและการกระจายคะแนน\n"
        "2. ระบุปัญหาที่สำคัญ เช่น ข้อสอบที่ยากเกินไป ง่ายเกินไป หรืออำนามจำแนกต่ำ\n"
        "3. วิเคราะห์รายบุคคลว่านักเรียนมีจุดแข็งและจุดที่ต้องพัฒนาอะไร\n"
        "4. เสนอแผนกิจกรรมซ่อมเสริมรายบุคคลที่ครูสามารถนำไปใช้ได้จริงในชั้นเรียน\n\n"
        "กฎข้อห้ามเด็ดขาดในการวิเคราะห์และจัดทำรายงาน:\n"
        "- ห้ามใส่ตัวเลขคะแนนดิบ (เช่น 16/20 คะแนน), เปอร์เซ็นต์ (เช่น 80%), หรือระบุเลขข้อสอบเป็นรายข้อ (เช่น ทำดีในข้อ 1, 2, 3 หรือ ทำผิดข้อ 4, 8) ลงในเนื้อหาบทวิเคราะห์เด็ดขาด เนื่องจากหน้าจอระบบ (Frontend UI) มีแถบกราฟแสดงข้อมูลสถิติเชิงปริมาณชุดนี้แยกไว้ชัดเจนแล้ว\n"
        "- ห้ามใช้คำฟุ่มเฟือยที่เป็นการอ่านทวนข้อมูลเชิงปริมาณดิบ ให้มุ่งเน้นการวิเคราะห์เชิงคุณภาพวิชาการ (Qualitative Academic Interpretation) เท่านั้น\n\n"
        "สำคัญ: ต้องตอบกลับเป็น JSON เท่านั้น ตามรูปแบบที่กำหนดใน user prompt"
    )


def _build_user_prompt(
    statistics: Dict[str, Any],
    item_analysis: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
    grouping: Dict[str, Any],
    exam_title: str,
) -> str:
    # Summarize statistics
    stats_text = (
        f"ค่าเฉลี่ย (Mean): {statistics.get('mean', 0):.2f}\n"
        f"ส่วนเบี่ยงเบนมาตรฐาน (SD): {statistics.get('sd', 0):.2f}\n"
        f"คะแนนสูงสุด: {statistics.get('max', 0)}\n"
        f"คะแนนต่ำสุด: {statistics.get('min', 0)}\n"
        f"อัตราสอบผ่าน: {statistics.get('pass_rate', 0):.1f}%\n"
        f"จำนวนนักเรียน: {statistics.get('count', 0)}\n"
    )

    # Summarize grouping
    grouping_text = (
        f"กลุ่มเก่ง (≥80%): {grouping.get('high', {}).get('count', 0)} คน ({grouping.get('high', {}).get('pct', 0):.1f}%)\n"
        f"กลุ่มปานกลาง (60-79%): {grouping.get('medium', {}).get('count', 0)} คน ({grouping.get('medium', {}).get('pct', 0):.1f}%)\n"
        f"กลุ่มต้องปรับปรุง (<60%): {grouping.get('low', {}).get('count', 0)} คน ({grouping.get('low', {}).get('pct', 0):.1f}%)\n"
    )

    # Summarize item analysis (limit to avoid token overflow)
    items_text = ""
    for ia in item_analysis[:30]:
        p = ia.get("difficulty_p", 0)
        r = ia.get("discrimination_r", 0)
        flag = ia.get("flag") or ""
        bloom = ia.get("bloom_level") or ""
        obec = ia.get("obec_indicator_code") or ""
        items_text += (
            f"  ข้อ {ia.get('item_no', '?')}: p={p:.3f}, r={r:.3f}"
            f"{' [⚠️ ' + flag + ']' if flag else ''}"
            f"{', Bloom=' + bloom if bloom else ''}"
            f"{', OBEC=' + obec if obec else ''}\n"
        )
    if not items_text:
        items_text = "  (ไม่มีข้อมูลการวิเคราะห์รายข้อ)\n"

    # Summarize student records (limit to 40 to manage token budget)
    students_text = ""
    for i, r in enumerate(records[:40]):
        pct = (r.get("total_score", 0) / r.get("max_score", 1) * 100) if r.get("max_score", 0) > 0 else 0
        scores = r.get("scores", [])
        # Show which items were answered poorly (score 0 or low)
        wrong_items = [str(idx + 1) for idx, sc in enumerate(scores) if isinstance(sc, (int, float)) and sc == 0]
        students_text += (
            f"  นักเรียน #{i + 1} (รหัส: {r.get('anonymized_id', 'N/A')}): "
            f"คะแนน {r.get('total_score', 0)}/{r.get('max_score', 0)} ({pct:.0f}%)"
            f"{', ทำผิดข้อ: ' + ', '.join(wrong_items) if wrong_items else ''}\n"
        )
    if len(records) > 40:
        students_text += f"  ... และอีก {len(records) - 40} คน\n"

    return f"""ชื่อการสอบ: {exam_title}

=== สถิติภาพรวม ===
{stats_text}

=== การกระจายคะแนน ===
{grouping_text}

=== การวิเคราะห์รายข้อ (Item Analysis) ===
{items_text}

=== คะแนนรายคน ===
{students_text}

กรุณาวิเคราะห์ข้อมูลข้างต้นและสร้างรายงานเป็น JSON ตามรูปแบบต่อไปนี้เท่านั้น:

{{
  "classroom_learning_profile": "บทวิเคราะห์ภาพรวมพฤติกรรมการเรียนรู้และสภาพปัญหาของห้องเรียนนี้ (2-3 ย่อหน้า) เช่น ระดับความรู้พื้นฐาน ความตระหนักรู้ และแนวโน้มผลสัมฤทธิ์ โดยไม่มีความจำเป็นต้องอ่านทวนคะแนนดิบหรือเปอร์เซ็นต์ซ้ำซ้อน",
  "wpa_teaching_adjustments": {{
    "activity_tuning": "ข้อเสนอแนะในการปรับปรุง/ปรับแต่งการจัดกิจกรรมในห้องเรียนสำหรับครูผู้สอนเพื่อลงเล่ม วPA (1 ประโยคหลักที่กระชับและปฏิบัติได้จริง)",
    "peer_matching": "ข้อเสนอแนะในการจับคู่หรือแบ่งกลุ่มนักเรียนแบบเพื่อนช่วยเพื่อนเพื่อการพัฒนาตามเป้าหมาย วPA (1 ประโยคหลักที่กระชับและปฏิบัติได้จริง)",
    "remediation_strategy": "กลยุทธ์/เทคนิคการสอนซ่อมเสริมเฉพาะเจาะจงที่ครูนำไปดำเนินการได้ทันทีเพื่อลงเล่ม วPA (1 ประโยคหลักที่กระชับและปฏิบัติได้จริง)"
  }},
  "student_diagnostics": [
    {{
      "student_index": 1,
      "anonymized_id": "รหัสนักเรียน",
      "behavioral_strength": "พฤติกรรมการเรียนรู้ที่เด่นชัดเชิงวิชาการ/จุดแข็ง โดยวิเคราะห์จากตัวชี้วัดหรือระดับ Bloom ที่นักเรียนทำได้สูง",
      "behavioral_weakness": "ปมปัญหาเชิงพฤติกรรมหรือทักษะวิชาการที่เป็นคอขวดสะสม/จุดวิกฤต โดยวิเคราะห์จากตัวชี้วัดหรือระดับ Bloom ที่นักเรียนบกพร่อง (หากคะแนนเต็ม 100% ให้ระบุว่า 'ไม่พบจุดวิกฤตที่น่ากังวล')",
      "wpa_individual_plan": "ข้อเสนอแนะกิจกรรมซ่อมเสริมปฏิบัติจริงรายบุคคลแบบเฉพาะเจาะจงและกระชับสำหรับคุณครูนำไประบุในข้อตกลง วPA (หากคะแนนเต็ม 100% ให้เสนอแผนขยายศักยภาพ เช่น กิจกรรมเรียนรู้แบบท้าทาย Enrichment Tasks หรือเป็นผู้ช่วยครู)"
    }}
  ]
}}

หมายเหตุและเกณฑ์การเขียนคำตอบรายหัวข้อ:
- ห้ามใส่ตัวเลขคะแนนดิบ เปอร์เซ็นต์ หรือระบุเลขข้อสอบเป็นรายข้อในเนื้อหาบทวิเคราะห์เด็ดขาด เนื่องจากหน้าจอระบบมีแถบกราฟแสดงข้อมูลเชิงปริมาณนี้แยกไว้ชัดเจนแล้ว
- ห้ามใช้คำฟุ่มเฟือยที่เป็นการอ่านทวนข้อมูลเชิงปริมาณดิบ ให้มุ่งเน้นการวิเคราะห์เชิงคุณภาพวิชาการ (Qualitative Academic Interpretation) เท่านั้น
- student_diagnostics ต้องครอบคลุมนักเรียนทุกคนที่ระบุในคะแนนรายคน
- student_index เริ่มจาก 1 ตรงกับลำดับในรายการ
- ใช้ภาษาไทยที่เป็นทางการและสุภาพ
- เกณฑ์สำหรับ behavioral_strength (🟢 ทักษะเด่น/จุดแข็ง): ให้ดูรหัสตัวชี้วัด OBEC และระดับ Bloom ที่นักเรียนทำได้สูง แล้วแปลงค่าออกมาเป็น \"พฤติกรรมการเรียนรู้ที่เด่นชัดเชิงวิชาการ\" ตัวอย่างเช่น \"มีความเข้าใจและจดจำคำศัพท์พื้นฐานได้อย่างแม่นยำ สามารถจับคู่ความหมายและเข้าใจโครงสร้างประโยคสั้นๆ ได้เป็นอย่างดี\"
- เกณฑ์สำหรับ behavioral_weakness (🔴 จุดวิกฤตที่ต้องช่วยด่วน): ให้ดูตัวชี้วัดหรือระดับ Bloom ที่นักเรียนทำผิดพลาด แล้ววิเคราะห์ปมปัญหาเชิงพฤติกรรม (Behavioral Root Cause) หรือทักษะที่เป็นคอขวด ตัวอย่างเช่น \"มักเกิดความสับสนเมื่อเจอข้อสอบประเภทพลิกแพลงหรือการประยุกต์ใช้ในสถานการณ์จริง (Apply) และยังติดขัดในส่วนของการตีความประโยคที่ยาวขึ้น\" (หมายเหตุ: หากเป็นกลุ่มนักเรียนที่ได้คะแนนเต็ม 100% ให้ระบุว่า \"ไม่พบจุดวิกฤตที่น่ากังวล\")
- เกณฑ์สำหรับ wpa_individual_plan (📝 กิจกรรมซ่อมเสริมสำหรับ วPA): เสนอแนะกิจกรรมปฏิบัติ (Actionable Interventions) ที่ครูสามารถนำข้อความนี้ไปลงเล่มข้อตกลง วPA ได้ทันที โดยกระชับและตรงจุดอ่อน ไม่ใช้คำกว้างๆ ตัวอย่างเช่น \"ควรจัดกิจกรรมบทบาทสมมติ (Role-play) เพื่อเสริมทักษะการประยุกต์ใช้ประโยค และให้ทำแบบฝึกหัดเพิ่มคลังคำศัพท์ผ่านแฟลชการ์ดสัปดาห์ละ 15 นาที\" (หมายเหตุ: หากได้คะแนนเต็ม ให้ระบุแผนขยายศักยภาพ เช่น \"แนะนำส่งเสริมกิจกรรมการเรียนรู้แบบท้าทาย (Enrichment Tasks) หรือเป็นผู้ช่วยครูประจำกลุ่มเรียน\")
"""


async def generate_ai_diagnostic(
    statistics: Dict[str, Any],
    item_analysis: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
    grouping: Dict[str, Any],
    exam_title: str = "รายงานผลสัมฤทธิ์ทางการเรียน",
) -> Dict[str, Any]:
    """Generate AI diagnostic insights using Gemini LLM.

    Args:
        statistics: Statistics dict with mean, sd, max, min, pass_rate, count.
        item_analysis: List of item analysis dicts with difficulty_p, discrimination_r, etc.
        records: List of student record dicts with scores, total_score, etc.
        grouping: Grouping dict with high/medium/low counts and percentages.
        exam_title: Title of the exam/report.

    Returns:
        Dict with keys:
            - classroom_learning_profile: str
            - wpa_teaching_adjustments: Dict
            - student_diagnostics: List[Dict]
            - usage_metadata: Dict (optional token counts)
    """
    api_key = settings.gemini_api_key
    if not api_key:
        raise ValueError(
            "Gemini API key is not configured. Set GEMINI_API_KEY in environment."
        )

    provider = get_provider("gemini", {
        "api_key": api_key,
        "model": settings.gemini_model,
    })

    system_prompt = _build_system_prompt()
    user_prompt = _build_user_prompt(
        statistics, item_analysis, records, grouping, exam_title
    )

    logger.info(
        "Sending AI diagnostic request to Gemini for '%s' (%d students, %d items)",
        exam_title,
        len(records),
        len(item_analysis),
    )

    # Use higher max_output_tokens for detailed per-student diagnostics
    response_text = await provider.chat(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout=120.0,
        max_output_tokens=8192,
        temperature=0.4,
    )

    # Parse JSON response
    try:
        result = json.loads(response_text)
        if not isinstance(result, dict):
            raise ValueError("LLM response is not a JSON object")
        # Validate required keys (support either classroom_learning_profile or classroom_overview_insight for backward compatibility)
        if "classroom_learning_profile" not in result and "classroom_overview_insight" not in result:
            raise ValueError("Missing classroom overview/profile in response")
        if "student_diagnostics" not in result:
            result["student_diagnostics"] = []
            
        # Append token usage metadata from Gemini provider
        result["usage_metadata"] = getattr(provider, "last_usage_metadata", {})
        
        logger.info(
            "AI diagnostic completed: %d student diagnostics generated",
            len(result["student_diagnostics"]),
        )
        return result
    except json.JSONDecodeError as e:
        logger.error("Failed to parse Gemini response as JSON: %s", response_text[:500])
        # Return a fallback structure
        return {
            "classroom_overview_insight": "ไม่สามารถประมวลผล AI ได้ในขณะนี้ กรุณาลองใหม่อีกครั้ง",
            "student_diagnostics": [],
            "_error": f"JSON parse error: {str(e)}",
        }

