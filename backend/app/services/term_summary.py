# -*- coding: utf-8 -*-
"""Term Summary Service.

Aggregates all score-analysis report cards for a given course (AcademicContext)
and semester, builds a Thai LLM context, calls the configured LLM provider
(Gemini preferred, OpenAI fallback) for a structured end-of-term executive
report, caches the result in ``score_analysis_reports`` (tagged with a
``__TERM_SUMMARY__`` title prefix), and produces a Thai PDF via ReportLab.

Public API:
    - build_term_context(...)      — aggregate report-card analytics
    - generate_term_summary(...)   — call LLM + cache + return payload
    - get_cached_term_summary(...) — read cached payload
    - generate_term_summary_pdf(...) — ReportLab PDF bytes
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.services.llm.factory import get_provider

# Models are imported lazily inside functions to avoid a circular import:
# plugins.kru.models imports app.models.project, which triggers
# app.models.__init__ → plugins.kru.models (partially initialized).
# The API router path loads _score_endpoints first, which breaks the cycle,
# but a direct `from app.services.term_summary import ...` would fail.

logger = logging.getLogger(__name__)

# Title prefix used to tag internal cache rows so they can be hidden from
# the regular report-card list and looked up by composite key.
TERM_SUMMARY_PREFIX = "__TERM_SUMMARY__"


# ─────────────────────────────────────────────────────────────────────────────
# Aggregation
# ─────────────────────────────────────────────────────────────────────────────

def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        if v is None:
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def _pct_of(record: Dict[str, Any]) -> float:
    """Compute percentage for a single student record."""
    total = _safe_float(record.get("total_score"))
    mx = _safe_float(record.get("max_score"))
    if mx <= 0:
        return 0.0
    return (total / mx) * 100.0


def _resolve_obec_code(item: Dict[str, Any]) -> str:
    """Pick the best OBEC indicator code from an item-analysis row."""
    code = item.get("obec_indicator_code") or ""
    if code:
        return str(code)
    inds = item.get("obec_indicators") or []
    if isinstance(inds, list) and inds:
        first = inds[0]
        if isinstance(first, str):
            return first
        if isinstance(first, dict):
            return str(first.get("code") or first.get("id") or "")
    return ""


def _extract_student_no(value: Any) -> Optional[int]:
    """Extract a numeric student number (เลขที่) from an anonymized_id or name."""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    # Prefer a leading integer (e.g. "1", "01", "1-นิรนาม")
    m = re.match(r"^\s*(\d+)", s)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def _status_from_pct(pct: float) -> str:
    """Classify a student's average percentage into high/medium/low."""
    if pct >= 80:
        return "high"
    if pct >= 60:
        return "medium"
    return "low"


def _merge_student_feedback(
    existing: Optional[Dict[str, Any]],
    new_fb: Dict[str, Any],
) -> Dict[str, Any]:
    """Merge AI feedback from a per-report diagnostic into the student accumulator.

    Prefer the most recently generated non-empty value for each field, but keep
    earlier ones as fallback so a student with partial diagnostics still shows
    something. Behavioral fields are preferred over the legacy strengths/
    weaknesses/remediation_plan fields.
    """
    out: Dict[str, Any] = dict(existing or {})
    for src_key, dst_key in (
        ("behavioral_strength", "behavioral_strength"),
        ("behavioral_weakness", "behavioral_weakness"),
        ("wpa_individual_plan", "wpa_individual_plan"),
        ("strengths", "strengths"),
        ("weaknesses", "weaknesses"),
        ("remediation_plan", "remediation_plan"),
    ):
        val = new_fb.get(src_key)
        if val:
            out[dst_key] = val
    return out


