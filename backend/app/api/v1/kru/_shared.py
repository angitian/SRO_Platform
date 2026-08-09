# -*- coding: utf-8 -*-
"""Shared database utilities and helpers for KRU v1 endpoints."""

import logging
import uuid
from typing import Tuple, Dict, Any, Optional
from fastapi import HTTPException
from sqlalchemy import select, and_, or_, cast, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.extraction_run import ExtractionRun, ExtractionStatus, ProviderType, PluginType
from app.models.document import Document
from plugins.kru.models import School, Teacher, LessonPlan
from app.utils.encryption import decrypt_api_key


logger = logging.getLogger(__name__)

MAX_UPLOAD_SIZE_BYTES = 20 * 1024 * 1024  # 20MB


async def validate_upload_file(file: Any, max_size: int = MAX_UPLOAD_SIZE_BYTES) -> bytes:
    """Validate uploaded file size and return contents."""
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File size ({len(content) / (1024*1024):.1f}MB) exceeds maximum limit of {max_size // (1024*1024)}MB"
        )
    return content

async def _get_or_create_unassigned_school(db: AsyncSession) -> School:
    """Get or create shared UNASSIGNED school entity for initial teacher profiles."""
    school = (
        await db.execute(select(School).where(School.code == "UNASSIGNED"))
    ).scalar_one_or_none()
    if not school:
        school = School(
            name="ยังไม่ระบุโรงเรียน",
            code="UNASSIGNED",
        )
        db.add(school)
        await db.flush()
    return school

async def _get_or_create_school_teacher(
    db: AsyncSession,
    user: User,
    school_id: Optional[str] = None,
) -> tuple:
    """Find or auto-create a School + Teacher record for the current user."""
    user_id = user.id
    user_email = str(user.email)
    user_full_name = str(user.full_name or user.username or "").strip() or "ครู ผู้สอน"

    # Try user_id lookup first (most reliable)
    logger.info("Looking up teacher by user_id=%s", user_id)
    teacher = (
        await db.execute(select(Teacher).where(Teacher.user_id == user_id))
    ).scalar_one_or_none()

    if not teacher:
        logger.info("No teacher found by user_id, trying email=%s", user_email)
        # Fallback to email lookup (stale records from migration/seed)
        teacher = (
            await db.execute(select(Teacher).where(Teacher.email == user_email))
        ).scalar_one_or_none()
        if teacher:
            logger.info("Found teacher by email=%s, linking user_id", user_email)
            teacher.user_id = user_id
            await db.flush()

    if teacher:
        logger.info("Teacher found id=%s, fetching school_id=%s", teacher.id, teacher.school_id)
        school = (
            await db.execute(select(School).where(School.id == teacher.school_id))
        ).scalar_one_or_none()
        if not school:
            school = await _get_or_create_unassigned_school(db)
            teacher.school_id = school.id
            await db.flush()
        logger.info("School resolved id=%s code=%s", school.id, school.code)
        return school, teacher

    # Create unassigned teacher profile from user identity
    logger.info("No teacher found, creating teacher for user=%s", user_id)
    if school_id:
        school = (
            await db.execute(
                select(School).where(School.id == uuid.UUID(school_id))
            )
        ).scalar_one_or_none()
        if not school:
            raise HTTPException(status_code=404, detail="School not found")
    else:
        school = await _get_or_create_unassigned_school(db)

    name_parts = user_full_name.split(" ", 1)
    teacher = Teacher(
        school_id=school.id,
        user_id=user_id,
        first_name=name_parts[0],
        last_name=name_parts[1] if len(name_parts) > 1 else "",
        email=user_email,
        employee_id=None,
        teacher_code=None,
    )
    db.add(teacher)
    await db.flush()
    logger.info("Created Teacher id=%s for user=%s", teacher.id, user_id)

    await db.commit()
    return school, teacher

async def _get_or_create_teacher(db: AsyncSession, user: User) -> Teacher:
    """Thin wrapper that returns only the Teacher record."""
    _, teacher = await _get_or_create_school_teacher(db, user)
    return teacher

