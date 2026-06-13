"""
Document Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from .base import BaseSchema
from ..models.document import ProcessingStatus


class DocumentBase(BaseModel):
    """Base document schema with common fields"""
    
    filename: str = Field(..., min_length=1, max_length=255, description="Document filename")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Document metadata")
    
    @validator('filename')
    def validate_filename(cls, v):
        """Validate filename"""
        if not v.strip():
            raise ValueError('Filename cannot be empty')
        return v.strip()


class DocumentCreate(DocumentBase):
    """Schema for creating a new document"""
    
    project_id: UUID = Field(..., description="Project ID")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    mime_type: Optional[str] = Field(None, description="MIME type")
    file_hash: str = Field(..., min_length=64, max_length=64, description="SHA-256 file hash")


class DocumentUpdate(BaseModel):
    """Schema for updating document information"""
    
    filename: Optional[str] = Field(None, min_length=1, max_length=255, description="Document filename")
    processing_status: Optional[ProcessingStatus] = Field(None, description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Document metadata")
    content_preview: Optional[str] = Field(None, description="Content preview")
    total_pages: Optional[int] = Field(None, ge=0, description="Total pages")
    total_words: Optional[int] = Field(None, ge=0, description="Total words")
    
    @validator('filename')
    def validate_filename(cls, v):
        """Validate filename if provided"""
        if v is not None:
            if not v.strip():
                raise ValueError('Filename cannot be empty')
            return v.strip()
        return v


class DocumentRead(BaseSchema):
    """Schema for reading document information"""
    
    project_id: UUID = Field(..., description="Project ID")
    filename: str = Field(..., description="Document filename")
    file_size: int = Field(..., description="File size in bytes")
    mime_type: Optional[str] = Field(None, description="MIME type")
    file_hash: str = Field(..., description="SHA-256 file hash")
    processing_status: ProcessingStatus = Field(..., description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Document metadata")
    content_preview: Optional[str] = Field(None, description="Content preview")
    total_pages: Optional[int] = Field(None, description="Total pages")
    total_words: Optional[int] = Field(None, description="Total words")


class DocumentReadMinimal(BaseModel):
    """Minimal document schema for lists"""
    
    id: UUID = Field(..., description="Document ID")
    filename: str = Field(..., description="Document filename")
    file_size: int = Field(..., description="File size in bytes")
    processing_status: ProcessingStatus = Field(..., description="Processing status")
    created_at: datetime = Field(..., description="Creation timestamp")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class DocumentStatusUpdate(BaseModel):
    """Schema for updating document status"""
    
    processing_status: ProcessingStatus = Field(..., description="New processing status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class DocumentMetadataUpdate(BaseModel):
    """Schema for updating document metadata"""
    
    metadata: Dict[str, Any] = Field(..., description="Document metadata to update")


class DocumentStatistics(BaseModel):
    """Schema for document statistics"""
    
    total_chunks: int = Field(..., description="Total number of text chunks")
    completed_chunks: int = Field(..., description="Number of completed chunks")
    failed_chunks: int = Field(..., description="Number of failed chunks")
    total_sros: int = Field(..., description="Total number of SROs extracted")
    total_words: int = Field(..., description="Total word count")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class DocumentWithStatistics(DocumentRead):
    """Document schema with statistics"""
    
    statistics: DocumentStatistics = Field(..., description="Document statistics")


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response"""
    
    document_id: UUID = Field(..., description="Uploaded document ID")
    filename: str = Field(..., description="Document filename")
    file_size: int = Field(..., description="File size in bytes")
    processing_status: ProcessingStatus = Field(..., description="Initial processing status")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v)
        }
