"""
User management endpoints for SRO App V2
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional

from app.api.deps import (
    get_database_session, 
    get_current_user, 
    get_current_superuser
)
from app.schemas.user import UserUpdate
from app.services.user_service import UserService
from app.models.user import User

router = APIRouter()


@router.get("")
@router.get("/")
async def get_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    is_superuser: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_superuser),  # Admin only
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get users list (admin only)"""
    user_service = UserService(db)
    return await user_service.get_users(
        page=page,
        size=size,
        search=search,
        is_active=is_active,
        is_superuser=is_superuser
    )


@router.get("/search")
async def search_users(
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Search users"""
    user_service = UserService(db)
    results = await user_service.search_users(query=query, limit=limit)
    return {"users": results}


@router.get("/me/profile")
async def get_my_profile(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get current user's profile with statistics"""
    user_service = UserService(db)
    return await user_service.get_user_profile(current_user.id)


@router.get("/{user_id}")
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get user by ID"""
    # Users can only view their own profile unless admin
    if str(current_user.id) != user_id and not current_user.is_superuser:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    user_service = UserService(db)
    return await user_service.get_user_by_id(user_id)


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Update user information"""
    # Users can only update themselves unless admin
    if str(current_user.id) != user_id and not current_user.is_superuser:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    user_service = UserService(db)
    return await user_service.update_user(
        user_id=user_id,
        user_data=user_data,
        current_user_id=current_user.id
    )


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_superuser),  # Admin only
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Delete user (admin only)"""
    user_service = UserService(db)
    return await user_service.delete_user(user_id)


@router.get("/{user_id}/statistics")
async def get_user_statistics(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get user statistics"""
    # Users can only view their own statistics unless admin
    if str(current_user.id) != user_id and not current_user.is_superuser:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    user_service = UserService(db)
    stats = await user_service.get_user_statistics(user_id)
    return {"statistics": stats}
