"""
Test authentication endpoints
"""

from httpx import AsyncClient
from fastapi import status


class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    async def test_register_user_success(self, client: AsyncClient):
        """Test successful user registration"""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "full_name": "New User",
                "password": "Test123!"
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["user"]["email"] == "newuser@example.com"
        assert data["user"]["username"] == "newuser"
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_register_user_duplicate_email(self, client: AsyncClient):
        """Test registration with duplicate email"""
        # First register a user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "duplicate@example.com",
                "username": "duplicate",
                "full_name": "Duplicate User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Then try to register with same email
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "duplicate@example.com",
                "username": "different",
                "full_name": "Different User",
                "password": "Test123!"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_json = response.json()
        assert "Email already registered" in response_json.get("detail", response_json.get("error", ""))
    
    async def test_register_user_duplicate_username(self, client: AsyncClient):
        """Test registration with duplicate username"""
        # First register a user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "username@example.com",
                "username": "duplicateuser",
                "full_name": "Username User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Then try to register with same username
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "different@example.com",
                "username": "duplicateuser",
                "full_name": "Different User",
                "password": "Test123!"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_json = response.json()
        assert "Username already taken" in response_json.get("detail", response_json.get("error", ""))
    
    async def test_register_user_weak_password(self, client: AsyncClient):
        """Test registration with weak password.

        Password strength is enforced by the UserCreate schema (Pydantic
        validator: >=8 chars + upper/lower/digit) -> 422, not a 400 from the
        service layer.
        """
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "weak@example.com",
                "username": "weakuser",
                "full_name": "Weak User",
                "password": "weak"  # < 8 chars
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

        # A 9-char password missing an uppercase letter also fails validation.
        response2 = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "weak2@example.com",
                "username": "weakuser2",
                "full_name": "Weak User 2",
                "password": "weakpass1"
            }
        )
        assert response2.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    async def test_login_success(self, client: AsyncClient):
        """Test successful login"""
        # First register a user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "logintest123@example.com",
                "username": "logintest123",
                "full_name": "Login Test User",
                "password": "Test123!"
            }
        )
        print(f"Register status: {register_response.status_code}")
        if register_response.status_code != 201:
            print(f"Register response: {register_response.json()}")
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Then login with that user
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "logintest123@example.com",
                "password": "Test123!"
            }
        )
        print(f"Login response status: {response.status_code}")
        print(f"Login response: {response.json()}")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["user"]["email"] == "logintest123@example.com"
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        # Role must be present so the frontend can gate admin surfaces
        # (sidebar "Administration" section). New users default to 'teacher'.
        assert "role" in data["user"]
        assert data["user"]["role"] == "teacher"
    
    async def test_login_with_username(self, client: AsyncClient):
        """Test login with username instead of email"""
        # First register a user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "usernametest@example.com",
                "username": "usernametest",
                "full_name": "Username Test User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Then login with username
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "usernametest",
                "password": "Test123!"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["user"]["username"] == "usernametest"
    
    async def test_login_invalid_credentials(self, client: AsyncClient):
        """Test login with invalid credentials"""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "nonexistent@example.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        response_json = response.json()
        print(f"Login invalid credentials response: {response_json}")
        assert "Invalid credentials" in response_json.get("detail", response_json.get("error", ""))
    
    async def test_login_wrong_password(self, client: AsyncClient):
        """Test login with correct email but wrong password"""
        # First register a user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrongpass@example.com",
                "username": "wrongpass",
                "full_name": "Wrong Pass User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Then try login with wrong password
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "wrongpass@example.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        response_json = response.json()
        assert "Invalid credentials" in response_json.get("detail", response_json.get("error", ""))
    
    async def test_refresh_token_success(self, client: AsyncClient):
        """Test successful token refresh"""
        # First register and login to get refresh token
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "refresh@example.com",
                "username": "refresh",
                "full_name": "Refresh User",
                "password": "Test123!"
            }
        )
        print(f"Refresh test - Register status: {register_response.status_code}")
        if register_response.status_code != 201:
            print(f"Refresh test - Register response: {register_response.json()}")
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "refresh@example.com",
                "password": "Test123!"
            }
        )
        
        print(f"Login response status: {login_response.status_code}")
        print(f"Login response: {login_response.json()}")
        
        refresh_token = login_response.json()["refresh_token"]
        
        # Now refresh the token
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_refresh_token_invalid(self, client: AsyncClient):
        """Test refresh with invalid token"""
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid_token"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        response_json = response.json()
        assert "Invalid refresh token" in response_json.get("detail", response_json.get("error", ""))
    
    async def test_get_current_user(self, client: AsyncClient):
        """Test getting current user info"""
        # First register and login to get auth headers
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "current@example.com",
                "username": "current",
                "full_name": "Current User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "current@example.com",
                "password": "Test123!"
            }
        )
        print(f"Get current user - Login status: {login_response.status_code}")
        if login_response.status_code != 200:
            print(f"Get current user - Login response: {login_response.json()}")
        access_token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        response = await client.get(
            "/api/v1/auth/me",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == "current@example.com"
        assert data["username"] == "current"
        assert data["full_name"] == "Current User"
        # /auth/me must expose `role` so the frontend can role-gate admin
        # surfaces (sidebar "Administration" section). Defaults to 'teacher'.
        assert "role" in data
        assert data["role"] == "teacher"
    
    async def test_get_current_user_unauthorized(self, client: AsyncClient):
        """Test getting current user without authentication"""
        response = await client.get("/api/v1/auth/me")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    async def test_logout_success(self, client: AsyncClient):
        """Test successful logout"""
        # First register and login to get auth headers
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "logout@example.com",
                "username": "logout",
                "full_name": "Logout User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "logout@example.com",
                "password": "Test123!"
            }
        )
        access_token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        response = await client.post(
            "/api/v1/auth/logout",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Successfully logged out"
    
    async def test_change_password_success(self, client: AsyncClient):
        """Test successful password change"""
        # First register and login to get auth headers
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "changepass@example.com",
                "username": "changepass",
                "full_name": "Change Pass User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "changepass@example.com",
                "password": "Test123!"
            }
        )
        access_token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        # The change-password endpoint takes current_password/new_password as
        # query params (unannotated str args in FastAPI).
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            params={
                "current_password": "Test123!",
                "new_password": "NewPass123!"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Password changed successfully"
    
    async def test_change_password_wrong_current(self, client: AsyncClient):
        """Test password change with wrong current password"""
        # First register and login to get auth headers
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrongcurrent@example.com",
                "username": "wrongcurrent",
                "full_name": "Wrong Current User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "wrongcurrent@example.com",
                "password": "Test123!"
            }
        )
        access_token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            params={
                "current_password": "wrongpassword",
                "new_password": "NewPassword123!"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Current password is incorrect" in response.json()["detail"]
    
    async def test_change_password_weak_new(self, client: AsyncClient):
        """Test password change with weak new password"""
        # First register and login to get auth headers
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "weaknew@example.com",
                "username": "weaknew",
                "full_name": "Weak New User",
                "password": "Test123!"
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "weaknew@example.com",
                "password": "Test123!"
            }
        )
        access_token = login_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            params={
                "current_password": "Test123!",
                "new_password": "weak"
            }
        )
        
        assert response.status_code in (400, 422)  # schema or service rejection
        assert "password" in str(response.json().get("detail", "")).lower()
