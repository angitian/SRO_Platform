"""
Extraction Runs API for SRO App V2

Provides endpoints for managing extraction runs on documents,
allowing multiple plugin extractions per document.
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from typing import List, Optional
from uuid import UUID

from app.api.deps import get_current_user, get_database_session as get_db
from app.models.user import User
from app.models.extraction_run import ExtractionRun, ExtractionStatus, ProviderType, PluginType
from app.models.document import Document
from app.schemas.extraction_run import (
    ExtractionRunCreate,
    ExtractionRunUpdate,
    ExtractionRunResponse,
    ExtractionRunDetail,
    ExtractionRunListResponse,
)
from app.services.extraction_service import create_runs, run_extraction, check_stuck_runs


router = APIRouter(prefix="/documents", tags=["extraction-runs"])


@router.post("/{document_id}/runs", response_model=list[ExtractionRunResponse])
async def create_extraction_runs(
    document_id: UUID,
    plugin_types: List[PluginType],
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create extraction runs on a document for specified plugins
    """
    # Verify document exists
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Create extraction runs
    runs = await create_runs(document_id, plugin_types, current_user.id, db)
    
    # Enqueue background extraction for each run
    for run in runs:
        background_tasks.add_task(run_extraction, str(run.id), db)
    
    return [
        ExtractionRunResponse(
            id=str(run.id),
            document_id=str(run.document_id),
            plugin_type=run.plugin_type.value,
            provider=run.provider.value,
            model=run.model,
            status=run.status.value,
            settings=run.settings,
            error_message=run.error_message,
            started_at=run.started_at,
            completed_at=run.completed_at,
            run_metadata=run.run_metadata,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )
        for run in runs
    ]


@router.get("/{document_id}/runs", response_model=ExtractionRunListResponse)
async def list_document_runs(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all extraction runs for a document
    """
    result = await db.execute(
        select(ExtractionRun).where(ExtractionRun.document_id == document_id)
    )
    runs = result.scalars().all()
    
    return ExtractionRunListResponse(
        items=[
            ExtractionRunResponse(
                id=str(run.id),
                document_id=str(run.document_id),
                plugin_type=run.plugin_type.value,
                provider=run.provider.value,
                model=run.model,
                status=run.status.value,
                settings=run.settings,
                error_message=run.error_message,
                started_at=run.started_at,
                completed_at=run.completed_at,
                run_metadata=run.run_metadata,
                created_at=run.created_at,
                updated_at=run.updated_at,
            )
            for run in runs
        ],
        total=len(runs)
    )


@router.get("/runs/{run_id}", response_model=ExtractionRunDetail)
async def get_extraction_run(
    run_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get details of a specific extraction run
    """
    result = await db.execute(
        select(ExtractionRun).where(ExtractionRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extraction run not found"
        )
    
    # Count SROs and text chunks
    from app.models.sro import SRO
    from app.models.text_chunk import TextChunk
    
    sro_count_result = await db.execute(
        select(func.count(SRO.id)).where(SRO.extraction_run_id == run_id)
    )
    sro_count = sro_count_result.scalar() or 0
    
    chunk_count_result = await db.execute(
        select(func.count(TextChunk.id)).where(TextChunk.extraction_run_id == run_id)
    )
    chunk_count = chunk_count_result.scalar() or 0
    
    duration = None
    if run.started_at and run.completed_at:
        duration = (run.completed_at - run.started_at).total_seconds()
    
    return ExtractionRunDetail(
        id=str(run.id),
        document_id=str(run.document_id),
        plugin_type=run.plugin_type.value,
        provider=run.provider.value,
        model=run.model,
        status=run.status.value,
        settings=run.settings,
        error_message=run.error_message,
        started_at=run.started_at,
        completed_at=run.completed_at,
        metadata=run.metadata,
        created_at=run.created_at,
        updated_at=run.updated_at,
        sro_count=sro_count,
        text_chunk_count=chunk_count,
        duration_seconds=duration,
    )


@router.post("/runs/{run_id}/retry", response_model=ExtractionRunResponse)
async def retry_extraction_run(
    run_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retry a failed extraction run
    """
    result = await db.execute(
        select(ExtractionRun).where(ExtractionRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extraction run not found"
        )
    
    if run.status == ExtractionStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Extraction run is already running"
        )
    
    # Reset run status
    run.status = ExtractionStatus.PENDING
    run.error_message = None
    run.started_at = None
    run.completed_at = None
    
    await db.commit()
    await db.refresh(run)
    
    # Enqueue background extraction
    background_tasks.add_task(run_extraction, str(run.id), db)
    
    return ExtractionRunResponse(
        id=str(run.id),
        document_id=str(run.document_id),
        plugin_type=run.plugin_type.value,
        provider=run.provider.value,
        model=run.model,
        status=run.status.value,
        settings=run.settings,
        error_message=run.error_message,
        started_at=run.started_at,
        completed_at=run.completed_at,
        metadata=run.metadata,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


@router.get("/runs/{run_id}/sros")
async def list_run_sros(
    run_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all SROs extracted by a specific run
    """
    from app.models.sro import SRO
    
    result = await db.execute(
        select(SRO).where(SRO.extraction_run_id == run_id)
    )
    sros = result.scalars().all()
    
    return {
        "run_id": str(run_id),
        "sros": [
            {
                "id": str(sro.id),
                "subject": sro.subject,
                "relationship_type": sro.relationship_type.value,
                "object": sro.object,
                "context": sro.context,
                "confidence": sro.confidence,
                "subject_type": sro.subject_type.value,
                "object_type": sro.object_type.value,
            }
            for sro in sros
        ],
        "total": len(sros)
    }


@router.post("/maintenance/check-stuck-runs")
async def check_stuck_runs_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Check for stuck extraction runs and mark them as failed
    This is a maintenance endpoint that can be called periodically
    """
    await check_stuck_runs(db)
    
    return {
        "message": "Checked for stuck runs",
        "status": "completed"
    }
