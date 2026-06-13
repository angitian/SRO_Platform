"""
Test user management endpoints
"""

from httpx import AsyncClient
from fastapi import status


class TestUserEndpoints:
    """Test user management endpoints"""
    
    async def test_get_users_admin_success(self, client: AsyncClient, admin_auth_headers: dict):
        """Test getting users list as admin"""
        response = await client.get(
            "/api/v1/users/",
            headers=admin_auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "users" in data
        assert "pagination" in data
        assert isinstance(data["users"], list)
    
    async def test_get_users_unauthorized(self, client: AsyncClient, auth_headers: dict):
        """Test getting users list as regular user (should fail)"""
        response = await client.get(
            "/api/v1/users/",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    async def test_search_users_success(self, client: AsyncClient, auth_headers: dict, test_user: dict):
        """Test searching users"""
        response = await client.get(
            f"/api/v1/users/search?query={test_user['username']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "users" in data
        assert isinstance(data["users"], list)
    
    async def test_get_my_profile_success(self, client: AsyncClient, auth_headers: dict, test_user: dict):
        """Test getting current user profile"""
        response = await client.get(
            "/api/v1/users/me/profile",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == test_user["email"]
        assert data["username"] == test_user["username"]
        assert "statistics" in data
    
    async def test_get_user_by_id_success(self, client: AsyncClient, auth_headers: dict, test_user: dict):
        """Test getting user by ID (own profile)"""
        response = await client.get(
            f"/api/v1/users/{test_user['id']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == test_user["id"]
        assert data["email"] == test_user["email"]
    
    async def test_get_user_by_id_access_denied(self, client: AsyncClient, auth_headers: dict, create_user):
        """Test getting another user's profile (should fail)"""
        other_user = await create_user("other@example.com", "otheruser", "OtherPass123!")
        
        response = await client.get(
            f"/api/v1/users/{other_user['id']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    async def test_update_user_success(self, client: AsyncClient, auth_headers: dict, test_user: dict):
        """Test updating user profile"""
        response = await client.put(
            f"/api/v1/users/{test_user['id']}",
            headers=auth_headers,
            json={
                "full_name": "Updated Name",
                "email": "updated@example.com"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["email"] == "updated@example.com"
    
    async def test_update_user_duplicate_email(self, client: AsyncClient, auth_headers: dict, create_user):
        """Test updating user with duplicate email"""
        other_user = await create_user("other@example.com", "otheruser", "OtherPass123!")
        
        response = await client.put(
            f"/api/v1/users/{other_user['id']}",
            headers=auth_headers,
            json={"email": "test@example.com"}  # Assuming test_user has this email
        )
        
        # This should fail if trying to use another user's email
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN]
    
    async def test_delete_user_admin_success(self, client: AsyncClient, admin_auth_headers: dict, create_user):
        """Test deleting user as admin"""
        user_to_delete = await create_user("delete@example.com", "deleteuser", "DeletePass123!")
        
        response = await client.delete(
            f"/api/v1/users/{user_to_delete['id']}",
            headers=admin_auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "User deleted successfully"
    
    async def test_delete_user_unauthorized(self, client: AsyncClient, auth_headers: dict, create_user):
        """Test deleting user as regular user (should fail)"""
        user_to_delete = await create_user("delete@example.com", "deleteuser", "DeletePass123!")
        
        response = await client.delete(
            f"/api/v1/users/{user_to_delete['id']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    async def test_get_user_statistics_success(self, client: AsyncClient, auth_headers: dict, test_user: dict):
        """Test getting user statistics"""
        response = await client.get(
            f"/api/v1/users/{test_user['id']}/statistics",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "statistics" in data
        assert "projects_count" in data["statistics"]
        assert "documents_count" in data["statistics"]
        assert "sros_count" in data["statistics"]
