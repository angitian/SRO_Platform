"""
Text Chunk Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from .base import BaseSchema
from ..models.text_chunk import ChunkType, ProcessingStatus


class TextChunkBase(BaseModel):
    """Base text chunk schema with common fields"""
    
    content: str = Field(..., min_length=1, description="Text content")
    section: Optional[str] = Field(None, max_length=100, description="Document section")
    chunk_type: ChunkType = Field(..., description="Type of content")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Chunk metadata")
    
    @validator('content')
    def validate_content(cls, v):
        """Validate content"""
        if not v.strip():
            raise ValueError('Content cannot be empty')
        return v.strip()


class TextChunkCreate(TextChunkBase):
    """Schema for creating a new text chunk"""
    
    document_id: UUID = Field(..., description="Document ID")
    chunk_index: int = Field(..., ge=0, description="Chunk index within document")
    word_count: int = Field(..., ge=0, description="Word count")
    character_count: int = Field(..., ge=0, description="Character count")
    start_page: Optional[int] = Field(None, ge=0, description="Starting page")
    end_page: Optional[int] = Field(None, ge=0, description="Ending page")
    start_char: Optional[int] = Field(None, ge=0, description="Starting character")
    end_char: Optional[int] = Field(None, ge=0, description="Ending character")


class TextChunkUpdate(BaseModel):
    """Schema for updating text chunk information"""
    
    content: Optional[str] = Field(None, min_length=1, description="Text content")
    section: Optional[str] = Field(None, max_length=100, description="Document section")
    chunk_type: Optional[ChunkType] = Field(None, description="Type of content")
    processing_status: Optional[ProcessingStatus] = Field(None, description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Chunk metadata")
    start_page: Optional[int] = Field(None, ge=0, description="Starting page")
    end_page: Optional[int] = Field(None, ge=0, description="Ending page")
    start_char: Optional[int] = Field(None, ge=0, description="Starting character")
    end_char: Optional[int] = Field(None, ge=0, description="Ending character")
    
    @validator('content')
    def validate_content(cls, v):
        """Validate content if provided"""
        if v is not None:
            if not v.strip():
                raise ValueError('Content cannot be empty')
            return v.strip()
        return v


class TextChunkRead(BaseSchema):
    """Schema for reading text chunk information"""
    
    document_id: UUID = Field(..., description="Document ID")
    chunk_index: int = Field(..., description="Chunk index within document")
    content: str = Field(..., description="Text content")
    word_count: int = Field(..., description="Word count")
    character_count: int = Field(..., description="Character count")
    section: Optional[str] = Field(None, description="Document section")
    chunk_type: ChunkType = Field(..., description="Type of content")
    processing_status: ProcessingStatus = Field(..., description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Chunk metadata")
    start_page: Optional[int] = Field(None, description="Starting page")
    end_page: Optional[int] = Field(None, description="Ending page")
    start_char: Optional[int] = Field(None, description="Starting character")
    end_char: Optional[int] = Field(None, description="Ending character")


class TextChunkReadMinimal(BaseModel):
    """Minimal text chunk schema for lists"""
    
    id: UUID = Field(..., description="Chunk ID")
    document_id: UUID = Field(..., description="Document ID")
    chunk_index: int = Field(..., description="Chunk index")
    chunk_type: ChunkType = Field(..., description="Type of content")
    word_count: int = Field(..., description="Word count")
    processing_status: ProcessingStatus = Field(..., description="Processing status")
    created_at: datetime = Field(..., description="Creation timestamp")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class TextChunkStatusUpdate(BaseModel):
    """Schema for updating text chunk status"""
    
    processing_status: ProcessingStatus = Field(..., description="New processing status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class TextChunkMetadataUpdate(BaseModel):
    """Schema for updating text chunk metadata"""
    
    metadata: Dict[str, Any] = Field(..., description="Chunk metadata to update")


class TextChunkStatistics(BaseModel):
    """Schema for text chunk statistics"""
    
    total_sros: int = Field(..., description="Total number of SROs extracted")
    confidence_average: Optional[float] = Field(None, description="Average confidence score")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class TextChunkWithStatistics(TextChunkRead):
    """Text chunk schema with statistics"""
    
    statistics: TextChunkStatistics = Field(..., description="Chunk statistics")


class TextChunkBatch(BaseModel):
    """Schema for batch text chunk operations"""
    
    document_id: UUID = Field(..., description="Document ID")
    chunks: list[TextChunkCreate] = Field(..., description="List of text chunks to create")
    
    @validator('chunks')
    def validate_chunks(cls, v):
        """Validate chunks list"""
        if not v:
            raise ValueError('Chunks list cannot be empty')
        return v


class TextChunkBatchResponse(BaseModel):
    """Schema for batch text chunk operation response"""
    
    successful_chunks: int = Field(..., description="Number of successfully created chunks")
    failed_chunks: int = Field(..., description="Number of failed chunks")
    chunk_ids: list[UUID] = Field(..., description="IDs of created chunks")
    errors: list[str] = Field(default_factory=list, description="Error messages for failed chunks")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v)
        }
