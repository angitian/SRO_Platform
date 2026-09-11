# -*- coding: utf-8 -*-
"""Shared helper functions for analytics endpoints."""

import re
import logging
from math import sqrt
from uuid import UUID
from typing import Optional, List
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from plugins.kru.models import (
    StudentPerformance, LessonPlan,
    ScoreAnalysisReport, AcademicContext,
)

logger = logging.getLogger(__name__)


def _score_pct(p) -> Optional[float]:
    """Normalized 0-100 percentage for a StudentPerformance record.

    Uses `percentage` when available (already 0-100); otherwise derives from
    raw `score` / `max_score`.  Returns None when no score data exists.
    """
    if p.percentage is not None:
        return float(p.percentage)
    if p.score is not None and p.max_score:
        return (float(p.score) / float(p.max_score)) * 100.0
    return p.score if p.score is not None else None


def normalize_uuid(value: str) -> str:
    """Normalize a UUID string to 32-char hex without hyphens.

    The database stores UUIDs as 32-char hex strings (no hyphens).
    This ensures consistent format regardless of input format.
    """
    return str(value).replace("-", "").strip().lower()


def parse_exam_list(exams: Optional[str]) -> List:
    """Parse comma-separated exam batch IDs into UUID objects.

    SQLAlchemy's UUID bind processor expects uuid.UUID objects (not strings),
    and converts them to 32-char hex via .hex, matching DB storage format.
    """
    from uuid import UUID as PyUUID
    if not exams:
        return []
    result = []
    for e in exams.split(","):
        e = e.strip()
        if e:
            try:
                result.append(PyUUID(e))
            except ValueError:
                pass
    return result


def format_classroom_name(token: str, grade_level: Optional[int] = None) -> str:
    if not token:
        return "ห้องเรียนหลัก"
    # Strip trailing/leading whitespace — production tokens often have spaces.
    token = token.strip()
    c_num = "1"
    num_match = re.search(r'/(\d+)', token)
    if num_match:
        c_num = num_match.group(1)
    else:
        digit_match = re.search(r'\d+', token)
        if digit_match:
            c_num = digit_match.group(0)

    if grade_level is not None:
        if 1 <= grade_level <= 6:
            return f"ป.{grade_level}/{c_num}"
        elif 7 <= grade_level <= 12:
            return f"ม.{grade_level - 6}/{c_num}"
        elif grade_level == 0:
            return f"อ.3/{c_num}"

    # Normalize: insert dot after Thai level prefix if missing (ป2/1 → ป.2/1).
    if "/" in token:
        m = re.match(r'^(ป|ม|อ)(\d+/.*)$', token)
        if m:
            token = f"{m.group(1)}.{m.group(2)}"
    if any(k in token for k in ["ป.", "ม.", "อ.", "/"]):
        return token
    return f"ป.2/{c_num}"


def _extract_grade_from_text(text: str) -> Optional[int]:
    """Extract grade level from Thai academic level text."""
    m = re.search(r'ป\.?\s*(\d+)', text)
    if m:
        return int(m.group(1))
    m_m = re.search(r'ม\.?\s*(\d+)', text)
    if m_m:
        return int(m_m.group(1)) + 6
    d = re.search(r'\d+', text)
    if d:
        return int(d.group(0))
    return None


async def _resolve_course_grade(db: AsyncSession, course_id: UUID, teacher: "Teacher | None" = None) -> tuple:
    """Resolve course grade level from LessonPlan, AcademicContext, or Classroom.
    Returns (grade, lp_or_ac, is_ac).

    When `teacher` is supplied, Classroom ids are bridged to an AcademicContext
    via `_resolve_course_context` so classroom-backed course cards resolve.
    """
    from plugins.kru.models import LessonPlan, AcademicContext

    lp_res = await db.execute(select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True)))
    lp = lp_res.scalar_one_or_none()

    if lp:
        ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == lp.academic_context_id))
        ac = ac_res.scalar_one_or_none()
        if not ac or not ac.is_active:
            return None, None, False
        course_grade = lp.grade_level
        if not course_grade and lp.academic_level:
            course_grade = _extract_grade_from_text(lp.academic_level)
        return course_grade, lp, False

    # Try as AcademicContext directly.
    ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
    ac = ac_res.scalar_one_or_none()
    if ac:
        if not ac.is_active:
            return None, None, True
        return ac.grade_level, ac, True

    # Try as a Classroom id (only when a teacher is available for scoping).
    if teacher is not None:
        ctx = await _resolve_course_context(db, teacher, course_id)
        if ctx:
            return ctx.grade_level, ctx, True

    return None, None, True


