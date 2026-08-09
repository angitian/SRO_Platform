"""
Authentication endpoints for SRO App V2
"""

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.api.deps import get_database_session, get_current_user
from app.schemas.user import UserCreate, UserLogin, GoogleLoginRequest, RefreshToken
from app.services.auth_service import AuthService
from app.models.user import User

router = APIRouter()
security = HTTPBearer()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Register a new user"""
    auth_service = AuthService(db)
    return await auth_service.register_user(user_data)


@router.post("/login")
async def login(
    login_data: UserLogin,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Authenticate user and return tokens"""
    auth_service = AuthService(db)
    return await auth_service.authenticate_user(login_data)


@router.post("/google")
async def google_login(
    data: GoogleLoginRequest,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Authenticate user using Google OAuth ID token"""
    auth_service = AuthService(db)
    return await auth_service.authenticate_google_user(data.credential)



@router.post("/refresh")
async def refresh_token(
    refresh_data: RefreshToken,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Refresh access token using refresh token"""
    auth_service = AuthService(db)
    return await auth_service.refresh_token(refresh_data.refresh_token)


@router.post("/logout")
async def logout():
    """Logout user (client-side token removal)"""
    # In a real implementation, you might want to:
    # - Add token to blacklist
    # - Revoke refresh token
    # - Log the logout event
    return {"message": "Successfully logged out"}


@router.get("/me")
async def get_current_user(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Get current user information"""
    auth_service = AuthService(db)
    return await auth_service.get_current_user_info(current_user.id)


@router.post("/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Change user password"""
    auth_service = AuthService(db)
    return await auth_service.change_password(
        current_user.id, 
        current_password, 
        new_password
    )


@router.post("/deactivate")
async def deactivate_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Deactivate user account"""
    auth_service = AuthService(db)
    return await auth_service.deactivate_user(current_user.id)
