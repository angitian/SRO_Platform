"""
Project Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from .base import BaseSchema
from ..models.project import ProjectStatus, PluginType


class ProjectBase(BaseModel):
    """Base project schema with common fields"""
    
    name: str = Field(..., min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(None, max_length=1000, description="Project description")
    plugin_type: PluginType = Field(..., description="Type of plugin for this project")
    settings: Optional[Dict[str, Any]] = Field(None, description="Project settings")
    
    @validator('name')
    def validate_name(cls, v):
        """Validate project name"""
        if not v.strip():
            raise ValueError('Project name cannot be empty')
        return v.strip()


class ProjectCreate(ProjectBase):
    """Schema for creating a new project"""
    
    pass


class ProjectUpdate(BaseModel):
    """Schema for updating project information"""
    
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(None, max_length=1000, description="Project description")
    status: Optional[ProjectStatus] = Field(None, description="Project status")
    settings: Optional[Dict[str, Any]] = Field(None, description="Project settings")
    
    @validator('name')
    def validate_name(cls, v):
        """Validate project name if provided"""
        if v is not None:
            if not v.strip():
                raise ValueError('Project name cannot be empty')
            return v.strip()
        return v


class ProjectRead(BaseSchema):
    """Schema for reading project information"""
    
    name: str = Field(..., description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    owner_id: UUID = Field(..., description="Project owner ID")
    plugin_type: PluginType = Field(..., description="Plugin type")
    status: ProjectStatus = Field(..., description="Project status")
    settings: Optional[Dict[str, Any]] = Field(None, description="Project settings")


class ProjectReadMinimal(BaseModel):
    """Minimal project schema for public display"""
    
    id: UUID = Field(..., description="Project ID")
    name: str = Field(..., description="Project name")
    plugin_type: PluginType = Field(..., description="Plugin type")
    status: ProjectStatus = Field(..., description="Project status")
    created_at: datetime = Field(..., description="Creation timestamp")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class ProjectStatusUpdate(BaseModel):
    """Schema for updating project status"""
    
    status: ProjectStatus = Field(..., description="New project status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class ProjectSettingsUpdate(BaseModel):
    """Schema for updating project settings"""
    
    settings: Dict[str, Any] = Field(..., description="Project settings to update")


class ProjectStatistics(BaseModel):
    """Schema for project statistics"""
    
    total_documents: int = Field(..., description="Total number of documents")
    completed_documents: int = Field(..., description="Number of completed documents")
    failed_documents: int = Field(..., description="Number of failed documents")
    total_text_chunks: int = Field(..., description="Total number of text chunks")
    processed_chunks: int = Field(..., description="Number of processed chunks")
    total_sros: int = Field(..., description="Total number of SROs extracted")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


class ProjectWithStatistics(ProjectRead):
    """Project schema with statistics"""
    
    statistics: ProjectStatistics = Field(..., description="Project statistics")