async def _fetch_performances(
    db: AsyncSession,
    lp_ids: list,
    classroom_tokens: Optional[list] = None,
) -> list:
    """Fetch StudentPerformance records scoped to the resolved course.

    Matches by lesson_plan_id (primary) or, for records with NULL lesson_plan_id,
    by classroom_token.  No unscoped fallback — returns [] when nothing matches.
    """
    if not lp_ids and not classroom_tokens:
        return []

    conditions = []
    if lp_ids:
        conditions.append(
            and_(
                StudentPerformance.lesson_plan_id.in_(lp_ids),
                StudentPerformance.is_active == True,
            )
        )
    if classroom_tokens:
        # Normalize tokens for matching: strip whitespace and include
        # dot-less variants (ป.2/1 ↔ ป2/1) since production stores both forms.
        norm_tokens = set()
        for t in classroom_tokens:
            if not t:
                continue
            t = t.strip()
            norm_tokens.add(t)
            # Also add dot-less variant
            norm_tokens.add(re.sub(r'^(ป|ม|อ)\.', r'\1', t))
        conditions.append(
            and_(
                StudentPerformance.lesson_plan_id.is_(None),
                StudentPerformance.classroom_token.in_(list(norm_tokens)),
                StudentPerformance.is_active == True,
            )
        )

    result = await db.execute(
        select(StudentPerformance).where(or_(*conditions))
    )
    return result.scalars().all()


def _aggregate_per_student(performances: list) -> dict:
    """Group performances by student_id → per-student average percentage (0-100).

    A student with N records (e.g. one per assessment item from a total-score
    sheet) is collapsed to a single average.  Records without student_id are
    each treated as their own unit so they are not silently dropped.
    """
    per_student: "defaultdict[str, list[float]]" = defaultdict(list)
    for p in performances:
        pct = _score_pct(p)
        if pct is None:
            continue
        sid = p.student_id
        if sid is None:
            # No student_id — treat each record as its own unit.
            sid = f"__rec__{id(p)}"
        per_student[str(sid)].append(pct)
    return {sid: sum(v) / len(v) for sid, v in per_student.items()}


def _compute_classroom_stats(
    performances: list,
    cls_filter_list: list,
) -> list:
    """Compute per-classroom statistics using per-student average percentage.

    Each student is collapsed to a single average first (so a 20-item total
    score sheet counts as 1 student, not 20 records).  Stats are then
    computed over the per-student averages, matching the meaning of
    "นักเรียน" used elsewhere in the dashboard.
    """
    # Group performances by classroom_token → student_id → [percentages]
    cls_student_map: "defaultdict[str, defaultdict[str, list[float]]]" = defaultdict(
        lambda: defaultdict(list)
    )
    for p in performances:
        pct = _score_pct(p)
        if pct is None:
            continue
        raw_token = (p.classroom_token or "ห้องเรียนหลัก").strip()
        sid = p.student_id
        if sid is None:
            sid = f"__rec__{id(p)}"
        cls_student_map[raw_token][str(sid)].append(pct)

    classrooms_stat = []
    for raw_token, students in cls_student_map.items():
        # Per-student averages
        student_avgs = [sum(v) / len(v) for v in students.values()]
        if not student_avgs:
            continue
        c_mean = sum(student_avgs) / len(student_avgs)
        c_var = sum((x - c_mean) ** 2 for x in student_avgs) / len(student_avgs)
        c_sd = sqrt(c_var)
        c_pass = sum(1 for s in student_avgs if s >= 60) / len(student_avgs) * 100
        display_name = format_classroom_name(raw_token)
        if cls_filter_list and len(cls_student_map) == 1:
            display_name = format_classroom_name(cls_filter_list[0])
        classrooms_stat.append({
            "name": display_name,
            "mean_score": round(c_mean, 2),
            "sd": round(c_sd, 2),
            "alignment_score": round(c_mean, 1),
            "pass_rate": round(c_pass, 1)
        })
    return classrooms_stat


