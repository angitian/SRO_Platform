"""
Base Pydantic Schemas for SRO App V2
"""

from pydantic import BaseModel, Field
from typing import Generic, TypeVar, List
from datetime import datetime
from uuid import UUID

# Generic type variable for model schemas
ModelType = TypeVar("ModelType")


class BaseSchema(BaseModel):
    """Base schema with common fields"""
    
    id: UUID = Field(..., description="Primary key UUID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class BaseResponse(BaseModel):
    """Base response schema"""
    
    success: bool = Field(True, description="Operation success status")
    message: str = Field("Operation completed successfully", description="Response message")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class BaseRequest(BaseModel):
    """Base request schema"""
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class PaginationParams(BaseRequest):
    """Pagination parameters"""
    
    page: int = Field(1, ge=1, description="Page number (starting from 1)")
    size: int = Field(20, ge=1, le=100, description="Page size (1-100)")
    
    @property
    def offset(self) -> int:
        """Calculate offset from page and size"""
        return (self.page - 1) * self.size


class PaginationInfo(BaseModel):
    """Pagination information"""
    
    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Items per page")
    total: int = Field(..., description="Total number of items")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class PaginatedResponse(BaseResponse, Generic[ModelType]):
    """Paginated response schema"""
    
    data: List[ModelType] = Field(..., description="List of items")
    pagination: PaginationInfo = Field(..., description="Pagination information")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


def create_paginated_response(
    data: List[ModelType],
    total: int,
    page: int,
    size: int,
    message: str = "Data retrieved successfully"
) -> PaginatedResponse[ModelType]:
    """Create a paginated response"""
    
    pages = (total + size - 1) // size  # Ceiling division
    has_next = page < pages
    has_prev = page > 1
    
    pagination = PaginationInfo(
        page=page,
        size=size,
        total=total,
        pages=pages,
        has_next=has_next,
        has_prev=has_prev
    )
    
    return PaginatedResponse(
        success=True,
        message=message,
        data=data,
        pagination=pagination
    )
