import asyncio
from app.config.database import AsyncSessionLocal
from plugins.kru.models import Teacher, School
from app.models.user import User
from sqlalchemy import select, delete

async def delete_teacher_for_admin():
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.username == 'admin'))).scalar_one_or_none()
        if not user:
            print("Admin user not found")
            return

        await db.execute(delete(Teacher).where(Teacher.user_id == user.id))
        await db.execute(delete(School).where(School.code == f"SCH-{str(user.id)[:8].upper()}"))
        await db.commit()
        print("Teacher profile and school deleted successfully")

if __name__ == '__main__':
    asyncio.run(delete_teacher_for_admin())
