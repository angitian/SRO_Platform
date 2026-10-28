# -*- coding: utf-8 -*-
"""
Staff Directory & Term Assignment API (ทะเบียนบุคลากรและภาระงานสอน — ADR-0020).

Endpoints (prefix `/kru`):
  GET  /staff/teachers                roster (school scope)
  GET  /staff/assignments             term workload view (NORMAL/OVERLOAD/UNDERLOAD)
  POST /staff/assignments/batch-save  grid/Excel ingestion (atomic upsert)
  POST /staff/assignments/clone-term  1-click duplicate assignments to a new term
  POST /staff/assignments/single      individual teacher CRUD upsert

RBAC (AGENTS 5): `school_admin` / `academic_head` / `admin` only. The App
Directory gates the surface UI (ADR-0019) but the backend is the real
enforcement. No trailing-slash paths (AGENTS 7).
"""
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_database_session
from app.api.dependencies.rbac import (
    _inject_user_context,
    require_feature,
    require_school_scope,
    require_write_access,
)
from app.models.user import User
from plugins.kru.models import Teacher

from plugins.kru.staff import service as staff_service
from plugins.kru.staff import views as staff_views
from plugins.kru.staff.schemas import (
    ActivityListResponse,
    ActivitySaveRequest,
    AssignmentSaveRequest,
    AssignmentSaveResponse,
    BatchSaveRequest,
    BatchSaveResponse,
    BulkDutyRequest,
    BulkDutyResponse,
    CloneTermRequest,
    CloneTermResponse,
    DutyListResponse,
    DutySaveRequest,
    MergeTeachersRequest,
    MergeTeachersResponse,
    ProfileSaveRequest,
    ProfileSaveResponse,
    RoomListResponse,
    RoomSaveRequest,
    SingleSaveRequest,
    SingleSaveResponse,
    StaffAssignmentListResponse,
    StaffTermsResponse,
    TeacherRosterListResponse,
)

router = APIRouter()
logger = logging.getLogger(__name__)

# RBAC: gated by the Feature Permission Registry (ADR-0021) — feature key
# "staff-directory". Built-in default = school_admin / academic_head / admin;
# admin can override globally or per school via /permissions/*.
# `teacher` / `mep_head` / `director` / `viewer` cannot read or write.
_FEATURE_KEY = "staff-directory"


async def _require_school_context(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session),
    school_id: Optional[str] = Query(None),
) -> uuid.UUID:
    """Resolve the user's school_id + inject RLS ctx.

    Delegates to the shared ``require_school_scope`` dependency (Teacher
    profile → unique-school fallback for manager roles). ``admin`` may pass
    an explicit ``?school_id=`` to manage a specific school — it is never
    forced to bind a Teacher profile.
    """
    return await require_school_scope(
        current_user=current_user, db=db, school_id=school_id
    )