async def build_term_context(
    db: AsyncSession,
    teacher_id: UUID,
    course_id: str,
    academic_year: Optional[str],
    semester: Optional[str],
    class_id: Optional[str],
) -> Dict[str, Any]:
    """Aggregate all active report cards for the course/semester.

    Raises:
        ValueError: if course_id is invalid or no data is found.
    """
    from plugins.kru.models import AcademicContext, Classroom, ScoreAnalysisReport

    # ── Resolve AcademicContext ──
    try:
        ctx_uuid = UUID(course_id)
    except (ValueError, TypeError):
        raise ValueError("Invalid course_id")

    ctx_res = await db.execute(
        select(AcademicContext).where(AcademicContext.id == ctx_uuid)
    )
    ctx = ctx_res.scalar_one_or_none()
    if not ctx:
        raise ValueError("Course (AcademicContext) not found")

    # ── Resolve optional classroom ──
    class_name: Optional[str] = None
    class_uuid: Optional[UUID] = None
    if class_id:
        try:
            class_uuid = UUID(class_id)
            cr_res = await db.execute(
                select(Classroom).where(Classroom.id == class_uuid)
            )
            cr = cr_res.scalar_one_or_none()
            if cr:
                class_name = cr.name
        except (ValueError, TypeError):
            pass

    # ── Query active report cards owned by the teacher ──
    q = select(ScoreAnalysisReport).where(
        and_(
            ScoreAnalysisReport.teacher_id == teacher_id,
            ScoreAnalysisReport.is_active == True,  # noqa: E712
            ScoreAnalysisReport.academic_context_id == ctx_uuid,
            # Exclude our own internal cache rows
            ~ScoreAnalysisReport.title.like(f"{TERM_SUMMARY_PREFIX}%"),
        )
    ).order_by(ScoreAnalysisReport.created_at.desc())

    if academic_year:
        q = q.where(ScoreAnalysisReport.academic_year == academic_year)
    if class_uuid:
        q = q.where(ScoreAnalysisReport.classroom_id == class_uuid)

    res = await db.execute(q)
    reports = list(res.scalars().all())

    if not reports:
        raise ValueError(
            "ยังไม่มีข้อมูลคะแนนสำหรับรายเทอมนี้ "
            "กรุณาอัพโหลดคะแนนสอบในแท็บ 'อัพโหลดคะแนนสอบ' ก่อน"
        )

    # ── Aggregate statistics (weighted by per-report student counts) ──
    total_students_weighted = 0.0
    mean_acc = 0.0
    sd_acc = 0.0
    pass_rate_acc = 0.0
    last_evaluated_at: Optional[datetime] = None

    grade_dist = {"high": 0, "medium": 0, "low": 0}  # ≥80 / 60-79 / <60
    red_zone_ids: set[str] = set()

    indicator_acc: Dict[str, Dict[str, Any]] = {}
    bloom_acc: Dict[str, Dict[str, Any]] = {}

    # Per-student accumulator keyed by anonymized_id (or student_name fallback)
    students_acc: Dict[str, Dict[str, Any]] = {}

    assessment_count = len(reports)

    for r in reports:
        stats = r.statistics_json or {}
        grouping = r.grouping_json or {}
        records = r.records_json or []
        item_analysis = r.item_analysis_json or []

        n = _safe_float(stats.get("count"), 0.0)
        if n <= 0 and records:
            n = float(len(records))
        if n <= 0:
            n = 1.0
        w = n
        total_students_weighted += n

        mean_acc += _safe_float(stats.get("mean")) * w
        sd_acc += _safe_float(stats.get("sd")) * w
        pass_rate_acc += _safe_float(stats.get("pass_rate")) * w

        # Grade distribution from grouping (preferred) else from records
        gh = grouping.get("high") or {}
        gm = grouping.get("medium") or {}
        gl = grouping.get("low") or {}
        grade_dist["high"] += int(gh.get("count") or 0)
        grade_dist["medium"] += int(gm.get("count") or 0)
        grade_dist["low"] += int(gl.get("count") or 0)

        # Red-zone: students with avg pct < 50
        for rec in records:
            if not isinstance(rec, dict):
                continue
            pct = _pct_of(rec)
            if pct < 50:
                aid = rec.get("anonymized_id") or rec.get("student_id")
                if aid:
                    red_zone_ids.add(str(aid))

        # Item analysis → OBEC indicator & Bloom mastery
        if isinstance(item_analysis, list):
            for it in item_analysis:
                if not isinstance(it, dict):
                    continue
                p = _safe_float(it.get("difficulty_p"))
                if p <= 0:
                    continue
                code = _resolve_obec_code(it)
                if code:
                    slot = indicator_acc.setdefault(code, {
                        "p_sum": 0.0, "n": 0, "bloom": "",
                    })
                    slot["p_sum"] += p
                    slot["n"] += 1
                    bloom = (it.get("bloom_level") or "").strip().lower()
                    if bloom and not slot["bloom"]:
                        slot["bloom"] = bloom
                bloom = (it.get("bloom_level") or "").strip().lower()
                if bloom:
                    bslot = bloom_acc.setdefault(bloom, {
                        "p_sum": 0.0, "n": 0,
                    })
                    bslot["p_sum"] += p
                    bslot["n"] += 1

        # ── Per-student aggregation across reports ──
        # Build a per-item lookup for this report so we can compute each
        # student's OBEC indicator mastery and Bloom mastery from raw scores.
        item_lookup: List[Dict[str, Any]] = (
            [it for it in item_analysis if isinstance(it, dict)]
            if isinstance(item_analysis, list) else []
        )

        # Pull cached AI diagnostic for this report (if any)
        ai_diag = r.ai_diagnostic_json if hasattr(r, "ai_diagnostic_json") else None
        ai_students: List[Dict[str, Any]] = []
        if isinstance(ai_diag, dict):
            sd = ai_diag.get("student_diagnostics")
            if isinstance(sd, list):
                ai_students = [s for s in sd if isinstance(s, dict)]

        for rec_idx, rec in enumerate(records):
            if not isinstance(rec, dict):
                continue
            aid = rec.get("anonymized_id") or rec.get("student_id")
            if not aid:
                # Fall back to student_name so we don't lose the row entirely
                aid = rec.get("student_name") or f"__idx_{id(rec)}"
            key = str(aid)
            slot = students_acc.setdefault(key, {
                "anonymized_id": key,
                "student_no": _extract_student_no(aid),
                "student_name": rec.get("student_name") or "",
                "pct_sum": 0.0,
                "pct_count": 0,
                "indicator": {},  # code -> {correct, total}
                "bloom": {},      # bloom -> {correct, total}
                "feedback": None,  # merged AI feedback
            })
            pct = _pct_of(rec)
            slot["pct_sum"] += pct
            slot["pct_count"] += 1
            # Prefer a real name if we previously only had a fallback
            if not slot["student_name"] and rec.get("student_name"):
                slot["student_name"] = rec["student_name"]
            # Prefer a numeric student_no if we now have one
            if slot["student_no"] is None:
                slot["student_no"] = _extract_student_no(aid)

            # Per-student indicator + Bloom mastery from raw scores
            scores = rec.get("scores") or []
            if isinstance(scores, list) and item_lookup:
                for it in item_lookup:
                    try:
                        item_no = int(it.get("item_no") or 0)
                    except (TypeError, ValueError):
                        continue
                    if item_no <= 0 or item_no > len(scores):
                        continue
                    s_val = scores[item_no - 1]
                    if s_val is None:
                        continue
                    try:
                        s_float = float(s_val)
                    except (TypeError, ValueError):
                        continue
                    max_pts = _safe_float(it.get("max_points"), 1.0) or 1.0
                    correct = s_float / max_pts >= 0.5
                    code = _resolve_obec_code(it)
                    if code:
                        islot = slot["indicator"].setdefault(
                            code, {"correct": 0, "total": 0}
                        )
                        islot["total"] += 1
                        if correct:
                            islot["correct"] += 1
                    bloom = (it.get("bloom_level") or "").strip().lower()
                    if bloom:
                        bslot = slot["bloom"].setdefault(
                            bloom, {"correct": 0, "total": 0}
                        )
                        bslot["total"] += 1
                        if correct:
                            bslot["correct"] += 1

            # Merge AI feedback for this student (match by anonymized_id or
            # by 1-based index in this report's record list)
            for sd in ai_students:
                sd_aid = sd.get("anonymized_id")
                sd_idx = sd.get("student_index")
                if (sd_aid and str(sd_aid) == key) or (
                    sd_idx is not None
                    and int(sd_idx) == rec_idx + 1
                ):
                    slot["feedback"] = _merge_student_feedback(slot["feedback"], sd)
                    break

        # Track latest evaluation timestamp
        if r.created_at:
            if last_evaluated_at is None or r.created_at > last_evaluated_at:
                last_evaluated_at = r.created_at

    # Weighted averages
    w_total = total_students_weighted if total_students_weighted > 0 else 1.0
    class_mean = mean_acc / w_total
    class_sd = sd_acc / w_total
    pass_rate = pass_rate_acc / w_total

    # Indicator mastery summary
    indicator_mastery: List[Dict[str, Any]] = []
    for code, slot in indicator_acc.items():
        n = slot["n"] or 1
        avg_p = slot["p_sum"] / n
        indicator_mastery.append({
            "code": code,
            "avg_p": round(avg_p, 3),
            "item_count": slot["n"],
            "bloom": slot["bloom"] or None,
            "struggling": avg_p < 0.5,
        })
    indicator_mastery.sort(key=lambda x: x["avg_p"])

    bloom_mastery: List[Dict[str, Any]] = []
    for bloom, slot in bloom_acc.items():
        n = slot["n"] or 1
        bloom_mastery.append({
            "bloom": bloom,
            "avg_p": round(slot["p_sum"] / n, 3),
            "item_count": slot["n"],
        })
    bloom_mastery.sort(key=lambda x: x["avg_p"])

    # ── Build the per-student list ──
    students: List[Dict[str, Any]] = []
    for slot in students_acc.values():
        pct_count = slot["pct_count"] or 1
        avg_pct = round(slot["pct_sum"] / pct_count, 1)
        status = _status_from_pct(avg_pct)

        indicator_list: List[Dict[str, Any]] = []
        for code, m in slot["indicator"].items():
            total = m.get("total", 0)
            correct = m.get("correct", 0)
            indicator_list.append({
                "code": code,
                "pct": round((correct / total) * 100, 1) if total > 0 else 0.0,
                "correct": correct,
                "total": total,
            })
        # Sort by pct ascending (weakest indicators first) and cap to keep
        # payload size bounded for large classes.
        indicator_list.sort(key=lambda x: (x["pct"], x["code"]))
        indicator_list = indicator_list[:8]

        bloom_list: List[Dict[str, Any]] = []
        for bloom, m in slot["bloom"].items():
            total = m.get("total", 0)
            correct = m.get("correct", 0)
            pct = round((correct / total) * 100, 1) if total > 0 else 0.0
            bloom_list.append({
                "bloom": bloom,
                "pct": pct,
                "passed": pct >= 50,
            })
        bloom_list.sort(key=lambda x: x["bloom"])

        fb = slot["feedback"]
        feedback: Optional[Dict[str, Any]] = None
        if fb:
            feedback = {
                "behavioral_strength": fb.get("behavioral_strength")
                    or fb.get("strengths"),
                "behavioral_weakness": fb.get("behavioral_weakness")
                    or fb.get("weaknesses"),
                "wpa_individual_plan": fb.get("wpa_individual_plan")
                    or fb.get("remediation_plan"),
            }
            # If every field is empty, treat as no feedback
            if not any(feedback.values()):
                feedback = None

        students.append({
            "anonymized_id": slot["anonymized_id"],
            "student_no": slot["student_no"],
            "student_name": slot["student_name"],
            "avg_pct": avg_pct,
            "assessment_count": slot["pct_count"],
            "status": status,
            "indicator_mastery": indicator_list,
            "bloom_mastery": bloom_list,
            "feedback": feedback,
        })

    # Sort by student_no (None last), then by name
    students.sort(key=lambda s: (
        s["student_no"] is None,
        s["student_no"] if s["student_no"] is not None else 0,
        s["student_name"] or "",
    ))

    return {
        "course": {
            "id": str(ctx.id),
            "name": ctx.name,
            "subject_area": ctx.subject_area,
            "grade_level": ctx.grade_level,
            "academic_level": ctx.academic_level,
            "semester": ctx.semester,
            "academic_year": ctx.academic_year,
            "class_size": ctx.class_size,
        },
        "class_id": str(class_uuid) if class_uuid else None,
        "class_name": class_name,
        "filter_academic_year": academic_year,
        "filter_semester": semester,
        "assessment_count": assessment_count,
        "total_students": int(total_students_weighted),
        "class_mean": round(class_mean, 2),
        "class_sd": round(class_sd, 2),
        "pass_rate": round(pass_rate, 1),
        "grade_distribution": grade_dist,
        "red_zone_count": len(red_zone_ids),
        "indicator_mastery": indicator_mastery[:30],
        "bloom_mastery": bloom_mastery,
        "last_evaluated_at": last_evaluated_at.isoformat() if last_evaluated_at else None,
        "students": students,
    }


