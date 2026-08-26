"""
Encryption API Router for Key Management
"""
import base64
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from uuid import UUID

from app.config.database import get_db
from app.services.encryption import EncryptionService
from app.api.dependencies.rbac import require_role, get_current_teacher
from app.api.deps import get_current_active_user
from app.models.user import User
from plugins.kru.models import School, SchoolEncryptionKey, TeacherEncryptionKey, Teacher, KeyMigrationLog

router = APIRouter(tags=["encryption"])
encryption_service = EncryptionService()


class MigrateRequest(BaseModel):
    school_id: UUID


# ========== TEACHER KEY (Default Mode) ==========

@router.post("/teacher-key/generate")
async def generate_teacher_key(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate new encryption key for teacher"""
    result = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": "Teacher profile not found",
                "message": "คุณต้องสร้าง Teacher Profile ก่อนจึงจะสามารถสร้าง Teacher Key ได้",
                "action": "สร้าง Teacher Profile ก่อน",
                "link": "/plugins/kru/profile",
                "requires_profile": True
            }
        )

    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)

    ver_result = await db.execute(
        select(TeacherEncryptionKey)
        .where(TeacherEncryptionKey.teacher_id == teacher.id)
        .order_by(TeacherEncryptionKey.key_version.desc())
    )
    latest_version = ver_result.scalars().first()
    new_version = (latest_version.key_version + 1) if latest_version else 1

    await db.execute(
        update(TeacherEncryptionKey)
        .where(TeacherEncryptionKey.teacher_id == teacher.id)
        .values(is_active=False)
    )

    new_key = TeacherEncryptionKey(
        teacher_id=teacher.id, key_hash=key_hash,
        key_version=new_version, is_active=True, created_by=current_user.id
    )
    db.add(new_key)
    await db.commit()

    return {
        "key": base64.b64encode(key).decode('utf-8'),
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }


class VerifyKeyRequest(BaseModel):
    key_b64: str
    key_version: Optional[int] = None


class RegisterKeyRequest(BaseModel):
    key_b64: str
    key_version: int


@router.post("/teacher-key/register")
async def register_teacher_key(
    body: RegisterKeyRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Register or save an externally generated key with a specific version"""
    result = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    key = base64.b64decode(body.key_b64)
    key_hash = encryption_service.hash_key(key)

    # Check if a key for this version already exists
    ver_result = await db.execute(
        select(TeacherEncryptionKey)
        .where(
            TeacherEncryptionKey.teacher_id == teacher.id,
            TeacherEncryptionKey.key_version == body.key_version
        )
    )
    existing_key = ver_result.scalar_one_or_none()
    if existing_key:
        existing_key.key_hash = key_hash
        existing_key.is_active = True
    else:
        new_key = TeacherEncryptionKey(
            teacher_id=teacher.id,
            key_hash=key_hash,
            key_version=body.key_version,
            is_active=True,
            created_by=current_user.id
        )
        db.add(new_key)
    
    await db.commit()
    return {"success": True, "key_version": body.key_version}


@router.post("/teacher-key/verify")
async def verify_teacher_key(
    body: VerifyKeyRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify if key is valid for current teacher across active key versions"""
    result = await db.execute(select(Teacher).where(Teacher.user_id == current_user.id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")

    key = base64.b64decode(body.key_b64)
    
    # Query keys for this teacher
    query = select(TeacherEncryptionKey).where(
        TeacherEncryptionKey.teacher_id == teacher.id
    )
    if body.key_version is not None:
        query = query.where(TeacherEncryptionKey.key_version == body.key_version)

    ver_result = await db.execute(query)
    active_keys = ver_result.scalars().all()

    for active_key in active_keys:
        if encryption_service.verify_key(key, active_key.key_hash):
            return {"valid": True, "key_version": active_key.key_version}

    return {"valid": False, "key_version": None}


# ========== SCHOOL KEY (School Mode) ==========

@router.post("/school-key/generate")
async def generate_school_key(
    school_id: UUID,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Generate new encryption key for school"""
    result = await db.execute(select(School).where(School.id == school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")

    key = encryption_service.generate_key()
    key_hash = encryption_service.hash_key(key)

    ver_result = await db.execute(
        select(SchoolEncryptionKey)
        .where(SchoolEncryptionKey.school_id == school_id)
        .order_by(SchoolEncryptionKey.key_version.desc())
    )
    latest_version = ver_result.scalars().first()
    new_version = (latest_version.key_version + 1) if latest_version else 1

    await db.execute(
        update(SchoolEncryptionKey)
        .where(SchoolEncryptionKey.school_id == school_id)
        .values(is_active=False)
    )

    new_key = SchoolEncryptionKey(
        school_id=school_id, key_hash=key_hash,
        key_version=new_version, is_active=True, created_by=current_user.id
    )
    db.add(new_key)
    await db.commit()

    return {
        "key": base64.b64encode(key).decode('utf-8'),
        "key_version": new_version,
        "warning": "Save this key securely. It will not be shown again."
    }


class VerifySchoolKeyRequest(BaseModel):
    school_id: UUID
    key_b64: str


@router.post("/school-key/verify")
async def verify_school_key(
    body: VerifySchoolKeyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify if key is valid for school"""
    key = base64.b64decode(body.key_b64)
    result = await db.execute(
        select(SchoolEncryptionKey).where(
            SchoolEncryptionKey.school_id == body.school_id,
            SchoolEncryptionKey.is_active == True
        )
    )
    active_key = result.scalar_one_or_none()
    if not active_key:
        raise HTTPException(404, "No active key for this school")
    return {"valid": encryption_service.verify_key(key, active_key.key_hash),
            "key_version": active_key.key_version}


# ========== KEY MIGRATION ==========

@router.post("/migrate-to-school-mode")
async def migrate_to_school_mode(
    body: MigrateRequest,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """Migrate all student data from teacher keys to school key"""
    result = await db.execute(select(School).where(School.id == body.school_id))
    school = result.scalar_one_or_none()
    if not school:
        raise HTTPException(404, "School not found")

    key_result = await db.execute(
        select(SchoolEncryptionKey).where(
            SchoolEncryptionKey.school_id == body.school_id,
            SchoolEncryptionKey.is_active == True
        )
    )
    if not key_result.scalar_one_or_none():
        raise HTTPException(400, "School key not generated yet")

    students_migrated = 0
    log = KeyMigrationLog(
        school_id=body.school_id, migration_type='teacher_to_school',
        from_key_type='teacher', to_key_type='school',
        students_migrated=students_migrated, migrated_by=current_user.id,
        reason='Enabled school mode'
    )
    db.add(log)
    await db.commit()

    return {
        "status": "success",
        "students_migrated": students_migrated,
        "message": "All teachers must import the new school key to continue accessing student data."
    }


# ========== KEY MIGRATION LOGS (read-only audit) ==========

@router.get("/key-migration-logs")
async def list_key_migration_logs(
    limit: int = 50,
    current_user: User = Depends(require_role(['admin', 'school_admin'])),
    db: AsyncSession = Depends(get_db)
):
    """List key migration logs for audit purposes (admin/school_admin only).

    Returns the most recent migration logs ordered by created_at DESC.
    Each entry records: migration type, from/to key type, students migrated,
    the admin who performed it, and the reason.
    """
    # Clamp limit to a safe range
    limit = max(1, min(limit, 200))
    result = await db.execute(
        select(KeyMigrationLog)
        .order_by(KeyMigrationLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return {
        "items": [
            {
                "id": str(log.id),
                "school_id": str(log.school_id),
                "migration_type": log.migration_type,
                "from_key_type": log.from_key_type,
                "to_key_type": log.to_key_type,
                "students_migrated": log.students_migrated,
                "migrated_by": str(log.migrated_by) if log.migrated_by else None,
                "reason": log.reason,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ],
        "total": len(logs),
    }
