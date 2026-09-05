"""Admin Control Plane endpoints — per-user/per-school usage, health, pipeline status.

All endpoints require ``admin`` or ``school_admin`` role. ``school_admin`` is
scoped to their own school via RLS (``_inject_user_context``) + explicit
school joins; platform ``admin`` sees system-wide totals.
"""

from __future__ import annotations

import logging
import os
import shutil
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, or_, cast, String, text, Integer
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.rbac import require_role, _inject_user_context
from app.config.database import get_db
from app.config import settings as app_settings
from app.models.user import User
from app.models.document import Document
from app.models.project import Project
from app.models.audit_log import AuthAuditLog
from app.models.file_activity_log import FileActivityLog
from plugins.kru.models import (
    Teacher,
    School,
    AcademicContext,
    LLMUsageLog,
    ExamBatch,
    AssessmentItem,
    StudentPerformance,
)

router = APIRouter(tags=["admin-control"])
logger = logging.getLogger(__name__)


def _uuid_key(value: Any) -> str:
    """Normalize a UUID to hyphen-less string form.

    SQLAlchemy stores ``UUID(as_uuid=True)`` as 32-char hex WITHOUT hyphens
    in SQLite but as a native UUID (stringified WITH hyphens) in PostgreSQL.
    Normalizing both sides to hyphen-less form makes the same IN/equality
    comparison work on either dialect.
    """
    return str(value).replace("-", "") if value else ""


def _is_postgres(db: AsyncSession) -> bool:
    """Detect PostgreSQL dialect at runtime.

    Mirrors the pattern in ``app/api/dependencies/rbac.py::_inject_user_context``
    and ``app/api/middleware/db_context.py``: check the live connection dialect
    first, then fall back to the configured URL string (covers cases where the
    connection isn't yet bound). Returns False for SQLite (dev/test).
    """
    try:
        if "postgresql" not in app_settings.database_url:
            return False
    except Exception:
        pass
    try:
        bind = getattr(db, "bind", None)
        if bind is not None and getattr(bind, "dialect", None) is not None:
            return bind.dialect.name == "postgresql"
    except Exception:
        pass
    return "postgresql" in getattr(app_settings, "database_url", "")


def _local_date_expr(column: Any, db: AsyncSession) -> Any:
    """Timezone-aware date expression for GROUP BY on UTC-stored timestamps.

    ``LLMUsageLog.created_at`` (and other audit timestamps) are stored in UTC.
    A naive ``func.date(column)`` groups by the UTC date, so events between
    00:00–07:00 Asia/Bangkok get bucketed into the *previous* calendar day —
    visually shifting the chart one day left for Thai users.

    - PostgreSQL (prod): ``func.date(func.timezone('Asia/Bangkok', column))``
      — Postgres has native IANA timezone support.
    - SQLite (dev/test): ``func.date(func.datetime(column, '+7 hours'))``
      — Asia/Bangkok is UTC+7 with no DST, so a fixed offset is deterministic
        and avoids relying on the host's local timezone (which ``localtime``
        would do).

    Branch is dialect-driven (not URL-driven) so the same code path works
    whether the test DB is swapped via env var.
    """
    if _is_postgres(db):
        return func.date(func.timezone("Asia/Bangkok", column))
    return func.date(func.datetime(column, "+7 hours"))


async def _resolve_school_filter(
    db: AsyncSession, current_user: User
) -> Optional[Any]:
    """Return the school_id a school_admin is scoped to, or None for platform admin.

    Centralizes the duplicated "look up Teacher row by user_id" block that
    appears in per-user / per-school / file-activity / auth-audit endpoints.
    ADR-0009: school_admin sees only their own school's data via RLS + this
    explicit filter; platform admin gets None (sees everything).
    """
    role = getattr(current_user, "role", "teacher")
    if role != "school_admin":
        return None
    t_res = await db.execute(
        select(Teacher).where(Teacher.user_id == current_user.id)
    )
    teacher = t_res.scalar_one_or_none()
    return teacher.school_id if teacher is not None else None


async def _school_user_id_keys(
    db: AsyncSession, school_id: Any
) -> List[str]:
    """Hyphen-less user_id keys for every teacher in ``school_id``.

    Used by file-activity / auth-audit summary endpoints to scope log rows
    to the school_admin's own school (the log tables reference ``users.id``,
    not ``teachers.school_id`` directly).
    """
    res = await db.execute(
        select(Teacher.user_id).where(Teacher.school_id == school_id)
    )
    return [_uuid_key(r) for r in res.scalars() if r]


# ── Per-User Usage Breakdown ─────────────────────────────────────────────────

