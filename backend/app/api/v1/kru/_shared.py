# -*- coding: utf-8 -*-
"""Shared database utilities and helpers for KRU v1 endpoints."""

import logging
import uuid
from typing import Tuple, Dict, Any, Optional
from fastapi import HTTPException
from sqlalchemy import select, and_, or_, cast, func, String
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.extraction_run import ExtractionRun, ExtractionStatus, ProviderType, PluginType
from app.models.document import Document
from plugins.kru.models import (
    School, Teacher, LessonPlan,
    AcademicContext, AcademicLevel, SubjectArea, Classroom,
)
from app.models.project import Project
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


# ── Classroom ↔ AcademicContext bridge (V2.x) ─────────────────────────────────
# Classrooms are subject-agnostic structural rooms (UUID PK). Lesson plans and
# many downstream tables require an `academic_context_id` (NOT NULL FK). When a
# teacher opens a classroom-backed course card and uploads a lesson plan, we
# auto-provision an AcademicContext + Project so the existing pipeline works
# without a schema migration.

def _unified_grade_to_academic(unified: int) -> Tuple[AcademicLevel, int]:
    """Map a unified classroom grade_level (1-15 picker scale) to
    (AcademicLevel, academic_contexts.grade_level).

    Mirrors `frontend/lib/course-source.ts` `deriveClassroomGradeLabel`:
      1-3   → kindergarten, gl = 1-3
      4-9   → primary,      gl = unified - 3   (ป.2 = 5 → primary/2)
      10-12 → lower_secondary, gl = unified - 6
      13-15 → upper_secondary, gl = unified - 6
    """
    if unified <= 3:
        return AcademicLevel.KINDERGARTEN, max(1, unified)
    if unified <= 9:
        return AcademicLevel.PRIMARY, unified - 3
    if unified <= 12:
        return AcademicLevel.LOWER_SECONDARY, unified - 6
    return AcademicLevel.UPPER_SECONDARY, unified - 6


async def _unambiguous_subject_id(db: AsyncSession, school_id, name) -> Optional[uuid.UUID]:
    """Catalog subject id when ``name`` matches exactly ONE active row.

    Classroom cards are room-centric — we never create catalog rows from a
    room name and never guess between same-named subjects (ไม่เดา). Advisory:
    any failure returns None.
    """
    try:
        from plugins.kru.subjects.models import SchoolSubject
        rows = (
            await db.execute(
                select(SchoolSubject.id).where(
                    SchoolSubject.school_id == school_id,
                    SchoolSubject.is_active == True,  # noqa: E712
                    func.lower(SchoolSubject.name) == (name or "").strip().lower(),
                )
            )
        ).scalars().all()
        return rows[0] if len(rows) == 1 else None
    except Exception:
        return None


