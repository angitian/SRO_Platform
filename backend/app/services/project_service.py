"""
Project Service for SRO App V2
"""

import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status

from ..models.project import Project, ProjectStatus
from ..models.document import Document
from ..models.sro import SRO
from ..schemas.project import ProjectCreate, ProjectUpdate

logger = logging.getLogger(__name__)


class ProjectService:
    """Project service for project management operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_projects(
        self,
        user_id: str,
        page: int = 1,
        size: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None,
        plugin_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get projects list with pagination and filtering"""
        
        # Build query - user can only see their own projects unless superuser
        query = select(Project).where(
            Project.owner_id == user_id,
            Project.is_deleted == False
        )
        
        # Apply filters
        if search:
            search_filter = or_(
                Project.name.ilike(f"%{search}%"),
                Project.description.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        if status:
            query = query.where(Project.status == status)
        
        if plugin_type:
            query = query.where(Project.plugin_type == plugin_type)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_count = await self.db.scalar(count_query)
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size).order_by(Project.created_at.desc())
        
        # Execute query
        result = await self.db.execute(query)
        projects = result.scalars().all()
        
        return {
            "projects": [
                {
                    "id": str(project.id),
                    "name": project.name,
                    "description": project.description,
                    "plugin_type": project.plugin_type,
                    "status": project.status,
                    "created_at": project.created_at,
                    "updated_at": project.updated_at
                }
                for project in projects
            ],
            "pagination": {
                "page": page,
                "size": size,
                "total": total_count,
                "pages": (total_count + size - 1) // size
            }
        }
    
    async def get_project_by_id(self, project_id: str, user_id: str) -> Dict[str, Any]:
        """Get project by ID with access control"""
        
        from uuid import UUID
        
        try:
            project_uuid = UUID(project_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project ID format"
            )
        
        project = await self.db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.owner_id == user_id,  # User can only access their own projects
                Project.is_deleted == False
            )
        )
        db_project = project.scalar_one_or_none()
        
        if not db_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        return {
            "id": str(db_project.id),
            "name": db_project.name,
            "description": db_project.description,
            "plugin_type": db_project.plugin_type,
            "status": db_project.status,
            "settings": db_project.settings,
            "created_at": db_project.created_at,
            "updated_at": db_project.updated_at
        }
    
    async def create_project(self, project_data: ProjectCreate, user_id: str) -> Dict[str, Any]:
        """Create new project"""
        
        # Check for duplicate project name for this user
        existing_project = await self.db.execute(
            select(Project).where(
                Project.name == project_data.name,
                Project.owner_id == user_id,
                Project.is_deleted == False
            )
        )
        if existing_project.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Project with this name already exists"
            )
        
        # Create new project
        db_project = Project(
            name=project_data.name,
            description=project_data.description,
            plugin_type=project_data.plugin_type,
            owner_id=user_id,
            status=ProjectStatus.ACTIVE,
            settings=project_data.settings or {}
        )
        
        self.db.add(db_project)
        await self.db.commit()
        await self.db.refresh(db_project)
        
        logger.info(f"Project created: {db_project.name} by user {user_id}")
        
        return {
            "id": str(db_project.id),
            "name": db_project.name,
            "description": db_project.description,
            "plugin_type": db_project.plugin_type,
            "status": db_project.status,
            "settings": db_project.settings,
            "created_at": db_project.created_at,
            "updated_at": db_project.updated_at
        }
    
    async def update_project(
        self,
        project_id: str,
        project_data: ProjectUpdate,
        user_id: str
    ) -> Dict[str, Any]:
        """Update project"""
        
        from uuid import UUID
        
        try:
            project_uuid = UUID(project_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project ID format"
            )
        
        # Get project
        project = await self.db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.owner_id == user_id,
                Project.is_deleted == False
            )
        )
        db_project = project.scalar_one_or_none()
        
        if not db_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Check for duplicate name if being updated
        update_data = project_data.dict(exclude_unset=True)
        if "name" in update_data:
            existing_project = await self.db.execute(
                select(Project).where(
                    Project.name == update_data["name"],
                    Project.id != project_uuid,
                    Project.owner_id == user_id,
                    Project.is_deleted == False
                )
            )
            if existing_project.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Project with this name already exists"
                )
        
        # Apply updates
        for field, value in update_data.items():
            setattr(db_project, field, value)
        
        await self.db.commit()
        await self.db.refresh(db_project)
        
        logger.info(f"Project updated: {db_project.name}")
        
        return {
            "id": str(db_project.id),
            "name": db_project.name,
            "description": db_project.description,
            "plugin_type": db_project.plugin_type,
            "status": db_project.status,
            "settings": db_project.settings,
            "created_at": db_project.created_at,
            "updated_at": db_project.updated_at
        }
    
    async def delete_project(self, project_id: str, user_id: str) -> Dict[str, Any]:
        """Delete project (soft delete)"""
        
        from uuid import UUID
        
        try:
            project_uuid = UUID(project_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project ID format"
            )
        
        project = await self.db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.owner_id == user_id,
                Project.is_deleted == False
            )
        )
        db_project = project.scalar_one_or_none()
        
        if not db_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Soft delete
        db_project.is_deleted = True
        await self.db.commit()
        
        logger.info(f"Project deleted: {db_project.name}")
        
        return {"message": "Project deleted successfully"}
    
    async def get_project_statistics(self, project_id: str, user_id: str) -> Dict[str, Any]:
        """Get project statistics"""
        
        from uuid import UUID
        
        try:
            project_uuid = UUID(project_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project ID format"
            )
        
        # Verify project access
        project = await self.db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.owner_id == user_id,
                Project.is_deleted == False
            )
        )
        db_project = project.scalar_one_or_none()
        
        if not db_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Get document count
        document_count = await self.db.scalar(
            select(func.count(Document.id)).where(
                Document.project_id == project_uuid,
                Document.is_deleted == False
            )
        )
        
        # Get SRO count
        sro_count = await self.db.scalar(
            select(func.count(SRO.id)).where(
                SRO.document_id.in_(
                    select(Document.id).where(
                        Document.project_id == project_uuid,
                        Document.is_deleted == False
                    )
                ),
                SRO.is_deleted == False
            )
        )
        
        # Get processing status breakdown
        processing_stats = await self.db.execute(
            select(
                Document.processing_status,
                func.count(Document.id)
            ).where(
                Document.project_id == project_uuid,
                Document.is_deleted == False
            ).group_by(Document.processing_status)
        )
        
        status_breakdown = {
            status: count for status, count in processing_stats.all()
        }
        
        return {
            "project_id": str(db_project.id),
            "project_name": db_project.name,
            "documents_count": document_count or 0,
            "sros_count": sro_count or 0,
            "processing_status_breakdown": status_breakdown,
            "plugin_type": db_project.plugin_type,
            "status": db_project.status,
            "created_at": db_project.created_at,
            "updated_at": db_project.updated_at
        }
    
    async def search_projects(
        self,
        user_id: str,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search projects"""
        
        search_filter = or_(
            Project.name.ilike(f"%{query}%"),
            Project.description.ilike(f"%{query}%")
        )
        
        projects = await self.db.execute(
            select(Project).where(
                search_filter,
                Project.owner_id == user_id,
                Project.is_deleted == False
            ).limit(limit).order_by(Project.name)
        )
        
        return [
            {
                "id": str(project.id),
                "name": project.name,
                "description": project.description,
                "plugin_type": project.plugin_type,
                "status": project.status
            }
            for project in projects.scalars().all()
        ]
