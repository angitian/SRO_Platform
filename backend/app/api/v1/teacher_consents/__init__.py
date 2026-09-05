"""Teacher Consent API Endpoints for PDPA Audit Trail

Logs every teacher consent action with IP and user agent for compliance.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session, get_current_active_user

router = APIRouter()


class TeacherConsentCreate(BaseModel):
    action_type: str  # UPLOAD_CLASS_LIST_AND_CONFIRMED_PDPA
    classroom_token: Optional[str] = None
    academic_year: Optional[str] = None


@router.post("")
@router.post("/")
async def create_consent(
    consent: TeacherConsentCreate,
    request: Request,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Record teacher consent action for PDPA audit trail."""
    from plugins.kru.models import TeacherConsent
    
    db_consent = TeacherConsent(
        teacher_id=current_user.id,
        action_type=consent.action_type,
        classroom_token=consent.classroom_token,
        academic_year=consent.academic_year,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        timestamp=datetime.utcnow()
    )
    db.add(db_consent)
    await db.commit()
    await db.refresh(db_consent)
    
    return {
        "id": str(db_consent.id),
        "teacher_id": str(db_consent.teacher_id),
        "action_type": db_consent.action_type,
        "classroom_token": db_consent.classroom_token,
        "academic_year": db_consent.academic_year,
        "timestamp": db_consent.timestamp.isoformat() if db_consent.timestamp else None
    }


@router.get("")
@router.get("/")
async def list_consents(
    classroom_token: Optional[str] = None,
    academic_year: Optional[str] = None,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """List teacher consents with optional filters."""
    from plugins.kru.models import TeacherConsent
    
    query = select(TeacherConsent).where(TeacherConsent.teacher_id == current_user.id)
    
    if classroom_token:
        query = query.where(TeacherConsent.classroom_token == classroom_token)
    if academic_year:
        query = query.where(TeacherConsent.academic_year == academic_year)
    
    query = query.order_by(TeacherConsent.timestamp.desc())
    result = await db.execute(query)
    consents = result.scalars().all()
    
    return [
        {
            "id": str(c.id),
            "action_type": c.action_type,
            "classroom_token": c.classroom_token,
            "academic_year": c.academic_year,
            "timestamp": c.timestamp.isoformat() if c.timestamp else None,
            "ip_address": c.ip_address
        }
        for c in consents
    ]