async def _fallback_classroom_stats(
    db: AsyncSession,
    teacher: "Teacher | None",
    cls_filter_list: list,
) -> list:
    """Generate fallback classroom stats when no performance data exists.

    Lists the teacher's real classrooms with zeroed stats so the UI shows
    "no data yet" honestly instead of fabricated 75-90% numbers.
    """
    from plugins.kru.models import Classroom

    cls_names = list(cls_filter_list)
    if not cls_names and teacher is not None:
        cls_res = await db.execute(
            select(Classroom).where(
                (Classroom.teacher_id == teacher.id) & (Classroom.is_active == True)
            )
        )
        db_classrooms = cls_res.scalars().all()
        cls_names = [c.name for c in db_classrooms] if db_classrooms else []

    classrooms_stat = []
    for name in cls_names:
        display_n = format_classroom_name(name)
        classrooms_stat.append({
            "name": display_n,
            "mean_score": 0.0,
            "sd": 0.0,
            "alignment_score": 0.0,
            "pass_rate": 0.0,
        })
    return classrooms_stat


def _compute_summary_stats(scores: list, classrooms_stat: list) -> dict:
    """Compute overall summary statistics from percentage scores (0-100)."""
    if scores:
        mean = sum(scores) / len(scores)
        variance = sum((x - mean) ** 2 for x in scores) / len(scores)
        sd = sqrt(variance)
        pass_rate = sum(1 for s in scores if s >= 60) / len(scores) * 100
        red_zone = sum(1 for s in scores if s < 50)
    else:
        c_means = [c["mean_score"] for c in classrooms_stat if c.get("mean_score")]
        mean = sum(c_means) / len(c_means) if c_means else 0.0
        sd = 0.0
        pass_rate = 0.0
        red_zone = 0
    return {
        "mean": round(mean, 2),
        "sd": round(sd, 2),
        "pass_rate": round(pass_rate, 1),
        "red_zone": red_zone,
    }


def _bloom_val(v) -> str:
    """Extract lowercase string value from enum or string."""
    if v is None:
        return "understand"
    if hasattr(v, "value"):
        return str(v.value).lower()
    return str(v).lower()


# Bloom taxonomy rank for mismatch comparison (cognitive domain).
# Referenced by `_match_item_to_objective`; defined here so the helper works.
_BLOOM_RANK = {
    "remember": 1,
    "understand": 2,
    "apply": 3,
    "analyze": 4,
    "evaluate": 5,
    "create": 6,
}


async def _resolve_course_context(
    db: AsyncSession,
    teacher: "Teacher",
    course_id: UUID,
) -> "AcademicContext | None":
    """Resolve a course_id (which may be a Classroom id, AcademicContext id,
    or LessonPlan id) to an AcademicContext.

    Classroom ids are bridged via the existing find-or-create resolver in
    `app/api/v1/kru/_shared.py`, mirroring the lesson-plan pipeline so that
    classroom-backed course cards drive analytics without a schema change.

    Returns the AcademicContext (or None if `course_id` does not resolve).
    """
    from plugins.kru.models import Classroom, LessonPlan
    from app.api.v1.kru._shared import _find_or_create_academic_context_for_classroom
    from app.models.user import User

    # 1. Try as a real AcademicContext first.
    ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
    ac = ac_res.scalar_one_or_none()
    if ac:
        return ac

    # 2. Try as a Classroom id (teacher-scoped).
    cls_res = await db.execute(
        select(Classroom).where(
            (Classroom.id == course_id) & (Classroom.is_active == True)
        )
    )
    classroom = cls_res.scalar_one_or_none()
    if classroom:
        # _find_or_create_academic_context_for_classroom needs a User object.
        if not teacher.user_id:
            return None
        user_res = await db.execute(select(User).where(User.id == teacher.user_id))
        user = user_res.scalar_one_or_none()
        if not user:
            return None
        ctx, _ = await _find_or_create_academic_context_for_classroom(db, user, classroom)
        return ctx

    # 3. Try as a LessonPlan id → its academic_context.
    lp_res = await db.execute(
        select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True))
    )
    lp = lp_res.scalar_one_or_none()
    if lp and lp.academic_context_id:
        ac_res2 = await db.execute(
            select(AcademicContext).where(AcademicContext.id == lp.academic_context_id)
        )
        return ac_res2.scalar_one_or_none()

    return None


