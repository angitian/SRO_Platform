"""
Staff assignment read views — roster + term workload serialization.

Split out of service.py so both stay under the 600-line cap (AGENTS 13).
All queries are scoped by school_id + is_active (AGENTS 4). Response shapes
match the Pydantic contracts in schemas.py 1:1 (AGENTS 5).
"""
from __future__ import annotations

import uuid
from typing import Dict, List, Optional

from sqlalchemy import distinct, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import app.models  # noqa: F401 — circular-import guard (see plugins/kru/timetable/excel_parser.py)
from plugins.kru.models import Classroom, Teacher
from plugins.kru.staff.models import (
    TeacherHomeroomAssignment,
    TeacherTermAssignment,
    TermSnapshot,
)
from plugins.kru.staff.service import DEFAULT_MAX_WEEKLY_PERIODS, latest_snapshot


def _uuid_or_none(value):
    """str → UUID (None-safe) — teacher_map keys are UUID objects."""
    if value is None:
        return None
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None


def _workload_status(total: int, max_periods: int) -> str:
    if total > max_periods:
        return "OVERLOAD"
    if total == 0:
        return "UNDERLOAD"
    return "NORMAL"


async def list_assignments(
    db: AsyncSession,
    school_id,
    academic_year: str,
    term: str,
    revision_no: Optional[int] = None,
) -> dict:
    """Term workload view for a snapshot revision (default = latest).

    Versioning (ADR-0020 v4): ระบุ revision_no → ดูเวอร์ชันนั้น; ไม่ระบุ →
    revision ล่าสุด. ครูปิดใช้งานไม่โผล่ (AGENTS 4).
    """
    if revision_no is not None:
        snapshot = (
            await db.execute(
                select(TermSnapshot).where(
                    TermSnapshot.school_id == school_id,
                    TermSnapshot.academic_year == academic_year,
                    TermSnapshot.term == term,
                    TermSnapshot.revision_no == revision_no,
                )
            )
        ).scalars().first()
    else:
        snapshot = (
            await db.execute(
                select(TermSnapshot)
                .where(
                    TermSnapshot.school_id == school_id,
                    TermSnapshot.academic_year == academic_year,
                    TermSnapshot.term == term,
                )
                .order_by(TermSnapshot.revision_no.desc())
            )
        ).scalars().first()
    if snapshot is None:
        return {"items": [], "total": 0, "revision_no": None}

    tas = (
        await db.execute(
            select(TeacherTermAssignment)
            .options(
                selectinload(TeacherTermAssignment.homeroom_assignments),
                selectinload(TeacherTermAssignment.subject_assignments),
            )
            .where(
                TeacherTermAssignment.school_id == school_id,
                TeacherTermAssignment.academic_year == academic_year,
                TeacherTermAssignment.term == term,
                TeacherTermAssignment.snapshot_id == snapshot.id,
                TeacherTermAssignment.is_active == True,  # noqa: E712
            )
            .order_by(TeacherTermAssignment.created_at)
        )
    ).scalars().all()
    if not tas:
        return {"items": [], "total": 0, "revision_no": snapshot.revision_no}

    teacher_ids = {ta.teacher_id for ta in tas}
    teachers = (
        await db.execute(
            select(Teacher).where(
                Teacher.id.in_(teacher_ids),
                Teacher.is_active == True,  # noqa: E712 — ครูปิดใช้งานไม่โผล่ในภาระงาน
            )
        )
    ).scalars().all()
    teacher_map = {t.id: t for t in teachers}
    # v5 — co-teachers may be outside the assignment set; load them too.
    extra_ids = {
        _uuid_or_none(cid)
        for ta in tas
        for s in ta.subject_assignments
        for cid in (list(s.secondary_teacher_ids or []) + ([s.secondary_teacher_id] if s.secondary_teacher_id else []))
    }
    missing = {i for i in extra_ids if i and i not in teacher_map}
    if missing:
        extra_teachers = (
            await db.execute(select(Teacher).where(Teacher.id.in_(missing)))
        ).scalars().all()
        teacher_map.update({t.id: t for t in extra_teachers})
    classrooms = (
        await db.execute(select(Classroom).where(Classroom.school_id == school_id))
    ).scalars().all()
    classroom_map = {c.id: c.name for c in classrooms}

    items = []
    for ta in tas:
        teacher = teacher_map.get(ta.teacher_id)
        if not teacher:
            continue
        homerooms = [
            {
                "id": str(h.id),
                "classroom_id": str(h.classroom_id),
                "classroom_name": classroom_map.get(h.classroom_id),
                "is_primary": bool(h.is_primary),
            }
            for h in ta.homeroom_assignments
        ]
        subjects = []
        for s in ta.subject_assignments:
            # v5 — co-teachers: secondary_teacher_ids JSON is canonical;
            # legacy single id/name kept as fallback (first element).
            co_ids = list(s.secondary_teacher_ids or [])
            if not co_ids and s.secondary_teacher_id:
                co_ids = [str(s.secondary_teacher_id)]
            co_names = []
            for cid in co_ids:
                sec = teacher_map.get(_uuid_or_none(cid))
                co_names.append(sec.full_name if sec else None)
            subjects.append({
                "id": str(s.id),
                "subject_code": s.subject_code,
                "subject_name": s.subject_name,
                "classroom_id": str(s.classroom_id),
                "classroom_name": classroom_map.get(s.classroom_id),
                "periods_per_week": s.periods_per_week,
                "is_double_period": bool(s.is_double_period),
                "secondary_teacher_id": co_ids[0] if co_ids else None,
                "secondary_teacher_name": co_names[0] if co_names else None,
                "secondary_teacher_ids": co_ids,
                "secondary_teacher_names": co_names,
                "lab_classroom_id": str(s.lab_classroom_id) if s.lab_classroom_id else None,
                "lab_classroom_name": classroom_map.get(s.lab_classroom_id) if s.lab_classroom_id else None,
            })
        total = sum(s["periods_per_week"] for s in subjects)
        max_periods = ta.max_weekly_periods or DEFAULT_MAX_WEEKLY_PERIODS
        items.append({
            "id": str(ta.id),
            "teacher_id": str(ta.teacher_id),
            "teacher_code": teacher.teacher_code,
            "teacher_name": teacher.full_name,
            "teacher_email": teacher.email,
            "department": ta.department,
            "program_type": ta.program_type,
            "max_weekly_periods": max_periods,
            "homeroom_assignments": homerooms,
            "subject_assignments": subjects,
            "total_periods_assigned": total,
            "workload_status": _workload_status(total, max_periods),
        })
    return {"items": items, "total": len(items), "revision_no": snapshot.revision_no}