async def _find_or_create_academic_context_for_classroom(
    db: AsyncSession,
    user: User,
    classroom: "Classroom",
) -> Tuple["AcademicContext", bool]:
    """Find or auto-create an AcademicContext (+ Project) bound to a Classroom.

    Matches on (owner_id, name, academic_level, grade_level, semester,
    academic_year, is_active). Creates a Project mirroring
    `create_academic_context` in `academic_context.py`.

    Returns (context, created_bool).
    """
    school, _ = await _get_or_create_school_teacher(db, user)
    academic_level, ctx_grade_level = _unified_grade_to_academic(classroom.grade_level or 4)

    existing_rows = (
        await db.execute(
            select(AcademicContext).where(
                and_(
                    AcademicContext.owner_id == user.id,
                    AcademicContext.name == classroom.name,
                    AcademicContext.academic_level == academic_level,
                    AcademicContext.grade_level == ctx_grade_level,
                    AcademicContext.semester == classroom.semester,
                    AcademicContext.academic_year == classroom.academic_year,
                    AcademicContext.is_active == True,
                )
            )
        )
    ).scalars().all()
    if existing_rows:
        # Race condition guard: two concurrent requests can both create the
        # same context (they did on 2026-09-20 for classroom "2/1"). Prefer the
        # fully-initialized row (project_id set); otherwise the first match.
        existing = next((r for r in existing_rows if r.project_id), existing_rows[0])
        if existing.subject_id is None:
            existing.subject_id = await _unambiguous_subject_id(
                db, school.id, classroom.name
            )
        if len(existing_rows) > 1:
            logger.warning(
                "[CLASSROOM→CTX] %d duplicate active contexts for classroom=%s — using ctx=%s (duplicates: %s)",
                len(existing_rows), classroom.id, existing.id,
                ", ".join(str(r.id) for r in existing_rows if r.id != existing.id),
            )
        logger.info(
            "[CLASSROOM→CTX] reused ctx=%s project=%s for classroom=%s",
            existing.id, existing.project_id, classroom.id,
        )
        return existing, False

    ctx = AcademicContext(
        school_id=school.id,
        owner_id=user.id,
        name=classroom.name,
        academic_level=academic_level,
        subject_area=SubjectArea.MATHEMATICS,  # default; classrooms are subject-agnostic
        grade_level=ctx_grade_level,
        semester=classroom.semester,
        academic_year=classroom.academic_year,
        class_size=classroom.class_size,
        curriculum_standards=[],
        language_of_instruction="Thai",
        # Classroom cards are room-centric — link only when the name is an
        # unambiguous catalog subject (never auto-create room-named rows).
        subject_id=await _unambiguous_subject_id(db, school.id, classroom.name),
    )
    db.add(ctx)
    try:
        await db.flush()
    except IntegrityError:
        # Lost a race with a concurrent create of the same context — reuse the
        # winner instead of 500ing (the unique partial index enforces it).
        await db.rollback()
        winner = (
            await db.execute(
                select(AcademicContext).where(
                    and_(
                        AcademicContext.owner_id == user.id,
                        AcademicContext.name == classroom.name,
                        AcademicContext.academic_level == academic_level,
                        AcademicContext.grade_level == ctx_grade_level,
                        AcademicContext.semester == classroom.semester,
                        AcademicContext.academic_year == classroom.academic_year,
                        AcademicContext.is_active == True,
                    )
                )
            )
        ).scalars().first()
        if winner:
            logger.info(
                "[CLASSROOM→CTX] race lost for classroom=%s — reusing ctx=%s",
                classroom.id, winner.id,
            )
            return winner, False
        raise

    project = Project(
        name=f"KRU - {classroom.name}",
        description=f"Project for classroom {classroom.name}",
        owner_id=user.id,
        plugin_type="kru",
    )
    db.add(project)
    await db.flush()
    ctx.project_id = project.id
    await db.commit()
    await db.refresh(ctx)

    logger.info(
        "[CLASSROOM→CTX] created ctx=%s project=%s for classroom=%s",
        ctx.id, ctx.project_id, classroom.id,
    )
    return ctx, True


async def _resolve_classroom_or_context(
    db: AsyncSession,
    user: User,
    academic_context_id: Optional[str],
    classroom_id: Optional[str] = None,
) -> "AcademicContext":
    """Resolve an `academic_context_id` that may actually be a Classroom id,
    or an explicit `classroom_id`, to a real AcademicContext (find-or-create).

    Used by `extract_kru` and `get_lesson_plans` so classroom-backed course
    cards can drive the lesson-plan pipeline without a schema change.
    """
    # 1. Try as a real AcademicContext first.
    if academic_context_id:
        try:
            ctx_uuid = uuid.UUID(academic_context_id)
            ctx = (
                await db.execute(
                    select(AcademicContext).where(AcademicContext.id == ctx_uuid)
                )
            ).scalar_one_or_none()
            if ctx:
                return ctx
        except ValueError:
            pass  # not a UUID — fall through to classroom lookup

        # 2. Try as a Classroom id (teacher-scoped).
        try:
            cls_uuid = uuid.UUID(academic_context_id)
            classroom = (
                await db.execute(
                    select(Classroom).where(
                        and_(
                            Classroom.id == cls_uuid,
                            Classroom.is_active == True,
                        )
                    )
                )
            ).scalar_one_or_none()
            if classroom:
                ctx, _ = await _find_or_create_academic_context_for_classroom(
                    db, user, classroom
                )
                return ctx
        except ValueError:
            pass

    # 3. Explicit classroom_id.
    if classroom_id:
        try:
            cls_uuid = uuid.UUID(classroom_id)
            classroom = (
                await db.execute(
                    select(Classroom).where(
                        and_(
                            Classroom.id == cls_uuid,
                            Classroom.is_active == True,
                        )
                    )
                )
            ).scalar_one_or_none()
            if classroom:
                ctx, _ = await _find_or_create_academic_context_for_classroom(
                    db, user, classroom
                )
                return ctx
        except ValueError:
            pass

    raise HTTPException(
        status_code=404,
        detail="Academic context not found and no matching classroom to bind",
    )
