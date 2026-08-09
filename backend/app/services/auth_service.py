"""
Authentication Service for SRO App V2
"""

import logging
from typing import Dict, Any
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
import uuid

from ..models.user import User
from ..schemas.user import UserCreate, UserLogin
from app.core.security import verify_password, hash_password, create_access_token, verify_token

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service for user management

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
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
    
    async def register_user(self, user_data: UserCreate) -> Dict[str, Any]:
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
        refresh_token = create_access_token(data={"sub": str(new_user.id)})
        
        logger.info(f"New user registered: {user_data.email}")
        
        return {
            "user": self._format_user_output(new_user),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    async def authenticate_user(self, login_data: UserLogin) -> Dict[str, Any]:
        """Authenticate user and return tokens"""
        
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
        
        # Verify password
        if not verify_password(login_data.password, auth_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Update last login with timezone-aware datetime
        auth_user.last_login = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(auth_user)
        
        # Generate tokens
        access_token = create_access_token(data={"sub": str(auth_user.id)})
        refresh_token = create_access_token(data={"sub": str(auth_user.id)})
        
        logger.info(f"User authenticated: {auth_user.email}")
        
        return {
            "user": self._format_user_output(auth_user, include_last_login=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }

    async def authenticate_google_user(self, credential: str) -> Dict[str, Any]:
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
        else:
            auth_user.last_login = datetime.now(timezone.utc)
            await self.db.commit()
            await self.db.refresh(auth_user)
            logger.info(f"User authenticated via Google OAuth: {email}")

        # Issue system tokens
        access_token = create_access_token(data={"sub": str(auth_user.id)})
        refresh_token = create_access_token(data={"sub": str(auth_user.id)})

        return {
            "user": self._format_user_output(auth_user, include_last_login=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token"""
        
        try:
            # Verify refresh token
            token_data = verify_token(refresh_token)
            
            if token_data.user_id is None:
                logger.warning("Invalid refresh token: no user_id found")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
            
            # Get user with standardized filter
            # Convert user_id to UUID if it's a string
            try:
                user_uuid = uuid.UUID(token_data.user_id) if isinstance(token_data.user_id, str) else token_data.user_id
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
                logger.warning(f"Refresh token failed: user {token_data.user_id} not found or inactive")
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