async def _resolve_extraction_run_config(
    db: AsyncSession,
    user_id: str,
) -> Tuple[ProviderType, str, Optional[str], Optional[str]]:
    """
    Resolve provider, model, encrypted API key, and base URL for a user.
    Order of precedence: user plugin setting > Gemini env key > Ollama fallback.
    """
    from app.models.user_plugin_setting import UserPluginSetting
    from app.config.settings import settings as app_settings

    # Coerce user_id to uuid.UUID if it's a string (required for SQLite UUID emulation)
    if isinstance(user_id, str):
        user_id = uuid.UUID(user_id)

    logger.info("Resolving extraction config for user_id=%s", user_id)
    setting_res = await db.execute(
        select(UserPluginSetting).where(
            and_(
                UserPluginSetting.user_id == user_id,
                UserPluginSetting.plugin_type == PluginType.KRU,
            )
        )
    )
    setting = setting_res.scalar_one_or_none()
    if setting:
        # If the user saved a setting but has no key, try fallback to env key for convenience
        api_key = setting.api_key_encrypted
        if not api_key and setting.provider == ProviderType.GEMINI:
            # We don't store plain API keys in setting, but we can return None here 
            # and let _build_provider_config handle falling back to settings.gemini_api_key.
            pass
        logger.info("Found UserPluginSetting: provider=%s model=%s has_key=%s", setting.provider, setting.model, bool(api_key))
        return setting.provider, setting.model, api_key, setting.base_url

    logger.info("No UserPluginSetting found, checking env GEMINI_API_KEY")
    if app_settings.gemini_api_key:
        logger.info("Using env Gemini config: model=%s", app_settings.gemini_model or "gemini-2.5-flash-lite")
        return (
            ProviderType.GEMINI,
            app_settings.gemini_model or "gemini-2.5-flash-lite",
            None,
            None,
        )

    logger.warning("No LLM provider config found (no UserPluginSetting, no env GEMINI_API_KEY)")
    return ProviderType.GEMINI, "gemini-2.5-flash-lite", None, None

def _build_provider_config(
    provider_name: str,
    model: str,
    api_key_encrypted: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the config dict passed to get_provider() from stored run settings."""
    from app.config.settings import settings

    api_key = None
    if api_key_encrypted:
        try:
            api_key = decrypt_api_key(api_key_encrypted)
        except Exception as e:
            logger.warning("Failed to decrypt API key from settings: %s", e)

    if not api_key and provider_name != "ollama":
        if provider_name == "gemini":
            api_key = settings.gemini_api_key
        elif provider_name == "openai":
            api_key = settings.openai_api_key
        elif provider_name == "anthropic":
            api_key = settings.anthropic_api_key

    config: Dict[str, Any] = {
        "api_key": api_key,
        "model": model,
    }
    if base_url:
        config["base_url"] = base_url
    return config

def _enum_val(value: Any) -> Any:
    """Return enum value if the object is an enum, otherwise return as-is."""
    if value is None:
        return None
    return value.value if hasattr(value, "value") else value

async def _mark_extraction_failed(
    run_id: str,
    lesson_plan_id: str,
    document_id: str,
    error_message: str,
) -> None:
    """Mark the extraction run, lesson plan, and document as failed (idempotent)."""
    from app.config.database import AsyncSessionLocal
    from datetime import datetime, timezone
    try:
        async with AsyncSessionLocal() as db:
            run_res = await db.execute(
                select(ExtractionRun).where(ExtractionRun.id == uuid.UUID(run_id))
            )
            run = run_res.scalar_one_or_none()
            if run:
                run.status = ExtractionStatus.FAILED
                run.error_message = error_message
                run.completed_at = datetime.now(timezone.utc)

            lp_uuid = uuid.UUID(lesson_plan_id)
            lp_res = await db.execute(
                select(LessonPlan).where(
                    or_(
                        LessonPlan.id == lp_uuid,
                        cast(LessonPlan.id, String).in_([str(lp_uuid), lp_uuid.hex]),
                    )
                )
            )
            lp = lp_res.scalar_one_or_none()
            if lp:
                lp.processing_status = "failed"

            doc_res = await db.execute(
                select(Document).where(Document.id == uuid.UUID(document_id))
            )
            doc = doc_res.scalar_one_or_none()
            if doc:
                doc.processing_status = "failed"

            await db.commit()
    except Exception:
        pass