# ── roster ───────────────────────────────────────────────────────────────────
@router.get("/staff/teachers", response_model=TeacherRosterListResponse)
async def list_staff_teachers(
    q: str = Query(None, description="ค้นหารหัสครู/ชื่อ/นามสกุล"),
    academic_year: Optional[str] = Query(None, description='ปีการศึกษา เช่น "2569" (ใช้คู่กับ term เพื่อดูห้องประจำชั้น)'),
    term: Optional[str] = Query(None, description="เทอม: 1 หรือ 2"),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_views.list_teachers(db, school_id, q, academic_year, term)


# ── term workload view ───────────────────────────────────────────────────────
@router.get("/staff/assignments", response_model=StaffAssignmentListResponse)
async def list_staff_assignments(
    academic_year: str = Query(..., description='ปีการศึกษา เช่น "2569"'),
    term: str = Query(..., description="เทอม: 1 หรือ 2"),
    revision_no: Optional[int] = Query(None, description="ดูเวอร์ชันเฉพาะ (ไม่ระบุ = ล่าสุด)"),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_views.list_assignments(db, school_id, academic_year, term, revision_no)


# ── term history (distinct snapshots) ────────────────────────────────────────
@router.get("/staff/assignments/terms", response_model=StaffTermsResponse)
async def list_staff_terms(
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_views.list_terms(db, school_id)


# ── grid ingestion (Excel upload / clipboard paste share one shape) ──────────
@router.post("/staff/assignments/batch-save", response_model=BatchSaveResponse)
async def batch_save_assignments(
    payload: BatchSaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    return await staff_service.save_batch(
        db, school_id, payload,
        created_by=current_user.id,
        created_by_name=(current_user.full_name or current_user.username),
    )


# ── clone term ───────────────────────────────────────────────────────────────
@router.post("/staff/assignments/clone-term", response_model=CloneTermResponse)
async def clone_term_assignments(
    payload: CloneTermRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    try:
        return await staff_service.clone_term(
            db, school_id, payload,
            created_by=current_user.id,
            created_by_name=(current_user.full_name or current_user.username),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ── single teacher CRUD (TeacherFormModal) ───────────────────────────────────
@router.post("/staff/assignments/single", response_model=SingleSaveResponse)
async def save_single_assignment(
    payload: SingleSaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    try:
        return await staff_service.save_single(
            db, school_id, payload,
            created_by=current_user.id,
            created_by_name=(current_user.full_name or current_user.username),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ── two-tier entry flow (TeacherProfileModal + TeacherAssignmentDrawer) ──────
@router.post("/staff/teachers/profile", response_model=ProfileSaveResponse)
async def save_teacher_profile(
    payload: ProfileSaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """Step 1 — upsert master profile (title/position/roles/status) + homeroom
    duties for the term. Profile fields write to ``teachers`` directly; a new
    snapshot revision is created only when homeroom state can change."""
    try:
        return await staff_service.save_profile(
            db, school_id, payload,
            created_by=current_user.id,
            created_by_name=(current_user.full_name or current_user.username),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/staff/teachers/{teacher_id}/assignments", response_model=AssignmentSaveResponse)
async def save_teacher_subject_assignments(
    teacher_id: str,
    payload: AssignmentSaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """Step 2 — replace the teacher's subject load for (year, term). Each row
    may carry multiple classrooms — expanded to flat records server-side."""
    try:
        return await staff_service.save_teacher_assignments(
            db, school_id, teacher_id, payload,
            created_by=current_user.id,
            created_by_name=(current_user.full_name or current_user.username),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ── merge duplicate teachers (ADR-0020 v3) ───────────────────────────────────
@router.post("/staff/teachers/merge", response_model=MergeTeachersResponse)
async def merge_staff_teachers(
    payload: MergeTeachersRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    try:
        return await staff_service.merge_teachers(
            db, school_id, payload.target_teacher_id, payload.source_teacher_ids,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ── deactivate teacher (soft-delete — ประวัติยังอยู่, หายจากภาระงาน view) ────
def _u(value: str):
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        return None


@router.post("/staff/teachers/{teacher_id}/deactivate")
async def deactivate_staff_teacher(
    teacher_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    teacher = (
        await db.execute(
            select(Teacher).where(
                Teacher.id == _u(teacher_id),
                Teacher.school_id == school_id,
                Teacher.is_active == True,  # noqa: E712
            )
        )
    ).scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "ไม่พบครูในโรงเรียนนี้")
    teacher.is_active = False
    await db.commit()
    return {"deactivated": str(teacher.id)}


# ── permanent delete (ลบถาวร — ADR-0020 v4) ─────────────────────────────────
@router.delete("/staff/teachers/{teacher_id}")
async def delete_staff_teacher(
    teacher_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบถาวร: ลบครู + ภาระงานทั้งหมด (ORM cascade) — ต่างจากปิดใช้งาน (soft)."""
    try:
        return await staff_service.delete_teacher(db, school_id, teacher_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── ตารางครูเวร (teacher duties — contract v6) ───────────────────────────────
@router.get("/staff/duties", response_model=DutyListResponse)
async def list_staff_duties(
    academic_year: str = Query(..., description='ปีการศึกษา เช่น "2569"'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_service.list_duties(db, school_id, academic_year, term)


@router.post("/staff/duties")
async def save_staff_duty(
    payload: DutySaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """สร้าง/อัปเดตเวร 1 รายการ — ครู resolve ด้วย code→name, จุดเวร auto-create."""
    try:
        return await staff_service.save_duty(
            db, school_id, payload.academic_year, payload.term, payload.duty,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/staff/duties/bulk", response_model=BulkDutyResponse)
async def bulk_create_staff_duties(
    payload: BulkDutyRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """วาง/นำเข้าเวรหลายแถว — per-row soft-fail เหมือน batch-save."""
    return await staff_service.bulk_create_duties(db, school_id, payload)


@router.delete("/staff/duties/{duty_id}")
async def delete_staff_duty(
    duty_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """Soft-delete (PDPA) — เก็บแถวไว้เพื่อ audit."""
    try:
        return await staff_service.delete_duty(db, school_id, duty_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── ทะเบียนห้องเรียน (rooms registry → classrooms shared table) ────────────────
@router.get("/staff/rooms", response_model=RoomListResponse)
async def list_staff_rooms(
    academic_year: str = Query(..., description='ปีการศึกษา เช่น "2569"'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_service.list_rooms(db, school_id, academic_year, term)


@router.post("/staff/rooms")
async def save_staff_room(
    payload: RoomSaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """สร้าง/แก้ห้อง — เขียน classrooms ตรง ๆ (ตารางสอน/นักเรียนอ่านตารางเดียวกัน)."""
    try:
        return await staff_service.save_room(
            db, school_id, payload.academic_year, payload.term, payload.room,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/staff/rooms/{room_id}")
async def delete_staff_room(
    room_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """Soft-delete — classroom ถูกอ้างโดย timetable/students อยู่แล้ว."""
    try:
        return await staff_service.delete_room(db, school_id, room_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── กิจกรรมพิเศษ & คาบล็อก (school_activities — GradeGroup convention) ─────────
@router.get("/staff/activities", response_model=ActivityListResponse)
async def list_staff_activities(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
):
    return await staff_service.list_activities(db, school_id, academic_year, term)


@router.post("/staff/activities")
async def save_staff_activity(
    payload: ActivitySaveRequest,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    try:
        return await staff_service.save_activity(
            db, school_id, payload.academic_year, payload.term, payload.activity,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/staff/activities/dedupe")
async def dedupe_staff_activities(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ล้างแถวซ้ำที่เกิดจากการอัปโหลดซ้ำ — soft-delete เท่านั้น."""
    return await staff_service.dedupe_activities(db, school_id, academic_year, term)


# ── เคลียร์ข้อมูลทั้งเทอม (soft-delete, ใช้อัปโหลดใหม่) ────────────────────────
@router.post("/staff/activities/clear")
async def clear_staff_activities(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบกิจกรรมพิเศษ/คาบล็อกทั้งหมดของปี/เทอมนี้ (soft-delete) — เพื่ออัปโหลดใหม่."""
    return await staff_service.clear_activities(db, school_id, academic_year, term)


@router.delete("/staff/activities/{activity_id}")
async def delete_staff_activity(
    activity_id: str,
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """Soft-delete — audit trail ตาม PDPA."""
    try:
        return await staff_service.delete_activity(db, school_id, activity_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/staff/duties/clear")
async def clear_staff_duties(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบเวร/หน้าที่ทั้งหมดของปี/เทอมนี้ (soft-delete) — เพื่ออัปโหลดใหม่."""
    return await staff_service.clear_duties(db, school_id, academic_year, term)


@router.post("/staff/rooms/clear")
async def clear_staff_rooms(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    semester: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบทะเบียนห้องเรียนทั้งหมดของปี/เทอมนี้ (soft-delete) — เพื่ออัปโหลดใหม่."""
    return await staff_service.clear_rooms(db, school_id, academic_year, semester)


@router.post("/staff/assignments/clear")
async def clear_staff_assignments(
    academic_year: str = Query(..., description='ปีการศึกษา'),
    term: str = Query(..., description='เทอม "1"/"2"'),
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบภาระงาน/บทบาททั้งหมดของปี/เทอมนี้ (soft-delete) — ไม่สร้าง snapshot ใหม่."""
    return await staff_service.clear_assignments(db, school_id, academic_year, term)


@router.post("/staff/teachers/clear")
async def clear_staff_teachers(
    school_id: uuid.UUID = Depends(_require_school_context),
    db: AsyncSession = Depends(get_database_session),
    current_user: User = Depends(require_feature(_FEATURE_KEY)),
    _write_ok: User = Depends(require_write_access),
):
    """ลบครูทุกคนของโรงเรียน (soft-delete master data) — ภาระงาน/เวร/ตารางจะไม่เจอครู."""
    return await staff_service.clear_teachers(db, school_id)
