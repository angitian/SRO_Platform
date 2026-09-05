"""
Authentication endpoints for SRO App V2
"""

from fastapi import APIRouter, Depends, status, Response, Request, HTTPException, Body
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, Optional
from pydantic import BaseModel, EmailStr

from app.api.deps import get_database_session, get_current_user
from app.schemas.user import UserCreate, UserLogin, GoogleLoginRequest, RefreshToken
from app.services.auth_service import AuthService, resolve_client_ip
from app.models.user import User
from app.core.cookies import set_auth_cookies, clear_auth_cookies, set_csrf_cookie
from app.config.settings import settings

router = APIRouter()
security = HTTPBearer()


def _attach_auth_cookies(response: Response, result: Dict[str, Any]) -> Dict[str, Any]:
    """Set httpOnly cookies for access/refresh tokens and inject CSRF token.

    Tokens remain in the JSON body for backward compatibility with Bearer-header
    clients during the transition period.
    """
    access = result.get("access_token")
    refresh = result.get("refresh_token")
    if access and refresh:
        set_auth_cookies(response, access, refresh)
    # Always refresh the CSRF double-submit cookie on auth events
    csrf_token = set_csrf_cookie(response)
    result["csrf_token"] = csrf_token
    return result


# ── Request/Response Schemas for Email Verification & Password Reset ─────────

class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    request: Request,
    user_data: UserCreate,
    response: Response,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Register a new user"""
    auth_service = AuthService(db)
    result = await auth_service.register_user(
        user_data,
        ip_address=resolve_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return _attach_auth_cookies(response, result)


@router.post("/login")
async def login(
    request: Request,
    login_data: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Authenticate user and return tokens"""
    auth_service = AuthService(db)
    result = await auth_service.authenticate_user(
        login_data,
        ip_address=resolve_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return _attach_auth_cookies(response, result)


@router.post("/google")
async def google_login(
    request: Request,
    data: GoogleLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Authenticate user using Google OAuth ID token"""
    auth_service = AuthService(db)
    result = await auth_service.authenticate_google_user(
        data.credential,
        ip_address=resolve_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return _attach_auth_cookies(response, result)



@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_database_session),
) -> Dict[str, Any]:
    """Refresh access token using refresh token.

    Phase 2.1: accepts refresh token from request body OR from the
    `sro_refresh_token` httpOnly cookie (cookie-based auth migration).
    """
    # Try body first, then fall back to cookie.
    token = None
    try:
        body = await request.json()
        if body and isinstance(body, dict):
            token = body.get("refresh_token")
    except Exception:
        pass  # Empty or invalid body — fall back to cookie.

    if not token:
        token = request.cookies.get(settings.cookie_refresh_name)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token required in body or cookie",
        )

    auth_service = AuthService(db)
    result = await auth_service.refresh_token(token)
    return _attach_auth_cookies(response, result)


@router.post("/logout")
async def logout(response: Response):
    """Logout user — clear auth cookies (client-side token removal)"""
    clear_auth_cookies(response)
    # In a real implementation, you might want to:
    # - Add token to blacklist
    # - Revoke refresh token
    # - Log the logout event
    return {"message": "Successfully logged out"}


@router.get("/me")
async def get_me(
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


# ── PDPA: Right to Access & Right to Erasure (Phase 2.7) ────────────────────

class DeleteAccountRequest(BaseModel):
    confirm_email: EmailStr


@router.get("/export-data")
async def export_user_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """PDPA Right to Access — export all data held about the current user."""
    auth_service = AuthService(db)
    return await auth_service.export_user_data(str(current_user.id))


@router.delete("/delete-account", status_code=status.HTTP_200_OK)
async def delete_account(
    data: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """PDPA Right to Erasure — permanently delete the user account.

    Requires the user to confirm by supplying their email address.
    """
    auth_service = AuthService(db)
    return await auth_service.delete_user_data(str(current_user.id), data.confirm_email)


# ── Email Verification Endpoints ─────────────────────────────────────────────

@router.post("/verify-email")
async def verify_email(
    data: VerifyEmailRequest,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Verify user email using the verification token sent to their email."""
    auth_service = AuthService(db)
    return await auth_service.verify_email(data.token)


@router.post("/resend-verification")
async def resend_email_verification(
    data: ResendVerificationRequest,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Resend email verification link to the given email address."""
    auth_service = AuthService(db)
    return await auth_service.resend_email_verification(data.email)


@router.post("/send-verification")
async def send_email_verification(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Send email verification link to the currently authenticated user."""
    auth_service = AuthService(db)
    return await auth_service.send_email_verification(current_user.id)


# ── Password Reset Endpoints ─────────────────────────────────────────────────

@router.post("/forgot-password")
async def forgot_password(
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Request a password reset link.

    Always returns the same message regardless of whether the email exists,
    to prevent email enumeration attacks.
    """
    auth_service = AuthService(db)
    return await auth_service.request_password_reset(data.email)


@router.post("/reset-password")
async def reset_password(
    data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """Reset password using a single-use reset token."""
    auth_service = AuthService(db)
    return await auth_service.reset_password(data.token, data.new_password)
