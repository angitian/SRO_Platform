"""
Document management endpoints for SRO App V2
"""

import logging

from fastapi import APIRouter, Depends, Query, status, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional, List

from app.api.deps import get_database_session, get_current_user, validate_project_access
from app.schemas.document import DocumentUpdate
from app.services.document_service import DocumentService
from app.services.extraction_service import create_runs
from app.models.extraction_run import PluginType
from app.models.user import User

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("")
@router.get("/")
async def get_documents(
    project_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    processing_status: Optional[str] = Query(None),
    is_exam: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get documents list"""
    document_service = DocumentService(db)
    return await document_service.get_documents(
        user_id=current_user.id,
        project_id=project_id,
        page=page,
        size=size,
        search=search,
        processing_status=processing_status,
        is_exam=is_exam
    )


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    project_id: str = Form(...),
    plugin_types: Optional[List[str]] = Form(None),
    force_new: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Upload document and optionally create extraction runs"""
    # Validate project access
    await validate_project_access(project_id, current_user, db)
    
    document_service = DocumentService(db)
    document = await document_service.upload_document(
        file=file,
        project_id=project_id,
        user_id=current_user.id,
        force_new=force_new
    )

    logger.info(
        "[ID-VALIDATION] upload_document: document_id=%s project_id=%s stored_in=documents",
        document.get("id"),
        project_id,
    )

    # Create extraction runs if plugin_types are provided
    if plugin_types:
        try:
            # Convert string plugin types to PluginType enum
            plugin_type_enums = []
            for pt in plugin_types:
                try:
                    plugin_type_enums.append(PluginType(pt))
                except ValueError:
                    # Skip invalid plugin types
                    pass
            
            if plugin_type_enums:
                runs = await create_runs(
                    document_id=document["id"],
                    plugin_types=plugin_type_enums,
                    user_id=current_user.id,
                    db=db
                )
                
                # Enqueue background extraction for each run
                from app.services.extraction_service import run_extraction
                for run in runs:
                    background_tasks.add_task(run_extraction, str(run.id), db)
                
                document["extraction_runs"] = len(runs)
        except Exception as e:
            # Log error but don't fail the upload
            logger.error("Failed to create extraction runs: %s", e)
    
    return document


@router.get("/{document_id}")
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get document by ID"""
    document_service = DocumentService(db)
    return await document_service.get_document_by_id(
        document_id=document_id,
        user_id=current_user.id
    )


@router.put("/{document_id}")
async def update_document(
    document_id: str,
    document_data: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Update document metadata"""
    document_service = DocumentService(db)
    return await document_service.update_document(
        document_id=document_id,
        document_data=document_data,
        user_id=current_user.id
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Delete document"""
    document_service = DocumentService(db)
    return await document_service.delete_document(
        document_id=document_id,
        user_id=current_user.id
    )


@router.get("/{document_id}/chunks")
async def get_document_chunks(
    document_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get text chunks for a document"""
    document_service = DocumentService(db)
    return await document_service.get_document_chunks(
        document_id=document_id,
        user_id=current_user.id,
        page=page,
        size=size
    )


@router.get("/statistics/overview")
async def get_document_statistics(
    project_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get document statistics"""
    document_service = DocumentService(db)
    return await document_service.get_document_statistics(
        project_id=project_id,
        user_id=current_user.id
    )
