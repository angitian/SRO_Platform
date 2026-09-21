"""
Test authentication service
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserLogin


class TestAuthService:
    """Test authentication service"""
    
    async def test_register_user_success(self, db_session: AsyncSession):
        """Test successful user registration"""
        auth_service = AuthService(db_session)
        
        user_data = UserCreate(
            email="newuser@example.com",
            username="newuser",
            full_name="New User",
            password="NewPass123!"
        )
        
        result = await auth_service.register_user(user_data)
        
        assert result["user"]["email"] == "newuser@example.com"
        assert result["user"]["username"] == "newuser"
        assert "access_token" in result
        assert "refresh_token" in result
        assert result["token_type"] == "bearer"
    
    async def test_register_user_duplicate_email(self, db_session: AsyncSession, test_user: dict):
        """Test registration with duplicate email"""
        auth_service = AuthService(db_session)
        
        user_data = UserCreate(
            email=test_user["email"],
            username="different",
            full_name="Different User",
            password="Test123!"
        )
        
        with pytest.raises(Exception) as exc_info:
            await auth_service.register_user(user_data)
        
        assert "Email already registered" in str(exc_info.value)
    
    async def test_register_user_weak_password(self, db_session: AsyncSession):
        """Test registration with weak password.

        Password strength is enforced by the UserCreate schema (Pydantic
        validator: >=8 chars + upper/lower/digit), so constructing a weak
        UserCreate raises ValidationError before the service layer is reached.
        """
        with pytest.raises(Exception) as exc_info:
            UserCreate(
                email="weak@example.com",
                username="weakuser",
                full_name="Weak User",
                password="weak"  # < 8 chars
            )

        # Pydantic v2 ValidationError message contains the field + reason.
        assert "password" in str(exc_info.value).lower()
        assert "at least 8" in str(exc_info.value).lower()
    
    async def test_authenticate_user_success(self, db_session: AsyncSession, test_user: dict):
        """Test successful user authentication"""
        auth_service = AuthService(db_session)
        
        login_data = UserLogin(
            identifier=test_user["email"],
            password=test_user["password"]
        )
        
        result = await auth_service.authenticate_user(login_data)
        
        assert result["user"]["email"] == test_user["email"]
        assert "access_token" in result
        assert "refresh_token" in result
    
    async def test_authenticate_user_invalid_credentials(self, db_session: AsyncSession):
        """Test authentication with invalid credentials"""
        auth_service = AuthService(db_session)
        
        login_data = UserLogin(
            identifier="nonexistent@example.com",
            password="wrongpassword"
        )
        
        with pytest.raises(Exception) as exc_info:
            await auth_service.authenticate_user(login_data)
        
        assert "Invalid credentials" in str(exc_info.value)
    
    async def test_get_current_user_info(self, db_session: AsyncSession, test_user: dict):
        """Test getting current user info"""
        auth_service = AuthService(db_session)
        
        result = await auth_service.get_current_user_info(test_user["id"])
        
        assert result["email"] == test_user["email"]
        assert result["username"] == test_user["username"]
    
    async def test_change_password_success(self, db_session: AsyncSession, test_user: dict):
        """Test successful password change"""
        auth_service = AuthService(db_session)
        
        result = await auth_service.change_password(
            user_id=test_user["id"],
            current_password=test_user["password"],
            new_password="NewPassword123!"
        )
        
        assert result["message"] == "Password changed successfully"
    
    async def test_change_password_wrong_current(self, db_session: AsyncSession, test_user: dict):
        """Test password change with wrong current password"""
        auth_service = AuthService(db_session)
        
        with pytest.raises(Exception) as exc_info:
            await auth_service.change_password(
                user_id=test_user["id"],
                current_password="wrongpassword",
                new_password="NewPassword123!"
            )
        
        assert "Current password is incorrect" in str(exc_info.value)
