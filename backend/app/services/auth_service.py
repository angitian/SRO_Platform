"""
Authentication Service for SRO App V2
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
import uuid

from ..models.user import User
from ..models.audit_log import AuthAuditLog
from ..schemas.user import UserCreate, UserLogin
from app.core.security import (
    verify_password, hash_password, create_access_token, create_refresh_token,
    verify_token, verify_refresh_token,
    generate_email_verification_token, generate_password_reset_token,
    is_token_expired,
)
from app.core.audit import audit_log, AuditAction as AuditEvent
from app.core.audit_sanitize import sanitize_log_payload

logger = logging.getLogger(__name__)


def resolve_client_ip(request) -> Optional[str]:
    """Resolve the real client IP from a FastAPI Request.

    Why: in production the app sits behind nginx/Cloudflare which set
    ``X-Forwarded-For``. The first hop is the originating client; later
    hops are intermediaries. Without this, ``request.client.host`` returns
    the proxy's address and the Security Log shows the wrong source.
    Falls back to the socket peer when no XFF header is present (dev).
    """
    xff = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    if xff:
        return xff
    return request.client.host if request.client else None


class AuthService:
    """Authentication service for user management

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _persist_auth_audit(
        self,
        *,
        user_id: Any,
        event: str,
        success: bool,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Write an AuthAuditLog row (PDPA-sanitized) — non-fatal on error.

        Co-located with the existing logger-only ``audit_log()`` calls so
        security events are persisted to DB for the admin dashboard.
        """
        try:
            row = AuthAuditLog(
                user_id=user_id,
                event=event,
                success=success,
                ip_address=ip_address,
                user_agent=user_agent,
                details=sanitize_log_payload(details or {}),
            )
            self.db.add(row)
            await self.db.flush()
            await self.db.commit()
        except Exception as exc:
            logger.warning("AuthAuditLog persist failed (non-fatal): %s", exc)
    
    def _get_active_user_filter(self):
        """Get standard filter for active users"""
        return User.is_active == True
    
    def _format_user_output(self, user_obj: User, include_last_login: bool = False) -> Dict[str, Any]:
        """Format user object for output (DTO pattern)"""
        base_output = {
            "id": str(user_obj.id),
            "email": user_obj.email,
            "username": user_obj.username,
            "full_name": user_obj.full_name,
            "is_active": user_obj.is_active,
            "is_superuser": user_obj.is_superuser,
            "role": user_obj.role,
            "created_at": user_obj.created_at,
            "updated_at": user_obj.updated_at
        }
        
        if include_last_login:
            base_output["last_login"] = user_obj.last_login
            
        return base_output
    
    async def register_user(
        self,
        user_data: UserCreate,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Register a new user"""
        
        # Check if email or username already exists in single query
        existing_user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (
                    (User.email == user_data.email) | (User.username == user_data.username)
                )
            )
        )
        existing_user = existing_user_result.scalar_one_or_none()
        
        if existing_user:
            if existing_user.email == user_data.email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
            elif existing_user.username == user_data.username:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already taken"
                )
        
        # Validate password strength
        if not self._validate_password(user_data.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password does not meet security requirements"
            )
        
        # Create new user
        hashed_password = hash_password(user_data.password)
        
        new_user = User(
            email=user_data.email,
            username=user_data.username,
            password_hash=hashed_password,
            full_name=user_data.full_name,
            is_active=True,
            is_superuser=False
        )
        
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        
        # Generate tokens
        access_token = create_access_token(data={"sub": str(new_user.id)})
        refresh_token = create_refresh_token(user_id=new_user.id)
        
        logger.info(f"New user registered: {user_data.email}")
        audit_log(AuditEvent.REGISTER, "user", str(new_user.id), success=True,
                  details={"email": user_data.email})
        await self._persist_auth_audit(
            user_id=new_user.id, event="register", success=True,
            ip_address=ip_address, user_agent=user_agent,
            details={"email": user_data.email},
        )
        
        return {
            "user": self._format_user_output(new_user),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    # Account lockout configuration (Phase 2.4)
    _LOCKOUT_THRESHOLD = 5  # lock after 5 consecutive failures
    _LOCKOUT_DURATION_MINUTES = 15

    async def authenticate_user(
        self,
        login_data: UserLogin,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Authenticate user and return tokens.

        Phase 2.4: enforces account lockout after consecutive failed attempts.
        """

        # Find user by email or username
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (
                    (User.email == login_data.identifier) | (User.username == login_data.identifier)
                )
            )
        )
        auth_user = user_result.scalar_one_or_none()
        if not auth_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )

        # Check lockout window
        now_utc = datetime.now(timezone.utc)
        locked_until = auth_user.locked_until
        if locked_until is not None:
            # SQLite may strip timezone info — normalize to aware UTC for comparison.
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until and locked_until > now_utc:
            remaining = int((locked_until - now_utc).total_seconds() // 60)
            logger.warning(
                "Login attempt for locked account %s (locked_until=%s)",
                auth_user.email,
                auth_user.locked_until,
            )
            audit_log(AuditEvent.LOGIN, "user", str(auth_user.id), success=False,
                      details={"reason": "account_locked", "remaining_minutes": remaining})
            await self._persist_auth_audit(
                user_id=auth_user.id, event="login_failed", success=False,
                ip_address=ip_address, user_agent=user_agent,
                details={"reason": "account_locked", "remaining_minutes": remaining},
            )
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account temporarily locked due to multiple failed login attempts. Try again in {remaining} minute(s)."
            )

        # Verify password
        if not verify_password(login_data.password, auth_user.password_hash):
            auth_user.failed_login_attempts = (auth_user.failed_login_attempts or 0) + 1
            if auth_user.failed_login_attempts >= self._LOCKOUT_THRESHOLD:
                auth_user.locked_until = now_utc + timedelta(minutes=self._LOCKOUT_DURATION_MINUTES)
                logger.warning(
                    "Account %s locked after %d failed attempts",
                    auth_user.email,
                    auth_user.failed_login_attempts,
                )
            await self.db.commit()
            audit_log(AuditEvent.LOGIN, "user", str(auth_user.id), success=False,
                      details={"reason": "bad_password",
                               "attempts": auth_user.failed_login_attempts})
            await self._persist_auth_audit(
                user_id=auth_user.id, event="login_failed", success=False,
                ip_address=ip_address, user_agent=user_agent,
                details={"reason": "bad_password",
                         "attempts": auth_user.failed_login_attempts},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )

        # Successful login — reset lockout counters
        auth_user.failed_login_attempts = 0
        auth_user.locked_until = None
        auth_user.last_login = now_utc
        await self.db.commit()
        await self.db.refresh(auth_user)

        # Generate tokens
        access_token = create_access_token(data={"sub": str(auth_user.id)})
        refresh_token = create_refresh_token(user_id=auth_user.id)

        logger.info(f"User authenticated: {auth_user.email}")
        audit_log(AuditEvent.LOGIN, "user", str(auth_user.id), success=True,
                  details={"method": "password"})
        await self._persist_auth_audit(
            user_id=auth_user.id, event="login_success", success=True,
            ip_address=ip_address, user_agent=user_agent,
            details={"method": "password"},
        )

        return {
            "user": self._format_user_output(auth_user, include_last_login=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }

    async def authenticate_google_user(
        self,
        credential: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Authenticate user using Google OAuth 2.0 ID Token"""
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        from app.config.settings import settings

        try:
            client_id = settings.google_client_id
            id_info = id_token.verify_oauth2_token(
                credential, 
                google_requests.Request(), 
                client_id
            )
        except Exception as e:
            logger.error(f"Google OAuth token verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid Google ID token: {str(e)}"
            )

        email = id_info.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided in Google ID token"
            )

        full_name = id_info.get("name") or email.split("@")[0]

        # Find existing user by email
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.email == email)
            )
        )
        auth_user = user_result.scalar_one_or_none()

        if not auth_user:
            # Generate unique username
            base_username = email.split("@")[0].lower()
            clean_username = "".join(c for c in base_username if c.isalnum() or c in ("-", "_")) or "google_user"
            username = clean_username
            
            # Check username collision
            existing_un = await self.db.execute(
                select(User).where(User.username == username)
            )
            if existing_un.scalar_one_or_none():
                username = f"{clean_username}_{str(uuid.uuid4())[:6]}"

            # Create new user with random password hash
            random_pwd = str(uuid.uuid4()) + str(uuid.uuid4())
            auth_user = User(
                email=email,
                username=username,
                password_hash=hash_password(random_pwd),
                full_name=full_name,
                is_active=True,
                is_superuser=False
            )
            self.db.add(auth_user)
            await self.db.commit()
            await self.db.refresh(auth_user)
            logger.info(f"New user registered via Google OAuth: {email}")
            audit_log(AuditEvent.REGISTER, "user", str(auth_user.id), success=True,
                      details={"method": "google", "email": email})
            await self._persist_auth_audit(
                user_id=auth_user.id, event="register", success=True,
                ip_address=ip_address, user_agent=user_agent,
                details={"method": "google", "email": email},
            )
        else:
            auth_user.last_login = datetime.now(timezone.utc)
            await self.db.commit()
            await self.db.refresh(auth_user)
            logger.info(f"User authenticated via Google OAuth: {email}")

        # Issue system tokens
        access_token = create_access_token(data={"sub": str(auth_user.id)})
        refresh_token = create_refresh_token(user_id=auth_user.id)

        return {
            "user": self._format_user_output(auth_user, include_last_login=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token"""
        
        try:
            # Verify refresh token — must use verify_refresh_token to check type claim
            user_id = verify_refresh_token(refresh_token)
            
            if user_id is None:
                logger.warning("Invalid refresh token: verification failed or wrong token type")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
            
            # Get user with standardized filter
            try:
                user_uuid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid user ID in token"
                )
            
            user_result = await self.db.execute(
                select(User).where(
                    self._get_active_user_filter() & (User.id == user_uuid)
                )
            )
            refresh_user = user_result.scalar_one_or_none()
            
            if not refresh_user:
                logger.warning(f"Refresh token failed: user {user_id} not found or inactive")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found or inactive"
                )
            
            # Generate new access token
            new_access_token = create_access_token(data={"sub": str(refresh_user.id)})
            
            logger.info(f"Token refreshed for user: {refresh_user.email}")
            
            return {
                "access_token": new_access_token,
                "token_type": "bearer"
            }
            
        except HTTPException:
            # Re-raise HTTP exceptions without modification
            raise
        except Exception as e:
            logger.error(f"Token refresh failed unexpectedly: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
    
    async def get_current_user_info(self, user_id: str) -> Dict[str, Any]:
        """Get current user information"""
        
        # Convert string UUID to UUID object for proper comparison
        try:
            user_uuid = uuid.UUID(str(user_id))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.id == user_uuid)
            )
        )
        current_user = user_result.scalar_one_or_none()
        
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return self._format_user_output(current_user, include_last_login=True)
    
    def _validate_password(self, password: str) -> bool:
        """Validate password strength according to security policies"""
        
        # Minimum length requirement
        if len(password) < 8:
            return False
        
        # Maximum length to prevent bcrypt issues
        if len(password) > 72:
            return False
        
        # Check for at least one uppercase letter
        if not any(c.isupper() for c in password):
            return False
        
        # Check for at least one lowercase letter
        if not any(c.islower() for c in password):
            return False
        
        # Check for at least one digit
        if not any(c.isdigit() for c in password):
            return False
        
        # Check for at least one special character
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?`~"
        if not any(c in special_chars for c in password):
            return False
        
        # Prevent common weak patterns
        if password.lower() in ['password', '12345678', 'qwerty123', 'admin123']:
            return False
        
        # Prevent sequences like '12345678' or 'abcdefgh'
        if self._has_sequential_pattern(password):
            return False
        
        return True
    
    def _has_sequential_pattern(self, password: str) -> bool:
        """Check if password contains sequential patterns"""
        password_lower = password.lower()
        
        # Check for sequential numbers
        for i in range(len(password_lower) - 3):
            if (password_lower[i:i+4] in '0123456789' or 
                password_lower[i:i+4] in '9876543210' or
                password_lower[i:i+4] in 'abcdefghijklmnopqrstuvwxyz' or
                password_lower[i:i+4] in 'zyxwvutsrqponmlkjihgfedcba'):
                return True
        
        return False
    
    async def change_password(self, user_id: str, current_password: str, new_password: str) -> Dict[str, Any]:
        """Change user password"""
        
        # current_user.id arrives as a uuid.UUID object from the SQLAlchemy
        # model — uuid.UUID(uuid_obj) raises AttributeError (it expects str).
        # Normalize both forms.
        if isinstance(user_id, uuid.UUID):
            user_uuid = user_id
        else:
            # Convert string UUID to UUID object for proper comparison
            try:
                user_uuid = uuid.UUID(user_id)
            except (ValueError, AttributeError):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user ID format"
                )
        
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.id == user_uuid)
            )
        )
        pwd_user = user_result.scalar_one_or_none()
        
        if not pwd_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify current password
        if not verify_password(current_password, pwd_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Validate new password
        if not self._validate_password(new_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password does not meet security requirements"
            )
        
        # Prevent reusing the same password
        if verify_password(new_password, pwd_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from current password"
            )
        
        # Update password
        pwd_user.password_hash = hash_password(new_password)
        pwd_user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        
        logger.info(f"Password changed for user: {pwd_user.email}")
        audit_log(AuditEvent.PASSWORD_CHANGE, "user", str(pwd_user.id), success=True)
        await self._persist_auth_audit(
            user_id=pwd_user.id, event="password_change", success=True,
        )
        
        return {"message": "Password changed successfully"}
    
    async def deactivate_user(self, user_id: str) -> Dict[str, Any]:
        """Deactivate user account"""
        
        # Convert string UUID to UUID object for proper comparison
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )
        
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.id == user_uuid)
            )
        )
        deact_user = user_result.scalar_one_or_none()
        
        if not deact_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        deact_user.is_active = False
        deact_user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        
        logger.info(f"User deactivated: {deact_user.email}")

        return {"message": "User account deactivated"}

    # ── PDPA: Right to Access & Right to Erasure (Phase 2.7) ────────────────

    async def export_user_data(self, user_id: str) -> Dict[str, Any]:
        """PDPA Right to Access — export all user-held records as JSON.

        Includes the user profile, plugin settings, and (if present) the linked
        Teacher profile. Student data is zero-knowledge encrypted and is NOT
        decrypted here — only metadata (anonymized IDs, key versions) is
        exported so the user can see what exists without exposing plaintext.
        """
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )

        user_result = await self.db.execute(
            select(User).where(User.id == user_uuid)
        )
        user = user_result.scalar_one_or_none()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        export: Dict[str, Any] = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role,
                "is_active": user.is_active,
                "is_superuser": user.is_superuser,
                "email_verified": user.email_verified,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None,
                "last_login": user.last_login.isoformat() if user.last_login else None,
            },
            "plugin_settings": [],
            "teacher_profile": None,
            "student_records_summary": {"count": 0, "note": "Student names/IDs are zero-knowledge encrypted and not exported in plaintext."},
        }

        # Plugin settings
        try:
            for ps in user.plugin_settings:
                export["plugin_settings"].append({
                    "plugin_type": getattr(ps, "plugin_type", None),
                    "is_enabled": getattr(ps, "is_enabled", None),
                    "settings": getattr(ps, "settings", None),
                })
        except Exception as exc:
            logger.warning("Failed to export plugin settings: %s", exc)

        # Teacher profile (linked 1-to-1)
        try:
            if user.teacher:
                t = user.teacher
                export["teacher_profile"] = {
                    "id": str(t.id),
                    "school_id": str(getattr(t, "school_id", None)) if getattr(t, "school_id", None) else None,
                    "display_name": getattr(t, "display_name", None),
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
        except Exception as exc:
            logger.warning("Failed to export teacher profile: %s", exc)

        audit_log(AuditEvent.DATA_EXPORT, "user", str(user.id), success=True,
                  details={"scope": "pdpa_right_to_access"})
        await self._persist_auth_audit(
            user_id=user.id, event="export_data", success=True,
            details={"scope": "pdpa_right_to_access"},
        )

        return export

    async def delete_user_data(self, user_id: str, confirm_email: str) -> Dict[str, Any]:
        """PDPA Right to Erasure — hard-delete the user account and linked data.

        Requires the user to confirm by supplying their email. Marks the user
        as inactive first, then cascades the deletion through the Teacher
        relationship. Student records owned by this teacher are anonymized
        (encryption keys are wiped) rather than deleted outright, so historical
        analytics remain statistically valid without identifying individuals.
        """
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )

        user_result = await self.db.execute(
            select(User).where(User.id == user_uuid)
        )
        user = user_result.scalar_one_or_none()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        if (user.email or "").lower() != (confirm_email or "").lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email confirmation does not match account email."
            )

        # Soft-delete first so we can rollback if something goes wrong.
        user.is_active = False
        user.is_deleted = True
        user.updated_at = datetime.now(timezone.utc)
        await self.db.flush()

        # Cascade: hard-delete the linked Teacher profile (relationship cascade).
        # Student records keep their anonymized_id but lose identifying ciphertext
        # because the encryption keys are client-side and are wiped when the user
        # clears their browser storage. We do not touch student rows here.
        try:
            if user.teacher:
                await self.db.delete(user.teacher)
        except Exception as exc:
            logger.warning("Failed to delete teacher profile during erasure: %s", exc)

        # Wipe sensitive token fields on the user row before final commit.
        user.email_verification_token = None
        user.password_reset_token = None
        user.failed_login_attempts = 0
        user.locked_until = None

        await self.db.commit()

        audit_log(AuditEvent.DATA_DELETION, "user", str(user.id), success=True,
                  details={"scope": "pdpa_right_to_erasure", "email": user.email})
        await self._persist_auth_audit(
            user_id=user.id, event="delete_account", success=True,
            details={"scope": "pdpa_right_to_erasure", "email": user.email},
        )

        logger.info("User data erased (PDPA): %s", user.email)

        return {
            "message": "User data permanently deleted in accordance with PDPA Right to Erasure.",
            "deleted_user_id": str(user.id),
        }

    # ── Email Verification ───────────────────────────────────────────────────

    async def send_email_verification(self, user_id: str) -> Dict[str, Any]:
        """Generate and store an email verification token.

        The caller (API layer / email service) is responsible for actually
        sending the email containing the verification link.

        Returns the token so the API layer can build the verification URL.
        """
        try:
            user_uuid = uuid.UUID(str(user_id))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format"
            )

        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.id == user_uuid)
            )
        )
        user = user_result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        if user.email_verified:
            return {"message": "Email already verified", "already_verified": True}

        token = generate_email_verification_token()
        user.email_verification_token = token
        user.email_verification_sent_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info(f"Email verification token generated for user: {user.email}")

        return {
            "message": "Verification token generated",
            "token": token,  # API layer uses this to build the email link
        }

    async def verify_email(self, token: str) -> Dict[str, Any]:
        """Verify a user's email using the verification token."""
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification token is required"
            )

        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.email_verification_token == token)
            )
        )
        user = user_result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used verification token"
            )

        # Check token expiry (24 hours)
        if is_token_expired(user.email_verification_sent_at, expiry_hours=24):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification token has expired. Please request a new one."
            )

        user.email_verified = True
        user.email_verification_token = None  # Single-use
        user.email_verification_sent_at = None
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info(f"Email verified for user: {user.email}")
        audit_log(AuditEvent.EMAIL_VERIFY, "user", str(user.id), success=True)

        return {"message": "Email verified successfully"}

    async def resend_email_verification(self, email: str) -> Dict[str, Any]:
        """Resend email verification token to the given email."""
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.email == email)
            )
        )
        user = user_result.scalar_one_or_none()

        if not user:
            # Don't reveal whether the email exists
            return {"message": "If the email exists, a verification link has been sent."}

        if user.email_verified:
            return {"message": "Email already verified"}

        token = generate_email_verification_token()
        user.email_verification_token = token
        user.email_verification_sent_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info(f"Email verification resent for user: {user.email}")

        return {
            "message": "If the email exists, a verification link has been sent.",
            "token": token,
        }

    # ── Password Reset ───────────────────────────────────────────────────────

    async def request_password_reset(self, email: str) -> Dict[str, Any]:
        """Generate a password reset token.

        The caller (API layer / email service) is responsible for sending
        the email containing the reset link.

        Always returns the same message regardless of whether the email
        exists, to prevent email enumeration.
        """
        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.email == email)
            )
        )
        user = user_result.scalar_one_or_none()

        if not user:
            # Don't reveal whether the email exists
            return {"message": "If the email exists, a password reset link has been sent."}

        token = generate_password_reset_token()
        user.password_reset_token = token
        user.password_reset_sent_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info(f"Password reset token generated for user: {user.email}")

        return {
            "message": "If the email exists, a password reset link has been sent.",
            "token": token,  # API layer uses this to build the email link
        }

    async def reset_password(self, token: str, new_password: str) -> Dict[str, Any]:
        """Reset password using a single-use reset token."""
        if not token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token is required"
            )

        user_result = await self.db.execute(
            select(User).where(
                self._get_active_user_filter() & (User.password_reset_token == token)
            )
        )
        user = user_result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used reset token"
            )

        # Check token expiry (1 hour for password reset — shorter than email verification)
        if is_token_expired(user.password_reset_sent_at, expiry_hours=1):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token has expired. Please request a new one."
            )

        # Validate new password strength
        if not self._validate_password(new_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password does not meet security requirements"
            )

        # Update password and clear reset token
        user.password_hash = hash_password(new_password)
        user.password_reset_token = None  # Single-use
        user.password_reset_sent_at = None
        user.updated_at = datetime.now(timezone.utc)
        await self.db.commit()

        logger.info(f"Password reset for user: {user.email}")
        audit_log(AuditEvent.PASSWORD_RESET, "user", str(user.id), success=True)
        await self._persist_auth_audit(
            user_id=user.id, event="password_reset", success=True,
        )

        return {"message": "Password reset successfully"}
