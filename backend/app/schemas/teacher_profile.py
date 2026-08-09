"""
Teacher Profile Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from uuid import UUID


class TeacherProfileBase(BaseModel):
    """Base teacher profile schema"""

    full_name: str = Field(..., min_length=1, max_length=100, description="Teacher's full name")
    teacher_code: Optional[str] = Field(None, max_length=50, description="Teacher / civil servant code")
    school_name: str = Field(..., min_length=1, max_length=200, description="School name")
    school_id: str = Field(..., min_length=10, max_length=10, description="10-digit SMIS school ID")
    department: Optional[str] = Field(None, max_length=100, description="Subject department")
    academic_rank: Optional[str] = Field(None, max_length=100, description="Academic rank")

    @validator('school_id')
    def validate_school_id(cls, v):
        """Validate school_id is exactly 10 digits"""
        if not v:
            raise ValueError('School ID is required')
        if not v.isdigit():
            raise ValueError('School ID must contain only digits')
        if len(v) != 10:
            raise ValueError('School ID must be exactly 10 digits')
        return v

    @validator('full_name')
    def validate_full_name(cls, v):
        """Validate full name is not empty"""
        if not v or not v.strip():
            raise ValueError('Full name is required')
        return v.strip()

    @validator('school_name')
    def validate_school_name(cls, v):
        """Validate school name is not empty"""
        if not v or not v.strip():
            raise ValueError('School name is required')
        return v.strip()


class TeacherProfileCreate(TeacherProfileBase):
    """Schema for creating a new teacher profile"""
    pass


class TeacherProfileUpdate(BaseModel):
    """Schema for updating teacher profile (all fields optional)"""

    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    teacher_code: Optional[str] = Field(None, max_length=50)
    school_name: Optional[str] = Field(None, min_length=1, max_length=200)
    school_id: Optional[str] = Field(None, min_length=10, max_length=10)
    department: Optional[str] = Field(None, max_length=100)
    academic_rank: Optional[str] = Field(None, max_length=100)

    @validator('school_id')
    def validate_school_id(cls, v):
        """Validate school_id if provided"""
        if v is not None:
            if not v.isdigit():
                raise ValueError('School ID must contain only digits')
            if len(v) != 10:
                raise ValueError('School ID must be exactly 10 digits')
        return v


class TeacherProfileRead(BaseModel):
    """Schema for reading teacher profile"""

    id: UUID
    user_id: UUID
    full_name: str
    teacher_code: Optional[str]
    school_name: str
    school_id: str
    department: Optional[str]
    academic_rank: Optional[str]
    is_profile_completed: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v)
        }
