"""
Seed demo Mission-Control data into backend/test.db (idempotent) —
ให้ Today Cockpit / Pacing / Calendar มีข้อมูลแสดงจริงสำหรับทดสอบ UX v2.
ไม่ลบข้อมูลเดิม — skip ถ้ามีอยู่แล้ว
"""
import asyncio
import os
import sys
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"  # force SQLite test.db

from sqlalchemy import select  # noqa: E402

import app.models  # noqa: E402,F401  (circular-import guard)
from app.config.database import AsyncSessionLocal  # noqa: E402
from plugins.kru.models import (  # noqa: E402
    AcademicCalendarEvent,
    Classroom,
    CoursePacingTracker,
    DailyScheduleStatus,
    PacingStatus,
    School,
    Teacher,
    TeacherActionTask,
    TimetableEntry,
    TimetableLessonBlock,
)
from plugins.kru.mission_control.pacing import refresh_pacing  # noqa: E402
from plugins.kru.mission_control.rolling_horizon import (  # noqa: E402
    apply_event_overlay,
    materialize_horizon,
)

YEAR = "2569"
TERM = "1"


async def main():
    async with AsyncSessionLocal() as db:
        school = (
            await db.execute(select(School).where(School.code == "SCH-F7F4BBE4"))
        ).scalar_one()
        teacher = (
            await db.execute(
                select(Teacher).where(
                    Teacher.school_id == school.id, Teacher.email == "admin@example.com"
                )
            )
        ).scalar_one()

        # ── 1. Classrooms (skip existing) ────────────────────────────────
        classrooms = []
        for name, grade in [("ม.1/1", 7), ("ม.1/2", 7), ("ม.2/1", 8)]:
            c = (
                await db.execute(
                    select(Classroom).where(
                        Classroom.school_id == school.id,
                        Classroom.name == name,
                        Classroom.academic_year == YEAR,
                        Classroom.semester == TERM,
                    )
                )
            ).scalar_one_or_none()
            if c is None:
                c = Classroom(
                    school_id=school.id,
                    teacher_id=teacher.id,
                    name=name,
                    grade_level=grade,
                    semester=TERM,
                    academic_year=YEAR,
                    class_size=30,
                )
                db.add(c)
                await db.flush()
            classrooms.append(c)

        # ── 2. Demo teachers (unique teacher per (day,period) constraint) ─
        teachers = {}
        for first, last, subj in [
            ("สมชาย", "ใจดี", "mathematics"),
            ("สมหญิง", "รักเรียน", "science"),
            ("ประดิษฐ์", "วิทย์", "language_arts"),
        ]:
            t = (
                await db.execute(
                    select(Teacher).where(
                        Teacher.school_id == school.id,
                        Teacher.email == f"demo_{subj}@sro.app",
                    )
                )
            ).scalar_one_or_none()
            if t is None:
                t = Teacher(
                    school_id=school.id,
                    first_name=first,
                    last_name=last,
                    email=f"demo_{subj}@sro.app",
                    employee_id=f"DEMO-{subj[:3].upper()}",
                    department="กลุ่มสาระฯ",
                    subjects=[subj],
                )
                db.add(t)
                await db.flush()
            teachers[subj] = t

        # ── 3. Lesson blocks + timetable entries (Mon/Wed, คาบ 1-2) ─────
        subjects = [
            ("mathematics", classrooms[0], teachers["mathematics"]),
            ("science", classrooms[1], teachers["science"]),
            ("language_arts", classrooms[2], teachers["language_arts"]),
        ]
        for subject_area, classroom, subject_teacher in subjects:
            block = (
                await db.execute(
                    select(TimetableLessonBlock).where(
                        TimetableLessonBlock.school_id == school.id,
                        TimetableLessonBlock.classroom_id == classroom.id,
                        TimetableLessonBlock.subject_area == subject_area,
                        TimetableLessonBlock.is_active == True,  # noqa: E712
                    )
                )
            ).scalars().first()
            if block is None:
                block = TimetableLessonBlock(
                    school_id=school.id,
                    teacher_id=subject_teacher.id,
                    classroom_id=classroom.id,
                    subject_area=subject_area,
                    periods_per_week=2,
                )
                db.add(block)
                await db.flush()
            for day, period in [(1, 1), (3, 2)]:
                entry = (
                    await db.execute(
                        select(TimetableEntry).where(
                            TimetableEntry.school_id == school.id,
                            TimetableEntry.lesson_block_id == block.id,
                            TimetableEntry.day_of_week == day,
                            TimetableEntry.period_number == period,
                        )
                    )
                ).scalar_one_or_none()
                if entry is None:
                    db.add(
                        TimetableEntry(
                            school_id=school.id,
                            academic_year=YEAR,
                            semester=TERM,
                            day_of_week=day,
                            period_number=period,
                            lesson_block_id=block.id,
                            classroom_id=classroom.id,
                            teacher_id=subject_teacher.id,
                        )
                    )

        # ── 3. Materialize rolling horizon (วันนี้ → +6 วัน) ─────────────
        today = date.today()
        result = await materialize_horizon(db, school.id, today, today + timedelta(days=6))
        print("horizon:", result)

        # ── 4. Tasks 3 กลุ่ม (ค้าง/วันนี้/ล่วงหน้า) ───────────────────────
        async def task(title, category, days_offset, hour=16):
            due = datetime.combine(today + timedelta(days=days_offset), time(hour), tzinfo=timezone.utc)
            exists = (
                await db.execute(
                    select(TeacherActionTask).where(
                        TeacherActionTask.school_id == school.id,
                        TeacherActionTask.teacher_id == teacher.id,
                        TeacherActionTask.title == title,
                        TeacherActionTask.is_active == True,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            if exists is None:
                db.add(
                    TeacherActionTask(
                        school_id=school.id,
                        teacher_id=teacher.id,
                        title=title,
                        task_category=category,
                        due_datetime=due,
                        source_document_title="คำสั่งโรงเรียน (demo)",
                    )
                )

        await task("ส่ง blueprint ข้อสอบกลางภาค (คณิตศาสตร์)", "EXAM_PREP", -2)
        await task("ส่ง ปพ.5 รอบที่ 1", "PP5_SUBMISSION", 0, hour=17)
        await task("ส่งรายงานโครงการ งานเกษตร", "PROJECT_REPORT", 3)
        await task("เข้าเวรช่วงเช้า หน้าประตู 2", "DUTY", 1, hour=7)

        # ── 5. Event กิจกรรมงดคาบ (วันทำงานที่มีคาบจริง — จันทร์ถัดไป) ────
        event_day = today + timedelta(days=(7 - today.isoweekday() + 1) % 7 or 7)
        ev = (
            await db.execute(
                select(AcademicCalendarEvent).where(
                    AcademicCalendarEvent.school_id == school.id,
                    AcademicCalendarEvent.title == "กิจกรรมกีฬาสี (demo)",
                )
            )
        ).scalar_one_or_none()
        if ev is not None:
            # re-run idempotent: ลบ event เดิมที่ไม่มีคาบถูกงดออก แล้วสร้างใหม่
            ev.is_active = False
            await db.flush()
        ev = AcademicCalendarEvent(
            school_id=school.id,
            academic_year=YEAR,
            term=TERM,
            title="กิจกรรมกีฬาสี (demo)",
            event_type="ACTIVITY",
            start_date=datetime.combine(event_day, time.min, tzinfo=timezone.utc),
            end_date=datetime.combine(event_day, time.max, tzinfo=timezone.utc),
            start_period_num=1,
            end_period_num=2,
            affects_teaching=True,
        )
        db.add(ev)
        await db.flush()
        suppressed = await apply_event_overlay(db, school.id, ev)
        print("event suppressed:", suppressed)

        # ── 6. Pacing refresh (risk radar จาก lost periods ที่เกิด) ──────
        await refresh_pacing(db, school.id, YEAR, TERM)
        trackers = (
            await db.execute(
                select(CoursePacingTracker).where(
                    CoursePacingTracker.school_id == school.id,
                    CoursePacingTracker.academic_year == YEAR,
                    CoursePacingTracker.term == TERM,
                )
            )
        ).scalars().all()
        print("pacing trackers:", [(t.subject_id, t.pacing_status) for t in trackers])

        await db.commit()
        print("seed done")


asyncio.run(main())
