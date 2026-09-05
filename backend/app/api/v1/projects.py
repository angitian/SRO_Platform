"""
Project management endpoints for SRO App V2
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional

from app.api.deps import get_database_session, get_current_user
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.project_service import ProjectService
from app.models.user import User

router = APIRouter()


@router.get("")
@router.get("/")
async def get_projects(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    plugin_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get projects list"""
    project_service = ProjectService(db)
    return await project_service.get_projects(
        user_id=current_user.id,
        page=page,
        size=size,
        search=search,
        status=status,
        plugin_type=plugin_type
    )


@router.get("/search")
async def search_projects(
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Search projects"""
    project_service = ProjectService(db)
    results = await project_service.search_projects(
        user_id=current_user.id,
        query=query,
        limit=limit
    )
    return {"projects": results}


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Create new project (both /projects and /projects/ — rule 7 alias)"""
    project_service = ProjectService(db)
    return await project_service.create_project(
        project_data=project_data,
        user_id=current_user.id
    )


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get project by ID"""
    project_service = ProjectService(db)
    return await project_service.get_project_by_id(
        project_id=project_id,
        user_id=current_user.id
    )


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Update project"""
    project_service = ProjectService(db)
    return await project_service.update_project(
        project_id=project_id,
        project_data=project_data,
        user_id=current_user.id
    )


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Delete project"""
    project_service = ProjectService(db)
    return await project_service.delete_project(
        project_id=project_id,
        user_id=current_user.id
    )


@router.get("/{project_id}/statistics")
async def get_project_statistics(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get project statistics"""
    project_service = ProjectService(db)
    return await project_service.get_project_statistics(
        project_id=project_id,
        user_id=current_user.id
    )
