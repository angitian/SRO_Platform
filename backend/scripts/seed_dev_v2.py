"""
Dev seed for sro_app_v2_dev (run locally — NOT for production).

Creates: admin user · demo school · school_admin + teachers + classrooms
so the new features (timetable / mission control / govdoc) are immediately
trialable. Idempotent (skips existing email/username/code).
"""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://sro_user:ZGX0zwycSviOKZNj0QIkvSEE2ZGy_YSW@localhost:15432/sro_app_v2_dev",
)

from app.config.database import AsyncSessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.user import User  # noqa: E402
from plugins.kru.models import Classroom, School, Teacher  # noqa: E402

ADMIN_PASSWORD = os.environ.get("POSTGRES_ADMIN_PASSWORD") or "Admin@2569!"
SCHOOL_ADMIN_PASSWORD = ADMIN_PASSWORD


async def get_or_create_user(db, email, username, password, full_name, role, is_superuser=False):
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing:
        return existing
    user = User(
        email=email,
        username=username,
        password_hash=hash_password(password),
        full_name=full_name,
        role=role,
        is_superuser=is_superuser,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    return user


async def main():
    async with AsyncSessionLocal() as db:
        # 1. Admin (superuser, no school bound)
        admin = await get_or_create_user(
            db, "admin@sro.app", "admin", ADMIN_PASSWORD,
            "ผู้ดูแลระบบ", "admin", is_superuser=True,
        )

        # 2. Demo school
        school = (await db.execute(select(School).where(School.code == "DEMO001"))).scalar_one_or_none()
        if school is None:
            school = School(
                name="โรงเรียนสาธิตพัฒนา (ทดสอบ)",
                code="DEMO001",
                address="1 ถ.พัฒนาการ กรุงเทพฯ",
                province="กรุงเทพมหานคร",
                school_mode_enabled=True,
            )
            db.add(school)
            await db.flush()

        # 3. School admin + teacher profile (needed by timetable APIs)
        sa_user = await get_or_create_user(
            db, "sa@demo.school", "schooladmin", SCHOOL_ADMIN_PASSWORD,
            "หัวหน้าฝ่ายวิชาการ", "school_admin",
        )
        sa_teacher = (await db.execute(select(Teacher).where(Teacher.email == "sa@demo.school"))).scalar_one_or_none()
        if sa_teacher is None:
            sa_teacher = Teacher(
                school_id=school.id, user_id=sa_user.id,
                first_name="วิชาการ", last_name="หัวหน้า",
                email="sa@demo.school", employee_id="DEMO-SA",
                department="วิชาการ", program_type="mep",
            )
            db.add(sa_teacher)
            await db.flush()

        # 4. Subject teachers + classrooms (for timetable demo)
        teachers = []
        for i, (first, last, subj) in enumerate([
            ("สมชาย", "ใจดี", "mathematics"),
            ("สมหญิง", "รักเรียน", "english"),
            ("ประดิษฐ์", "วิทย์", "science"),
        ]):
            t = (await db.execute(select(Teacher).where(Teacher.email == f"t{i + 1}@demo.school"))).scalar_one_or_none()
            if t is None:
                t = Teacher(
                    school_id=school.id,
                    first_name=first, last_name=last,
                    email=f"t{i + 1}@demo.school", employee_id=f"DEMO-T{i + 1}",
                    department="กลุ่มสาระฯ", subjects=[subj],
                )
                db.add(t)
                await db.flush()
            teachers.append(t)

        classrooms = []
        for name, grade in [("ม.1/1", 7), ("ม.1/2", 7), ("ม.2/1", 8)]:
            c = (await db.execute(
                select(Classroom).where(
                    Classroom.school_id == school.id,
                    Classroom.name == name,
                    Classroom.academic_year == "2569",
                    Classroom.semester == "1",
                )
            )).scalar_one_or_none()
            if c is None:
                c = Classroom(
                    school_id=school.id, teacher_id=teachers[0].id,
                    name=name, grade_level=grade,
                    semester="1", academic_year="2569", class_size=30,
                )
                db.add(c)
                await db.flush()
            classrooms.append(c)

        await db.commit()
        print(f"Seeded: admin={admin.email} · school={school.name} · "
              f"teachers={len(teachers)} · classrooms={len(classrooms)}")


asyncio.run(main())
