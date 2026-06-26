"""
Middleware to set PostgreSQL session variables for RLS
"""
from fastapi import Request
from sqlalchemy import text

from app.config.settings import settings

async def set_db_user_context(request: Request, call_next):
    """Set app.current_user_id in PostgreSQL session for RLS"""
    response = await call_next(request)
    return response


async def inject_user_context(db, user_id: str):
    """
    เรียกใน endpoint หลัง authenticate เพื่อตั้ง session variable
    ให้ RLS policy ใช้งานได้ (no-op บน non-PostgreSQL)
    """
    try:
        conn = await db.connection()
        if getattr(conn, "dialect", None) and conn.dialect.name != "postgresql":
            return
        elif "postgresql" not in settings.database_url:
            return
    except Exception:
        if "postgresql" not in settings.database_url:
            return
    await db.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": str(user_id)}
    )
