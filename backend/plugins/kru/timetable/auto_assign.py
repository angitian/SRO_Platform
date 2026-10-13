"""
Timetable auto-assign — the "heart" of publish (timetable.md §3).

After a solver result is published, upsert `TeacherClassroomAssignment` rows:

* ครูประจำชั้น (homeroom teacher): the block with `is_homeroom=True`, or the
  block with the most periods in the classroom → `is_primary=True`.
* ครูประจำวิชา: EVERY teacher bound to any block in the classroom
  (teacher_id + secondary_teacher_id + class_teachers) → `is_primary=False`.

UNION policy (ADR-0011): never replace existing assignments. Upsert on the
unique key (teacher_id, classroom, academic_year, semester) and only add —
admin/manual assignments and co-teachers stay untouched.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plugins.kru.models import TeacherClassroomAssignment

logger = logging.getLogger(__name__)


async def _resolve_teacher_ids(db: AsyncSession, teacher_id_objs) -> Dict[str, str]:
    """Map raw ids (uuid str/hex) to canonical hyphenated uuid strings.

    UUID both-format rule (AGENTS 9): the DB may store 32-char hex; the API
    layer normalizes before upserting, but we still guard here.
    """
    import uuid as _uuid

    resolved: Dict[str, str] = {}
    for raw in teacher_id_objs:
        try:
            resolved[str(raw)] = str(_uuid.UUID(str(raw)))
        except (ValueError, AttributeError):
            resolved[str(raw)] = raw
    return resolved


async def apply_auto_assign(
    db: AsyncSession,
    school_id,
    academic_year: str,
    semester: str,
    blocks,
) -> Dict[str, object]:
    """Upsert TeacherClassroomAssignment from published lesson blocks.

    ``blocks`` — list of TimetableLessonBlock ORM rows (already persisted).

    Returns a summary dict {added, updated, primary_by_classroom}.

    NOTE (PG bug fix 2026-10-13): TeacherClassroomAssignment.classroom stores
    the classroom NAME ("ม.1/1"), not the UUID — the column is VARCHAR(20)
    and SQLite silently accepted 36-char UUIDs (length not enforced), but
    PG15 raises StringDataRightTruncationError. Classrooms are resolved by id.
    """
    from plugins.kru.models import Classroom

    # Resolve classroom rows once (name + grade_level for the assignment).
    classroom_rows = (
        await db.execute(
            select(Classroom).where(Classroom.id.in_([b.classroom_id for b in blocks]))
        )
    ).scalars().all()
    classroom_info = {
        str(c.id): {"name": c.name, "grade_level": c.grade_level or 0}
        for c in classroom_rows
    }

    # Aggregate per classroom: teachers + homeroom candidates.
    classroom_teachers: Dict[str, set] = defaultdict(set)
    homeroom_teacher: Dict[str, str] = {}

    for block in blocks:
        cid = str(block.classroom_id)
        classroom_teachers[cid].add(str(block.teacher_id))
        if block.secondary_teacher_id:
            classroom_teachers[cid].add(str(block.secondary_teacher_id))
        for raw in (block.class_teachers or []):
            classroom_teachers[cid].add(str(raw))
        if block.is_homeroom:
            homeroom_teacher.setdefault(cid, str(block.teacher_id))

    # Fallback: most periods in the room (timetable.md §3).
    for cid, _ in classroom_teachers.items():
        if cid not in homeroom_teacher:
            candidates: Dict[str, int] = defaultdict(int)
            for block in blocks:
                if str(block.classroom_id) != cid:
                    continue
                candidates[str(block.teacher_id)] += block.periods_per_week
            if candidates:
                homeroom_teacher[cid] = max(candidates, key=candidates.get)

    added = 0
    updated = 0
    primary_by_classroom: Dict[str, str] = {}

    for cid, teacher_ids in classroom_teachers.items():
        primary_tid = homeroom_teacher.get(cid)
        primary_by_classroom[cid] = primary_tid or ""
        info = classroom_info.get(cid, {"name": cid, "grade_level": 0})
        classroom_name = info["name"]
        grade_level = info["grade_level"]
        for raw_tid in teacher_ids:
            import uuid as _uuid
            try:
                tid = str(_uuid.UUID(raw_tid))
            except ValueError:
                tid = raw_tid

            is_primary = bool(primary_tid and tid == primary_tid)
            existing = (
                await db.execute(
                    select(TeacherClassroomAssignment).where(
                        TeacherClassroomAssignment.teacher_id == _uuid.UUID(tid),
                        TeacherClassroomAssignment.classroom == classroom_name,
                        TeacherClassroomAssignment.academic_year == academic_year,
                        TeacherClassroomAssignment.semester == semester,
                    )
                )
            ).scalar_one_or_none()

            if existing:
                if is_primary and not existing.is_primary:
                    existing.is_primary = True
                    updated += 1
                continue

            db.add(TeacherClassroomAssignment(
                teacher_id=_uuid.UUID(tid),
                classroom=classroom_name,
                grade_level=grade_level,
                academic_year=academic_year,
                semester=semester,
                is_primary=is_primary,
            ))
            added += 1

    await db.flush()
    logger.info(
        "auto_assign: +%d added, %d promoted for school=%s year=%s term=%s",
        added, updated, school_id, academic_year, semester,
    )
    return {
        "added": added,
        "updated": updated,
        "primary_by_classroom": primary_by_classroom,
        "classroom_count": len(classroom_teachers),
    }