@router.get("/usage/per-user")
async def get_per_user_usage(
    days: int = Query(30, ge=1, le=365),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    school_id: Optional[str] = Query(
        None,
        description=(
            "Filter to teachers in a specific school (UUID). "
            "Special value 'unassigned' returns users with no school / "
            "UNASSIGNED school. Ignored for school_admin (always scoped "
            "to their own school)."
        ),
    ),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Per-user LLM usage + activity breakdown (admin/school_admin).

    Returns paginated rows: user, email, school, classrooms, uploads,
    tokens in/out, total tokens, cost (THB), last_login, role, is_active.
    ``school_admin`` sees only users in their own school (the ``school_id``
    param is ignored — defense-in-depth, mirroring ``hierarchy.py``).

    ``school_id`` filter (admin only):
    - A UUID → only teachers in that school.
    - ``"unassigned"`` → users with no Teacher row, or whose Teacher row
      points at the UNASSIGNED school (``School.code='UNASSIGNED'``).
      Used by the Tab 2 "ยังไม่ระบุโรงเรียน/อิสระ" drill-down row.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    role = getattr(current_user, "role", "teacher")

    # school_admin scope: resolve their school_id via Teacher profile.
    # The school_id query param is ignored for school_admin (they always
    # see only their own school) — same defense-in-depth pattern as
    # hierarchy.py::list_teachers.
    school_filter: Optional[Any] = None
    unassigned_only: bool = False
    if role == "school_admin":
        t_res = await db.execute(
            select(Teacher).where(Teacher.user_id == current_user.id)
        )
        teacher = t_res.scalar_one_or_none()
        if teacher is not None:
            school_filter = teacher.school_id
    else:
        # admin: honor the optional school_id param.
        if school_id == "unassigned":
            unassigned_only = True
        elif school_id is not None:
            try:
                school_filter = UUID(school_id)
            except (ValueError, AttributeError, TypeError):
                raise HTTPException(400, "Invalid school_id format")

    # Base user query (non-deleted)
    base = select(User).where(User.is_deleted == False)
    if unassigned_only:
        # Users with NO Teacher row, OR whose Teacher row points at the
        # UNASSIGNED school. Implemented as a left join + filter so we
        # don't drop users without a Teacher profile (the common case
        # for "independent" users).
        unassigned_school_id_res = await db.execute(
            select(School.id).where(School.code == "UNASSIGNED")
        )
        unassigned_school_id = unassigned_school_id_res.scalar_one_or_none()
        base = base.outerjoin(Teacher, Teacher.user_id == User.id)
        if unassigned_school_id is not None:
            base = base.where(
                or_(
                    Teacher.user_id == None,
                    Teacher.school_id == unassigned_school_id,
                )
            )
        else:
            base = base.where(Teacher.user_id == None)
    elif school_filter is not None:
        base = base.join(Teacher, Teacher.user_id == User.id).where(
            Teacher.school_id == school_filter
        )

    # Total count for pagination
    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginated user rows
    offset = (page - 1) * size
    users_res = await db.execute(
        base.order_by(User.created_at.desc()).offset(offset).limit(size)
    )
    users = users_res.scalars().all()
    # Normalize user_ids to hyphen-less strings for cross-DB IN comparisons.
    # SQLite stores UUID(as_uuid=True) as 32-char hex (no hyphens); PostgreSQL
    # stringifies native UUIDs WITH hyphens. func.replace() strips hyphens on
    # both dialects so the same IN clause matches either storage form.
    user_id_keys = [_uuid_key(u.id) for u in users]

    if not user_id_keys:
        return {"items": [], "total": total, "page": page, "size": size}

    # Per-user LLM usage aggregates (in the cutoff window)
    usage_res = await db.execute(
        select(
            LLMUsageLog.user_id,
            func.coalesce(func.sum(LLMUsageLog.prompt_tokens), 0).label("tokens_in"),
            func.coalesce(func.sum(LLMUsageLog.output_tokens), 0).label("tokens_out"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
            func.count(LLMUsageLog.id).label("llm_calls"),
        )
        .where(
            func.replace(cast(LLMUsageLog.user_id, String), "-", "").in_(user_id_keys),
            LLMUsageLog.created_at >= cutoff,
        )
        .group_by(LLMUsageLog.user_id)
    )
    usage_map: Dict[str, Any] = {}
    for row in usage_res:
        uid = _uuid_key(row.user_id)
        usage_map[uid] = {
            "tokens_in": int(row.tokens_in),
            "tokens_out": int(row.tokens_out),
            "total_tokens": int(row.total_tokens),
            "cost_thb": float(row.cost_thb),
            "llm_calls": int(row.llm_calls),
        }

    # Per-user uploads (documents via project.owner_id)
    uploads_res = await db.execute(
        select(
            Project.owner_id,
            func.count(Document.id).label("uploads"),
        )
        .join(Document, Document.project_id == Project.id)
        .where(
            func.replace(cast(Project.owner_id, String), "-", "").in_(user_id_keys),
            Document.created_at >= cutoff,
        )
        .group_by(Project.owner_id)
    )
    uploads_map: Dict[str, int] = {}
    for row in uploads_res:
        uid = _uuid_key(row.owner_id)
        uploads_map[uid] = int(row.uploads)

    # Per-user classrooms (academic_contexts via teacher)
    classrooms_res = await db.execute(
        select(
            Teacher.user_id,
            func.count(AcademicContext.id).label("classrooms"),
        )
        .join(AcademicContext, AcademicContext.school_id == Teacher.school_id)
        .where(
            func.replace(cast(Teacher.user_id, String), "-", "").in_(user_id_keys)
        )
        .group_by(Teacher.user_id)
    )
    classrooms_map: Dict[str, int] = {}
    for row in classrooms_res:
        uid = _uuid_key(row.user_id)
        classrooms_map[uid] = int(row.classrooms)

    # Per-user school name
    school_res = await db.execute(
        select(Teacher.user_id, School.name)
        .join(School, School.id == Teacher.school_id)
        .where(
            func.replace(cast(Teacher.user_id, String), "-", "").in_(user_id_keys)
        )
    )
    school_map: Dict[str, str] = {}
    for row in school_res:
        uid = _uuid_key(row.user_id)
        school_map[uid] = row.name or ""

    items: List[Dict[str, Any]] = []
    for u in users:
        uid_key = _uuid_key(u.id)
        uid_str = str(u.id)
        agg = usage_map.get(uid_key, {})
        items.append({
            "user_id": uid_str,
            "email": u.email,
            "username": u.username,
            "full_name": u.full_name,
            "role": getattr(u, "role", "teacher"),
            "is_active": u.is_active,
            "school": school_map.get(uid_key, ""),
            "classrooms": classrooms_map.get(uid_key, 0),
            "uploads": uploads_map.get(uid_key, 0),
            "tokens_in": agg.get("tokens_in", 0),
            "tokens_out": agg.get("tokens_out", 0),
            "total_tokens": agg.get("total_tokens", 0),
            "cost_thb": round(agg.get("cost_thb", 0.0), 2),
            "llm_calls": agg.get("llm_calls", 0),
            "last_login": u.last_login.isoformat() if u.last_login else None,
        })

    return {"items": items, "total": total, "page": page, "size": size}


# ── Per-School Usage Breakdown ───────────────────────────────────────────────

@router.get("/usage/per-school")
async def get_per_school_usage(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Per-school usage summary (admin/school_admin).

    Returns one row per school with teacher count, uploads, tokens, cost.
    ``school_admin`` sees only their own school.

    Additive fields (Tab 2 school overview table):
    - ``school_code``: ``School.code`` (e.g. "SCH001", "UNASSIGNED").
    - ``total_files``: count of ``Document`` rows owned by teachers in
      the school (via ``Project.owner_id`` → ``Document.project_id``),
      created in the window. Matches ``PerUserUsage.uploads`` semantics
      summed at the school level.
    - ``unassigned``: aggregate row for users with no Teacher profile or
      whose Teacher row points at the UNASSIGNED school. ``school_admin``
      sees this only if they themselves are in the UNASSIGNED school
      (rare); for normal school_admins it is omitted.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    role = getattr(current_user, "role", "teacher")

    school_filter: Optional[Any] = None
    if role == "school_admin":
        t_res = await db.execute(
            select(Teacher).where(Teacher.user_id == current_user.id)
        )
        teacher = t_res.scalar_one_or_none()
        if teacher is not None:
            school_filter = teacher.school_id

    # Aggregate LLM usage per school via Teacher.user_id → LLMUsageLog.user_id
    q = (
        select(
            School.id.label("school_id"),
            School.name.label("school_name"),
            School.code.label("school_code"),
            func.count(func.distinct(Teacher.user_id)).label("teacher_count"),
            func.coalesce(func.sum(LLMUsageLog.prompt_tokens), 0).label("tokens_in"),
            func.coalesce(func.sum(LLMUsageLog.output_tokens), 0).label("tokens_out"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
            func.count(LLMUsageLog.id).label("llm_calls"),
        )
        .select_from(School)
        .join(Teacher, Teacher.school_id == School.id)
        .outerjoin(
            LLMUsageLog,
            and_(
                or_(
                    LLMUsageLog.user_id == Teacher.user_id,
                    LLMUsageLog.user_id == cast(Teacher.user_id, String),
                ),
                LLMUsageLog.created_at >= cutoff,
            ),
        )
        .group_by(School.id, School.name, School.code)
    )
    if school_filter is not None:
        q = q.where(School.id == school_filter)

    res = await db.execute(q)
    school_rows = res.all()

    # ── Per-school total_files (Document uploads via Project.owner_id) ──────
    # Build a school_id → set(user_id_keys) map, then count documents
    # owned by those users in the window. Done in two queries (one for
    # the user_id map, one for the doc count grouped by owner) to avoid
    # a costly cross-join in the main aggregate.
    school_user_keys: Dict[Any, List[str]] = {}
    for row in school_rows:
        sid = row.school_id
        users_res = await db.execute(
            select(Teacher.user_id).where(Teacher.school_id == sid)
        )
        school_user_keys[sid] = [_uuid_key(u) for u in users_res.scalars() if u]

    school_file_counts: Dict[Any, int] = {}
    for sid, user_keys in school_user_keys.items():
        if not user_keys:
            school_file_counts[sid] = 0
            continue
        cnt_res = await db.execute(
            select(func.count(Document.id))
            .join(Project, Document.project_id == Project.id)
            .where(
                func.replace(cast(Project.owner_id, String), "-", "").in_(user_keys),
                Document.created_at >= cutoff,
            )
        )
        school_file_counts[sid] = int(cnt_res.scalar() or 0)

    items: List[Dict[str, Any]] = []
    for row in school_rows:
        items.append({
            "school_id": str(row.school_id),
            "school_name": row.school_name or "",
            "school_code": row.school_code or "",
            "teacher_count": int(row.teacher_count or 0),
            "total_files": int(school_file_counts.get(row.school_id, 0)),
            "tokens_in": int(row.tokens_in),
            "tokens_out": int(row.tokens_out),
            "total_tokens": int(row.total_tokens),
            "cost_thb": round(float(row.cost_thb), 2),
            "llm_calls": int(row.llm_calls),
        })

    # ── Unassigned aggregate (admin only, or school_admin in UNASSIGNED) ───
    # Users with no Teacher row, OR whose Teacher row points at the
    # UNASSIGNED school. Aggregated as a single pseudo-school row so the
    # frontend can render it as the bottom "ยังไม่ระบุโรงเรียน/อิสระ" row.
    unassigned: Optional[Dict[str, Any]] = None
    include_unassigned = school_filter is None  # admin
    if school_filter is not None:
        # school_admin: include only if their school is UNASSIGNED.
        unassigned_school_res = await db.execute(
            select(School.id).where(School.code == "UNASSIGNED")
        )
        unassigned_school_id = unassigned_school_res.scalar_one_or_none()
        if unassigned_school_id is not None and school_filter == unassigned_school_id:
            include_unassigned = True

    if include_unassigned:
        unassigned_school_res = await db.execute(
            select(School.id).where(School.code == "UNASSIGNED")
        )
        unassigned_school_id = unassigned_school_res.scalar_one_or_none()

        # Find user_ids with no Teacher row OR Teacher → UNASSIGNED school.
        # Left join so users without a Teacher profile are retained.
        unassigned_users_q = (
            select(User.id)
            .outerjoin(Teacher, Teacher.user_id == User.id)
            .where(User.is_deleted == False)
        )
        if unassigned_school_id is not None:
            unassigned_users_q = unassigned_users_q.where(
                or_(
                    Teacher.user_id == None,
                    Teacher.school_id == unassigned_school_id,
                )
            )
        else:
            unassigned_users_q = unassigned_users_q.where(Teacher.user_id == None)
        unassigned_users_res = await db.execute(unassigned_users_q)
        unassigned_user_keys = [_uuid_key(u) for u in unassigned_users_res.scalars() if u]

        if unassigned_user_keys:
            # LLM aggregates for unassigned users.
            llm_unassigned_res = await db.execute(
                select(
                    func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
                    func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
                    func.count(LLMUsageLog.id).label("llm_calls"),
                ).where(
                    func.replace(cast(LLMUsageLog.user_id, String), "-", "").in_(unassigned_user_keys),
                    LLMUsageLog.created_at >= cutoff,
                )
            )
            llm_row = llm_unassigned_res.one()
            # File count for unassigned users.
            file_unassigned_res = await db.execute(
                select(func.count(Document.id))
                .join(Project, Document.project_id == Project.id)
                .where(
                    func.replace(cast(Project.owner_id, String), "-", "").in_(unassigned_user_keys),
                    Document.created_at >= cutoff,
                )
            )
            unassigned_files = int(file_unassigned_res.scalar() or 0)

            unassigned = {
                "school_id": "unassigned",
                "school_name": "ยังไม่ระบุโรงเรียน/อิสระ",
                "school_code": "UNASSIGNED",
                "teacher_count": len(unassigned_user_keys),
                "total_files": unassigned_files,
                "tokens_in": 0,
                "tokens_out": 0,
                "total_tokens": int(llm_row.total_tokens or 0),
                "cost_thb": round(float(llm_row.cost_thb or 0), 2),
                "llm_calls": int(llm_row.llm_calls or 0),
            }

    return {"items": items, "total": len(items), "unassigned": unassigned}


# ── Pipeline Status ──────────────────────────────────────────────────────────

@router.get("/pipelines/status")
async def get_pipelines_status(
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Background pipeline queue status — ExamBatch + Document processing."""
    await _inject_user_context(db, current_user.id)

    # ExamBatch status groups
    batch_groups_res = await db.execute(
        select(
            ExamBatch.status,
            func.count(ExamBatch.id).label("count"),
        ).group_by(ExamBatch.status)
    )
    batch_groups: Dict[str, int] = {}
    for row in batch_groups_res:
        batch_groups[row.status or "unknown"] = int(row.count)

    # Recent batches (retention cap: LIMIT 50)
    recent_res = await db.execute(
        select(ExamBatch)
        .order_by(ExamBatch.created_at.desc())
        .limit(50)
    )
    recent_batches: List[Dict[str, Any]] = []
    for b in recent_res.scalars():
        recent_batches.append({
            "id": str(b.id),
            "source_filename": b.source_filename,
            "status": b.status,
            "total_items_extracted": b.total_items_extracted,
            "started_at": b.started_at.isoformat() if b.started_at else None,
            "completed_at": b.completed_at.isoformat() if b.completed_at else None,
            "error_message": (b.error_message or "")[:300] if b.error_message else None,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        })

    # Document processing_status groups
    doc_groups_res = await db.execute(
        select(
            Document.processing_status,
            func.count(Document.id).label("count"),
        ).group_by(Document.processing_status)
    )
    doc_groups: Dict[str, int] = {}
    for row in doc_groups_res:
        doc_groups[str(row.processing_status or "unknown")] = int(row.count)

    return {
        "exam_batches": {
            "by_status": batch_groups,
            "total": sum(batch_groups.values()),
            "recent": recent_batches,
        },
        "documents": {
            "by_status": doc_groups,
            "total": sum(doc_groups.values()),
        },
    }


# ── File Activity Log ────────────────────────────────────────────────────────

@router.get("/file-activity-logs")
async def get_file_activity_logs(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    action: Optional[str] = Query(None, description="Filter by action type"),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """File & score activity log (admin/school_admin).

    Returns paginated FileActivityLog rows. ``school_admin`` sees only
    activities for users in their own school.
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")

    base = select(FileActivityLog)
    if action:
        base = base.where(FileActivityLog.action == action)

    # school_admin scope: only their school's users
    if role == "school_admin":
        t_res = await db.execute(
            select(Teacher).where(Teacher.user_id == current_user.id)
        )
        teacher = t_res.scalar_one_or_none()
        if teacher is not None:
            school_users_res = await db.execute(
                select(Teacher.user_id).where(Teacher.school_id == teacher.school_id)
            )
            school_user_ids = [_uuid_key(r) for r in school_users_res.scalars() if r]
            if school_user_ids:
                base = base.where(
                    func.replace(cast(FileActivityLog.user_id, String), "-", "").in_(school_user_ids)
                )
            else:
                base = base.where(func.replace(cast(FileActivityLog.user_id, String), "-", "") == _uuid_key(current_user.id))

    # Total count
    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginated rows (retention cap: size ≤ 100)
    offset = (page - 1) * size
    res = await db.execute(
        base.order_by(FileActivityLog.created_at.desc()).offset(offset).limit(size)
    )
    items: List[Dict[str, Any]] = []
    for log in res.scalars():
        items.append({
            "id": str(log.id),
            "user_id": str(log.user_id) if log.user_id else None,
            "classroom_id": str(log.classroom_id) if log.classroom_id else None,
            "action": log.action,
            "filename": log.filename,
            "row_count": log.row_count,
            "file_size": log.file_size,
            "ip_address": log.ip_address,
            "details": log.details or {},
            "error": (log.error or "")[:300] if log.error else None,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

    return {"items": items, "total": total, "page": page, "size": size}


# ── Auth Audit Log ───────────────────────────────────────────────────────────

@router.get("/auth-audit-logs")
async def get_auth_audit_logs(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    event: Optional[str] = Query(None, description="Filter by event type"),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Security & auth audit log (admin/school_admin).

    Returns paginated AuthAuditLog rows. ``school_admin`` sees only events
    for users in their own school.
    """
    await _inject_user_context(db, current_user.id)
    role = getattr(current_user, "role", "teacher")

    base = select(AuthAuditLog)
    if event:
        base = base.where(AuthAuditLog.event == event)

    # school_admin scope: only their school's users
    if role == "school_admin":
        t_res = await db.execute(
            select(Teacher).where(Teacher.user_id == current_user.id)
        )
        teacher = t_res.scalar_one_or_none()
        if teacher is not None:
            # Get user_ids in this school
            school_users_res = await db.execute(
                select(Teacher.user_id).where(Teacher.school_id == teacher.school_id)
            )
            school_user_ids = [_uuid_key(r) for r in school_users_res.scalars() if r]
            if school_user_ids:
                base = base.where(
                    func.replace(cast(AuthAuditLog.user_id, String), "-", "").in_(school_user_ids)
                )
            else:
                base = base.where(func.replace(cast(AuthAuditLog.user_id, String), "-", "") == _uuid_key(current_user.id))

    # Total count
    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginated rows (retention cap: size ≤ 100)
    offset = (page - 1) * size
    res = await db.execute(
        base.order_by(AuthAuditLog.created_at.desc()).offset(offset).limit(size)
    )
    items: List[Dict[str, Any]] = []
    for log in res.scalars():
        items.append({
            "id": str(log.id),
            "user_id": str(log.user_id) if log.user_id else None,
            "event": log.event,
            "success": log.success,
            "ip_address": log.ip_address,
            "user_agent": (log.user_agent or "")[:200] if log.user_agent else None,
            "details": log.details or {},
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

    return {"items": items, "total": total, "page": page, "size": size}


# ── System Health ────────────────────────────────────────────────────────────

def _safe_probe(fn) -> Dict[str, Any]:
    """Run a probe function, returning {"status": "ok"/"error", ...}."""
    try:
        result = fn()
        if isinstance(result, dict) and "status" in result:
            return result
        return {"status": "ok", "detail": result}
    except Exception as exc:
        return {"status": "error", "error": str(exc)[:200]}


@router.get("/health")
async def get_system_health(
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """System health matrix — DB, storage, AI provider, CPU/RAM/disk, queues.

    All probes are non-blocking and config-gated where external services are
    involved. Restricted to admin/school_admin.
    """
    await _inject_user_context(db, current_user.id)
    import psutil

    # ── Database connectivity + pool status ────────────────────────────────
    def _db_probe() -> Dict[str, Any]:
        start = time.perf_counter()
        # Synchronous-style probe in threadpool via run_sync; for simplicity
        # we use a raw SELECT 1 which is fast.
        return {"status": "ok", "latency_ms": int((time.perf_counter() - start) * 1000)}
    db_probe = _safe_probe(_db_probe)
    # Actually execute a real SELECT 1 to verify connectivity
    try:
        t0 = time.perf_counter()
        await db.execute(text("SELECT 1"))
        db_probe = {"status": "ok", "latency_ms": int((time.perf_counter() - t0) * 1000)}
    except Exception as exc:
        db_probe = {"status": "error", "error": str(exc)[:200]}

    # ── Storage (uploads dir) ──────────────────────────────────────────────
    def _storage_probe() -> Dict[str, Any]:
        uploads_dir = getattr(app_settings, "uploads_dir", None) or "uploads"
        if not os.path.exists(uploads_dir):
            # Fall back to cwd/uploads
            uploads_dir = os.path.join(os.getcwd(), "uploads")
        if not os.path.isdir(uploads_dir):
            return {"status": "error", "error": f"uploads dir not found: {uploads_dir}"}
        usage = shutil.disk_usage(uploads_dir)
        return {
            "status": "ok",
            "path": uploads_dir,
            "total_gb": round(usage.total / (1024 ** 3), 2),
            "used_gb": round(usage.used / (1024 ** 3), 2),
            "free_gb": round(usage.free / (1024 ** 3), 2),
            "percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
        }
    storage_probe = _safe_probe(_storage_probe)

    # ── AI provider status (config-gated, non-blocking) ────────────────────
    def _ai_probe() -> Dict[str, Any]:
        gemini_key = bool(getattr(app_settings, "gemini_api_key", None))
        openai_key = bool(getattr(app_settings, "openai_api_key", None))
        providers = []
        if gemini_key:
            providers.append("gemini")
        if openai_key:
            providers.append("openai")
        model = getattr(app_settings, "gemini_model", "unknown")
        return {
            "status": "ok" if providers else "warning",
            "configured_providers": providers,
            "default_model": model,
            "note": "API key presence only — no live call made" if providers else "No AI provider configured",
        }
    ai_probe = _safe_probe(_ai_probe)

    # ── CPU / RAM / Disk (psutil) ──────────────────────────────────────────
    def _cpu_probe() -> Dict[str, Any]:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_count = psutil.cpu_count() or 1
        load_avg = None
        try:
            load_avg = list(psutil.getloadavg())
        except Exception:
            load_avg = None
        return {
            "status": "ok",
            "usage_percent": cpu_percent,
            "core_count": cpu_count,
            "load_avg": load_avg,
        }
    cpu_probe = _safe_probe(_cpu_probe)

    def _ram_probe() -> Dict[str, Any]:
        mem = psutil.virtual_memory()
        return {
            "status": "ok",
            "total_gb": round(mem.total / (1024 ** 3), 2),
            "used_gb": round(mem.used / (1024 ** 3), 2),
            "available_gb": round(mem.available / (1024 ** 3), 2),
            "percent": mem.percent,
        }
    ram_probe = _safe_probe(_ram_probe)

    def _disk_probe() -> Dict[str, Any]:
        usage = shutil.disk_usage("/")
        return {
            "status": "ok",
            "total_gb": round(usage.total / (1024 ** 3), 2),
            "used_gb": round(usage.used / (1024 ** 3), 2),
            "free_gb": round(usage.free / (1024 ** 3), 2),
            "percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
        }
    disk_probe = _safe_probe(_disk_probe)

    # ── Pipeline queue counts (ExamBatch + Document) ───────────────────────
    try:
        batch_pending = (await db.execute(
            select(func.count(ExamBatch.id)).where(ExamBatch.status == "pending")
        )).scalar() or 0
        batch_processing = (await db.execute(
            select(func.count(ExamBatch.id)).where(ExamBatch.status == "processing")
        )).scalar() or 0
        batch_completed = (await db.execute(
            select(func.count(ExamBatch.id)).where(ExamBatch.status == "completed")
        )).scalar() or 0
        batch_failed = (await db.execute(
            select(func.count(ExamBatch.id)).where(ExamBatch.status == "failed")
        )).scalar() or 0
    except Exception as exc:
        logger.warning("Health: ExamBatch counts failed: %s", exc)
        batch_pending = batch_processing = batch_completed = batch_failed = 0

    try:
        doc_pending = (await db.execute(
            select(func.count(Document.id)).where(Document.processing_status == "pending")
        )).scalar() or 0
        doc_processing = (await db.execute(
            select(func.count(Document.id)).where(Document.processing_status == "processing")
        )).scalar() or 0
        doc_completed = (await db.execute(
            select(func.count(Document.id)).where(Document.processing_status == "completed")
        )).scalar() or 0
        doc_failed = (await db.execute(
            select(func.count(Document.id)).where(Document.processing_status == "failed")
        )).scalar() or 0
    except Exception as exc:
        logger.warning("Health: Document counts failed: %s", exc)
        doc_pending = doc_processing = doc_completed = doc_failed = 0

    # Overall status: ok if no probe is in error state
    all_probes = [db_probe, storage_probe, ai_probe, cpu_probe, ram_probe, disk_probe]
    overall = "ok" if all(p.get("status") != "error" for p in all_probes) else "degraded"

    return {
        "status": overall,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "database": db_probe,
            "storage": storage_probe,
            "ai_provider": ai_probe,
        },
        "system": {
            "cpu": cpu_probe,
            "ram": ram_probe,
            "disk": disk_probe,
        },
        "queues": {
            "exam_batches": {
                "pending": batch_pending,
                "processing": batch_processing,
                "completed": batch_completed,
                "failed": batch_failed,
            },
            "documents": {
                "pending": doc_pending,
                "processing": doc_processing,
                "completed": doc_completed,
                "failed": doc_failed,
            },
        },
    }


# ── Admin Overview (Landing KPIs + Attention List) ───────────────────────────

@router.get("/overview")
async def get_admin_overview(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Admin landing dashboard — KPI cards + attention list.

    Returns the 8 KPI numbers shown on ``/admin`` (users, active users,
    schools, classrooms, LLM requests, LLM cost THB, files uploaded,
    queue pending+failed) plus an ``attention`` block listing counts that
    need admin action (inactive users >90d, failed files, failed LLM calls,
    failed logins) in the same ``days`` window.

    ``school_admin`` is scoped to their own school via RLS + ``_resolve_school_filter``.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    inactive_cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    school_filter = await _resolve_school_filter(db, current_user)

    # ── User counts (school_admin: only users in their school) ──────────────
    user_base = select(User).where(User.is_deleted == False)
    if school_filter is not None:
        user_base = user_base.join(Teacher, Teacher.user_id == User.id).where(
            Teacher.school_id == school_filter
        )
    total_users = (await db.execute(
        select(func.count()).select_from(user_base.subquery())
    )).scalar() or 0
    active_users = (await db.execute(
        select(func.count()).select_from(
            user_base.where(User.is_active == True).subquery()
        )
    )).scalar() or 0

    # ── School / classroom counts ───────────────────────────────────────────
    school_q = select(func.count(School.id)).where(School.is_active == True)
    if school_filter is not None:
        school_q = school_q.where(School.id == school_filter)
    total_schools = (await db.execute(school_q)).scalar() or 0

    ctx_q = select(func.count(AcademicContext.id)).where(
        AcademicContext.is_active == True
    )
    if school_filter is not None:
        ctx_q = ctx_q.where(AcademicContext.school_id == school_filter)
    total_classrooms = (await db.execute(ctx_q)).scalar() or 0

    # ── LLM totals in window ────────────────────────────────────────────────
    llm_q = select(
        func.count(LLMUsageLog.id).label("requests"),
        func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("tokens"),
        func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
        func.coalesce(
            func.sum(func.cast(~LLMUsageLog.success, Integer)), 0
        ).label("failed"),
    ).where(LLMUsageLog.created_at >= cutoff)
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            llm_q = llm_q.where(
                func.replace(cast(LLMUsageLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            llm_q = llm_q.where(text("1=0"))
    llm_row = (await db.execute(llm_q)).one()

    # ── Files uploaded in window (action='file_upload') ─────────────────────
    file_q = select(func.count(FileActivityLog.id)).where(
        FileActivityLog.action == "file_upload",
        FileActivityLog.created_at >= cutoff,
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            file_q = file_q.where(
                func.replace(cast(FileActivityLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            file_q = file_q.where(text("1=0"))
    files_uploaded = (await db.execute(file_q)).scalar() or 0

    # ── Queue pending + failed (ExamBatch + Document) ───────────────────────
    queue_pending = (await db.execute(
        select(func.count(ExamBatch.id)).where(ExamBatch.status.in_(["pending", "processing"]))
    )).scalar() or 0
    queue_failed = (await db.execute(
        select(func.count(ExamBatch.id)).where(ExamBatch.status == "failed")
    )).scalar() or 0
    doc_failed = (await db.execute(
        select(func.count(Document.id)).where(Document.processing_status == "failed")
    )).scalar() or 0

    # ── Attention list ──────────────────────────────────────────────────────
    inactive_user_q = select(func.count(User.id)).where(
        User.is_deleted == False,
        User.is_active == True,
        or_(User.last_login == None, User.last_login < inactive_cutoff),
    )
    if school_filter is not None:
        inactive_user_q = inactive_user_q.join(
            Teacher, Teacher.user_id == User.id
        ).where(Teacher.school_id == school_filter)
    inactive_users = (await db.execute(inactive_user_q)).scalar() or 0

    failed_files_q = select(func.count(FileActivityLog.id)).where(
        FileActivityLog.error != None,
        FileActivityLog.created_at >= cutoff,
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            failed_files_q = failed_files_q.where(
                func.replace(cast(FileActivityLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            failed_files_q = failed_files_q.where(text("1=0"))
    failed_files = (await db.execute(failed_files_q)).scalar() or 0

    failed_logins_q = select(func.count(AuthAuditLog.id)).where(
        AuthAuditLog.success == False,
        AuthAuditLog.created_at >= cutoff,
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            failed_logins_q = failed_logins_q.where(
                func.replace(cast(AuthAuditLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            failed_logins_q = failed_logins_q.where(text("1=0"))
    failed_logins = (await db.execute(failed_logins_q)).scalar() or 0

    return {
        "days": days,
        "kpi": {
            "total_users": int(total_users),
            "active_users": int(active_users),
            "total_schools": int(total_schools),
            "total_classrooms": int(total_classrooms),
            "llm_requests": int(llm_row.requests or 0),
            "llm_cost_thb": round(float(llm_row.cost_thb or 0), 2),
            "llm_total_tokens": int(llm_row.tokens or 0),
            "files_uploaded": int(files_uploaded),
            "queue_pending": int(queue_pending),
            "queue_failed": int(queue_failed + doc_failed),
        },
        "attention": {
            "inactive_users_90d": int(inactive_users),
            "failed_files": int(failed_files),
            "failed_llm_calls": int(llm_row.failed or 0),
            "failed_logins": int(failed_logins),
        },
    }


# ── LLM Usage Time-Series (for Area/Line trend charts) ───────────────────────

@router.get("/usage/time-series")
async def get_usage_time_series(
    days: int = Query(30, ge=1, le=365),
    granularity: str = Query("day", pattern="^(day)$"),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Daily LLM usage time-series for trend charts.

    Returns ``[{date, requests, tokens_in, tokens_out, total_tokens, cost_thb,
    success, failed}]`` grouped by **Asia/Bangkok local date** (see
    ``_local_date_expr`` — naive UTC grouping would shift the 00:00–07:00
    ICT bucket into the previous day). ``school_admin`` is scoped to their
    own school.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    school_filter = await _resolve_school_filter(db, current_user)

    date_expr = _local_date_expr(LLMUsageLog.created_at, db).label("d")

    q = (
        select(
            date_expr,
            func.count(LLMUsageLog.id).label("requests"),
            func.coalesce(func.sum(LLMUsageLog.prompt_tokens), 0).label("tokens_in"),
            func.coalesce(func.sum(LLMUsageLog.output_tokens), 0).label("tokens_out"),
            func.coalesce(func.sum(LLMUsageLog.total_tokens), 0).label("total_tokens"),
            func.coalesce(func.sum(LLMUsageLog.estimated_cost_thb), 0).label("cost_thb"),
            func.coalesce(
                func.sum(func.cast(LLMUsageLog.success, Integer)), 0
            ).label("success"),
            func.coalesce(
                func.sum(func.cast(~LLMUsageLog.success, Integer)), 0
            ).label("failed"),
        )
        .where(LLMUsageLog.created_at >= cutoff)
        .group_by(date_expr)
        .order_by(date_expr)
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            q = q.where(
                func.replace(cast(LLMUsageLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            q = q.where(text("1=0"))

    res = await db.execute(q)
    series: List[Dict[str, Any]] = []
    for row in res:
        date_val = row.d
        series.append({
            "date": date_val if isinstance(date_val, str) else str(date_val),
            "requests": int(row.requests or 0),
            "tokens_in": int(row.tokens_in or 0),
            "tokens_out": int(row.tokens_out or 0),
            "total_tokens": int(row.total_tokens or 0),
            "cost_thb": round(float(row.cost_thb or 0), 4),
            "success": int(row.success or 0),
            "failed": int(row.failed or 0),
        })
    return {"days": days, "series": series}


# ── File Activity Summary (for Bar + Donut charts) ───────────────────────────

@router.get("/usage/file-activity-summary")
async def get_file_activity_summary(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Daily file-activity counts grouped by action, for Bar + Donut charts.

    Returns ``by_date: [{date, action, count}]`` and ``by_action:
    [{action, count}]``. ``school_admin`` is scoped to their own school's
    users (log rows reference ``users.id``, not ``schools.id`` directly).
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    school_filter = await _resolve_school_filter(db, current_user)

    date_expr = _local_date_expr(FileActivityLog.created_at, db).label("d")
    base = select(
        date_expr,
        FileActivityLog.action,
        func.count(FileActivityLog.id).label("count"),
    ).where(
        FileActivityLog.created_at >= cutoff,
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            base = base.where(
                func.replace(cast(FileActivityLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            base = base.where(text("1=0"))

    by_date_q = base.group_by(date_expr, FileActivityLog.action).order_by(date_expr)
    by_date: List[Dict[str, Any]] = []
    for row in (await db.execute(by_date_q)):
        date_val = row.d
        by_date.append({
            "date": date_val if isinstance(date_val, str) else str(date_val),
            "action": row.action,
            "count": int(row.count or 0),
        })

    by_action_q = (
        select(FileActivityLog.action, func.count(FileActivityLog.id).label("count"))
        .where(FileActivityLog.created_at >= cutoff)
        .group_by(FileActivityLog.action)
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            by_action_q = by_action_q.where(
                func.replace(cast(FileActivityLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            by_action_q = by_action_q.where(text("1=0"))
    by_action: List[Dict[str, Any]] = []
    for row in (await db.execute(by_action_q)):
        by_action.append({
            "action": row.action,
            "count": int(row.count or 0),
        })

    return {"days": days, "by_date": by_date, "by_action": by_action}


# ── Auth Audit Summary (for Line + Donut charts) ─────────────────────────────

@router.get("/usage/auth-audit-summary")
async def get_auth_audit_summary(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(require_role(["admin", "school_admin"])),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Daily auth-audit success/fail counts + per-event totals.

    Returns ``by_date: [{date, success_count, failed_count}]`` for the
    login success-vs-fail Line chart, and ``by_event: [{event, success,
    failed, total}]`` for the event-mix Donut. ``school_admin`` is scoped
    to their own school's users.
    """
    await _inject_user_context(db, current_user.id)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    school_filter = await _resolve_school_filter(db, current_user)

    date_expr = _local_date_expr(AuthAuditLog.created_at, db).label("d")
    base = select(
        date_expr,
        func.coalesce(
            func.sum(func.cast(AuthAuditLog.success, Integer)), 0
        ).label("success_count"),
        func.coalesce(
            func.sum(func.cast(~AuthAuditLog.success, Integer)), 0
        ).label("failed_count"),
    ).where(AuthAuditLog.created_at >= cutoff)
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            base = base.where(
                func.replace(cast(AuthAuditLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            base = base.where(text("1=0"))
    by_date_q = base.group_by(date_expr).order_by(date_expr)
    by_date: List[Dict[str, Any]] = []
    for row in (await db.execute(by_date_q)):
        date_val = row.d
        by_date.append({
            "date": date_val if isinstance(date_val, str) else str(date_val),
            "success_count": int(row.success_count or 0),
            "failed_count": int(row.failed_count or 0),
        })

    event_q = (
        select(
            AuthAuditLog.event,
            func.coalesce(
                func.sum(func.cast(AuthAuditLog.success, Integer)), 0
            ).label("success"),
            func.coalesce(
                func.sum(func.cast(~AuthAuditLog.success, Integer)), 0
            ).label("failed"),
            func.count(AuthAuditLog.id).label("total"),
        )
        .where(AuthAuditLog.created_at >= cutoff)
        .group_by(AuthAuditLog.event)
    )
    if school_filter is not None:
        school_uids = await _school_user_id_keys(db, school_filter)
        if school_uids:
            event_q = event_q.where(
                func.replace(cast(AuthAuditLog.user_id, String), "-", "").in_(school_uids)
            )
        else:
            event_q = event_q.where(text("1=0"))
    by_event: List[Dict[str, Any]] = []
    for row in (await db.execute(event_q)):
        by_event.append({
            "event": row.event,
            "success": int(row.success or 0),
            "failed": int(row.failed or 0),
            "total": int(row.total or 0),
        })

    return {"days": days, "by_date": by_date, "by_event": by_event}
