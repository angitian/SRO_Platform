"""
Timetable schedule service — create / clone / import named timetables
(SRO_Timetable ScheduleTemplate). A schedule owns its period definitions and a
classroom snapshot; blocks/entries link to it via ``schedule_id``.

Clone mirrors the staff ``clone_term`` pattern: copy schedule shape + periods +
classroom snapshot + lesson blocks into a new (or same) term.
"""
from __future__ import annotations

from typing import List, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plugins.kru.models import (
    Classroom,
    Room,
    TimetableLessonBlock,
    TimetableSchedule,
    TimetableScheduleClassroom,
    TimetableSchedulePeriod,
)


def _u(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


# ── default period times (50 min periods, 08:30 start, lunch after period 4) ──
def _default_periods(periods_per_day: int) -> List[dict]:
    """Auto-generate period rows when the caller didn't supply times."""
    out = []
    minutes = 8 * 60 + 30  # 08:30
    for n in range(1, periods_per_day + 1):
        ptype = "class"
        if n == 1:
            ptype = "assembly"
        start = minutes
        end = minutes + 50
        out.append({
            "period_num": n,
            "start_time": f"{start // 60:02d}:{start % 60:02d}",
            "end_time": f"{end // 60:02d}:{end % 60:02d}",
            "period_type": ptype,
            "label": f"คาบ {n}",
        })
        minutes = end + (50 if n == (periods_per_day // 2) else 10)  # lunch 50m mid-day
    return out


def schedule_to_dict(s: TimetableSchedule) -> dict:
    return {
        "id": str(s.id),
        "school_id": str(s.school_id),
        "name": s.name,
        "description": s.description,
        "academic_year": s.academic_year,
        "semester": s.semester,
        "days_per_week": s.days_per_week,
        "periods_per_day": s.periods_per_day,
        "lunch_periods": s.lunch_periods,
        "assembly_slots": s.assembly_slots,
        "pe_hot_periods": s.pe_hot_periods,
        "max_consecutive_mode": s.max_consecutive_mode,
        "max_consecutive_limit": s.max_consecutive_limit,
        "heavy_morning_mode": s.heavy_morning_mode,
        "optimization_mode": getattr(s, "optimization_mode", "balanced"),
        "workload_balance_mode": getattr(s, "workload_balance_mode", "soft"),
        "subject_day_spacing_mode": getattr(s, "subject_day_spacing_mode", "soft"),
        "gap_clustering_mode": getattr(s, "gap_clustering_mode", "off"),
        "am_pm_free_mode": getattr(s, "am_pm_free_mode", "off"),
        "subject_time_rules": getattr(s, "subject_time_rules", None),
        "teacher_constraints": getattr(s, "teacher_constraints", None),
        "source": s.source,
        "source_schedule_id": str(s.source_schedule_id) if s.source_schedule_id else None,
        "is_active": bool(s.is_active),
        "created_at": s.created_at,
        "periods": [
            {
                "id": str(p.id),
                "period_num": p.period_num,
                "start_time": p.start_time,
                "end_time": p.end_time,
                "period_type": p.period_type,
                "label": p.label,
            }
            for p in sorted(s.periods or [], key=lambda p: p.period_num)
        ],
        "classrooms": [
            {
                "id": str(c.id),
                "classroom_id": str(c.classroom_id) if c.classroom_id else None,
                "name": c.name,
                "grade_level": c.grade_level,
                "is_extra": bool(c.is_extra),
            }
            for c in (s.schedule_classrooms or [])
            if c.is_active
        ],
    }


async def list_schedules(
    db: AsyncSession, school_id, academic_year: str, semester: str
) -> List[TimetableSchedule]:
    rows = (
        await db.execute(
            select(TimetableSchedule)
            .options(
                selectinload(TimetableSchedule.periods),
                selectinload(TimetableSchedule.schedule_classrooms),
            )
            .where(
                TimetableSchedule.school_id == _u(school_id),
                TimetableSchedule.academic_year == academic_year,
                TimetableSchedule.semester == semester,
                TimetableSchedule.is_active == True,  # noqa: E712
            ).order_by(TimetableSchedule.created_at)
        )
    ).scalars().all()
    return list(rows)


async def get_schedule(
    db: AsyncSession, school_id, schedule_id
) -> Optional[TimetableSchedule]:
    return (
        await db.execute(
            select(TimetableSchedule)
            .options(
                selectinload(TimetableSchedule.periods),
                selectinload(TimetableSchedule.schedule_classrooms),
            )
            .where(
                TimetableSchedule.school_id == _u(school_id),
                TimetableSchedule.id == _u(schedule_id),
                TimetableSchedule.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()


async def create_schedule(
    db: AsyncSession,
    school_id,
    payload,
    created_by=None,
    source: str = "manual",
    source_schedule_id=None,
) -> TimetableSchedule:
    """Create a timetable + default periods + optional classroom snapshot."""
    s = TimetableSchedule(
        school_id=_u(school_id),
        name=payload.name,
        description=payload.description,
        academic_year=payload.academic_year,
        semester=payload.semester,
        days_per_week=payload.days_per_week,
        periods_per_day=payload.periods_per_day,
        lunch_periods=payload.lunch_periods or [payload.periods_per_day // 2 + 1],
        assembly_slots=payload.assembly_slots or [{"day": 1, "period": 1}],
        pe_hot_periods=payload.pe_hot_periods or [4, 5, 6],
        max_consecutive_mode=payload.max_consecutive_mode,
        max_consecutive_limit=payload.max_consecutive_limit,
        heavy_morning_mode=payload.heavy_morning_mode,
        optimization_mode=getattr(payload, "optimization_mode", None) or "balanced",
        workload_balance_mode=getattr(payload, "workload_balance_mode", None) or "soft",
        subject_day_spacing_mode=getattr(payload, "subject_day_spacing_mode", None) or "soft",
        gap_clustering_mode=getattr(payload, "gap_clustering_mode", None) or "off",
        am_pm_free_mode=getattr(payload, "am_pm_free_mode", None) or "off",
        subject_time_rules=getattr(payload, "subject_time_rules", None),
        teacher_constraints=getattr(payload, "teacher_constraints", None),
        source=source,
        source_schedule_id=_u(source_schedule_id),
        created_by=_u(created_by),
    )
    db.add(s)
    await db.flush()

    period_rows = (
        [p.model_dump() for p in payload.periods]
        if getattr(payload, "periods", None)
        else _default_periods(s.periods_per_day)
    )
    for p in period_rows:
        db.add(TimetableSchedulePeriod(schedule_id=s.id, **p))

    for c in (getattr(payload, "classrooms", None) or []):
        db.add(TimetableScheduleClassroom(
            schedule_id=s.id,
            classroom_id=_u(c.classroom_id),
            name=c.name,
            grade_level=c.grade_level,
            is_extra=c.is_extra,
        ))
    await db.commit()
    return await get_schedule(db, school_id, s.id)


async def update_schedule(
    db: AsyncSession,
    s: TimetableSchedule,
    payload,
) -> TimetableSchedule:
    """Partial update — only provided fields change; ``periods`` replaces all."""
    data = payload.model_dump(exclude_unset=True)
    periods = data.pop("periods", None)
    for k, v in data.items():
        setattr(s, k, v)

    if periods is not None:
        for p in list(s.periods or []):
            await db.delete(p)
        await db.flush()
        for p in periods:
            db.add(TimetableSchedulePeriod(schedule_id=s.id, **p))

    await db.commit()
    return await get_schedule(db, s.school_id, s.id)


async def delete_schedule(db: AsyncSession, s: TimetableSchedule) -> None:
    """Soft-delete the schedule; its blocks/entries stay but lose their owner
    context in the UI (schedule_id still points at the inactive row)."""
    s.is_active = False
    await db.commit()


async def clone_schedule(
    db: AsyncSession,
    school_id,
    source: TimetableSchedule,
    payload,
    created_by=None,
) -> TimetableSchedule:
    """Clone a schedule (shape + periods + classrooms + lesson blocks) —
    mirrors staff clone_term semantics."""
    new = TimetableSchedule(
        school_id=_u(school_id),
        name=payload.name,
        description=payload.description or source.description,
        academic_year=payload.academic_year or source.academic_year,
        semester=payload.semester or source.semester,
        days_per_week=source.days_per_week,
        periods_per_day=source.periods_per_day,
        lunch_periods=source.lunch_periods,
        assembly_slots=source.assembly_slots,
        pe_hot_periods=source.pe_hot_periods,
        max_consecutive_mode=source.max_consecutive_mode,
        max_consecutive_limit=source.max_consecutive_limit,
        heavy_morning_mode=source.heavy_morning_mode,
        optimization_mode=getattr(source, "optimization_mode", "balanced"),
        workload_balance_mode=getattr(source, "workload_balance_mode", "soft"),
        subject_day_spacing_mode=getattr(source, "subject_day_spacing_mode", "soft"),
        gap_clustering_mode=getattr(source, "gap_clustering_mode", "off"),
        am_pm_free_mode=getattr(source, "am_pm_free_mode", "off"),
        subject_time_rules=getattr(source, "subject_time_rules", None),
        teacher_constraints=getattr(source, "teacher_constraints", None),
        source="clone",
        source_schedule_id=source.id,
        created_by=_u(created_by),
    )
    db.add(new)
    await db.flush()

    for row in (source.periods or []):
        db.add(TimetableSchedulePeriod(
            schedule_id=new.id,
            period_num=row.period_num,
            start_time=row.start_time,
            end_time=row.end_time,
            period_type=row.period_type,
            label=row.label,
        ))

    # Classroom snapshot
    for c in (source.schedule_classrooms or []):
        if c.is_active:
            db.add(TimetableScheduleClassroom(
                schedule_id=new.id,
                classroom_id=c.classroom_id,
                name=c.name,
                grade_level=c.grade_level,
                is_extra=c.is_extra,
            ))

    # Lesson blocks → new schedule (blocks stay in the source term's
    # classrooms; cross-term clones keep the same classroom references —
    # term-specific classroom mapping is an explicit later step).
    src_blocks = (
        await db.execute(
            select(TimetableLessonBlock).where(
                TimetableLessonBlock.schedule_id == source.id,
                TimetableLessonBlock.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    for b in src_blocks:
        db.add(TimetableLessonBlock(
            school_id=b.school_id,
            teacher_id=b.teacher_id,
            secondary_teacher_id=b.secondary_teacher_id,
            class_teachers=b.class_teachers,
            classroom_id=b.classroom_id,
            subject_area=b.subject_area,
            periods_per_week=b.periods_per_week,
            is_double_period=b.is_double_period,
            fixed_day=b.fixed_day,
            fixed_period=b.fixed_period,
            fixed_slots=b.fixed_slots,
            activity_group=b.activity_group,
            lab_periods=b.lab_periods,
            is_homeroom=b.is_homeroom,
            grade_group=b.grade_group,
            room_id=b.room_id,
            is_outdoor_pe=b.is_outdoor_pe,
            is_heavy_subject=b.is_heavy_subject,
            schedule_id=new.id,
        ))
    await db.commit()
    return await get_schedule(db, school_id, new.id)


# ── schedule classrooms (term-specific adjustments over central data) ────────
async def add_schedule_classroom(
    db: AsyncSession, s: TimetableSchedule, payload
) -> TimetableScheduleClassroom:
    row = TimetableScheduleClassroom(
        schedule_id=s.id,
        classroom_id=_u(payload.classroom_id),
        name=payload.name,
        grade_level=payload.grade_level,
        is_extra=payload.is_extra,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def remove_schedule_classroom(
    db: AsyncSession, s: TimetableSchedule, row_id
) -> bool:
    row = (
        await db.execute(
            select(TimetableScheduleClassroom).where(
                TimetableScheduleClassroom.schedule_id == s.id,
                TimetableScheduleClassroom.id == _u(row_id),
            )
        )
    ).scalar_one_or_none()
    if not row:
        return False
    row.is_active = False
    await db.commit()
    return True


async def populate_classrooms_from_term(
    db: AsyncSession, s: TimetableSchedule
) -> int:
    """Snapshot all active classrooms of the schedule's term into
    schedule_classrooms (idempotent — skips already-linked ids)."""
    existing = {str(c.classroom_id) for c in s.schedule_classrooms if c.classroom_id}
    classrooms = (
        await db.execute(
            select(Classroom).where(
                Classroom.school_id == s.school_id,
                Classroom.academic_year == s.academic_year,
                Classroom.semester == s.semester,
                Classroom.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    added = 0
    for c in classrooms:
        if str(c.id) in existing:
            continue
        db.add(TimetableScheduleClassroom(
            schedule_id=s.id,
            classroom_id=c.id,
            name=c.name,
            grade_level=c.grade_level,
        ))
        added += 1
    await db.commit()
    return added


async def populate_rooms_central(
    db: AsyncSession, school_id
) -> List[Room]:
    """Central room list — rooms are school-scoped already, so 'import rooms'
    means listing the central facilities for the UI to review."""
    return list((
        await db.execute(
            select(Room).where(
                Room.school_id == _u(school_id),
                Room.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all())


async def clear_schedule_blocks(
    db: AsyncSession, school_id, academic_year: str, semester: str
) -> dict:
    """Soft-delete lesson blocks ของทุก schedule active ของ (school, year, semester)
    — ไม่สร้าง schedule/version ใหม่ (ใช้เคลียร์แล้วอัปโหลดใหม่)."""
    schedules = (
        await db.execute(
            select(TimetableSchedule.id).where(
                TimetableSchedule.school_id == school_id,
                TimetableSchedule.academic_year == academic_year,
                TimetableSchedule.semester == semester,
                TimetableSchedule.is_active.is_(True),
            )
        )
    ).scalars().all()
    removed = 0
    for sid in schedules:
        blocks = (
            await db.execute(
                select(TimetableLessonBlock).where(
                    TimetableLessonBlock.schedule_id == sid,
                    TimetableLessonBlock.is_active.is_(True),
                )
            )
        ).scalars().all()
        for b in blocks:
            b.is_active = False
            removed += 1
    if removed:
        await db.commit()
    return {"removed": removed}