async def list_teachers(
    db: AsyncSession,
    school_id,
    q: Optional[str] = None,
    academic_year: Optional[str] = None,
    term: Optional[str] = None,
) -> dict:
    """Roster view — profile fields + homeroom names of the selected term.

    ``academic_year``/``term`` are optional: when provided, each teacher's
    ``homeroom_classrooms`` is filled from the LATEST snapshot of that term;
    when omitted the list stays empty (callers without a term context).
    """
    stmt = select(Teacher).where(Teacher.school_id == school_id)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Teacher.first_name.ilike(like),
                Teacher.last_name.ilike(like),
                Teacher.teacher_code.ilike(like),
                Teacher.employee_id.ilike(like),
            )
        )
    rows = (
        await db.execute(stmt.order_by(Teacher.first_name, Teacher.last_name))
    ).scalars().all()

    homeroom_map: Dict[str, List[str]] = {}
    if academic_year and term:
        snapshot = await latest_snapshot(db, school_id, academic_year, term)
        if snapshot is not None:
            tas = (
                await db.execute(
                    select(TeacherTermAssignment)
                    .options(selectinload(TeacherTermAssignment.homeroom_assignments))
                    .where(
                        TeacherTermAssignment.snapshot_id == snapshot.id,
                        TeacherTermAssignment.is_active == True,  # noqa: E712
                    )
                )
            ).scalars().all()
            room_ids = {
                h.classroom_id for ta in tas for h in ta.homeroom_assignments
            }
            name_map = {}
            if room_ids:
                name_map = {
                    c.id: c.name
                    for c in (
                        await db.execute(select(Classroom).where(Classroom.id.in_(room_ids)))
                    ).scalars().all()
                }
            for ta in tas:
                names = [
                    name_map[h.classroom_id]
                    for h in ta.homeroom_assignments
                    if h.classroom_id in name_map
                ]
                if names:
                    homeroom_map[str(ta.teacher_id)] = names

    items = [
        {
            "id": str(t.id),
            "teacher_code": t.teacher_code,
            "employee_id": t.employee_id,
            "title": t.title,
            "first_name": t.first_name,
            "last_name": t.last_name,
            "full_name": t.full_name,
            "email": t.email,
            "department": t.department,
            "program_type": t.program_type,
            "academic_rank": t.academic_rank,
            "academic_roles": t.academic_roles or [],
            "status": t.status,
            "homeroom_classrooms": homeroom_map.get(str(t.id), []),
            "is_active": bool(t.is_active),
        }
        for t in rows
    ]
    return {"items": items, "total": len(items)}


async def list_terms(db: AsyncSession, school_id) -> dict:
    """Snapshot revisions ของทุก (year, term) — ประวัติเทอม (ADR-0020 v4).

    แต่ละแถว = หนึ่ง version ("เทอม 1", "เทอม 1-1"...) พร้อม audit
    (created_at, created_by_name) และจำนวนครู.
    """
    rows = (
        await db.execute(
            select(
                TermSnapshot,
                func.count(distinct(TeacherTermAssignment.teacher_id)),
            )
            .outerjoin(
                TeacherTermAssignment,
                TeacherTermAssignment.snapshot_id == TermSnapshot.id,
            )
            .where(
                TermSnapshot.school_id == school_id,
                TeacherTermAssignment.is_active == True,  # noqa: E712
            )
            .group_by(TermSnapshot.id)
            .order_by(
                TermSnapshot.academic_year.desc(),
                TermSnapshot.term.desc(),
                TermSnapshot.revision_no.desc(),
            )
        )
    ).all()
    items = []
    for snap, teacher_count in rows:
        revision_no = snap.revision_no
        label = f"เทอม {snap.term}" if revision_no == 1 else f"เทอม {snap.term}-{revision_no - 1}"
        items.append({
            "academic_year": snap.academic_year,
            "term": snap.term,
            "revision_no": revision_no,
            "label": label,
            "teacher_count": teacher_count or 0,
            "created_at": snap.created_at,
            "created_by_name": snap.created_by_name,
            "note": snap.note,
        })
    return {"items": items, "total": len(items)}
