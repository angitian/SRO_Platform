"""
Seed KRU Mock Data Script

Populates the database with realistic Thai educational mock data for testing KRU plugin.
Supports PostgreSQL and SQLite databases.

Usage:
    python scripts/seed_kru_mock_data.py [--reset]
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime, timezone
from typing import Optional

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.config.database import Base
from app.config.settings import settings

# Import KRU models
from plugins.kru.models import (
    School, Teacher, AcademicContext, LessonPlan,
    LearningObjective, AssessmentItem, Student, StudentPerformance,
    KRUSRORelationship, AcademicLevel, SubjectArea, AssessmentType,
    LearningOutcomeLevel, PerformanceLevel
)

# Import core models
from app.models.user import User
from app.models.project import Project, ProjectStatus, PluginType
from app.models.user_plugin_setting import UserPluginSetting, ProviderType
from app.core.security import hash_password
from app.utils.encryption import encrypt_api_key
from app.services.encryption import EncryptionService

# Import encryption key models for PDPA-compliant student seeding
from plugins.kru.models import TeacherEncryptionKey


# Mock data constants
THAI_SCHOOLS = [
    {
        "name": "โรงเรียนวัดไผ่เขียว",
        "code": "WPK001",
        "address": "แขวงบางยี่เข เขตบางยี่เข กรุงเทพมหานคร",
        "province": "กรุงเทพมหานคร",
        "school_type": "public"
    }
]

THAI_TEACHERS = [
    {
        "first_name": "สมชาย",
        "last_name": "ใจดี",
        "email": "somchai.jaidee@testschool.ac.th",
        "employee_id": "T001",
        "subjects": ["mathematics"]
    },
    {
        "first_name": "สมหญิง",
        "last_name": "รักเรียน",
        "email": "somying.rakrian@testschool.ac.th",
        "employee_id": "T002",
        "subjects": ["science"]
    }
]

ACADEMIC_CONTEXTS = [
    {
        "name": "ชั้นประถมศึกษาปีที่ 1 คณิตศาสตร์",
        "academic_level": "primary",
        "subject_area": "mathematics",
        "grade_level": 1,
        "semester": "1",
        "academic_year": "2024",
        "class_size": 35
    },
    {
        "name": "ชั้นประถมศึกษาปีที่ 5 วิทยาศาสตร์",
        "academic_level": "primary",
        "subject_area": "science",
        "grade_level": 5,
        "semester": "1",
        "academic_year": "2024",
        "class_size": 32
    },
    {
        "name": "ชั้นมัธยมศึกษาปีที่ 2 ภาษาไทย",
        "academic_level": "lower_secondary",
        "subject_area": "language_arts",
        "grade_level": 8,
        "semester": "1",
        "academic_year": "2024",
        "class_size": 40
    }
]

LESSON_PLANS = [
    {
        "title": "การบวกและลบเลข 1-10",
        "description": "สอนการบวกและลขเลขพื้นฐานสำหรับเด็กประถมศึกษาปีที่ 1",
        "subject_area": "mathematics",
        "academic_level": "primary",
        "unit_number": 1,
        "unit_title": "เลขและการนับ",
        "lesson_number": 1,
        "duration_minutes": 50,
        "teaching_materials": ["แผ่นตัวเลข", "กระดาษ", "ดินสอ"],
        "teaching_methods": ["lecture", "practice", "game"],
        "assessment_methods": ["observation", "quiz"],
        "vocabulary_terms": ["บวก", "ลบ", "เท่ากับ", "มากกว่า", "น้อยกว่า"],
        "prerequisite_knowledge": ["รู้จักตัวเลข 1-10"],
        "curriculum_standards": ["มค1.1", "มค1.2"]
    },
    {
        "title": "วัฏจักรของน้ำ",
        "description": "ศึกษาวัฏจักรของน้ำในธรรมชาติและความสำคัญ",
        "subject_area": "science",
        "academic_level": "primary",
        "unit_number": 2,
        "unit_title": "น้ำและชีวิต",
        "lesson_number": 3,
        "duration_minutes": 60,
        "teaching_materials": ["แบบจำลองวัฏจักรน้ำ", "วิดีโอ", "ภาพประกอบ"],
        "teaching_methods": ["demonstration", "discussion", "experiment"],
        "assessment_methods": ["worksheet", "oral_test"],
        "vocabulary_terms": ["ระเหย", "ควบแน่น", "น้ำฝน", "น้ำแข็ง", "ไอน้ำ"],
        "prerequisite_knowledge": ["รู้จักสถานะของน้ำ"],
        "curriculum_standards": ["วท1.1", "วท1.2"]
    },
    {
        "title": "การอ่านเข้าใจเรื่องสั้น",
        "description": "ฝึกอ่านเข้าใจเนื้อหาและสรุปใจความสำคัญของเรื่องสั้น",
        "subject_area": "language_arts",
        "academic_level": "lower_secondary",
        "unit_number": 1,
        "unit_title": "การอ่านเข้าใจ",
        "lesson_number": 2,
        "duration_minutes": 50,
        "teaching_materials": ["เรื่องสั้น", "แผ่นงาน"],
        "teaching_methods": ["guided_reading", "discussion", "group_work"],
        "assessment_methods": ["written_test", "presentation"],
        "vocabulary_terms": ["ตัวละคร", "เนื้อเรื่อง", "โครงเรื่อง", "จบเรื่อง"],
        "prerequisite_knowledge": ["อ่านออกเสียงได้ถูกต้อง"],
        "curriculum_standards": ["ภา1.1", "ภา1.2"]
    }
]

LEARNING_OBJECTIVES = [
    {
        "title": "นักเรียนสามารถบวกเลข 1-10 ได้ถูกต้อง",
        "description": "นักเรียนสามารถบวกเลข 1-10 ได้อย่างถูกต้องโดยใช้วัตถุจริงช่วย",
        "bloom_taxonomy_level": "apply",
        "cognitive_domain": "psychomotor",
        "difficulty_level": 2,
        "estimated_time_minutes": 20
    },
    {
        "title": "นักเรียนสามารถลบเลข 1-10 ได้ถูกต้อง",
        "description": "นักเรียนสามารถลบเลข 1-10 ได้อย่างถูกต้องโดยใช้วัตถุจริงช่วย",
        "bloom_taxonomy_level": "apply",
        "cognitive_domain": "psychomotor",
        "difficulty_level": 2,
        "estimated_time_minutes": 20
    },
    {
        "title": "นักเรียนอธิบายวัฏจักรของน้ำได้",
        "description": "นักเรียนสามารถอธิบายขั้นตอนของวัฏจักรน้ำได้อย่างถูกต้อง",
        "bloom_taxonomy_level": "understand",
        "cognitive_domain": "cognitive",
        "difficulty_level": 3,
        "estimated_time_minutes": 15
    },
    {
        "title": "นักเรียนสรุปเนื้อหาเรื่องสั้นได้",
        "description": "นักเรียนสามารถสรุปใจความสำคัญของเรื่องสั้นได้อย่างถูกต้อง",
        "bloom_taxonomy_level": "analyze",
        "cognitive_domain": "cognitive",
        "difficulty_level": 4,
        "estimated_time_minutes": 25
    }
]

ASSESSMENT_ITEMS = [
    {
        "title": "แบบฝึกหัดบวกเลข",
        "description": "แบบฝึกหัดบวกเลข 1-10 จำนวน 10 ข้อ",
        "assessment_type": "formative",
        "question_type": "short_answer",
        "question_text": "คำนวณค่าต่อไปนี้: 2 + 3 = ?, 5 + 4 = ?, 7 + 2 = ?",
        "max_points": 10.0,
        "difficulty_level": 2,
        "estimated_time_minutes": 15
    },
    {
        "title": "แบบทดสอบวัฏจักรน้ำ",
        "description": "แบบทดสอบเกี่ยวกับวัฏจักรของน้ำ",
        "assessment_type": "summative",
        "question_type": "multiple_choice",
        "question_text": "ขั้นตอนแรกของวัฏจักรน้ำคืออะไร? ก) ระเหย ข) ควบแน่น ค) น้ำฝน ง) ไหลลงสมุทร",
        "options": ["ระเหย", "ควบแน่น", "น้ำฝน", "ไหลลงสมุทร"],
        "correct_answer": "ระเหย",
        "max_points": 5.0,
        "difficulty_level": 3,
        "estimated_time_minutes": 10
    },
    {
        "title": "สรุปเรื่องสั้น",
        "description": "สรุปเรื่องสั้นเรื่อง 'กระต่ายกับเต่า'",
        "assessment_type": "formative",
        "question_type": "essay",
        "question_text": "สรุปเรื่องสั้นเรื่อง 'กระต่ายกับเต่า' ให้ได้ไม่เกิน 100 คำ",
        "max_points": 20.0,
        "difficulty_level": 4,
        "estimated_time_minutes": 30
    }
]

STUDENT_NAMES = [
    "ด.ช. กิตติ สุขสันต์", "ด.ญ. กนกวลี ใจดี", "ด.ช. ธนา รักเรียน",
    "ด.ญ. นภา มีสุข", "ด.ช. ปิติ ฉลาด", "ด.ญ. พิชชา แก้วสุข",
    "ด.ช. มานะ มั่นคง", "ด.ญ. รุจิรา รัตนะ", "ด.ช. วิชัย ชนะ",
    "ด.ญ. สุดา สุขใจ", "ด.ช. อนันต์ อารมณ์", "ด.ญ. อารียา อนันต์",
    "ด.ช. เกียรติ กิตติ", "ด.ญ. จิตรา จริงใจ", "ด.ช. ชัย ชาญ",
    "ด.ญ. ณัฐ นภา", "ด.ช. ทิพย์ ทรัพย์", "ด.ญ. ธัญญา ธรรม",
    "ด.ช. นิติ นิติ", "ด.ญ. บุญ บังเอิญ", "ด.ช. ประยุทธ์ ประเสริฐ",
    "ด.ญ. พร พรรณ", "ด.ช. มนตรี มั่น", "ด.ญ. ยุพา ยิ่ง",
    "ด.ช. รัชชา รุ่ง", "ด.ญ. ลักษณ์ ลาภ", "ด.ช. วิทย์ วิชา",
    "ด.ญ. ศิริ ศรี", "ด.ช. สมศักดิ์ สมหมาย", "ด.ญ. อังคณา อรุณ"
]


async def seed_database(db: AsyncSession, reset: bool = False):
    """Seed the database with KRU mock data"""
    
    if reset:
        print("Clearing existing KRU data...")
        await db.execute(delete(StudentPerformance))
        await db.execute(delete(Student))
        await db.execute(delete(TeacherEncryptionKey))
        await db.execute(delete(KRUSRORelationship))
        await db.execute(delete(AssessmentItem))
        await db.execute(delete(LearningObjective))
        await db.execute(delete(LessonPlan))
        await db.execute(delete(AcademicContext))
        await db.execute(delete(Teacher))
        await db.execute(delete(School))
        await db.execute(delete(Project).where(Project.name == "KRU Test Project"))
        await db.execute(delete(User).where(User.username.in_(["kru_test_user", "admin"])))
        await db.commit()
        print("Cleared existing data.")

    print("Seeding KRU mock data...")

    # 10. Create test user first so we can link it
    print("Creating test user...")
    user = User(
        email="kru_test@example.com",
        username="kru_test_user",
        password_hash=hash_password("Test123!"),
        full_name="KRU Test User",
        is_active=True,
        is_superuser=False
    )
    db.add(user)
    
    print("Creating admin user...")
    admin_user = User(
        email="admin@example.com",
        username="admin",
        password_hash=hash_password("admin"),
        full_name="System Admin",
        is_active=True,
        is_superuser=True,
        role="admin"
    )
    db.add(admin_user)
    await db.flush()

    # 1. Create schools
    print("Creating schools...")
    schools = []
    for school_data in THAI_SCHOOLS:
        school = School(**school_data)
        db.add(school)
        schools.append(school)
    await db.flush()
    print(f"Created {len(schools)} schools")

    # 2. Create teachers
    print("Creating teachers...")
    teachers = []
    for i, teacher_data in enumerate(THAI_TEACHERS):
        teacher = Teacher(
            school_id=schools[0].id,
            user_id=user.id if i == 0 else None,
            **teacher_data
        )
        db.add(teacher)
        teachers.append(teacher)
    await db.flush()
    print(f"Created {len(teachers)} teachers")

    # 3. Create academic contexts
    print("Creating academic contexts...")
    contexts = []
    for ctx_data in ACADEMIC_CONTEXTS:
        ctx = AcademicContext(
            school_id=schools[0].id,
            **ctx_data
        )
        db.add(ctx)
        contexts.append(ctx)
    await db.flush()
    print(f"Created {len(contexts)} academic contexts")

    # 4. Create lesson plans
    print("Creating lesson plans...")
    lesson_plans = []
    for i, lp_data in enumerate(LESSON_PLANS):
        lp = LessonPlan(
            school_id=schools[0].id,
            teacher_id=teachers[i % len(teachers)].id,
            academic_context_id=contexts[i % len(contexts)].id,
            processing_status="completed",
            sro_extracted_at=datetime.now(timezone.utc),
            extraction_confidence=0.85,
            **lp_data
        )
        db.add(lp)
        lesson_plans.append(lp)
    await db.flush()
    print(f"Created {len(lesson_plans)} lesson plans")

    # 5. Create learning objectives
    print("Creating learning objectives...")
    objectives = []
    for i, obj_data in enumerate(LEARNING_OBJECTIVES):
        obj = LearningObjective(
            lesson_plan_id=lesson_plans[i % len(lesson_plans)].id,
            academic_context_id=contexts[i % len(contexts)].id,
            extraction_confidence=0.80,
            position_in_lesson=i + 1,
            **obj_data
        )
        db.add(obj)
        objectives.append(obj)
    await db.flush()
    print(f"Created {len(objectives)} learning objectives")

    # 6. Create assessment items
    print("Creating assessment items...")
    assessments = []
    for i, ass_data in enumerate(ASSESSMENT_ITEMS):
        ass = AssessmentItem(
            lesson_plan_id=lesson_plans[i % len(lesson_plans)].id,
            teacher_id=teachers[i % len(teachers)].id,
            learning_objective_id=objectives[i % len(objectives)].id if objectives else None,
            extraction_confidence=0.75,
            position_in_lesson=i + 1,
            **ass_data
        )
        db.add(ass)
        assessments.append(ass)
    await db.flush()
    print(f"Created {len(assessments)} assessment items")

    # 7. Create students (PDPA-compliant: encrypted, no plaintext PII)
    print("Creating teacher encryption keys for PDPA-compliant student seeding...")
    enc_service = EncryptionService()
    teacher_keys: dict[str, bytes] = {}  # teacher_id str -> raw key bytes
    for teacher in teachers:
        raw_key = enc_service.generate_key()
        key_hash = enc_service.hash_key(raw_key)
        tek = TeacherEncryptionKey(
            teacher_id=teacher.id,
            key_hash=key_hash,
            key_version=1,
            is_active=True,
            created_by=user.id,
        )
        db.add(tek)
        teacher_keys[str(teacher.id)] = raw_key
    await db.flush()
    print(f"Created {len(teacher_keys)} teacher encryption keys")

    print("Creating students (PDPA-compliant: encrypted names, no plaintext)...")
    students = []
    for i, name in enumerate(STUDENT_NAMES):
        teacher = teachers[i % len(teachers)]
        raw_key = teacher_keys[str(teacher.id)]
        raw_student_id = f"STD{2024:04d}{i+1:03d}"

        # Generate deterministic anonymized_id from the raw student id
        anonymized_id = enc_service.generate_anonymized_id(raw_student_id, raw_key)

        # Encrypt name and student_id with AES-256-GCM (versioned format)
        aad = EncryptionService.build_aad(1, anonymized_id)
        encrypted_name = enc_service.encrypt_versioned(name, raw_key, aad)
        encrypted_student_id = enc_service.encrypt_versioned(raw_student_id, raw_key, aad)

        student = Student(
            school_id=schools[0].id,
            teacher_id=teacher.id,
            # PDPA: plaintext columns MUST be NULL
            first_name=None,
            last_name=None,
            student_id=None,
            # Encrypted / anonymized fields
            anonymized_id=anonymized_id,
            encrypted_name=encrypted_name,
            encrypted_student_id=encrypted_student_id,
            encryption_key_version=1,
            grade_level=contexts[i % len(contexts)].grade_level,
            is_active=True,
        )
        db.add(student)
        students.append(student)
    await db.flush()
    print(f"Created {len(students)} students (all encrypted, zero plaintext PII)")

    # 8. Create student performances
    print("Creating student performances...")
    performances = []
    for i, student in enumerate(students[:20]):  # First 20 students
        for j, assessment in enumerate(assessments):
            score = (j + 1) * 2.0 + (i % 3)  # Varied scores
            perf = StudentPerformance(
                student_id=student.id,
                lesson_plan_id=lesson_plans[j % len(lesson_plans)].id,
                assessment_item_id=assessment.id,
                score=score,
                max_score=assessment.max_points,
                percentage=(score / assessment.max_points) * 100 if assessment.max_points > 0 else 0,
                performance_level=PerformanceLevel.GOOD if score >= assessment.max_points * 0.7 else PerformanceLevel.SATISFACTORY,
                assessment_date=datetime.now(timezone.utc),
                strengths=["การมีส่วนร่วม", "ความขยัน"],
                weaknesses=["ความละเอียด"] if i % 3 == 0 else None,
                feedback="ดีมาก ควรพัฒนาต่อไป",
                composite_token=f"STD-{student.anonymized_id}-G{student.grade_level}-C1-Y2024-MATH",
                grade_level=student.grade_level,
                classroom_token="C1",
                academic_year="2024",
                subject_code="MATH"
            )
            db.add(perf)
            performances.append(perf)
    await db.flush()
    print(f"Created {len(performances)} student performances")

    # 9. Create SRO relationships
    print("Creating SRO relationships...")
    relationships = []
    relationship_types = ["teaches", "assesses", "requires", "builds_on", "supports"]
    for i, lp in enumerate(lesson_plans):
        for j, obj in enumerate(objectives[:2]):  # Link to first 2 objectives
            rel = KRUSRORelationship(
                source_entity_type="lesson_plan",
                source_entity_id=lp.id,
                target_entity_type="learning_objective",
                target_entity_id=obj.id,
                relationship_type=relationship_types[i % len(relationship_types)],
                relationship_strength=0.8,
                confidence_score=0.75,
                academic_context_id=lp.academic_context_id,
                subject_area=lp.subject_area,
                academic_level=lp.academic_level,
                extraction_method="llm",
                source_evidence=f"Extracted from lesson plan: {lp.title}"
            )
            db.add(rel)
            relationships.append(rel)
    await db.flush()
    print(f"Created {len(relationships)} SRO relationships")

    # 10. Create project
    print("Creating project...")
    project = Project(
        name="KRU Test Project",
        description="Test project for KRU plugin",
        plugin_type=PluginType.KRU,
        status=ProjectStatus.ACTIVE,
        owner_id=user.id,
        settings={}
    )
    db.add(project)
    await db.flush()

    # 11. Create user plugin setting for Gemini
    print("Creating user plugin setting for Gemini...")
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if gemini_api_key:
        setting = UserPluginSetting(
            user_id=user.id,
            plugin_type=PluginType.KRU,
            is_enabled=True,
            is_default=True,
            provider=ProviderType.GEMINI,
            model="gemini-2.5-flash-lite",
            api_key_encrypted=encrypt_api_key(gemini_api_key)
        )
        db.add(setting)
        print("Created user plugin setting with Gemini API key")
    else:
        print("Warning: GEMINI_API_KEY not set, skipping user plugin setting")

    await db.commit()
    print("\n[SUCCESS] Seeding completed successfully!")
    print(f"Summary:")
    print(f"  - Schools: {len(schools)}")
    print(f"  - Teachers: {len(teachers)}")
    print(f"  - Academic Contexts: {len(contexts)}")
    print(f"  - Lesson Plans: {len(lesson_plans)}")
    print(f"  - Learning Objectives: {len(objectives)}")
    print(f"  - Assessment Items: {len(assessments)}")
    print(f"  - Students: {len(students)}")
    print(f"  - Student Performances: {len(performances)}")
    print(f"  - SRO Relationships: {len(relationships)}")
    print(f"  - Test User: kru_test@example.com / Test123!")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Seed KRU mock data")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding")
    args = parser.parse_args()

    # Create database engine
    engine = create_async_engine(
        settings.database_url,
        echo=False,
        future=True
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, checkfirst=True)

    # Create session
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    # Seed data
    async with AsyncSessionLocal() as db:
        await seed_database(db, reset=args.reset)

    # Close engine
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
