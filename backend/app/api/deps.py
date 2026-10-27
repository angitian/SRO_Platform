"""
Dependency Injection for SRO App V2 API
"""

from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.database import get_db_session
from app.core.security import verify_token
from app.models.user import User
from app.config.settings import settings

# HTTP Bearer token scheme — auto_error=False so cookie fallback can kick in
security = HTTPBearer(auto_error=False)


async def _extract_token(
    credentials: Optional[HTTPAuthorizationCredentials],
    request: Request,
) -> Optional[str]:
    """Resolve the access token from Bearer header first, then httpOnly cookie."""
    if credentials and credentials.credentials:
        return credentials.credentials
    if request is not None:
        cookie_token = request.cookies.get(settings.cookie_access_name)
        if cookie_token:
            return cookie_token
    return None


async def get_database_session() -> Generator[AsyncSession, None, None]:
    """Dependency for database session"""
    async for session in get_db_session():
        yield session


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_database_session)
) -> User:
    """Dependency to get current authenticated user.

    Reads JWT from Bearer Authorization header first, then falls back to the
    httpOnly cookie set on login/register/refresh (Phase 2.1).
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = await _extract_token(credentials, request)
    if not token:
        raise credentials_exception

    try:
        # Verify JWT token
        token_data = verify_token(token)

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

    # Stash the raw `?school_id=` query value for this request — every
    # authenticated endpoint goes through here, so school-scoped modules can
    # honor an explicit admin school selection without each endpoint
    # declaring the query param (see school_context.set_request_school_id).
    from app.services.school_context import set_request_school_id
    set_request_school_id(request.query_params.get("school_id"))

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
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """Optional dependency for current user (doesn't raise exception if no token).

    Resolves token from Bearer header or httpOnly cookie.
    """
    if credentials is not None and credentials.credentials:
        return credentials.credentials
    if request is not None:
        cookie_token = request.cookies.get(settings.cookie_access_name)
        if cookie_token:
            return cookie_token
    return None


# ── Phase 4.3: Role-based permission mapping ────────────────────────────────
#
# RBAC hierarchy: admin → school_admin → teacher → viewer
# Each role inherits the permissions of the roles below it.

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "viewer": {
        "dashboard:read",
        "project:read",
        "document:read",
        "student:read",
        "analytics:read",
        "curriculum:read",
        "teacher-profile:read",
    },
    "teacher": {
        # Inherits viewer permissions
        "dashboard:read",
        "project:read",
        "document:read",
        "student:read",
        "analytics:read",
        "curriculum:read",
        "teacher-profile:read",
        # Teacher-specific write permissions
        "project:write",
        "document:write",
        "student:write",
        "lesson-plan:write",
        "assessment:write",
        "score:write",
        "encryption-key:manage",
        "teacher-profile:write",
    },
    "school_admin": {
        # Inherits teacher permissions
        "dashboard:read",
        "project:read",
        "document:read",
        "student:read",
        "analytics:read",
        "curriculum:read",
        "teacher-profile:read",
        "project:write",
        "document:write",
        "student:write",
        "lesson-plan:write",
        "assessment:write",
        "score:write",
        "encryption-key:manage",
        "teacher-profile:write",
        # School-admin-specific
        "school:read",
        "school:write",
        "school-key:generate",
        "user:read",
        "teacher:manage",
    },
    "admin": {
        # Admin has all permissions (also granted via is_superuser bypass)
        "admin",
        "dashboard:read",
        "project:read", "project:write",
        "document:read", "document:write",
        "student:read", "student:write",
        "lesson-plan:write",
        "assessment:write",
        "score:write",
        "encryption-key:manage",
        "teacher-profile:read", "teacher-profile:write",
        "school:read", "school:write",
        "school-key:generate",
        "user:read", "user:write",
        "teacher:manage",
        "system:configure",
    },
}


def get_user_permissions(user: User) -> set[str]:
    """Return the set of permission strings for the user's role.

    Superusers implicitly have all permissions (checked separately in
    PermissionChecker), but we still return the admin set for completeness.
    """
    role = (user.role or "teacher").lower()
    return ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["teacher"])


class PermissionChecker:
    """Permission checking dependency (Phase 4.3: populated with real mappings)."""

    def __init__(self, required_permissions: list[str]):
        self.required_permissions = required_permissions

    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        """Check if user has required permissions based on their role."""
        # Superusers have all permissions
        if current_user.is_superuser:
            return current_user

        user_permissions = get_user_permissions(current_user)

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
require_student_write = PermissionChecker(["student:write"])
require_score_write = PermissionChecker(["score:write"])
require_encryption_key_manage = PermissionChecker(["encryption-key:manage"])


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