# ─────────────────────────────────────────────────────────────────────────────
# LLM prompt + generation
# ─────────────────────────────────────────────────────────────────────────────

def _build_system_prompt() -> str:
    return (
        "คุณเป็นผู้เชี่ยวชาญด้านการวัดและประเมินผลการศึกษาของไทย ระดับนายกสภาการศึกษา "
        "มีความเชี่ยวชาญในการวิเคราะห์ภาพรวมผลสัมฤทธิ์รายเทอมของรายวิชา การตีความค่า difficulty (p) "
        "ระดับ Bloom และตัวชี้วัด OBEC รวมถึงการเขียนข้อตกลง วPA (วิเทศฐานะ) ของครูผู้สอน\n\n"
        "หน้าที่ของคุณในการจัดทำรายงานสรุปผลรายเทอม:\n"
        "1. วิเคราะห์ภาพรวมผลสัมฤทธิ์และพฤติกรรมการเรียนรู้ของรายวิชาในเทอมที่ผ่านมา\n"
        "2. ระบุจุดแข็งเชิงวิชาการ 2-3 ประการที่นักเรียนทำได้ดี\n"
        "3. ระบุจุดวิกฤต/ช่องว่างการเรียนรู้ 2-3 ประการที่ต้องเร่งพัฒนา\n"
        "4. เสนอแผนปฏิบัติการ (วPA) ที่ครูนำไปลงเล่มข้อตกลง วPA ได้ทันที\n"
        "5. เสนอหัวข้อซ่อมเสริมเฉพาะเจาะจงสำหรับนักเรียนกลุ่มเสี่ยง (Red zone)\n\n"
        "กฎข้อห้ามเด็ดขาดในการวิเคราะห์และจัดทำรายงาน:\n"
        "- ห้ามใส่ตัวเลขคะแนนดิบ เปอร์เซ็นต์ หรือระบุเลขข้อสอบเป็นรายข้อในเนื้อหาบทวิเคราะห์เด็ดขาด "
        "เนื่องจากหน้าจกระบบมีแถบกราฟแสดงข้อมูลสถิติเชิงปริมาณชุดนี้แยกไว้ชัดเจนแล้ว\n"
        "- ห้ามใช้คำฟุ่มเฟือยที่เป็นการอ่านทวนข้อมูลเชิงปริมาณดิบ ให้มุ่งเน้นการวิเคราะห์เชิงคุณภาพ "
        "วิชาการ (Qualitative Academic Interpretation) เท่านั้น\n\n"
        "สำคัญ: ต้องตอบกลับเป็น JSON เท่านั้น ตามรูปแบบที่กำหนดใน user prompt"
    )


