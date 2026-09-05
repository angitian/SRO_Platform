"""AI Narrative Dataset API Endpoints for ThaiLLM Bulk Export

Stores pure text narratives with anonymization layer before export.
"""

import re
from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_database_session, get_current_active_user

router = APIRouter()


class AINarrativeCreate(BaseModel):
    composite_token: str
    narrative_text: str
    extra_metadata: Optional[dict] = None


class AINarrativeExport(BaseModel):
    export_format: str = "jsonl"  # jsonl, csv


def anonymize_text(text: str) -> str:
    """Anonymization layer: scan and remove potential PII using regex."""
    # Remove Thai citizen ID numbers (13 digits)
    text = re.sub(r'\d{13}', '[REDACTED-ID]', text)
    # Remove phone numbers
    text = re.sub(r'0\d{8,9}', '[REDACTED-PHONE]', text)
    # Remove email addresses
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED-EMAIL]', text)
    return text


@router.post("")
@router.post("/")
async def create_narrative(
    narrative: AINarrativeCreate,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Create AI narrative with anonymization layer applied."""
    from plugins.kru.models import AINarrativeDataset
    
    # Apply anonymization layer
    cleaned_text = anonymize_text(narrative.narrative_text)
    
    db_narrative = AINarrativeDataset(
        composite_token=narrative.composite_token,
        narrative_text=cleaned_text,
        extra_metadata=narrative.extra_metadata,
        anonymization_status="cleaned"
    )
    db.add(db_narrative)
    await db.commit()
    await db.refresh(db_narrative)
    
    return {
        "id": str(db_narrative.id),
        "composite_token": db_narrative.composite_token,
        "narrative_text": db_narrative.narrative_text,
        "extra_metadata": db_narrative.extra_metadata,
        "anonymization_status": db_narrative.anonymization_status,
        "created_at": db_narrative.created_at.isoformat() if db_narrative.created_at else None
    }


@router.get("/export")
async def export_narratives(
    export_format: str = "jsonl",
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """Bulk export anonymized narratives for ThaiLLM training."""
    from plugins.kru.models import AINarrativeDataset
    
    query = select(AINarrativeDataset).where(
        AINarrativeDataset.export_status == "pending",
        AINarrativeDataset.anonymization_status == "cleaned"
    )
    
    result = await db.execute(query)
    narratives = result.scalars().all()
    
    export_data = [
        {
            "composite_token": n.composite_token,
            "narrative_text": n.narrative_text,
            "extra_metadata": n.extra_metadata
        }
        for n in narratives
    ]
    
    # Update export status
    if narratives:
        await db.execute(
            update(AINarrativeDataset)
            .where(AINarrativeDataset.export_status == "pending")
            .where(AINarrativeDataset.anonymization_status == "cleaned")
            .values(
                export_status="exported",
                exported_at=datetime.now(timezone.utc)
            )
        )
        await db.commit()
    
    return {
        "format": export_format,
        "count": len(export_data),
        "data": export_data
    }


@router.get("")
@router.get("/")
async def list_narratives(
    composite_token: Optional[str] = None,
    export_status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_database_session),
    current_user=Depends(get_current_active_user)
):
    """List AI narratives with optional filters."""
    from plugins.kru.models import AINarrativeDataset
    
    query = select(AINarrativeDataset)
    
    if composite_token:
        query = query.where(AINarrativeDataset.composite_token == composite_token)
    if export_status:
        query = query.where(AINarrativeDataset.export_status == export_status)
    
    query = query.order_by(AINarrativeDataset.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    narratives = result.scalars().all()
    
    return [
        {
            "id": str(n.id),
            "composite_token": n.composite_token,
            "narrative_text": n.narrative_text,
            "extra_metadata": n.extra_metadata,
            "export_status": n.export_status,
            "anonymization_status": n.anonymization_status,
            "created_at": n.created_at.isoformat() if n.created_at else None
        }
        for n in narratives
    ]
