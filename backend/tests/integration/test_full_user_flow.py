"""
Test full user flow end-to-end integration
"""

from httpx import AsyncClient
from fastapi import status


class TestFullUserFlow:
    """Test complete user workflow from registration to document processing"""
    
    async def test_complete_user_workflow(self, client: AsyncClient, sample_text_file: bytes):
        """Test complete user workflow: register -> login -> create project -> upload document"""
        
        # Step 1: Register new user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "flowtest@example.com",
                "username": "flowtest",
                "full_name": "Flow Test User",
                "password": "FlowTest1!"
            }
        )
        
        assert register_response.status_code == status.HTTP_201_CREATED
        register_data = register_response.json()
        access_token = register_data["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        # Step 2: Get current user info
        me_response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert me_response.status_code == status.HTTP_200_OK
        user_data = me_response.json()
        assert user_data["email"] == "flowtest@example.com"
        
        # Step 3: Create a project
        project_response = await client.post(
            "/api/v1/projects/",
            headers=auth_headers,
            json={
                "name": "Flow Test Project",
                "description": "A project for testing complete flow",
                "plugin_type": "kru",
                "settings": {}
            }
        )
        
        assert project_response.status_code == status.HTTP_201_CREATED
        project_data = project_response.json()
        project_id = project_data["id"]
        
        # Step 4: Get projects list
        projects_response = await client.get("/api/v1/projects/", headers=auth_headers)
        assert projects_response.status_code == status.HTTP_200_OK
        projects_data = projects_response.json()
        assert len(projects_data["projects"]) >= 1
        assert projects_data["projects"][0]["id"] == project_id
        
        # Step 5: Upload a document
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": project_id}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert upload_response.status_code == status.HTTP_201_CREATED
        document_data = upload_response.json()
        document_id = document_data["id"]
        
        # Step 6: Get documents list
        documents_response = await client.get("/api/v1/documents/", headers=auth_headers)
        assert documents_response.status_code == status.HTTP_200_OK
        documents_data = documents_response.json()
        assert len(documents_data["documents"]) >= 1
        
        # Step 7: Get document details
        document_detail_response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        assert document_detail_response.status_code == status.HTTP_200_OK
        document_detail = document_detail_response.json()
        assert document_detail["id"] == document_id
        
        # Step 8: Get project statistics
        project_stats_response = await client.get(
            f"/api/v1/projects/{project_id}/statistics",
            headers=auth_headers
        )
        assert project_stats_response.status_code == status.HTTP_200_OK
        project_stats = project_stats_response.json()
        assert project_stats["documents_count"] >= 1
        
        # Step 9: Get user profile with statistics
        profile_response = await client.get("/api/v1/users/me/profile", headers=auth_headers)
        assert profile_response.status_code == status.HTTP_200_OK
        profile_data = profile_response.json()
        assert profile_data["statistics"]["projects_count"] >= 1
        assert profile_data["statistics"]["documents_count"] >= 1
        
        # Step 10: Logout
        logout_response = await client.post("/api/v1/auth/logout", headers=auth_headers)
        assert logout_response.status_code == status.HTTP_200_OK
    
    async def test_user_project_document_permissions(self, client: AsyncClient, sample_text_file: bytes):
        """Test that users can only access their own projects and documents"""
        
        # Create first user
        user1_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user1@example.com",
                "username": "user1",
                "full_name": "User One",
                "password": "UserPass123!"
            }
        )
        
        user1_token = user1_response.json()["access_token"]
        user1_headers = {"Authorization": f"Bearer {user1_token}"}
        
        # Create second user
        user2_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user2@example.com",
                "username": "user2",
                "full_name": "User Two",
                "password": "UserPass123!"
            }
        )
        
        user2_token = user2_response.json()["access_token"]
        user2_headers = {"Authorization": f"Bearer {user2_token}"}
        
        # User 1 creates a project
        project1_response = await client.post(
            "/api/v1/projects/",
            headers=user1_headers,
            json={
                "name": "User1 Project",
                "description": "Project for user 1",
                "plugin_type": "kru",
                "settings": {}
            }
        )
        
        project1_id = project1_response.json()["id"]
        
        # User 1 uploads a document
        files = {"file": ("user1.txt", sample_text_file, "text/plain")}
        data = {"project_id": project1_id}
        
        doc1_response = await client.post(
            "/api/v1/documents/upload",
            headers=user1_headers,
            files=files,
            data=data
        )
        
        doc1_id = doc1_response.json()["id"]
        
        # User 2 tries to access User 1's project (should fail)
        project_access_response = await client.get(
            f"/api/v1/projects/{project1_id}",
            headers=user2_headers
        )
        assert project_access_response.status_code == status.HTTP_404_NOT_FOUND
        
        # User 2 tries to access User 1's document (should fail)
        doc_access_response = await client.get(
            f"/api/v1/documents/{doc1_id}",
            headers=user2_headers
        )
        assert doc_access_response.status_code == status.HTTP_404_NOT_FOUND
        
        # User 1 can still access their own resources
        assert await client.get(f"/api/v1/projects/{project1_id}", headers=user1_headers)
        assert await client.get(f"/api/v1/documents/{doc1_id}", headers=user1_headers)
    
    async def test_token_refresh_flow(self, client: AsyncClient):
        """Test token refresh workflow"""
        
        # Register and login
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "refresh@example.com",
                "username": "refreshuser",
                "full_name": "Refresh User",
                "password": "RefreshPass123!"
            }
        )
        
        refresh_token = register_response.json()["refresh_token"]
        
        # Use access token until it expires (simulate)
        # In real test, you'd wait for token to expire or use a short-lived token
        
        # Refresh the token
        refresh_response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        
        assert refresh_response.status_code == status.HTTP_200_OK
        new_access_token = refresh_response.json()["access_token"]
        new_headers = {"Authorization": f"Bearer {new_access_token}"}
        
        # Use new token to access protected endpoint
        me_response = await client.get("/api/v1/auth/me", headers=new_headers)
        assert me_response.status_code == status.HTTP_200_OK
        assert me_response.json()["email"] == "refresh@example.com"
    
    async def test_password_change_flow(self, client: AsyncClient):
        """Test password change workflow"""
        
        # Register user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "password@example.com",
                "username": "passworduser",
                "full_name": "Password User",
                "password": "OldPass123!"
            }
        )
        
        access_token = register_response.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {access_token}"}
        
        # Change password (endpoint takes query params)
        change_response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            params={
                "current_password": "OldPass123!",
                "new_password": "NewPass123!"
            }
        )
        
        assert change_response.status_code == status.HTTP_200_OK
        
        # Login with new password
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "password@example.com",
                "password": "NewPass123!"
            }
        )
        
        assert login_response.status_code == status.HTTP_200_OK
        
        # Try login with old password (should fail)
        old_login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "password@example.com",
                "password": "OldPass123!"
            }
        )
        
        assert old_login_response.status_code == status.HTTP_401_UNAUTHORIZED