def _build_user_prompt(ctx: Dict[str, Any]) -> str:
    course = ctx["course"]
    gd = ctx["grade_distribution"]
    indicators = ctx["indicator_mastery"] or []
    blooms = ctx["bloom_mastery"] or []

    indicators_text = ""
    for ind in indicators[:30]:
        flag = "⚠️ ต้องซ่อมเสริม" if ind.get("struggling") else "✓ ผ่านเกณฑ์"
        indicators_text += (
            f"  - {ind['code']}: p={ind['avg_p']:.3f} "
            f"({ind['item_count']} ข้อ){', Bloom=' + ind['bloom'] if ind.get('bloom') else ''} "
            f"[{flag}]\n"
        )
    if not indicators_text:
        indicators_text = "  (ไม่มีข้อมูลตัวชี้วัด OBEC ที่วิเคราะห์ได้)\n"

    bloom_text = ""
    for b in blooms:
        bloom_text += f"  - {b['bloom']}: p={b['avg_p']:.3f} ({b['item_count']} ข้อ)\n"
    if not bloom_text:
        bloom_text = "  (ไม่มีข้อมูลระดับ Bloom)\n"

    semester_label = course.get("semester") or ctx.get("filter_semester") or "-"
    year_label = course.get("academic_year") or ctx.get("filter_academic_year") or "-"
    class_label = ctx.get("class_name") or "ทุกห้องเรียน"

    return f"""รายวิชา: {course.get('name') or '-'} (วิชา {course.get('subject_area') or '-'}, ชั้น ม.{course.get('grade_level') or '-'})
ภาคเรียนที่ {semester_label} ปีการศึกษา {year_label}
ห้องเรียน: {class_label}

=== สถิติภาพรวมรายเทอม ===
จำนวนครั้งที่ประเมิน: {ctx['assessment_count']}
จำนวนนักเรียนรวม (weighted): {ctx['total_students']}
ค่าเฉลี่ยรวม (Mean): {ctx['class_mean']:.2f}
ส่วนเบี่ยงเบนมาตรฐานรวม (SD): {ctx['class_sd']:.2f}
อัตราสอบผ่านรวม: {ctx['pass_rate']:.1f}%

=== การกระจายคะแนนรวม ===
กลุ่มเก่ง (≥80%): {gd['high']} คน
กลุ่มปานกลาง (60-79%): {gd['medium']} คน
กลุ่มต้องปรับปรุง (<60%): {gd['low']} คน
นักเรียนกลุ่มเสี่ยง (Red zone, <50%): {ctx['red_zone_count']} คน

=== ตัวชี้วัด OBEC (เรียงตามค่า p จากน้อยไปมาก) ===
{indicators_text}

=== ระดับ Bloom ===
{bloom_text}

กรุณาวิเคราะห์ข้อมูลข้างต้นและสร้างรายงานสรุปผลรายเทอมเป็น JSON ตามรูปแบบต่อไปนี้เท่านั้น:

{{
  "overall_narrative": "บทวิเคราะห์ภาพรวมผลสัมฤทธิ์และพฤติกรรมการเรียนรู้ของรายวิชาในเทอมที่ผ่านมา (2-3 ย่อหน้า) ครอบคลุมระดับความรู้พื้นฐาน แนวโน้มผลสัมฤทธิ์ และลักษณะเด่น/ปมปัญหาของห้องเรียน โดยไม่อ่านทวนคะแนนดิบหรือเปอร์เซ็นต์ซ้ำซ้อน",
  "strengths": [
    {{
      "title": "ชื่อจุดแข็ง (กระชับ 1 ประโยค)",
      "description": "อธิบายจุดแข็งเชิงวิชาการโดยอ้างอิงตัวชี้วัด OBEC/ระดับ Bloom ที่นักเรียนทำได้สูง"
    }}
  ],
  "critical_gaps": [
    {{
      "indicator": "รหัสตัวชี้วัด OBEC หรือทักษะที่เป็นจุดวิกฤต",
      "description": "อธิบายช่องว่างการเรียนรู้/จุดวิกฤตที่ต้องเร่งพัฒนา"
    }}
  ],
  "pa_action_plan": [
    {{
      "action": "ข้อตกลง/แผนปฏิบัติการที่ครูนำไปลงเล่ม วPA ได้ทันที (กระชับ 1 ประโยค ปฏิบัติได้จริง)"
    }}
  ],
  "remedial_suggestions": [
    {{
      "topic": "หัวข้อซ่อมเสริมเฉพาะเจาะจง",
      "focus": "วิธีการ/กิจกรรมซ่อมเสริมที่เน้นกลุ่ม Red zone"
    }}
  ]
}}

หมายเหตุและเกณฑ์การเขียนคำตอบรายหัวข้อ:
- strengths ให้ 2-3 รายการ โดยดูจากตัวชี้วัด/ระดับ Bloom ที่มีค่า p สูง
- critical_gaps ให้ 2-3 รายการ โดยดูจากตัวชี้วัดที่มีค่า p < 0.5 ก่อน แล้วตามด้วยจุดวิกฤตเชิงพฤติกรรมการเรียนรู้
- pa_action_plan ให้ 3-5 ข้อ ที่ครูนำไปลงเล่มข้อตกลง วPA ได้ทันที กระชับและปฏิบัติได้จริง
- remedial_suggestions ให้ 2-4 หัวข้อ สำหรับนักเรียนกลุ่ม Red zone
- ใช้ภาษาไทยที่เป็นทางการและสุภาพ
- ห้ามใส่ตัวเลขคะแนนดิบ เปอร์เซ็นต์ หรือเลขข้อสอบเป็นรายข้อในเนื้อหาบทวิเคราะห์เด็ดขาด
"""


def _get_llm_provider():
    """Resolve an LLM provider, preferring Gemini, falling back to OpenAI."""
    api_key = getattr(settings, "gemini_api_key", None)
    if api_key:
        return get_provider("gemini", {
            "api_key": api_key,
            "model": getattr(settings, "gemini_model", "gemini-2.5-flash-lite"),
        }), "gemini"
    openai_key = getattr(settings, "openai_api_key", None)
    if openai_key:
        return get_provider("openai", {
            "api_key": openai_key,
            "model": getattr(settings, "openai_model", "gpt-4o-mini"),
        }), "openai"
    raise ValueError(
        "ไม่พบคีย์ LLM ที่กำหนดค่าไว้ กรุณาตั้งค่า GEMINI_API_KEY หรือ OPENAI_API_KEY "
        "ใน environment ของเซิร์ฟเวอร์"
    )


async def _call_llm(system_prompt: str, user_prompt: str) -> Tuple[str, Dict[str, Any], str]:
    provider, provider_name = _get_llm_provider()
    response_text = await provider.chat(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        timeout=120.0,
        max_output_tokens=4096,
        temperature=0.4,
    )
    usage = getattr(provider, "last_usage_metadata", {}) or {}
    return response_text, usage, provider_name