def _build_mismatch_entry(
    item_id: str,
    q_no: str,
    q_text: str,
    obj_title: str,
    exp_bloom: str,
    act_cog: str,
    is_match: bool,
    r_act: int,
    r_exp: int,
) -> dict:
    """Build a mismatch/alignment entry for a single item."""
    return {
        "item_id": item_id,
        "question_no": q_no,
        "question_text": q_text,
        "objective_title": obj_title,
        "expected_bloom": exp_bloom.capitalize(),
        "actual_cognitive": act_cog.capitalize(),
        "matched": is_match,
        "type": None if is_match else ("Over-testing (วัดสูงกว่าวัตถุประสงค์)" if r_act > r_exp else "Under-testing (วัดต่ำกว่าวัตถุประสงค์)"),
        "severity": None if is_match else ("high" if abs(r_act - r_exp) >= 2 else "medium")
    }


def _match_item_to_objective(item, objs: list, idx: int) -> tuple:
    """Match an assessment item to a learning objective. Returns (entry, is_mismatch, has_link)."""
    act_cog = _bloom_val(item.bloom_level) if item.bloom_level else _bloom_val(item.cognitive_demand) if item.cognitive_demand else "apply"
    r_act = _BLOOM_RANK.get(act_cog, 3)

    q_text = item.question_text or item.question_body or item.title or f"ข้อ {idx + 1}"
    q_no = f"ข้อ {idx + 1}"

    # 1. Try explicit learning_objective_id link
    matched_obj = next((o for o in objs if o.id == item.learning_objective_id), None)

    if matched_obj:
        exp_bloom = _bloom_val(matched_obj.bloom_taxonomy_level)
        r_exp = _BLOOM_RANK.get(exp_bloom, 2)
        obj_title = matched_obj.title or matched_obj.description or "ไม่มีชื่อ"
        is_match = (r_act == r_exp)
        entry = _build_mismatch_entry(str(item.id), q_no, q_text, obj_title, exp_bloom, act_cog, is_match, r_act, r_exp)
        return entry, not is_match, True

    # 2. Smart lesson plan alignment
    same_lp_objs = [o for o in objs if o.lesson_plan_id == item.lesson_plan_id]
    if same_lp_objs:
        ref_obj = min(
            same_lp_objs,
            key=lambda o: abs(_BLOOM_RANK.get(_bloom_val(o.bloom_taxonomy_level), 2) - r_act)
        )
        exp_bloom = _bloom_val(ref_obj.bloom_taxonomy_level)
        r_exp = _BLOOM_RANK.get(exp_bloom, 2)
        obj_title = ref_obj.title or ref_obj.description or "ไม่มีชื่อ"
        is_match = any(_BLOOM_RANK.get(_bloom_val(o.bloom_taxonomy_level), 2) == r_act for o in same_lp_objs)
        entry = _build_mismatch_entry(str(item.id), q_no, q_text, obj_title, exp_bloom, act_cog, is_match, r_act, r_exp)
        return entry, not is_match, True

    # 3. No LOs found
    entry = {
        "item_id": str(item.id),
        "question_no": q_no,
        "question_text": q_text,
        "objective_title": "ไม่พบวัตถุประสงค์ที่เชื่อมโยง",
        "expected_bloom": "-",
        "actual_cognitive": act_cog.capitalize(),
        "matched": False,
        "type": "ยังไม่ได้เชื่อมโยง",
        "severity": "low"
    }
    return entry, True, False


