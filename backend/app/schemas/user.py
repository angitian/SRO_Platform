"""
User Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional
from datetime import datetime
from uuid import UUID

from .base import BaseSchema


class UserBase(BaseModel):
    """Base user schema with common fields"""
    
    email: EmailStr = Field(..., description="User's email address")
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    full_name: str = Field(..., min_length=1, max_length=100, description="Full name")
    
    @validator('username')
    def validate_username(cls, v):
        """Validate username format"""
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username must contain only alphanumeric characters, hyphens, and underscores')
        return v.lower()


class UserCreate(UserBase):
    """Schema for creating a new user"""
    
    password: str = Field(..., min_length=8, max_length=128, description="Password")
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserUpdate(BaseModel):
    """Schema for updating user information"""
    
    email: Optional[EmailStr] = Field(None, description="User's email address")
    username: Optional[str] = Field(None, min_length=3, max_length=50, description="Username")
    full_name: Optional[str] = Field(None, min_length=1, max_length=100, description="Full name")
    is_active: Optional[bool] = Field(None, description="Account active status")
    
    @validator('username')
    def validate_username(cls, v):
        """Validate username format if provided"""
        if v is not None:
            if not v.replace('_', '').replace('-', '').isalnum():
                raise ValueError('Username must contain only alphanumeric characters, hyphens, and underscores')
            return v.lower()
        return v


class UserLogin(BaseModel):
    """Schema for user login"""
    
    identifier: str = Field(..., description="Username or email")
    password: str = Field(..., description="Password")


class GoogleLoginRequest(BaseModel):
    """Schema for Google OAuth login request containing ID Token"""
    credential: str = Field(..., description="Google OAuth 2.0 ID Token")



class UserRead(BaseSchema):
    """Schema for reading user information"""
    
    email: str = Field(..., description="User's email address")
    username: str = Field(..., description="Username")
    full_name: str = Field(..., description="Full name")
    is_active: bool = Field(..., description="Account active status")
    is_superuser: bool = Field(..., description="Superuser status")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    onboarding_completed: bool = Field(default=False, description="Whether user has completed onboarding")
    persona: Optional[str] = Field(None, description="User's persona (teacher, researcher, both)")


class UserReadMinimal(BaseModel):
    """Minimal user schema for public display"""
    
    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    full_name: str = Field(..., description="Full name")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v)
        }


# Token Schemas
class TokenBase(BaseModel):
    """Base token schema"""
    
    token_type: str = Field("bearer", description="Token type")


class Token(TokenBase):
    """Schema for access token"""
    
    access_token: str = Field(..., description="JWT access token")
    expires_in: int = Field(..., description="Token expiration time in seconds")


class TokenData(BaseModel):
    """Schema for token data payload"""
    
    user_id: Optional[UUID] = Field(None, description="User ID from token")
    username: Optional[str] = Field(None, description="Username from token")
    is_superuser: bool = Field(False, description="Superuser status from token")


class RefreshToken(BaseModel):
    """Schema for refresh token request.

    Phase 2.1: `refresh_token` is optional in the body to support cookie-based
    refresh. When omitted, the endpoint reads it from the httpOnly cookie.
    """

    refresh_token: Optional[str] = Field(None, description="Refresh token (optional when using cookie auth)")


class PasswordChange(BaseModel):
    """Schema for password change"""
    
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, max_length=128, description="New password")
    
    @validator('new_password')
    def validate_new_password(cls, v):
        """Validate new password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class PasswordReset(BaseModel):
    """Schema for password reset request"""
    
    email: EmailStr = Field(..., description="Email address for password reset")
