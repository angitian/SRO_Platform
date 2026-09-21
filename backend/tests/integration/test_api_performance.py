"""
Test API performance and concurrent requests
"""

import asyncio
import time
import pytest
from httpx import AsyncClient
from fastapi import status


class TestAPIPerformance:
    """Test API performance under various conditions"""
    
    @pytest.mark.skip(reason="Concurrency test needs per-request DB sessions "
                       "(the shared-session fixture + SQLite cannot run parallel "
                       "commits) — belongs in the layer-2 PG harness")
    async def test_concurrent_user_registrations(self, client: AsyncClient):
        """Test concurrent user registrations"""
        
        async def register_user(user_num: int):
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"perfuser{user_num}@example.com",
                    "username": f"perfuser{user_num}",
                    "full_name": f"Performance User {user_num}",
                    "password": "PerfPass123!"
                }
            )
            return response
        
        # Register 10 users concurrently
        start_time = time.time()
        tasks = [register_user(i) for i in range(10)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Verify all registrations succeeded
        successful_regs = 0
        for response in responses:
            if isinstance(response, Exception):
                print(f"Registration failed with exception: {response}")
            else:
                if response.status_code == status.HTTP_201_CREATED:
                    successful_regs += 1
        
        assert successful_regs >= 8  # Allow for some failures due to rate limiting
        print(f"Registered {successful_regs}/10 users in {end_time - start_time:.2f} seconds")
    
    @pytest.mark.skip(reason="Concurrency test needs per-request DB sessions "
                       "(the shared-session fixture + SQLite cannot run parallel "
                       "commits) — belongs in the layer-2 PG harness")
    async def test_concurrent_project_creation(self, client: AsyncClient, auth_headers: dict):
        """Test concurrent project creation"""
        
        async def create_project(project_num: int):
            response = await client.post(
                "/api/v1/projects/",
                headers=auth_headers,
                json={
                    "name": f"Performance Project {project_num}",
                    "description": f"Project {project_num} for performance testing",
                    "plugin_type": "KRU",
                    "settings": {}
                }
            )
            return response
        
        # Create 5 projects concurrently
        start_time = time.time()
        tasks = [create_project(i) for i in range(5)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Verify all creations succeeded
        successful_creations = 0
        for response in responses:
            if isinstance(response, Exception):
                print(f"Project creation failed with exception: {response}")
            else:
                if response.status_code == status.HTTP_201_CREATED:
                    successful_creations += 1
        
        assert successful_creations >= 4  # Allow for some failures
        print(f"Created {successful_creations}/5 projects in {end_time - start_time:.2f} seconds")
    
    @pytest.mark.skip(reason="Concurrency test needs per-request DB sessions "
                       "(the shared-session fixture + SQLite cannot run parallel "
                       "commits) — belongs in the layer-2 PG harness")
    async def test_concurrent_document_uploads(self, client: AsyncClient, auth_headers: dict, test_project: dict, sample_text_file: bytes):
        """Test concurrent document uploads"""
        
        async def upload_document(doc_num: int):
            files = {"file": (f"perf_doc_{doc_num}.txt", sample_text_file, "text/plain")}
            data = {"project_id": test_project["id"]}
            
            response = await client.post(
                "/api/v1/documents/upload",
                headers=auth_headers,
                files=files,
                data=data
            )
            return response
        
        # Upload 5 documents concurrently
        start_time = time.time()
        tasks = [upload_document(i) for i in range(5)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Verify all uploads succeeded
        successful_uploads = 0
        for response in responses:
            if isinstance(response, Exception):
                print(f"Document upload failed with exception: {response}")
            else:
                if response.status_code == status.HTTP_201_CREATED:
                    successful_uploads += 1
        
        assert successful_uploads >= 4  # Allow for some failures
        print(f"Uploaded {successful_uploads}/5 documents in {end_time - start_time:.2f} seconds")
    
    async def test_api_response_times(self, client: AsyncClient, auth_headers: dict):
        """Test API response times for various endpoints"""
        
        # Warm-up: the first RATE-LIMITED request pays the Redis rate-limiter
        # cold-connect (~4s TCP timeout when no local Redis) — not a real
        # latency signal. /health is exempt from the limiter, so warm up with
        # a real endpoint.
        await client.get("/api/v1/projects/", headers=auth_headers)

        # Test health endpoint
        start_time = time.time()
        health_response = await client.get("/health")
        health_time = time.time() - start_time
        
        assert health_response.status_code == status.HTTP_200_OK
        assert health_time < 1.0  # Should respond within 1 second
        
        # Test auth me endpoint
        start_time = time.time()
        me_response = await client.get("/api/v1/auth/me", headers=auth_headers)
        me_time = time.time() - start_time
        
        assert me_response.status_code == status.HTTP_200_OK
        assert me_time < 2.0  # Should respond within 2 seconds
        
        # Test projects list endpoint
        start_time = time.time()
        projects_response = await client.get("/api/v1/projects/", headers=auth_headers)
        projects_time = time.time() - start_time
        
        assert projects_response.status_code == status.HTTP_200_OK
        assert projects_time < 2.0  # Should respond within 2 seconds
        
        # Test documents list endpoint
        start_time = time.time()
        docs_response = await client.get("/api/v1/documents/", headers=auth_headers)
        docs_time = time.time() - start_time
        
        assert docs_response.status_code == status.HTTP_200_OK
        assert docs_time < 2.0  # Should respond within 2 seconds
        
        print(f"Response times - Health: {health_time:.3f}s, Me: {me_time:.3f}s, Projects: {projects_time:.3f}s, Docs: {docs_time:.3f}s")
    
    async def test_pagination_performance(self, client: AsyncClient, auth_headers: dict, create_project):
        """Test pagination performance with large datasets"""
        
        # Create multiple projects for testing pagination
        project_ids = []
        for i in range(20):
            project = await create_project(f"Pagination Test {i}", "00000000-0000-0000-0000-000000000001")
            project_ids.append(project["id"])
        
        # Test different page sizes
        page_sizes = [5, 10, 20, 50]
        
        for page_size in page_sizes:
            start_time = time.time()
            response = await client.get(
                f"/api/v1/projects/?size={page_size}",
                headers=auth_headers
            )
            end_time = time.time()
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            
            # Verify pagination metadata
            assert "pagination" in data
            assert data["pagination"]["size"] == page_size
            
            response_time = end_time - start_time
            assert response_time < 3.0  # Should respond within 3 seconds
            
            print(f"Page size {page_size}: {response_time:.3f}s, returned {len(data['projects'])} projects")
    
    async def test_search_performance(self, client: AsyncClient, auth_headers: dict, create_project):
        """Test search performance with multiple projects"""
        
        # Create projects with searchable names
        search_terms = ["research", "analysis", "study", "experiment", "investigation"]
        
        for i, term in enumerate(search_terms):
            await create_project(f"{term.title()} Project {i}", "00000000-0000-0000-0000-000000000001")
        
        # Test search performance
        for term in search_terms:
            start_time = time.time()
            response = await client.get(
                f"/api/v1/projects/search?query={term}",
                headers=auth_headers
            )
            end_time = time.time()
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            
            response_time = end_time - start_time
            assert response_time < 2.0  # Should respond within 2 seconds
            
            print(f"Search '{term}': {response_time:.3f}s, found {len(data['projects'])} projects")
    
    async def test_concurrent_read_operations(self, client: AsyncClient, auth_headers: dict, test_project: dict):
        """Test concurrent read operations on the same resource"""
        
        async def read_project():
            response = await client.get(
                f"/api/v1/projects/{test_project['id']}",
                headers=auth_headers
            )
            return response
        
        async def read_project_stats():
            response = await client.get(
                f"/api/v1/projects/{test_project['id']}/statistics",
                headers=auth_headers
            )
            return response
        
        # Mix of different read operations
        start_time = time.time()
        tasks = []
        
        # Add 10 project reads
        tasks.extend([read_project() for _ in range(10)])
        
        # Add 5 statistics reads
        tasks.extend([read_project_stats() for _ in range(5)])
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Verify all reads succeeded
        successful_reads = 0
        for response in responses:
            if isinstance(response, Exception):
                print(f"Read operation failed with exception: {response}")
            else:
                if response.status_code == status.HTTP_200_OK:
                    successful_reads += 1
        
        assert successful_reads >= 14  # Allow for some failures
        print(f"Completed {successful_reads}/15 read operations in {end_time - start_time:.2f} seconds")
    
    @pytest.mark.skip(reason="Concurrency test needs per-request DB sessions "
                       "(the shared-session fixture + SQLite cannot run parallel "
                       "commits) — belongs in the layer-2 PG harness")
    async def test_memory_usage_simulation(self, client: AsyncClient, auth_headers: dict, sample_text_file: bytes):
        """Test memory usage patterns with large file uploads"""
        
        # Create a larger text file for testing
        large_content = sample_text_file * 100  # Make it 100x larger
        
        async def upload_large_file(file_num: int):
            files = {"file": (f"large_file_{file_num}.txt", large_content, "text/plain")}
            
            # Create a project for each file to avoid duplicate detection
            project_response = await client.post(
                "/api/v1/projects/",
                headers=auth_headers,
                json={
                    "name": f"Large File Project {file_num}",
                    "description": "Project for large file testing",
                    "plugin_type": "KRU",
                    "settings": {}
                }
            )
            
            if project_response.status_code == status.HTTP_201_CREATED:
                project_id = project_response.json()["id"]
                data = {"project_id": project_id}
                
                upload_response = await client.post(
                    "/api/v1/documents/upload",
                    headers=auth_headers,
                    files=files,
                    data=data
                )
                return upload_response
            
            return project_response
        
        # Upload 3 large files concurrently
        start_time = time.time()
        tasks = [upload_large_file(i) for i in range(3)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        
        # Verify uploads succeeded
        successful_uploads = 0
        for response in responses:
            if isinstance(response, Exception):
                print(f"Large file upload failed with exception: {response}")
            else:
                if response.status_code == status.HTTP_201_CREATED:
                    successful_uploads += 1
        
        assert successful_uploads >= 2  # Allow for some failures
        print(f"Uploaded {successful_uploads}/3 large files in {end_time - start_time:.2f} seconds")
