"""
Project Model for SRO App V2
"""

from sqlalchemy import Column, String, Text, ForeignKey, Enum, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum

from .base import BaseModel


class PluginType(str, enum.Enum):
    """Plugin type enumeration"""
    KRU = "kru"
    PAPER = "paper"
    RESEARCH = "research"
    CUSTOM = "custom"


class ProjectStatus(str, enum.Enum):
    """Project status enumeration"""
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"
    FAILED = "failed"
    PENDING = "pending"


class Project(BaseModel):
    """Project model for managing analysis projects"""
    
    __tablename__ = "projects"
    
    # Basic information
    name = Column(
        String(255),
        nullable=False,
        index=True,
        comment="Project name"
    )
    
    description = Column(
        Text,
        nullable=True,
        comment="Project description"
    )
    
    # Ownership
    owner_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Project owner user ID"
    )
    
    # Plugin type
    plugin_type = Column(
        Enum(PluginType),
        nullable=False,
        default=PluginType.KRU,
        index=True,
        comment="Type of plugin used for this project"
    )
    
    # Status and settings
    status = Column(
        Enum(ProjectStatus),
        nullable=False,
        default=ProjectStatus.ACTIVE,
        index=True,
        comment="Current project status"
    )
    
    settings = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Project-specific settings as JSON"
    )
    
    # Relationships
    # owner = relationship(
    #     "User",
    #     back_populates="projects"
    # )
    
    documents = relationship(
        "Document",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_project_owner_status', 'owner_id', 'status'),
        Index('idx_project_created_at', 'created_at'),
        Index('idx_project_name_owner', 'name', 'owner_id'),
    )
    
    def __repr__(self):
        """String representation of the project"""
        return f"<Project(id={self.id}, name={self.name}, owner_id={self.owner_id})>"
    
    def update_status(self, new_status: ProjectStatus):
        """Update project status"""
        self.status = new_status
    
    def get_setting(self, key: str, default=None):
        """Get a specific setting value"""
        if not self.settings:
            return default
        return self.settings.get(key, default)
    
    def set_setting(self, key: str, value):
        """Set a specific setting value"""
        if not self.settings:
            self.settings = {}
        self.settings[key] = value
    
    def to_dict(self, include_sensitive=False):
        """Convert project to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove sensitive settings if needed
            pass
        return data
