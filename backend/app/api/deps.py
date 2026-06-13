"""
Dependency Injection for SRO App V2 API
"""

from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.database import get_db_session
from app.core.security import verify_token
from app.models.user import User

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_database_session() -> Generator[AsyncSession, None, None]:
    """Dependency for database session"""
    async for session in get_db_session():
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_database_session)
) -> User:
    """Dependency to get current authenticated user"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Verify JWT token
        token_data = verify_token(credentials.credentials)
        
        if token_data.user_id is None:
            raise credentials_exception
            
    except Exception:
        raise credentials_exception
    
    # Get user from database
    from sqlalchemy import select
    
    result = await db.execute(
        select(User).where(
            User.id == token_data.user_id,
            User.is_active == True,
            User.is_deleted == False
        )
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Dependency to get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """Dependency to get current superuser"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """Optional dependency for current user (doesn't raise exception if no token)"""
    if credentials is None:
        return None
    return credentials.credentials


class PermissionChecker:
    """Permission checking dependency"""
    
    def __init__(self, required_permissions: list[str]):
        self.required_permissions = required_permissions
    
    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        """Check if user has required permissions"""
        
        # Superusers have all permissions
        if current_user.is_superuser:
            return current_user
        
        # Check user permissions (you can extend this with a permission system)
        user_permissions = []  # Get from user roles/permissions
        
        for permission in self.required_permissions:
            if permission not in user_permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission required: {permission}"
                )
        
        return current_user


# Common permission checkers
require_admin = PermissionChecker(["admin"])
require_user_management = PermissionChecker(["user:read", "user:write"])
require_project_management = PermissionChecker(["project:read", "project:write"])
require_document_access = PermissionChecker(["document:read", "document:write"])


async def get_pagination_params(
    page: int = 1,
    size: int = 20
) -> dict:
    """Dependency for pagination parameters"""
    
    if page < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page must be >= 1"
        )
    
    if size < 1 or size > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Size must be between 1 and 100"
        )
    
    return {
        "page": page,
        "size": size,
        "offset": (page - 1) * size
    }


async def validate_project_access(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_database_session)
) -> bool:
    """Validate that user has access to a project"""
    
    from sqlalchemy import select
    from ..models.project import Project
    import uuid
    
    try:
        project_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    # Get project
    result = await db.execute(
        select(Project).where(
            Project.id == project_uuid,
            Project.is_deleted == False
        )
    )
    project = result.scalar_one_or_none()
    
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check if user is owner or superuser
    if str(project.owner_id) == str(current_user.id) or current_user.is_superuser:
        return True
    
    # You can add additional access control logic here
    # (e.g., project sharing, team members, etc.)
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied to this project"
    )
