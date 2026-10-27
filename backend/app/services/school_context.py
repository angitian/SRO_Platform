"""
Shared school-scope resolver (ADR-0020 follow-up / ADR-0021).

Both the staff module (``_require_school_context``) and the feature
permission dependency (``require_feature``) must resolve the SAME school_id
for a user — otherwise per-school feature overrides silently miss manager
accounts that have no Teacher record (their scope comes from the fallback).

Resolution:
  1. Teacher profile → real school (code != UNASSIGNED) → use it
  2. Manager roles (school_admin / academic_head) without a real
     school → the unique School with ``school_mode_enabled=True``
     (0 / several → clear error, never guess — ADR-0002)
  3. Non-managers keep their teacher profile scope even if UNASSIGNED.
  4. ``admin`` (superuser) is platform-level: it never requires a Teacher
     profile. It may pass ``explicit_school_id`` to manage a specific
     school (validated), falls back to its bound teacher school, and to
     the unique enabled school. Multiple enabled schools + no selection →
     a clear "please select a school" error (NEVER a profile-binding
     requirement).
"""
from __future__ import annotations

import contextvars
import uuid
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401 — circular-import guard
from plugins.kru.models import School, Teacher

# Per-request explicit school selection (`?school_id=`). Captured once by the
# auth dependency (``get_current_user`` — every authenticated endpoint goes
# through it) so school-scoped endpoints that resolve context inside their
# body — e.g. the timetable ``_resolve_school_id(db, user)`` helpers — see it
# without needing a signature change. Honored ONLY for ``admin``.
_REQUEST_SCHOOL_ID: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "kru_request_school_id", default=None
)


def set_request_school_id(value: Optional[str]) -> None:
    """Store the raw `?school_id=` query value for the current request."""
    _REQUEST_SCHOOL_ID.set(value)


def get_request_school_id() -> Optional[str]:
    """The raw `?school_id=` query value for the current request (or None)."""
    return _REQUEST_SCHOOL_ID.get()

# School-scoped manager roles only — ``admin`` is platform-level and is
# handled by its own branch (explicit school selection, never a forced
# Teacher-profile binding).
_MANAGER_ROLES = ("school_admin", "academic_head")


async def resolve_school_scope(
    db: AsyncSession,
    user_id,
    role: str,
    explicit_school_id: Optional[uuid.UUID] = None,
) -> Tuple[Optional[uuid.UUID], Optional[str]]:
    """Resolve the school scope for a user. Returns (school_id, error_message).

    ``explicit_school_id`` is honored ONLY for ``admin`` — it is ignored for
    every other role (privilege-escalation guard; a school-scoped account can
    never point itself at a different school).
    """
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user_id))
    ).scalar_one_or_none()

    if role == "admin":
        # 1. explicit selection — the superuser may manage any school.
        if explicit_school_id is not None:
            school = (
                await db.execute(
                    select(School).where(
                        School.id == explicit_school_id,
                        School.is_active == True,  # noqa: E712
                    )
                )
            ).scalar_one_or_none()
            if school:
                return school.id, None
            return None, "ไม่พบโรงเรียนที่เลือก — ตรวจสอบ school_id"
        # 2. a bound Teacher profile (e.g. the superuser is also a teacher).
        if teacher:
            school = (
                await db.execute(select(School).where(School.id == teacher.school_id))
            ).scalar_one_or_none()
            if school and school.code != "UNASSIGNED":
                return teacher.school_id, None
        # 3. unique enabled school → keep the single-school UX (no prompt).
        schools = (
            await db.execute(
                select(School).where(
                    School.school_mode_enabled == True,  # noqa: E712
                    School.is_active == True,  # noqa: E712
                )
            )
        ).scalars().all()
        if len(schools) == 1:
            return schools[0].id, None
        if len(schools) == 0:
            return None, "ยังไม่มีโรงเรียนที่เปิดโหมดโรงเรียน — เปิดโหมดโรงเรียนก่อนใช้งาน"
        return None, (
            "กรุณาเลือกโรงเรียนที่ต้องการจัดการ (school_id) — "
            "super admin จัดการได้ทุกโรงเรียนโดยไม่ต้องผูก Teacher profile"
        )

    if teacher:
        school = (
            await db.execute(select(School).where(School.id == teacher.school_id))
        ).scalar_one_or_none()
        if school and school.code != "UNASSIGNED":
            return teacher.school_id, None
        if role not in _MANAGER_ROLES:
            return teacher.school_id, None

    if role in _MANAGER_ROLES:
        schools = (
            await db.execute(
                select(School).where(
                    School.school_mode_enabled == True,  # noqa: E712
                    School.is_active == True,  # noqa: E712
                )
            )
        ).scalars().all()
        if len(schools) == 1:
            return schools[0].id, None
        if len(schools) == 0:
            return None, "ไม่พบโรงเรียนที่เปิดโหมดโรงเรียน — ติดต่อผู้ดูแลระบบเพื่อเปิดสิทธิ์"
        return None, (
            "พบหลายโรงเรียนที่เปิดโหมดโรงเรียน — ไม่สามารถเลือกอัตโนมัติได้ "
            "โปรดผูก Teacher profile ของบัญชีนี้กับโรงเรียนที่ต้องการ"
        )

    return None, "บัญชีนี้ไม่มี Teacher profile ผูกกับโรงเรียน — ติดต่อผู้ดูแลโรงเรียน"
