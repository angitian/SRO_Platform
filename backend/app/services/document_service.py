"""
Document Service for SRO App V2
"""

import logging
import hashlib
import os
import uuid
from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status, UploadFile
from fastapi.concurrency import run_in_threadpool

from ..models.document import Document, ProcessingStatus
from ..models.project import Project
from ..models.text_chunk import TextChunk
from ..schemas.document import DocumentUpdate

logger = logging.getLogger(__name__)


def _to_uuid(value: Any) -> Any:
    """Safely convert a string or UUID object to a UUID object for SQLAlchemy."""
    if value is None:
        return None
    from uuid import UUID
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except Exception:
        return value


class DocumentService:
    """Document service for document management operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.upload_dir = "uploads"
        self.max_file_size = 50 * 1024 * 1024  # 50MB
        self.allowed_extensions = {'.pdf', '.docx', '.doc', '.txt'}
        
        # Ensure upload directory exists
        os.makedirs(self.upload_dir, exist_ok=True)
    
    async def get_documents(
        self,
        user_id: str,
        project_id: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        search: Optional[str] = None,
        processing_status: Optional[str] = None,
        is_exam: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Get documents list with pagination and filtering"""
        
        # Build query - user can only see documents from their own projects, unless they are a superuser
        from app.models.user import User
        user_res = await self.db.execute(select(User).where(User.id == _to_uuid(user_id)))
        user_obj = user_res.scalar_one_or_none()
        is_superuser = user_obj.is_superuser if user_obj else False

        if is_superuser:
            query = select(Document).join(Project).where(
                Document.is_deleted == False,
                Project.is_deleted == False
            )
        else:
            query = select(Document).join(Project).where(
                Project.owner_id == _to_uuid(user_id),
                Document.is_deleted == False,
                Project.is_deleted == False
            )
        
        # Apply filters
        if project_id:
            query = query.where(Document.project_id == _to_uuid(project_id))
        
        if search:
            search_filter = or_(
                Document.filename.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        if processing_status:
            query = query.where(Document.processing_status == processing_status)

        if is_exam is True:
            query = query.where(Document.doc_metadata.op('->>')('is_exam') == 'true')
        elif is_exam is False:
            query = query.where(
                or_(
                    Document.doc_metadata.op('->>')('is_exam').is_(None),
                    Document.doc_metadata.op('->>')('is_exam') != 'true'
                )
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_count = await self.db.scalar(count_query)
        
        # Apply pagination
        offset = (page - 1) * size
        query = query.offset(offset).limit(size).order_by(Document.created_at.desc())
        
        # Execute query
        result = await self.db.execute(query)
        documents = result.scalars().all()
        
        return {
            "documents": [
                {
                    "id": str(doc.id),
                    "filename": doc.filename,
                    "original_filename": doc.filename,
                    "project_id": str(doc.project_id),
                    "file_type": os.path.splitext(doc.filename)[1].lower(),
                    "file_size": doc.file_size,
                    "file_hash": doc.file_hash,
                    "processing_status": doc.processing_status,
                    "metadata": doc.doc_metadata,
                    # P9: expose consent + source_type so frontend can render
                    # the dataset consent toggle without an extra round-trip.
                    "consent_for_training": bool(doc.consent_for_training) if hasattr(doc, "consent_for_training") else False,
                    "source_type": doc.source_type if hasattr(doc, "source_type") else None,
                    "created_at": doc.created_at,
                    "updated_at": doc.updated_at
                }
                for doc in documents
            ],
            "pagination": {
                "page": page,
                "size": size,
                "total": total_count,
                "pages": (total_count + size - 1) // size
            }
        }
    
    async def get_document_by_id(self, document_id: str, user_id: str) -> Dict[str, Any]:
        """Get document by ID with access control"""
        
        from uuid import UUID
        
        try:
            doc_uuid = UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )
        
        # Get superuser status
        from app.models.user import User
        user_res = await self.db.execute(select(User).where(User.id == _to_uuid(user_id)))
        user_obj = user_res.scalar_one_or_none()
        is_superuser = user_obj.is_superuser if user_obj else False

        stmt = select(Document).join(Project).where(
            Document.id == doc_uuid,
            Document.is_deleted == False,
            Project.is_deleted == False
        )
        if not is_superuser:
            stmt = stmt.where(Project.owner_id == _to_uuid(user_id))

        document = await self.db.execute(stmt)
        db_document = document.scalar_one_or_none()
        
        if not db_document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        return {
            "id": str(db_document.id),
            "filename": db_document.filename,
            "original_filename": db_document.filename,
            "project_id": str(db_document.project_id),
            "file_type": os.path.splitext(db_document.filename)[1].lower(),
            "file_size": db_document.file_size,
            "file_hash": db_document.file_hash,
            "processing_status": db_document.processing_status,
            "metadata": db_document.doc_metadata,
            "created_at": db_document.created_at,
            "updated_at": db_document.updated_at
        }
    
    async def upload_document(
        self,
        file: UploadFile,
        project_id: str,
        user_id: str,
        force_new: bool = False
    ) -> Dict[str, Any]:
        """Upload document with validation and processing"""
        
        # Validate project access
        from uuid import UUID
        try:
            project_uuid = UUID(project_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid project ID format"
            )
        
        project = await self.db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.owner_id == _to_uuid(user_id),
                Project.is_deleted == False
            )
        )
        db_project = project.scalar_one_or_none()
        
        if not db_project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Validate file
        await self._validate_file(file)
        
        # Calculate file hash
        file_content = await file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        
        # Check for duplicate — return existing document to allow re-entrant workflow
        # (skip if force_new=True, e.g. exam uploads that need distinct entries)
        if not force_new:
            existing_doc = await self.db.execute(
                select(Document).where(
                    Document.project_id == project_uuid,
                    Document.file_hash == file_hash,
                    Document.is_deleted == False
                ).limit(1)
            )
            existing = existing_doc.scalar_one_or_none()
            if existing:
                return {
                    "id": str(existing.id),
                    "filename": existing.filename,
                    "original_filename": existing.filename,
                    "project_id": str(existing.project_id),
                    "file_size": existing.file_size,
                    "file_hash": existing.file_hash,
                    "processing_status": existing.processing_status.value if hasattr(existing.processing_status, 'value') else str(existing.processing_status),
                    "created_at": existing.created_at,
                    "message": "existing_document"
                }
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1].lower()
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(self.upload_dir, unique_filename)
        
        # Save file (offload sync I/O to thread pool to avoid blocking event loop)
        def _write_file(path: str, content: bytes) -> None:
            with open(path, "wb") as f:
                f.write(content)
        await run_in_threadpool(_write_file, file_path, file_content)
        
        # Create document record
        db_document = Document(
            filename=file.filename,
            file_path=file_path,
            project_id=project_uuid,
            file_size=len(file_content),
            file_hash=file_hash,
            processing_status=ProcessingStatus.UPLOADED,
            doc_metadata={
                "original_filename": file.filename,
                "stored_filename": unique_filename,
                "content_type": file.content_type,
                "upload_timestamp": datetime.utcnow().isoformat()
            }
        )
        
        self.db.add(db_document)
        await self.db.commit()
        await self.db.refresh(db_document)
        
        logger.info(f"Document uploaded: {file.filename} to project {project_id}")
        
        # Start text extraction (async)
        # TODO: Implement background task for text extraction
        
        return {
            "id": str(db_document.id),
            "filename": db_document.filename,
            "original_filename": db_document.filename,
            "project_id": str(db_document.project_id),
            "file_size": db_document.file_size,
            "file_hash": db_document.file_hash,
            "processing_status": db_document.processing_status,
            "created_at": db_document.created_at
        }
    
    async def update_document(
        self,
        document_id: str,
        document_data: DocumentUpdate,
        user_id: str
    ) -> Dict[str, Any]:
        """Update document metadata"""
        
        from uuid import UUID
        
        try:
            doc_uuid = UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )
        
        # Get superuser status
        from app.models.user import User
        user_res = await self.db.execute(select(User).where(User.id == _to_uuid(user_id)))
        user_obj = user_res.scalar_one_or_none()
        is_superuser = user_obj.is_superuser if user_obj else False

        stmt = select(Document).join(Project).where(
            Document.id == doc_uuid,
            Document.is_deleted == False,
            Project.is_deleted == False
        )
        if not is_superuser:
            stmt = stmt.where(Project.owner_id == _to_uuid(user_id))

        document = await self.db.execute(stmt)
        db_document = document.scalar_one_or_none()
        
        if not db_document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Apply updates
        update_data = document_data.dict(exclude_unset=True)
        # Map schema field 'metadata' to model column 'doc_metadata'
        if "metadata" in update_data:
            if isinstance(update_data["metadata"], dict):
                # Create a new dict so SQLAlchemy detects the JSON column change
                db_document.doc_metadata = {
                    **(db_document.doc_metadata or {}),
                    **update_data["metadata"]
                }
            else:
                db_document.doc_metadata = update_data["metadata"]
            del update_data["metadata"]
        for field, value in update_data.items():
            setattr(db_document, field, value)
        
        await self.db.commit()
        await self.db.refresh(db_document)
        
        logger.info(f"Document updated: {db_document.filename}")
        
        return {
            "id": str(db_document.id),
            "filename": db_document.filename,
            "original_filename": db_document.filename,
            "project_id": str(db_document.project_id),
            "processing_status": db_document.processing_status,
            "metadata": db_document.doc_metadata,
            "updated_at": db_document.updated_at
        }
    
    async def delete_document(self, document_id: str, user_id: str) -> Dict[str, Any]:
        """Delete document (soft delete)"""
        
        from uuid import UUID
        
        try:
            doc_uuid = UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )
        
        # Get superuser status
        from app.models.user import User
        user_res = await self.db.execute(select(User).where(User.id == _to_uuid(user_id)))
        user_obj = user_res.scalar_one_or_none()
        is_superuser = user_obj.is_superuser if user_obj else False

        stmt = select(Document).join(Project).where(
            Document.id == doc_uuid,
            Document.is_deleted == False,
            Project.is_deleted == False
        )
        if not is_superuser:
            stmt = stmt.where(Project.owner_id == _to_uuid(user_id))

        document = await self.db.execute(stmt)
        db_document = document.scalar_one_or_none()
        
        if not db_document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Soft delete document
        db_document.is_deleted = True
        
        # Soft delete associated assessment items
        try:
            from sqlalchemy import update
            from plugins.kru.models import AssessmentItem
            await self.db.execute(
                update(AssessmentItem)
                .where(AssessmentItem.document_id == str(db_document.id))
                .values(is_active=False)
            )
        except Exception as e:
            logger.warning("Failed to soft-delete associated assessment items for doc %s: %s", db_document.id, e)
            
        await self.db.commit()
        
        # TODO: Schedule file cleanup with background task
        
        logger.info(f"Document deleted: {db_document.filename}")
        
        return {"message": "Document deleted successfully"}
    
    async def get_document_chunks(
        self,
        document_id: str,
        user_id: str,
        page: int = 1,
        size: int = 20
    ) -> Dict[str, Any]:
        """Get text chunks for a document"""
        
        from uuid import UUID
        
        try:
            doc_uuid = UUID(document_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid document ID format"
            )
        
        # Verify document access
        document = await self.db.execute(
            select(Document).join(Project).where(
                Document.id == doc_uuid,
                Project.owner_id == _to_uuid(user_id),
                Document.is_deleted == False,
                Project.is_deleted == False
            )
        )
        db_document = document.scalar_one_or_none()
        
        if not db_document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Get chunks
        chunks_query = select(TextChunk).where(
            TextChunk.document_id == doc_uuid,
            TextChunk.is_deleted == False
        )
        
        # Get total count
        count_query = select(func.count()).select_from(chunks_query.subquery())
        total_count = await self.db.scalar(count_query)
        
        # Apply pagination
        offset = (page - 1) * size
        chunks_query = chunks_query.offset(offset).limit(size).order_by(TextChunk.chunk_index)
        
        # Execute query
        result = await self.db.execute(chunks_query)
        chunks = result.scalars().all()
        
        return {
            "document_id": str(db_document.id),
            "document_name": db_document.filename,
            "chunks": [
                {
                    "id": str(chunk.id),
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content[:500] + "..." if len(chunk.content) > 500 else chunk.content,
                    "chunk_type": chunk.chunk_type,
                    "processing_status": chunk.processing_status,
                    "created_at": chunk.created_at
                }
                for chunk in chunks
            ],
            "pagination": {
                "page": page,
                "size": size,
                "total": total_count,
                "pages": (total_count + size - 1) // size
            }
        }
    
    async def _validate_file(self, file: UploadFile) -> None:
        """Validate uploaded file"""
        
        # Check file size
        if file.size and file.size > self.max_file_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum limit of {self.max_file_size // (1024*1024)}MB"
            )
        
        # Check file extension
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in self.allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_extension} not allowed. Allowed types: {', '.join(self.allowed_extensions)}"
            )
        
        # Check content type
        allowed_content_types = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
            '.txt': 'text/plain'
        }
        
        if file.content_type and file.content_type not in allowed_content_types.values():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Content type {file.content_type} not allowed"
            )
    
    async def get_document_statistics(
        self,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get document statistics"""
        
        # Build query
        query = select(Document).join(Project).where(
            Document.is_deleted == False,
            Project.is_deleted == False
        )
        
        if project_id:
            query = query.where(Document.project_id == _to_uuid(project_id))
        
        if user_id:
            query = query.where(Project.owner_id == _to_uuid(user_id))
        
        # Get total documents
        total_docs = await self.db.scalar(
            select(func.count()).select_from(query.subquery())
        )
        
        # Get processing status breakdown
        status_breakdown = await self.db.execute(
            select(
                Document.processing_status,
                func.count(Document.id)
            ).where(
                Document.id.in_(
                    select(Document.id).join(Project).where(
                        Document.is_deleted == False,
                        Project.is_deleted == False
                    )
                )
            ).group_by(Document.processing_status)
        )
        
        status_stats = {
            status: count for status, count in status_breakdown.all()
        }
        
        return {
            "total_documents": total_docs or 0,
            "processing_status_breakdown": status_stats
        }
