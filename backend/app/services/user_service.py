"""
User Service for SRO App V2
"""

import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status

from ..models.user import User
from ..schemas.user import UserUpdate

logger = logging.getLogger(__name__)


class UserService:
    """User service for user management operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_users(
        self,
        page: int = 1,
        size: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_superuser: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Get users list with pagination and filtering"""
        
        # Build query
        query = select(User).where(User.is_deleted == False)
        
        # Apply filters
        if search:
            search_filter = or_(
                User.email.ilike(f"%{search}%"),
                User.username.ilike(f"%{search}%"),
                User.full_name.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        
        if is_superuser is not None:
            query = query.where(User.is_superuser == is_superuser)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_count = await self.db.scalar(count_query)
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size).order_by(User.created_at.desc())
        
        # Execute query
        result = await self.db.execute(query)
        users = result.scalars().all()
        
        return {
            "users": [
                {
                    "id": str(user.id),
                    "email": user.email,
                    "username": user.username,
                    "full_name": user.full_name,
                    "is_active": user.is_active,
                    "is_superuser": user.is_superuser,
                    "created_at": user.created_at,
                    "updated_at": user.updated_at,
                    "last_login": user.last_login
                }
                for user in users
            ],
            "pagination": {
                "page": page,
                "size": size,
                "total": total_count,
                "pages": (total_count + size - 1) // size
            }
        }
    
    async def get_user_by_id(self, user_id: str) -> Dict[str, Any]:
        """Get user by ID"""
        
        from uuid import UUID
        
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        user = await self.db.execute(
            select(User).where(
                User.id == user_uuid,
                User.is_deleted == False
            )
        )
        db_user = user.scalar_one_or_none()
        
        if not db_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return {
            "id": str(db_user.id),
            "email": db_user.email,
            "username": db_user.username,
            "full_name": db_user.full_name,
            "is_active": db_user.is_active,
            "is_superuser": db_user.is_superuser,
            "created_at": db_user.created_at,
            "updated_at": db_user.updated_at,
            "last_login": db_user.last_login
        }
    
    async def update_user(
        self,
        user_id: str,
        user_data: UserUpdate,
        current_user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update user information"""
        
        from uuid import UUID
        
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        # Get user
        user = await self.db.execute(
            select(User).where(
                User.id == user_uuid,
                User.is_deleted == False
            )
        )
        db_user = user.scalar_one_or_none()
        
        if not db_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check permissions (users can only update themselves unless admin)
        if current_user_id and current_user_id != user_id and not db_user.is_superuser:
            # In a real implementation, check if current_user is admin
            pass
        
        # Update fields
        update_data = user_data.dict(exclude_unset=True)
        
        # Check for duplicate email/username if being updated
        if "email" in update_data:
            existing_email = await self.db.execute(
                select(User).where(
                    User.email == update_data["email"],
                    User.id != user_uuid,
                    User.is_deleted == False
                )
            )
            if existing_email.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already exists"
                )
        
        if "username" in update_data:
            existing_username = await self.db.execute(
                select(User).where(
                    User.username == update_data["username"],
                    User.id != user_uuid,
                    User.is_deleted == False
                )
            )
            if existing_username.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already exists"
                )
        
        # Apply updates
        for field, value in update_data.items():
            setattr(db_user, field, value)
        
        await self.db.commit()
        await self.db.refresh(db_user)
        
        logger.info(f"User updated: {db_user.email}")
        
        return {
            "id": str(db_user.id),
            "email": db_user.email,
            "username": db_user.username,
            "full_name": db_user.full_name,
            "is_active": db_user.is_active,
            "is_superuser": db_user.is_superuser,
            "created_at": db_user.created_at,
            "updated_at": db_user.updated_at,
            "last_login": db_user.last_login
        }
    
    async def delete_user(self, user_id: str) -> Dict[str, Any]:
        """Soft delete user"""
        
        from uuid import UUID
        
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        user = await self.db.execute(
            select(User).where(
                User.id == user_uuid,
                User.is_deleted == False
            )
        )
        db_user = user.scalar_one_or_none()
        
        if not db_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Soft delete
        db_user.is_deleted = True
        db_user.is_active = False
        await self.db.commit()
        
        logger.info(f"User deleted: {db_user.email}")
        
        return {"message": "User deleted successfully"}
    
    async def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get detailed user profile with statistics"""
        
        user_info = await self.get_user_by_id(user_id)
        
        # Get user statistics
        stats = await self.get_user_statistics(user_id)
        
        return {
            **user_info,
            "statistics": stats
        }
    
    async def get_user_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        
        from uuid import UUID
        
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        # Get project count
        from ..models.project import Project
        project_count = await self.db.scalar(
            select(func.count(Project.id)).where(
                Project.owner_id == user_uuid,
                Project.is_deleted == False
            )
        )
        
        # Get document count
        from ..models.document import Document
        document_count = await self.db.scalar(
            select(func.count(Document.id)).where(
                Document.project_id.in_(
                    select(Project.id).where(
                        Project.owner_id == user_uuid,
                        Project.is_deleted == False
                    )
                ),
                Document.is_deleted == False
            )
        )
        
        # Get SRO count
        from ..models.sro import SRO
        sro_count = await self.db.scalar(
            select(func.count(SRO.id)).where(
                SRO.document_id.in_(
                    select(Document.id).where(
                        Document.project_id.in_(
                            select(Project.id).where(
                                Project.owner_id == user_uuid,
                                Project.is_deleted == False
                            )
                        ),
                        Document.is_deleted == False
                    )
                ),
                SRO.is_deleted == False
            )
        )
        
        return {
            "projects_count": project_count or 0,
            "documents_count": document_count or 0,
            "sros_count": sro_count or 0
        }
    
    async def search_users(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search users by email, username, or full name"""
        
        search_filter = or_(
            User.email.ilike(f"%{query}%"),
            User.username.ilike(f"%{query}%"),
            User.full_name.ilike(f"%{query}%")
        )
        
        users = await self.db.execute(
            select(User).where(
                search_filter,
                User.is_active == True,
                User.is_deleted == False
            ).limit(limit).order_by(User.full_name)
        )
        
        return [
            {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name
            }
            for user in users.scalars().all()
        ]
