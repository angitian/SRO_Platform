"""
Test document processing integration
"""

from httpx import AsyncClient
from fastapi import status


class TestDocumentProcessing:
    """Test document processing workflow integration"""
    
    async def test_document_upload_processing_flow(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test complete document upload and processing flow"""
        
        # Step 1: Upload document
        files = {"file": ("processing_test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert upload_response.status_code == status.HTTP_201_CREATED
        document_data = upload_response.json()
        document_id = document_data["id"]
        assert document_data["processing_status"] == "uploaded"
        
        # Step 2: Get document details immediately after upload
        detail_response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert detail_response.status_code == status.HTTP_200_OK
        detail_data = detail_response.json()
        assert detail_data["processing_status"] == "uploaded"
        
        # Step 3: Get document chunks (should be empty initially)
        chunks_response = await client.get(
            f"/api/v1/documents/{document_id}/chunks",
            headers=auth_headers
        )
        
        assert chunks_response.status_code == status.HTTP_200_OK
        chunks_data = chunks_response.json()
        assert chunks_data["document_id"] == document_id
        assert len(chunks_data["chunks"]) == 0  # No chunks yet
        
        # Step 4: Update document status to simulate processing
        update_response = await client.put(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers,
            json={
                "processing_status": "processing",
                "metadata": {"processing_started": True}
            }
        )
        
        assert update_response.status_code == status.HTTP_200_OK
        update_data = update_response.json()
        assert update_data["processing_status"] == "processing"
        
        # Step 5: Simulate processing completion
        complete_response = await client.put(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers,
            json={
                "processing_status": "completed",
                "metadata": {
                    "processing_completed": True,
                    "chunks_created": 3,
                    "extraction_confidence": 0.85
                }
            }
        )
        
        assert complete_response.status_code == status.HTTP_200_OK
        complete_data = complete_response.json()
        assert complete_data["processing_status"] == "completed"
        
        # Step 6: Get project statistics to see updated counts
        stats_response = await client.get(
            f"/api/v1/projects/{test_project['id']}/statistics",
            headers=auth_headers
        )
        
        assert stats_response.status_code == status.HTTP_200_OK
        stats_data = stats_response.json()
        assert stats_data["documents_count"] >= 1
    
    async def test_multiple_document_uploads(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes, sample_pdf_file: bytes):
        """Test uploading multiple documents to the same project"""
        
        document_ids = []
        
        # Upload multiple documents. Content must differ per file — the
        # upload endpoint dedups by sha256(file_hash), so two identical files
        # collapse into one row (intentional re-entrant behavior).
        second_text = sample_text_file + b"\nsecond document content"
        for i, (filename, content, content_type) in enumerate([
            ("doc1.txt", sample_text_file, "text/plain"),
            ("doc2.txt", second_text, "text/plain"),
            ("doc1.pdf", sample_pdf_file, "application/pdf")
        ]):
            files = {"file": (filename, content, content_type)}
            data = {"project_id": test_project["id"]}
            
            response = await client.post(
                "/api/v1/documents/upload",
                headers=auth_headers,
                files=files,
                data=data
            )
            
            assert response.status_code == status.HTTP_201_CREATED
            doc_data = response.json()
            document_ids.append(doc_data["id"])
        
        # Verify all documents are listed
        docs_response = await client.get(
            f"/api/v1/documents/?project_id={test_project['id']}",
            headers=auth_headers
        )
        
        assert docs_response.status_code == status.HTTP_200_OK
        docs_data = docs_response.json()
        assert len(docs_data["documents"]) >= 3
        
        # Verify each document can be accessed individually
        for doc_id in document_ids:
            doc_response = await client.get(
                f"/api/v1/documents/{doc_id}",
                headers=auth_headers
            )
            assert doc_response.status_code == status.HTTP_200_OK
    
    async def test_document_duplicate_detection(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test duplicate document detection"""
        
        # Upload first document
        files1 = {"file": ("original.txt", sample_text_file, "text/plain")}
        data1 = {"project_id": test_project["id"]}
        
        response1 = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files1,
            data=data1
        )
        
        assert response1.status_code == status.HTTP_201_CREATED
        
        # Upload identical document (should fail)
        files2 = {"file": ("duplicate.txt", sample_text_file, "text/plain")}
        data2 = {"project_id": test_project["id"]}
        
        response2 = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files2,
            data=data2
        )
        
        # Duplicate detection now returns the existing document (201) for
        # re-entrant workflows instead of 400.
        assert response2.status_code == status.HTTP_201_CREATED
        assert response2.json().get("message") == "existing_document"
        assert response2.json()["id"] == response1.json()["id"]
        
        # Upload same content to different project (should succeed)
        # Create another project
        new_project_response = await client.post(
            "/api/v1/projects/",
            headers=auth_headers,
            json={
                "name": "Another Project",
                "description": "For testing duplicate detection",
                "plugin_type": "kru",
                "settings": {}
            }
        )
        
        new_project_id = new_project_response.json()["id"]
        
        files3 = {"file": ("same_content.txt", sample_text_file, "text/plain")}
        data3 = {"project_id": new_project_id}
        
        response3 = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files3,
            data=data3
        )
        
        assert response3.status_code == status.HTTP_201_CREATED
    
    async def test_document_processing_error_handling(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test error handling in document processing"""
        
        # Upload document
        files = {"file": ("error_test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert upload_response.status_code == status.HTTP_201_CREATED
        document_id = upload_response.json()["id"]
        
        # Simulate processing error
        error_response = await client.put(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers,
            json={
                "processing_status": "failed",
                "metadata": {
                    "error_message": "Text extraction failed",
                    "error_code": "EXTRACTION_ERROR"
                }
            }
        )
        
        assert error_response.status_code == status.HTTP_200_OK
        error_data = error_response.json()
        assert error_data["processing_status"] == "failed"
        assert error_data["metadata"]["error_message"] == "Text extraction failed"
        
        # Verify document is still accessible despite error
        detail_response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert detail_response.status_code == status.HTTP_200_OK
        detail_data = detail_response.json()
        assert detail_data["processing_status"] == "failed"
    
    async def test_document_deletion_cascade(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test document deletion and its effects on project statistics"""
        
        # Get initial project statistics
        initial_stats_response = await client.get(
            f"/api/v1/projects/{test_project['id']}/statistics",
            headers=auth_headers
        )
        
        initial_stats = initial_stats_response.json()
        initial_doc_count = initial_stats["documents_count"]
        
        # Upload document
        files = {"file": ("delete_test.txt", sample_text_file, "text/plain")}
        data = {"project_id": test_project["id"]}
        
        upload_response = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert upload_response.status_code == status.HTTP_201_CREATED
        document_id = upload_response.json()["id"]
        
        # Verify document count increased
        after_upload_stats_response = await client.get(
            f"/api/v1/projects/{test_project['id']}/statistics",
            headers=auth_headers
        )
        
        after_upload_stats = after_upload_stats_response.json()
        assert after_upload_stats["documents_count"] == initial_doc_count + 1
        
        # Delete document
        delete_response = await client.delete(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert delete_response.status_code == status.HTTP_200_OK
        
        # Verify document is no longer accessible
        detail_response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers
        )
        
        assert detail_response.status_code == status.HTTP_404_NOT_FOUND
        
        # Verify document is not in list
        docs_response = await client.get(
            f"/api/v1/documents/?project_id={test_project['id']}",
            headers=auth_headers
        )
        
        docs_data = docs_response.json()
        doc_ids = [doc["id"] for doc in docs_data["documents"]]
        assert document_id not in doc_ids
