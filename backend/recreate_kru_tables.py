"""
Script to drop and recreate KRU tables with String types instead of Enum
Run this after updating the models to ensure tables match the new schema
"""
import os
import asyncio
from sqlalchemy import text
from app.config.database import AsyncSessionLocal, engine

async def recreate_kru_tables():
    """Drop and recreate KRU tables (DESTRUCTIVE RESET)"""
    if os.getenv("ALLOW_DESTRUCTIVE_RESET") != "true":
        raise RuntimeError(
            "SAFETY GUARD TRIGGERED: Running recreate_kru_tables will WIPE ALL KRU DATA! "
            "If you truly intend to wipe data, set environment variable ALLOW_DESTRUCTIVE_RESET=true"
        )
    kru_tables = [
        'kru_metadata',
        'curriculum_standards',
        'kru_sro_relationships',
        'student_performances',
        'students',
        'assessment_items',
        'learning_objectives',
        'lesson_plans',
        'academic_contexts',
        'teachers',
        'schools'
    ]
    
    async with engine.begin() as conn:
        # Drop tables in reverse order (to handle foreign keys)
        for table in reversed(kru_tables):
            try:
                await conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                print(f"Dropped table: {table}")
            except Exception as e:
                print(f"Error dropping {table}: {e}")
        
        print("\nTables dropped. Now recreating with new schema...")
    
    # Import models to register them with Base
    from plugins.kru.models import (
        School, Teacher, AcademicContext, LessonPlan, LearningObjective,
        AssessmentItem, Student, StudentPerformance, KRUSRORelationship,
        CurriculumStandard, KRUMetadata,
    )
    from app.database.base import Base
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all, checkfirst=False)
        print("KRU tables recreated successfully!")

if __name__ == "__main__":
    asyncio.run(recreate_kru_tables())
