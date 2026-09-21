"""
Test project management endpoints
"""

from httpx import AsyncClient
from fastapi import status


class TestProjectEndpoints:
    """Test project management endpoints"""
    
    async def test_get_projects_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting projects list"""
        response = await client.get(
            "/api/v1/projects/",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "projects" in data
        assert "pagination" in data
        assert isinstance(data["projects"], list)
        assert len(data["projects"]) >= 1
    
    async def test_create_project_success(self, client: AsyncClient, auth_headers: dict):
        """Test creating a new project"""
        response = await client.post(
            "/api/v1/projects/",
            headers=auth_headers,
            json={
                "name": "New Test Project",
                "description": "A new test project",
                "plugin_type": "kru",  # PluginType.KRU.value
                "settings": {}
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "New Test Project"
        assert data["plugin_type"] == "kru"
        assert data["status"] == "active"
    
    async def test_create_project_duplicate_name(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test creating project with duplicate name"""
        response = await client.post(
            "/api/v1/projects/",
            headers=auth_headers,
            json={
                "name": test_project["name"],
                "description": "Duplicate project",
                "plugin_type": "kru",
                "settings": {}
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Project with this name already exists" in response.json()["detail"]
    
    async def test_get_project_by_id_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting project by ID"""
        response = await client.get(
            f"/api/v1/projects/{test_project['id']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == test_project["id"]
        assert data["name"] == test_project["name"]
    
    async def test_get_project_by_id_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test getting non-existent project"""
        response = await client.get(
            "/api/v1/projects/00000000-0000-0000-0000-000000000000",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Project not found" in response.json()["detail"]
    
    async def test_update_project_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test updating project"""
        response = await client.put(
            f"/api/v1/projects/{test_project['id']}",
            headers=auth_headers,
            json={
                "name": "Updated Project Name",
                "description": "Updated description"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Updated Project Name"
        assert data["description"] == "Updated description"
    
    async def test_delete_project_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test deleting project"""
        response = await client.delete(
            f"/api/v1/projects/{test_project['id']}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Project deleted successfully"
    
    async def test_get_project_statistics_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting project statistics"""
        response = await client.get(
            f"/api/v1/projects/{test_project['id']}/statistics",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "project_id" in data
        assert "project_name" in data
        assert "documents_count" in data
        assert "sros_count" in data
        assert "processing_status_breakdown" in data
    
    async def test_search_projects_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test searching projects"""
        response = await client.get(
            f"/api/v1/projects/search?query={test_project['name'][:5]}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "projects" in data
        assert isinstance(data["projects"], list)
    
    async def test_get_projects_with_filters(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting projects with filters"""
        response = await client.get(
            f"/api/v1/projects/?plugin_type={test_project['plugin_type']}&status=ACTIVE",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "projects" in data
        assert "pagination" in data
