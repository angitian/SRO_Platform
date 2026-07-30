"""
Extraction Run Schemas for SRO App V2
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any
import enum


class ExtractionStatus(str, enum.Enum):
    """Extraction run status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProviderType(str, enum.Enum):
    """LLM provider type enumeration"""
    OPENAI = "openai"
    OLLAMA = "ollama"
    CUSTOM = "custom"
    GEMINI = "gemini"


class PluginType(str, enum.Enum):
    """Plugin type enumeration"""
    KRU = "kru"
    PAPER = "paper"
    RESEARCH = "research"
    CUSTOM = "custom"


class ExtractionRunBase(BaseModel):
    """Base extraction run schema"""
    plugin_type: PluginType = Field(..., description="Type of plugin used for extraction")
    provider: ProviderType = Field(default=ProviderType.GEMINI, description="LLM provider")
    model: str = Field(default="gemini-2.5-flash-lite", description="Model name used for extraction")
    settings: Optional[Dict[str, Any]] = Field(default=None, description="Extraction-specific settings")


class ExtractionRunCreate(ExtractionRunBase):
    """Schema for creating a new extraction run"""
    document_id: str = Field(..., description="Source document ID")


class ExtractionRunUpdate(BaseModel):
    """Schema for updating an extraction run"""
    status: Optional[ExtractionStatus] = Field(None, description="Current extraction status")
    error_message: Optional[str] = Field(None, description="Error message if extraction failed")
    settings: Optional[Dict[str, Any]] = Field(None, description="Extraction-specific settings")
    run_metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ExtractionRunResponse(ExtractionRunBase):
    """Schema for extraction run response"""
    id: str
    document_id: str
    status: ExtractionStatus
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    run_metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ExtractionRunDetail(ExtractionRunResponse):
    """Detailed extraction run schema with counts"""
    sro_count: int = Field(default=0, description="Number of SROs extracted")
    text_chunk_count: int = Field(default=0, description="Number of text chunks created")
    duration_seconds: Optional[float] = Field(None, description="Extraction duration in seconds")


class ExtractionRunListResponse(BaseModel):
    """Schema for listing extraction runs"""
    items: list[ExtractionRunResponse]
    total: int
    page: int
    page_size: int
