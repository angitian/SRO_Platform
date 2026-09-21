"""
Test document management endpoints
"""

import uuid

from httpx import AsyncClient
from fastapi import status


class TestDocumentEndpoints:
    """Test document management endpoints"""
    
    async def test_get_documents_success(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting documents list"""
        response = await client.get(
            "/api/v1/documents/",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "documents" in data
        assert "pagination" in data
        assert isinstance(data["documents"], list)
    
    async def test_upload_document_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test successful document upload"""
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        result = response.json()
        assert result["original_filename"] == "test.txt"
        assert result["project_id"] == test_project["id"]
        assert result["processing_status"] == "uploaded"
    
    async def test_upload_pdf_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_pdf_file: bytes):
        """Test uploading PDF file"""
        files = {"file": ("test.pdf", sample_pdf_file, "application/pdf")}
        data = {"project_id": test_project["id"]}
        
        response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        result = response.json()
        assert result["original_filename"] == "test.pdf"
        assert result["project_id"] == test_project["id"]
    
    async def test_upload_document_invalid_project(self, client: AsyncClient, auth_headers: dict, sample_text_file: bytes):
        """Test uploading to non-existent project"""
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": "00000000-0000-0000-0000-000000000000"}
        
        response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Project not found" in response.json()["detail"]
    
    async def test_upload_document_unauthorized_project(self, client: AsyncClient, auth_headers: dict, create_project, sample_text_file: bytes):
        """Test uploading to project user doesn't have access to"""
        # Create a project for a different user. Use a real random uuid —
        # the fixed all-zero uuid (int==1) trips a SQLite Uuid column quirk.
        other_user_id = str(uuid.uuid4())
        other_project = await create_project("Other Project", other_user_id)
        
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": other_project["id"]}
        
        response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    async def test_get_document_by_id_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test getting document by ID"""
        # First upload a document
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        document_id = upload_response.json()["id"]
        
        # Now get the document
        response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == document_id
        assert data["original_filename"] == "test.txt"
    
    async def test_get_document_by_id_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test getting non-existent document"""
        response = await client.get(
            "/api/v1/documents/00000000-0000-0000-0000-000000000000",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Document not found" in response.json()["detail"]
    
    async def test_update_document_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test updating document metadata"""
        # First upload a document
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        document_id = upload_response.json()["id"]
        
        # Now update the document
        response = await client.put(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers,
            json={
                "processing_status": "processing",
                "metadata": {"test": "metadata"}
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["processing_status"] == "processing"
        assert data["metadata"]["test"] == "metadata"
    
    async def test_delete_document_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test deleting document"""
        # First upload a document
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        document_id = upload_response.json()["id"]
        
        # Now delete the document
        response = await client.delete(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"] == "Document deleted successfully"
    
    async def test_get_document_chunks_success(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test getting document chunks"""
        # First upload a document
        files = {"file": ("test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        document_id = upload_response.json()["id"]
        
        # Now get chunks (will be empty for new document)
        response = await client.get(
            f"/api/v1/documents/{document_id}/chunks",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "document_id" in data
        assert "chunks" in data
        assert "pagination" in data
        assert isinstance(data["chunks"], list)
    
    async def test_get_document_statistics_success(self, client: AsyncClient, auth_headers: dict):
        """Test getting document statistics"""
        response = await client.get(
            "/api/v1/documents/statistics/overview",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "total_documents" in data
        assert "processing_status_breakdown" in data
    
    async def test_get_documents_with_filters(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test getting documents with filters"""
        response = await client.get(
            f"/api/v1/documents/?project_id={test_project['id']}&processing_status=UPLOADED",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "documents" in data
        assert "pagination" in data