def _parse_summary_json(response_text: str) -> Dict[str, Any]:
    """Parse and validate the LLM JSON response."""
    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse term-summary LLM JSON: %s", response_text[:500])
        return {
            "overall_narrative": "ไม่สามารถประมวลผล AI ได้ในขณะนี้ กรุณาลองใหม่อีกครั้ง",
            "strengths": [],
            "critical_gaps": [],
            "pa_action_plan": [],
            "remedial_suggestions": [],
            "_error": f"JSON parse error: {str(e)}",
        }

    if not isinstance(result, dict):
        return {
            "overall_narrative": "รูปแบบผลลัพธ์ AI ไม่ถูกต้อง กรุณาลองใหม่อีกครั้ง",
            "strengths": [],
            "critical_gaps": [],
            "pa_action_plan": [],
            "remedial_suggestions": [],
            "_error": "LLM response is not a JSON object",
        }

    # Ensure required keys exist
    result.setdefault("overall_narrative", "")
    result.setdefault("strengths", [])
    result.setdefault("critical_gaps", [])
    result.setdefault("pa_action_plan", [])
    result.setdefault("remedial_suggestions", [])
    return result


def _cache_title(ctx: Dict[str, Any]) -> str:
    course_id = ctx["course"]["id"]
    year = ctx.get("filter_academic_year") or ctx["course"].get("academic_year") or "any"
    sem = ctx.get("filter_semester") or ctx["course"].get("semester") or "any"
    class_id = ctx.get("class_id") or "all"
    return f"{TERM_SUMMARY_PREFIX}{course_id}:{year}:{sem}:{class_id}"


async def _upsert_cache(
    db: AsyncSession,
    teacher_id: UUID,
    ctx: Dict[str, Any],
    payload: Dict[str, Any],
) -> "ScoreAnalysisReport":
    """Insert or update the cached term-summary row."""
    from plugins.kru.models import ScoreAnalysisReport

    title = _cache_title(ctx)
    course_uuid = UUID(ctx["course"]["id"])
    class_uuid = UUID(ctx["class_id"]) if ctx.get("class_id") else None
    year = ctx.get("filter_academic_year") or ctx["course"].get("academic_year")

    res = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.teacher_id == teacher_id,
                ScoreAnalysisReport.title == title,
                ScoreAnalysisReport.is_active == True,  # noqa: E712
            )
        )
    )
    report = res.scalar_one_or_none()

    if report is None:
        report = ScoreAnalysisReport(
            teacher_id=teacher_id,
            academic_context_id=course_uuid,
            classroom_id=class_uuid,
            academic_year=year,
            title=title,
            source_filename=None,
            saved_count=ctx.get("total_students", 0),
            statistics_json={
                "mean": ctx["class_mean"],
                "sd": ctx["class_sd"],
                "pass_rate": ctx["pass_rate"],
                "count": ctx["total_students"],
            },
            grouping_json={
                "high": {"count": ctx["grade_distribution"]["high"]},
                "medium": {"count": ctx["grade_distribution"]["medium"]},
                "low": {"count": ctx["grade_distribution"]["low"]},
            },
            term_summary_json=payload,
        )
        db.add(report)
    else:
        report.term_summary_json = payload
        report.saved_count = ctx.get("total_students", 0)
        report.statistics_json = {
            "mean": ctx["class_mean"],
            "sd": ctx["class_sd"],
            "pass_rate": ctx["pass_rate"],
            "count": ctx["total_students"],
        }
        report.grouping_json = {
            "high": {"count": ctx["grade_distribution"]["high"]},
            "medium": {"count": ctx["grade_distribution"]["medium"]},
            "low": {"count": ctx["grade_distribution"]["low"]},
        }
        report.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(report)
    return report


async def generate_term_summary(
    db: AsyncSession,
    teacher_id: UUID,
    course_id: str,
    academic_year: Optional[str],
    semester: Optional[str],
    class_id: Optional[str],
) -> Dict[str, Any]:
    """Aggregate → LLM → cache → return full payload (summary + meta)."""
    ctx = await build_term_context(
        db, teacher_id, course_id, academic_year, semester, class_id
    )

    system_prompt = _build_system_prompt()
    user_prompt = _build_user_prompt(ctx)

    logger.info(
        "Generating term summary for course=%s year=%s semester=%s class=%s",
        course_id, academic_year, semester, class_id,
    )

    response_text, usage, provider_name = await _call_llm(system_prompt, user_prompt)
    summary = _parse_summary_json(response_text)
    summary["usage_metadata"] = usage
    summary["provider"] = provider_name

    report = await _upsert_cache(db, teacher_id, ctx, summary)

    return _build_payload(ctx, summary, report)


