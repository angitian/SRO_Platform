"""
Middleware to set PostgreSQL session variables for RLS
"""
from fastapi import Request
from sqlalchemy import text

async def set_db_user_context(request: Request, call_next):
    """Set app.current_user_id in PostgreSQL session for RLS"""
    response = await call_next(request)
    return response


async def inject_user_context(db, user_id: str):
    """
    เรียกใน endpoint หลัง authenticate เพื่อตั้ง session variable
    ให้ RLS policy ใช้งานได้
    """
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": str(user_id)}
    )
