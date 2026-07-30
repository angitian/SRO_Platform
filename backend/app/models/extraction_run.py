"""
Extraction Run Model for SRO App V2

Tracks individual plugin extraction runs on documents, allowing
multiple extraction runs per document for comparative analysis.
"""

from sqlalchemy import Column, String, Text, ForeignKey, Enum, Index, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum

from .base import BaseModel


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
    """Plugin type enumeration (moved from Project)"""
    KRU = "kru"
    PAPER = "paper"
    RESEARCH = "research"
    CUSTOM = "custom"


class ExtractionRun(BaseModel):
    """Extraction run model for tracking plugin-specific extractions"""
    
    __tablename__ = "extraction_runs"
    
    # Document reference
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Source document ID"
    )
    
    # Plugin configuration
    plugin_type = Column(
        Enum(PluginType),
        nullable=False,
        index=True,
        comment="Type of plugin used for this extraction"
    )
    
    provider = Column(
        Enum(ProviderType),
        nullable=False,
        default=ProviderType.GEMINI,
        index=True,
        comment="LLM provider used (openai, ollama, custom, gemini)"
    )
    
    model = Column(
        String(100),
        nullable=False,
        default="gemini-2.5-flash-lite",
        comment="Model name used for extraction"
    )
    
    # Status tracking
    status = Column(
        Enum(ExtractionStatus),
        nullable=False,
        default=ExtractionStatus.PENDING,
        index=True,
        comment="Current extraction status"
    )
    
    # Settings and configuration
    settings = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Extraction-specific settings (prompt, parameters, etc.)"
    )
    
    # Error handling
    error_message = Column(
        Text,
        nullable=True,
        comment="Error message if extraction failed"
    )
    
    # Timestamps for execution tracking
    started_at = Column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Timestamp when extraction started"
    )
    
    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Timestamp when extraction completed or failed"
    )
    
    # Metadata
    run_metadata = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Additional metadata about the extraction run"
    )
    
    # Relationships
    document = relationship(
        "Document",
        back_populates="extraction_runs"
    )
    
    sros = relationship(
        "SRO",
        back_populates="extraction_run",
        cascade="all, delete-orphan"
    )
    
    text_chunks = relationship(
        "TextChunk",
        back_populates="extraction_run",
        cascade="all, delete-orphan"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_extraction_run_document_status', 'document_id', 'status'),
        Index('idx_extraction_run_plugin_status', 'plugin_type', 'status'),
        Index('idx_extraction_run_provider_status', 'provider', 'status'),
        Index('idx_extraction_run_started_at', 'started_at'),
        Index('idx_extraction_run_completed_at', 'completed_at'),
    )
    
    def __repr__(self):
        """String representation of the extraction run"""
        return f"<ExtractionRun(id={self.id}, plugin={self.plugin_type}, status={self.status})>"
    
    def mark_started(self):
        """Mark extraction as started"""
        self.status = ExtractionStatus.RUNNING
        self.started_at = func.now()
    
    def mark_completed(self):
        """Mark extraction as completed"""
        self.status = ExtractionStatus.COMPLETED
        self.completed_at = func.now()
    
    def mark_failed(self, error_message: str):
        """Mark extraction as failed with error message"""
        self.status = ExtractionStatus.FAILED
        self.error_message = error_message
        self.completed_at = func.now()
    
    def mark_cancelled(self):
        """Mark extraction as cancelled"""
        self.status = ExtractionStatus.CANCELLED
        self.completed_at = func.now()
    
    def get_duration_seconds(self) -> float:
        """Get extraction duration in seconds"""
        if not self.started_at or not self.completed_at:
            return 0.0
        delta = self.completed_at - self.started_at
        return delta.total_seconds()
    
    def is_running(self) -> bool:
        """Check if extraction is currently running"""
        return self.status == ExtractionStatus.RUNNING
    
    def is_completed(self) -> bool:
        """Check if extraction completed successfully"""
        return self.status == ExtractionStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """Check if extraction failed"""
        return self.status == ExtractionStatus.FAILED
    
    def to_dict(self, include_sensitive=False):
        """Convert extraction run to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove sensitive settings if needed
            if 'settings' in data and isinstance(data['settings'], dict):
                data['settings'].pop('api_key', None)
        return data