async def get_cached_term_summary(
    db: AsyncSession,
    teacher_id: UUID,
    course_id: str,
    academic_year: Optional[str],
    semester: Optional[str],
    class_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Return cached payload if present, else None."""
    from plugins.kru.models import AcademicContext, Classroom, ScoreAnalysisReport

    try:
        ctx_uuid = UUID(course_id)
    except (ValueError, TypeError):
        raise ValueError("Invalid course_id")

    class_uuid = UUID(class_id) if class_id else None
    year = academic_year

    # Build the same composite title used at write time
    sem = semester or "any"
    class_key = class_id or "all"
    year_key = year or "any"
    title = f"{TERM_SUMMARY_PREFIX}{course_id}:{year_key}:{sem}:{class_key}"

    res = await db.execute(
        select(ScoreAnalysisReport).where(
            and_(
                ScoreAnalysisReport.teacher_id == teacher_id,
                ScoreAnalysisReport.title == title,
                ScoreAnalysisReport.is_active == True,  # noqa: E712
            )
        )
    )
    report = res.scalar_one_or_none()
    if not report or not report.term_summary_json:
        return None

    # Re-aggregate a fresh, full ctx from the underlying report cards so that
    # indicator_mastery / bloom_mastery / red_zone_count / students are always
    # up to date on a cached GET (the previous minimal cached_ctx left these
    # empty). This is cheap (no LLM call). If the source report cards have been
    # deleted, fall back to the minimal cached ctx derived from the cache row.
    try:
        fresh_ctx = await build_term_context(
            db, teacher_id, course_id, academic_year, semester, class_id
        )
        cached_ctx = fresh_ctx
    except ValueError:
        # Source data no longer available — reconstruct a minimal ctx from the
        # stored cache row so the cached AI summary can still be displayed.
        ctx_res = await db.execute(
            select(AcademicContext).where(AcademicContext.id == ctx_uuid)
        )
        ctx = ctx_res.scalar_one_or_none()
        course_meta = {
            "id": str(ctx.id) if ctx else course_id,
            "name": ctx.name if ctx else "",
            "subject_area": ctx.subject_area if ctx else None,
            "grade_level": ctx.grade_level if ctx else None,
            "academic_level": ctx.academic_level if ctx else None,
            "semester": semester or (ctx.semester if ctx else None),
            "academic_year": academic_year or (ctx.academic_year if ctx else None),
            "class_size": ctx.class_size if ctx else None,
        }

        class_name: Optional[str] = None
        if class_uuid:
            cr_res = await db.execute(
                select(Classroom).where(Classroom.id == class_uuid)
            )
            cr = cr_res.scalar_one_or_none()
            if cr:
                class_name = cr.name

        cached_ctx = {
            "course": course_meta,
            "class_id": str(class_uuid) if class_uuid else None,
            "class_name": class_name,
            "filter_academic_year": academic_year,
            "filter_semester": semester,
            "assessment_count": 0,
            "total_students": (report.statistics_json or {}).get("count", 0),
            "class_mean": (report.statistics_json or {}).get("mean", 0.0),
            "class_sd": (report.statistics_json or {}).get("sd", 0.0),
            "pass_rate": (report.statistics_json or {}).get("pass_rate", 0.0),
            "grade_distribution": {
                "high": ((report.grouping_json or {}).get("high") or {}).get("count", 0),
                "medium": ((report.grouping_json or {}).get("medium") or {}).get("count", 0),
                "low": ((report.grouping_json or {}).get("low") or {}).get("count", 0),
            },
            "red_zone_count": 0,
            "indicator_mastery": [],
            "bloom_mastery": [],
            "last_evaluated_at": report.created_at.isoformat() if report.created_at else None,
            "students": [],
        }

    return _build_payload(cached_ctx, report.term_summary_json, report)


def _build_payload(
    ctx: Dict[str, Any],
    summary: Dict[str, Any],
    report: "ScoreAnalysisReport",
) -> Dict[str, Any]:
    course = ctx["course"]
    return {
        "summary": {
            "overall_narrative": summary.get("overall_narrative", ""),
            "strengths": summary.get("strengths", []) or [],
            "critical_gaps": summary.get("critical_gaps", []) or [],
            "pa_action_plan": summary.get("pa_action_plan", []) or [],
            "remedial_suggestions": summary.get("remedial_suggestions", []) or [],
            "usage_metadata": summary.get("usage_metadata", {}),
            "provider": summary.get("provider"),
            "_error": summary.get("_error"),
        },
        "meta": {
            "report_id": str(report.id),
            "course_id": course.get("id"),
            "course_name": course.get("name"),
            "subject_area": course.get("subject_area"),
            "grade_level": course.get("grade_level"),
            "academic_level": course.get("academic_level"),
            "semester": ctx.get("filter_semester") or course.get("semester"),
            "academic_year": ctx.get("filter_academic_year") or course.get("academic_year"),
            "class_id": ctx.get("class_id"),
            "class_name": ctx.get("class_name"),
            "total_students": ctx.get("total_students", 0),
            "assessment_count": ctx.get("assessment_count", 0),
            "class_mean": ctx.get("class_mean", 0.0),
            "class_sd": ctx.get("class_sd", 0.0),
            "pass_rate": ctx.get("pass_rate", 0.0),
            "grade_distribution": ctx.get("grade_distribution", {}),
            "red_zone_count": ctx.get("red_zone_count", 0),
            "indicator_mastery": ctx.get("indicator_mastery", []),
            "bloom_mastery": ctx.get("bloom_mastery", []),
            "last_evaluated_at": ctx.get("last_evaluated_at"),
            "generated_at": report.updated_at.isoformat() if report.updated_at else None,
        },
        "students": ctx.get("students", []),
    }


# ─────────────────────────────────────────────────────────────────────────────
# PDF export (ReportLab)
# ─────────────────────────────────────────────────────────────────────────────

def _register_thai_font() -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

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
    return font_name


def generate_term_summary_pdf(payload: Dict[str, Any]) -> bytes:
    """Render a Thai PDF executive report from a cached term-summary payload."""
    from io import BytesIO
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    )

    font_name = _register_thai_font()
    summary = payload.get("summary", {}) or {}
    meta = payload.get("meta", {}) or {}

    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=A4,
        topMargin=20 * mm, bottomMargin=20 * mm,
        leftMargin=18 * mm, rightMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ThaiTitle", parent=styles["Title"], fontName=font_name, fontSize=16,
        textColor=colors.HexColor("#4c1d95"),
    )
    heading_style = ParagraphStyle(
        "ThaiHeading", parent=styles["Heading2"], fontName=font_name, fontSize=13,
        textColor=colors.HexColor("#5b21b6"),
    )
    normal_style = ParagraphStyle(
        "ThaiNormal", parent=styles["Normal"], fontName=font_name, fontSize=10,
        leading=14,
    )
    bullet_style = ParagraphStyle(
        "ThaiBullet", parent=normal_style, leftIndent=12, bulletIndent=2,
    )

    elements: List[Any] = []

    # ── Header ──
    elements.append(Paragraph("รายงานสรุปผลรายเทอมด้วย AI", title_style))
    elements.append(Spacer(1, 6 * mm))
    header_rows = [
        ["รายวิชา", str(meta.get("course_name") or "-")],
        ["ภาคเรียน", f"ที่ {meta.get('semester') or '-'} ปีการศึกษา {meta.get('academic_year') or '-'}"],
        ["ห้องเรียน", str(meta.get("class_name") or "ทุกห้องเรียน")],
        ["จำนวนนักเรียนที่ประเมิน", str(meta.get("total_students") or 0)],
        ["ครั้งที่ประเมิน", str(meta.get("assessment_count") or 0)],
        ["ค่าเฉลี่ยรวม / SD", f"{meta.get('class_mean', 0):.2f} / {meta.get('class_sd', 0):.2f}"],
        ["อัตราสอบผ่าน", f"{meta.get('pass_rate', 0):.1f}%"],
        ["นักเรียนกลุ่มเสี่ยง (Red zone)", str(meta.get("red_zone_count") or 0)],
        ["ประมวลผลล่าสุด", str(meta.get("generated_at") or meta.get("last_evaluated_at") or "-")],
    ]
    header_table = Table(header_rows, colWidths=[55 * mm, 120 * mm])
    header_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ede9fe")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#4c1d95")),
        ("FONTNAME", (0, 0), (0, -1), font_name),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c4b5fd")),
        ("ROWBACKGROUNDS", (1, 0), (1, -1), [colors.white, colors.HexColor("#f5f3ff")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 8 * mm))

    # ── Section 1: Overall narrative ──
    elements.append(Paragraph("ภาพรวมผลสัมฤทธิ์และพฤติกรรมการเรียนรู้", heading_style))
    elements.append(Spacer(1, 4 * mm))
    narrative = (summary.get("overall_narrative") or "").replace("\n", "<br/>")
    elements.append(Paragraph(narrative or "-", normal_style))
    elements.append(Spacer(1, 8 * mm))

    # ── Section 2: วPA action plan ──
    pa = summary.get("pa_action_plan") or []
    if pa:
        elements.append(Paragraph("ข้อตกลงและแผนปฏิบัติการ วPA", heading_style))
        elements.append(Spacer(1, 4 * mm))
        for i, item in enumerate(pa, 1):
            txt = item.get("action") if isinstance(item, dict) else str(item)
            elements.append(Paragraph(f"{i}. {txt or '-'}", bullet_style))
        elements.append(Spacer(1, 8 * mm))

    # ── Section 3: Strengths & Critical gaps (two-column table) ──
    strengths = summary.get("strengths") or []
    gaps = summary.get("critical_gaps") or []

    def _strength_rows():
        rows = [["🟢 จุดแข็ง", ""]]
        for s in strengths:
            if not isinstance(s, dict):
                continue
            rows.append([
                str(s.get("title") or "-"),
                str(s.get("description") or "-"),
            ])
        if len(rows) == 1:
            rows.append(["-", "-"])
        return rows

    def _gap_rows():
        rows = [["🔴 จุดวิกฤตที่ต้องพัฒนา", ""]]
        for g in gaps:
            if not isinstance(g, dict):
                continue
            rows.append([
                str(g.get("indicator") or "-"),
                str(g.get("description") or "-"),
            ])
        if len(rows) == 1:
            rows.append(["-", "-"])
        return rows

    elements.append(Paragraph("จุดแข็งและจุดวิกฤตที่ต้องพัฒนา", heading_style))
    elements.append(Spacer(1, 4 * mm))

    col_w = 85 * mm
    s_table = Table(_strength_rows(), colWidths=[35 * mm, 50 * mm])
    s_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10b981")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("SPAN", (0, 0), (-1, 0)),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#a7f3d0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#ecfdf5")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    g_table = Table(_gap_rows(), colWidths=[35 * mm, 50 * mm])
    g_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ef4444")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("SPAN", (0, 0), (-1, 0)),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#fecaca")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fef2f2")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))

    wrapper = Table([[s_table, g_table]], colWidths=[col_w, col_w])
    wrapper.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    elements.append(wrapper)
    elements.append(Spacer(1, 8 * mm))

    # ── Section 4: Remedial suggestions ──
    remedial = summary.get("remedial_suggestions") or []
    if remedial:
        elements.append(Paragraph("หัวข้อซ่อมเสริมสำหรับนักเรียนกลุ่มเสี่ยง (Red zone)", heading_style))
        elements.append(Spacer(1, 4 * mm))
        rem_rows = [["หัวข้อ", "วิธีการ/กิจกรรมซ่อมเสริม"]]
        for r in remedial:
            if not isinstance(r, dict):
                continue
            rem_rows.append([
                str(r.get("topic") or "-"),
                str(r.get("focus") or "-"),
            ])
        rem_table = Table(rem_rows, colWidths=[55 * mm, 120 * mm])
        rem_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f59e0b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#fcd34d")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fffbeb")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(rem_table)

    doc.build(elements)
    return output.getvalue()


# ─────────────────────────────────────────────────────────────────────────────
# Per-student export (Excel / PDF)
# ─────────────────────────────────────────────────────────────────────────────

_STATUS_LABELS = {"high": "เก่ง", "medium": "ปานกลาง", "low": "ปรับปรุง"}


def _student_status_label(status: str) -> str:
    return _STATUS_LABELS.get(status, status or "-")


def _student_strength_text(student: Dict[str, Any]) -> str:
    fb = student.get("feedback") or {}
    return str(fb.get("behavioral_strength") or "-")


def _student_weakness_text(student: Dict[str, Any]) -> str:
    fb = student.get("feedback") or {}
    return str(fb.get("behavioral_weakness") or "-")


def _student_remediation_text(student: Dict[str, Any]) -> str:
    fb = student.get("feedback") or {}
    return str(fb.get("wpa_individual_plan") or "-")


def _student_indicator_summary(student: Dict[str, Any]) -> str:
    inds = student.get("indicator_mastery") or []
    if not inds:
        return "-"
    # Show weakest 3 indicators with their pct
    parts = []
    for ind in inds[:3]:
        parts.append(f"{ind.get('code', '?')} {ind.get('pct', 0):.0f}%")
    return ", ".join(parts)


def generate_term_students_excel(payload: Dict[str, Any]) -> bytes:
    """Build an Excel workbook of per-student term-level diagnosis."""
    import pandas as pd
    from io import BytesIO

    meta = payload.get("meta", {}) or {}
    students = payload.get("students") or []

    rows = []
    for s in students:
        rows.append({
            "เลขที่": s.get("student_no") or s.get("anonymized_id") or "",
            "ชื่อ-นามสกุล": s.get("student_name") or "-",
            "สถานะ": _student_status_label(s.get("status", "")),
            "ค่าเฉลี่ย (%)": s.get("avg_pct", 0),
            "จำนวนครั้งประเมิน": s.get("assessment_count", 0),
            "ตัวชี้วัดเชี่ยวชาญ (อ่อนสุด 3)": _student_indicator_summary(s),
            "จุดแข็ง (AI)": _student_strength_text(s),
            "จุดวิกฤต (AI)": _student_weakness_text(s),
            "แนวทางซ่อมเสริม วPA (AI)": _student_remediation_text(s),
        })

    df_students = pd.DataFrame(rows)

    # Summary sheet with class-level meta
    summary_rows = [
        {"รายการ": "รายวิชา", "ค่า": meta.get("course_name") or "-"},
        {"รายการ": "ภาคเรียน", "ค่า": f"ที่ {meta.get('semester') or '-'}"},
        {"รายการ": "ปีการศึกษา", "ค่า": meta.get("academic_year") or "-"},
        {"รายการ": "ห้องเรียน", "ค่า": meta.get("class_name") or "ทุกห้องเรียน"},
        {"รายการ": "จำนวนนักเรียน", "ค่า": meta.get("total_students") or 0},
        {"รายการ": "ค่าเฉลี่ยรวม", "ค่า": meta.get("class_mean") or 0},
        {"รายการ": "อัตราสอบผ่าน (%)", "ค่า": meta.get("pass_rate") or 0},
        {"รายการ": "นักเรียนกลุ่มเสี่ยง", "ค่า": meta.get("red_zone_count") or 0},
    ]
    df_summary = pd.DataFrame(summary_rows)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_summary.to_excel(writer, sheet_name="ภาพรวม", index=False)
        df_students.to_excel(writer, sheet_name="วินิจฉัยรายบุคคล", index=False)
    return output.getvalue()


def generate_term_students_pdf(payload: Dict[str, Any]) -> bytes:
    """Build a Thai PDF of per-student term-level diagnosis."""
    from io import BytesIO
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
    )

    font_name = _register_thai_font()
    meta = payload.get("meta", {}) or {}
    students = payload.get("students") or []

    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=A4,
        topMargin=18 * mm, bottomMargin=18 * mm,
        leftMargin=15 * mm, rightMargin=15 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ThaiTitle", parent=styles["Title"], fontName=font_name, fontSize=15,
        textColor=colors.HexColor("#0f766e"),
    )
    heading_style = ParagraphStyle(
        "ThaiHeading", parent=styles["Heading2"], fontName=font_name, fontSize=12,
        textColor=colors.HexColor("#0d9488"),
    )
    normal_style = ParagraphStyle(
        "ThaiNormal", parent=styles["Normal"], fontName=font_name, fontSize=9,
        leading=12,
    )
    cell_style = ParagraphStyle(
        "ThaiCell", parent=normal_style, fontSize=8, leading=10,
    )
    cell_bold = ParagraphStyle(
        "ThaiCellBold", parent=cell_style, fontName=font_name,
        textColor=colors.HexColor("#0f766e"),
    )

    elements: List[Any] = []

    # ── Header ──
    elements.append(Paragraph("รายงานวินิจฉัยรายบุคคลรายเทอม", title_style))
    elements.append(Spacer(1, 4 * mm))
    header_rows = [
        ["รายวิชา", str(meta.get("course_name") or "-")],
        ["ภาคเรียน", f"ที่ {meta.get('semester') or '-'} ปีการศึกษา {meta.get('academic_year') or '-'}"],
        ["ห้องเรียน", str(meta.get("class_name") or "ทุกห้องเรียน")],
        ["จำนวนนักเรียน", str(meta.get("total_students") or 0)],
        ["ค่าเฉลี่ย / อัตราสอบผ่าน",
         f"{meta.get('class_mean', 0):.2f} / {meta.get('pass_rate', 0):.1f}%"],
    ]
    h_table = Table(header_rows, colWidths=[45 * mm, 130 * mm])
    h_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ccfbf1")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0f766e")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#5eead4")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(h_table)
    elements.append(Spacer(1, 6 * mm))

    if not students:
        elements.append(Paragraph(
            "ยังไม่มีข้อมูลนักเรียนรายบุคคลสำหรับรายเทอมนี้", normal_style
        ))
        doc.build(elements)
        return output.getvalue()

    # ── Per-student cards ──
    elements.append(Paragraph("บัญชีรายบุคคล", heading_style))
    elements.append(Spacer(1, 4 * mm))

    status_colors = {
        "high": colors.HexColor("#10b981"),
        "medium": colors.HexColor("#f59e0b"),
        "low": colors.HexColor("#ef4444"),
    }

    for s in students:
        no = s.get("student_no") or s.get("anonymized_id") or "-"
        name = s.get("student_name") or "-"
        status = s.get("status") or "low"
        avg = s.get("avg_pct", 0)
        assess_n = s.get("assessment_count", 0)
        status_label = _student_status_label(status)
        status_color = status_colors.get(status, colors.grey)

        # Card header row
        head = Table(
            [[
                Paragraph(f"<b>เลขที่ {no}</b>", cell_bold),
                Paragraph(f"<b>{name}</b>", cell_bold),
                Paragraph(f"<b>{status_label}</b>", ParagraphStyle(
                    "st", parent=cell_style, textColor=status_color,
                    fontSize=9,
                )),
                Paragraph(f"เฉลี่ย {avg:.1f}% · {assess_n} ครั้ง", cell_style),
            ]],
            colWidths=[25 * mm, 60 * mm, 30 * mm, 60 * mm],
        )
        head.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdfa")),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#5eead4")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))

        # Indicator mastery line
        inds = s.get("indicator_mastery") or []
        ind_text = "ตัวชี้วัด: " + (
            ", ".join(f"{i.get('code', '?')} {i.get('pct', 0):.0f}%" for i in inds[:5])
            if inds else "-"
        )
        blooms = s.get("bloom_mastery") or []
        bloom_text = "Bloom: " + (
            ", ".join(
                f"{b.get('bloom', '?')} {'ผ่าน' if b.get('passed') else 'ปรับปรุง'}"
                for b in blooms
            ) if blooms else "-"
        )

        # AI feedback block
        fb = s.get("feedback") or {}
        strength = str(fb.get("behavioral_strength") or "-")
        weakness = str(fb.get("behavioral_weakness") or "-")
        remediation = str(fb.get("wpa_individual_plan") or "-")
        if not fb:
            strength = weakness = remediation = (
                "ยังไม่มีข้อมูลวินิจฉัย AI — รัน AI วินิจฉัยในแท็บรายงานชุดสอบก่อน"
            )

        fb_rows = [
            [Paragraph("🟢 จุดแข็ง", cell_style), Paragraph(strength, cell_style)],
            [Paragraph("🔴 จุดวิกฤต", cell_style), Paragraph(weakness, cell_style)],
            [Paragraph("📝 ซ่อมเสริม วPA", cell_style), Paragraph(remediation, cell_style)],
        ]
        fb_table = Table(fb_rows, colWidths=[28 * mm, 147 * mm])
        fb_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#faf5ff")),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e9d5ff")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))

        body = Table(
            [[Paragraph(ind_text, cell_style)], [Paragraph(bloom_text, cell_style)], [fb_table]],
            colWidths=[175 * mm],
        )
        body.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#d1d5db")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))

        elements.append(KeepTogether([head, body, Spacer(1, 4 * mm)]))

    doc.build(elements)
    return output.getvalue()


def generate_term_students_export(payload: Dict[str, Any], fmt: str) -> bytes:
    """Dispatch per-student export by format ('excel' or 'pdf')."""
    fmt_norm = (fmt or "").lower()
    if fmt_norm == "excel":
        return generate_term_students_excel(payload)
    if fmt_norm == "pdf":
        return generate_term_students_pdf(payload)
    raise ValueError(f"Unsupported export format: {fmt!r} (expected 'excel' or 'pdf')")