async def _resolve_bloom_lp_ids(db: AsyncSession, course_id: UUID, teacher: "Teacher | None" = None) -> tuple:
    """Resolve lesson plan IDs for bloom mismatch query. Returns (lp_ids, is_valid).

    When `teacher` is supplied, Classroom ids are bridged to an AcademicContext
    via `_resolve_course_context` so classroom-backed course cards resolve.
    """
    from plugins.kru.models import AssessmentItem, LearningObjective, LessonPlan, AcademicContext

    ac_res = await db.execute(select(AcademicContext).where(AcademicContext.id == course_id))
    ac = ac_res.scalar_one_or_none()
    if not ac and teacher is not None:
        ac = await _resolve_course_context(db, teacher, course_id)
    if ac:
        if not ac.is_active:
            return [], False
        lp_res = await db.execute(
            select(LessonPlan.id).where(
                (LessonPlan.academic_context_id == ac.id) & (LessonPlan.is_active == True)
            )
        )
        lp_ids = [r[0] for r in lp_res.all()]
        return lp_ids, True

    lp_res = await db.execute(select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True)))
    lp = lp_res.scalar_one_or_none()
    if not lp:
        return [], False
    ac_res2 = await db.execute(select(AcademicContext.is_active).where(AcademicContext.id == lp.academic_context_id))
    if ac_res2.scalar() is False:
        return [], False
    lp_ids = [lp.id]
    return lp_ids, True


def _parse_classrooms(classrooms: Optional[str]) -> List[str]:
    if not classrooms:
        return []
    return [c.strip() for c in classrooms.split(",") if c.strip()]


async def _resolve_course_classrooms(db: AsyncSession, course_id: UUID, teacher: "Teacher | None" = None) -> tuple:
    """Resolve a course_id to (lp_ids, classroom_tokens) for matching StudentPerformance records.

    Handles AcademicContext IDs, LessonPlan IDs, and (when `teacher` is supplied)
    Classroom IDs via `_resolve_course_context`.
    Returns:
        (lesson_plan_ids: List[UUID], classroom_tokens: List[str])
    """
    from plugins.kru.models import Classroom

    # Try as AcademicContext first (or via classroom bridge)
    ac_res = await db.execute(
        select(AcademicContext).where(AcademicContext.id == course_id)
    )
    ac = ac_res.scalar_one_or_none()
    bridged_classroom: Optional[Classroom] = None
    if not ac and teacher is not None:
        ac = await _resolve_course_context(db, teacher, course_id)
        # When bridging from a Classroom, also grab the Classroom row so we
        # can include its name as a token for NULL-lp performance matching.
        if ac is not None:
            cls_res = await db.execute(
                select(Classroom).where(
                    (Classroom.id == course_id) & (Classroom.is_active == True)
                )
            )
            bridged_classroom = cls_res.scalar_one_or_none()
    if ac:
        # Get all lesson plan IDs under this context
        lp_res = await db.execute(
            select(LessonPlan.id).where(
                (LessonPlan.academic_context_id == ac.id) & (LessonPlan.is_active == True)
            )
        )
        lp_ids = [r[0] for r in lp_res.all()]

        # Get classroom tokens from ScoreAnalysisReport linked to this context
        sar_res = await db.execute(
            select(ScoreAnalysisReport.classroom_name).where(
                (ScoreAnalysisReport.academic_context_id == ac.id)
                & (ScoreAnalysisReport.is_active == True)
                & (ScoreAnalysisReport.classroom_name.isnot(None))
            ).distinct()
        )
        classroom_tokens = [r[0] for r in sar_res.all() if r[0]]
        # Also include the bridged Classroom's name as a token.
        if bridged_classroom and bridged_classroom.name:
            classroom_tokens.append(bridged_classroom.name)
        return lp_ids, classroom_tokens

    # Try as LessonPlan
    lp_res = await db.execute(
        select(LessonPlan).where((LessonPlan.id == course_id) & (LessonPlan.is_active == True))
    )
    lp = lp_res.scalar_one_or_none()
    if lp:
        # Get sibling lesson plans under same academic context
        sibling_res = await db.execute(
            select(LessonPlan.id).where(
                (LessonPlan.academic_context_id == lp.academic_context_id)
                & (LessonPlan.is_active == True)
            )
        )
        lp_ids = [r[0] for r in sibling_res.all()]

        # Get classroom tokens from ScoreAnalysisReport under same context
        sar_res = await db.execute(
            select(ScoreAnalysisReport.classroom_name).where(
                (ScoreAnalysisReport.academic_context_id == lp.academic_context_id)
                & (ScoreAnalysisReport.is_active == True)
                & (ScoreAnalysisReport.classroom_name.isnot(None))
            ).distinct()
        )
        classroom_tokens = [r[0] for r in sar_res.all() if r[0]]
        return lp_ids, classroom_tokens

    return [], []
