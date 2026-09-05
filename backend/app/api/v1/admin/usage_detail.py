"""Admin Usage Detail — per-user breakdown drawer endpoint.

Provides ``GET /admin/usage/users/{user_id}/breakdown`` backing the
User Usage Inspector Drawer on ``/admin/usage`` Tab 2. Returns a single
user's KPI summary, cost/token distribution across 4 functional
categories (Exams/Worksheets, Student Scores, Lesson Plans,
Analysis/Research), and a bounded recent-activity feed merging
``LLMUsageLog`` and ``FileActivityLog`` events.

Why a separate module: ``control.py`` is already ~1100 lines (> 600 LOC
project cap) and the breakdown endpoint is cohesive enough to merit its
own router, included via ``include_router`` from ``__init__.py`` — same
pattern as ``hierarchy.py``.

All endpoints require ``admin`` or ``school_admin``. ``school_admin`` is
scoped to their own school via ``_resolve_school_filter`` (ADR-0009):
a school_admin requesting a user outside their own school gets 403
(not 404) so legitimate admins can distinguish "wrong school" from
"no such user". Cross-dialect UUID normalization is reused from
``control.py`` (AGENTS.md §UUID-both-formats).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, or_, cast, String, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.rbac import require_role, _inject_user_context
from app.config.database import get_db
from app.models.user import User
from app.models.document import Document
from app.models.project import Project
from app.models.file_activity_log import FileActivityLog
from plugins.kru.models import (
    Teacher,
    School,
    LLMUsageLog,
    ExamBatch,
)

# Reuse cross-dialect UUID normalizer + school-admin scope helpers from
# the control module so every new query stays consistent with existing
# ones (AGENTS.md §UUID-both-formats, §soft-delete-scope-isolation).
from .control import _uuid_key, _resolve_school_filter

router = APIRouter(tags=["admin-usage-detail"])
logger = logging.getLogger(__name__)


# ── Category mapping ─────────────────────────────────────────────────────────
#
# Maps raw ``LLMUsageLog.task_type`` and ``FileActivityLog.action`` values
# to the 4 functional categories shown in the drawer. Documented here so
# the mapping is testable and explicit (rather than buried in inline
# conditionals).
#
#   exams         — ข้อสอบ/ใบงาน
#     LLM:    exam_structure_extraction, taxonomy_classification
#     File:   file_upload (exam/docx sources)
#   scores        — คะแนนนักเรียน
#     LLM:    ai_diagnostic, ai_narrative_generation
#     File:   score_save, score_import
#   lesson_plans  — แผนการสอน
#     LLM:    lesson_plan_extraction
#     File:   (none currently — lesson plans are LLM-driven)
#   analysis      — วิเคราะห์/วิจัย (catch-all for everything else)
#     LLM:    taxonomy_classification (analysis variant), report_export,
#             fallback, test_task, and any unmapped task_type
#     File:   template_download, report_export, and any unmapped action
#
# Note: taxonomy_classification appears in both `exams` and `analysis`
# because in practice it is invoked both as part of exam extraction
# (counts toward exam cost) and as standalone analysis. We resolve the
# ambiguity by treating it as `exams` (the dominant call site) — see
# ``_category_for_task_type``. The mapping is deterministic and tested.

_EXAM_TASK_TYPES = {
    "exam_structure_extraction",
    "taxonomy_classification",
}
_SCORE_TASK_TYPES = {
    "ai_diagnostic",
    "ai_narrative_generation",
}
_LESSON_PLAN_TASK_TYPES = {
    "lesson_plan_extraction",
}

_SCORE_FILE_ACTIONS = {
    "score_save",
    "score_import",
}
_ANALYSIS_FILE_ACTIONS = {
    "template_download",
    "report_export",
}

CATEGORY_LABELS: Dict[str, str] = {
    "exams": "ข้อสอบ/ใบงาน",
    "scores": "คะแนนนักเรียน",
    "lesson_plans": "แผนการสอน",
    "analysis": "วิเคราะห์/วิจัย",
}
CATEGORY_ORDER: List[str] = ["exams", "scores", "lesson_plans", "analysis"]


def _category_for_task_type(task_type: Optional[str]) -> str:
    """Map an ``LLMUsageLog.task_type`` to one of the 4 drawer categories."""
    if not task_type:
        return "analysis"
    if task_type in _EXAM_TASK_TYPES:
        return "exams"
    if task_type in _SCORE_TASK_TYPES:
        return "scores"
    if task_type in _LESSON_PLAN_TASK_TYPES:
        return "lesson_plans"
    return "analysis"


def _category_for_file_action(action: Optional[str]) -> str:
    """Map a ``FileActivityLog.action`` to one of the 4 drawer categories."""
    if not action:
        return "analysis"
    if action in _SCORE_FILE_ACTIONS:
        return "scores"
    if action in _ANALYSIS_FILE_ACTIONS:
        return "analysis"
    if action == "file_upload":
        # Generic uploads default to the exams/worksheets bucket — the
        # dominant upload type on the platform. The drawer's category
        # table makes this assumption visible to the admin.
        return "exams"
    return "analysis"


# ── Endpoint ─────────────────────────────────────────────────────────────────


@router.get("/usage/users/{user_id}/breakdown")
async def get_user_usage_breakdown(
    user_id: UUID,
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Per-user usage breakdown for the Usage Inspector Drawer.

    Returns ``user_info`` (safe fields only — no password_hash/tokens),
    ``summary`` (total cost/tokens/files + avg cost per file),
    ``category_breakdown`` (4 functional categories with file/token/cost
    aggregates), and ``recent_activities`` (≤15 merged LLM + file events,
    newest first).

    Authorization:
    - ``admin``: any non-deleted user.
    - ``school_admin``: only users in their own school. A request for a
      user outside their school returns 403 (not 404) so the admin can
      tell "wrong school" from "no such user".

    ``file_count`` semantics (documented for the drawer's category table):
    - ``summary.total_files`` = count of ``Document`` rows owned by the
      user (via ``Project.owner_id``) created in the window. This matches
      the existing ``PerUserUsage.uploads`` field on the per-user table.
    - ``category_breakdown[].file_count`` = count of *distinct*
      ``ExamBatch.document_id`` values linked to that category's LLM
      calls (via ``LLMUsageLog.exam_batch_id`` → ``ExamBatch.document_id``),
      plus score-file uploads for the ``scores`` category. This is an
      approximation — a single document may produce LLM calls in multiple
      categories — but it gives the admin a useful per-category file
      signal without double-counting within a single category.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    user_key = _uuid_key(user_id)

    # ── Resolve target user + authorization ────────────────────────────────
    user_res = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == False)
    )
    target = user_res.scalar_one_or_none()
    if target is None:
        raise HTTPException(404, "User not found")

    # school_admin scope: target must be a teacher in their own school.
    role = getattr(current_user, "role", "teacher")
    if role == "school_admin":
        scope = await _resolve_school_filter(db, current_user)
        if scope is None:
            # school_admin with no Teacher profile → cannot prove scope.
            raise HTTPException(403, "school_admin scope could not be resolved")
        # Look up the target user's Teacher row.
        t_res = await db.execute(
            select(Teacher).where(Teacher.user_id == user_id)
        )
        target_teacher = t_res.scalar_one_or_none()
        if target_teacher is None or target_teacher.school_id != scope:
            raise HTTPException(403, "school_admin can only view users in their own school")

    # ── user_info (safe fields only) ───────────────────────────────────────
    school_name = ""
    t_name_res = await db.execute(
        select(School.name)
        .join(Teacher, Teacher.school_id == School.id)
        .where(Teacher.user_id == user_id)
    )
    school_name_row = t_name_res.scalar_one_or_none()
    if school_name_row:
        school_name = school_name_row or ""

    user_info: Dict[str, Any] = {
        "id": str(target.id),
        "full_name": target.full_name or target.username or "",
        "email": target.email,
        "school_name": school_name,
        "last_login": target.last_login.isoformat() if target.last_login else None,
    }

    # ── LLM usage aggregates in window ─────────────────────────────────────
    llm_rows_res = await db.execute(
        select(
            LLMUsageLog.task_type,
            LLMUsageLog.total_tokens,
            LLMUsageLog.estimated_cost_thb,
            LLMUsageLog.exam_batch_id,
            LLMUsageLog.success,
            LLMUsageLog.created_at,
            LLMUsageLog.id,
        ).where(
            func.replace(cast(LLMUsageLog.user_id, String), "-", "") == user_key,
            LLMUsageLog.created_at >= cutoff,
        ).order_by(LLMUsageLog.created_at.desc())
    )
    llm_rows = llm_rows_res.all()

    # ── File activity rows in window ───────────────────────────────────────
    file_rows_res = await db.execute(
        select(
            FileActivityLog.action,
            FileActivityLog.filename,
            FileActivityLog.error,
            FileActivityLog.created_at,
            FileActivityLog.id,
        ).where(
            func.replace(cast(FileActivityLog.user_id, String), "-", "") == user_key,
            FileActivityLog.created_at >= cutoff,
        ).order_by(FileActivityLog.created_at.desc())
    )
    file_rows = file_rows_res.all()

    # ── Document uploads (summary.total_files) ─────────────────────────────
    # Matches PerUserUsage.uploads semantics: COUNT(Document) joined via
    # Project.owner_id, created in the window.
    uploads_res = await db.execute(
        select(func.count(Document.id))
        .join(Project, Document.project_id == Project.id)
        .where(
            func.replace(cast(Project.owner_id, String), "-", "") == user_key,
            Document.created_at >= cutoff,
        )
    )
    total_files = int(uploads_res.scalar() or 0)

    # ── Category breakdown ─────────────────────────────────────────────────
    # Aggregate LLM cost/tokens per category. file_count per category is
    # approximated via distinct ExamBatch.document_id linked to that
    # category's LLM calls (see docstring).
    cat_agg: Dict[str, Dict[str, Any]] = {
        c: {"file_count": 0, "total_tokens": 0, "cost_thb": 0.0, "llm_calls": 0}
        for c in CATEGORY_ORDER
    }
    # Track distinct document_ids per category to avoid double-counting.
    cat_doc_ids: Dict[str, set] = {c: set() for c in CATEGORY_ORDER}
    # Collect exam_batch_ids to resolve document_id below.
    batch_ids_per_cat: Dict[str, set] = {c: set() for c in CATEGORY_ORDER}

    for row in llm_rows:
        cat = _category_for_task_type(row.task_type)
        cat_agg[cat]["total_tokens"] += int(row.total_tokens or 0)
        cat_agg[cat]["cost_thb"] += float(row.estimated_cost_thb or 0.0)
        cat_agg[cat]["llm_calls"] += 1
        if row.exam_batch_id is not None:
            batch_ids_per_cat[cat].add(_uuid_key(row.exam_batch_id))

    # Resolve distinct document_ids per category from the collected
    # exam_batch_ids. One query per category that has batches (typically
    # only `exams` and `lesson_plans`).
    for cat, batch_keys in batch_ids_per_cat.items():
        if not batch_keys:
            continue
        doc_res = await db.execute(
            select(ExamBatch.document_id).where(
                func.replace(cast(ExamBatch.id, String), "-", "").in_(list(batch_keys))
            )
        )
        for (doc_id,) in doc_res.all():
            if doc_id is not None:
                cat_doc_ids[cat].add(_uuid_key(doc_id))
        cat_agg[cat]["file_count"] = len(cat_doc_ids[cat])

    # Add score-file uploads to the `scores` category file_count.
    score_file_count = sum(
        1 for r in file_rows if (r.action or "") in _SCORE_FILE_ACTIONS
    )
    cat_agg["scores"]["file_count"] += score_file_count

    # Round cost per category.
    for cat in CATEGORY_ORDER:
        cat_agg[cat]["cost_thb"] = round(cat_agg[cat]["cost_thb"], 2)

    category_breakdown: List[Dict[str, Any]] = []
    for cat in CATEGORY_ORDER:
        agg = cat_agg[cat]
        category_breakdown.append({
            "key": cat,
            "category_name": CATEGORY_LABELS[cat],
            "file_count": int(agg["file_count"]),
            "total_tokens": int(agg["total_tokens"]),
            "cost_thb": float(agg["cost_thb"]),
            "llm_calls": int(agg["llm_calls"]),
        })

    # ── Summary ────────────────────────────────────────────────────────────
    total_cost = round(sum(c["cost_thb"] for c in category_breakdown), 2)
    total_tokens = sum(c["total_tokens"] for c in category_breakdown)
    avg_cost_per_file = round(total_cost / total_files, 2) if total_files > 0 else 0.0

    summary: Dict[str, Any] = {
        "total_cost_thb": total_cost,
        "total_tokens": total_tokens,
        "total_files": total_files,
        "avg_cost_per_file": avg_cost_per_file,
    }

    # ── Recent activities (merge LLM + file, ≤15, newest first) ────────────
    activities: List[Dict[str, Any]] = []

    for row in llm_rows[:15]:
        activities.append({
            "type": "llm",
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "label": row.task_type or "llm_call",
            "tokens": int(row.total_tokens or 0),
            "cost_thb": round(float(row.estimated_cost_thb or 0.0), 4),
            "status": "success" if row.success else "failed",
        })

    for row in file_rows[:15]:
        action = row.action or "file_activity"
        filename = row.filename or ""
        label = f"{action} {filename}".strip()
        activities.append({
            "type": "file",
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "label": label,
            "tokens": 0,
            "cost_thb": 0.0,
            "status": "failed" if row.error else "success",
        })

    # Sort merged list newest-first and cap at 15.
    activities.sort(
        key=lambda a: a["created_at"] or "",
        reverse=True,
    )
    recent_activities = activities[:15]

    return {
        "user_info": user_info,
        "summary": summary,
        "category_breakdown": category_breakdown,
        "recent_activities": recent_activities,
    }
