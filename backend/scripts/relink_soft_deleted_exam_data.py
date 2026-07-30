import asyncio
import sys
import uuid
from sqlalchemy import select, update
from app.config.database import AsyncSessionLocal
from plugins.kru.models import LessonPlan, LearningObjective, AssessmentItem, AcademicContext
from app.models.document import Document

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    db = AsyncSessionLocal()
    
    deleted_ctx_id = uuid.UUID('55b5cac2-2012-4d57-b305-24f58274ea94')
    active_ctx_id = uuid.UUID('1549c098-1df6-4cad-941e-06cd6eb409cc')
    
    # Get project IDs
    res = await db.execute(select(AcademicContext).where(AcademicContext.id == deleted_ctx_id))
    del_ctx = res.scalar()
    res = await db.execute(select(AcademicContext).where(AcademicContext.id == active_ctx_id))
    act_ctx = res.scalar()
    
    if not del_ctx or not act_ctx:
        print("Could not find both contexts!")
        await db.close()
        return

    del_project_id = del_ctx.project_id
    act_project_id = act_ctx.project_id
    print(f"Deleted Context ProjectID: {del_project_id}")
    print(f"Active Context ProjectID: {act_project_id}")

    # 1. Update LessonPlan academic_context_id
    lp_count = await db.execute(
        update(LessonPlan)
        .where(LessonPlan.academic_context_id == deleted_ctx_id)
        .values(academic_context_id=active_ctx_id)
    )
    print(f"Updated LessonPlans count: {lp_count.rowcount}")

    # 2. Update LearningObjective academic_context_id
    lo_count = await db.execute(
        update(LearningObjective)
        .where(LearningObjective.academic_context_id == deleted_ctx_id)
        .values(academic_context_id=active_ctx_id)
    )
    print(f"Updated LearningObjectives count: {lo_count.rowcount}")

    # 3. Update Document project_id (if projects are different)
    if del_project_id and act_project_id and del_project_id != act_project_id:
        doc_count = await db.execute(
            update(Document)
            .where(Document.project_id == del_project_id)
            .values(project_id=act_project_id)
        )
        print(f"Updated Documents project_id count: {doc_count.rowcount}")

    await db.commit()
    print("Database commit successful.")
    await db.close()

if __name__ == "__main__":
    asyncio.run(main())
