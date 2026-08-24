"""
Document Model for SRO App V2
"""

from sqlalchemy import Column, String, Text, ForeignKey, BigInteger, Enum, Index, CheckConstraint, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum
from typing import Dict, List, Optional, Union, Any

from .base import BaseModel


class ProcessingStatus(str, enum.Enum):
    """Document processing status enumeration"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING = "pending"


class Document(BaseModel):
    """Document model for managing uploaded files"""
    
    __tablename__ = "documents"
    
    # Project relationship
    project_id = Column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Project ID this document belongs to"
    )
    
    # File information
    filename = Column(
        String(255),
        nullable=False,
        index=True,
        comment="Original filename"
    )
    
    file_path = Column(
        String(500),
        nullable=False,
        comment="File storage path"
    )
    
    file_hash = Column(
        String(64),  # SHA-256 hash length
        nullable=False,
        index=True,
        comment="SHA-256 hash of the file"
    )
    
    file_size = Column(
        BigInteger,
        nullable=False,
        comment="File size in bytes"
    )
    
    mime_type = Column(
        String(100),
        nullable=True,
        comment="MIME type of the file"
    )
    
    # Processing information
    processing_status = Column(
        Enum(ProcessingStatus),
        nullable=False,
        default=ProcessingStatus.UPLOADED,
        index=True,
        comment="Current processing status"
    )
    
    error_message = Column(Text, nullable=True)
    
    # Metadata and content
    doc_metadata = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Document metadata as JSON"
    )
    
    content_preview = Column(
        Text,
        nullable=True,
        comment="Preview of document content"
    )

    extracted_text = Column(
        Text,
        nullable=True,
        comment="Full text extracted from all pages of the document"
    )

    token_in = Column(
        BigInteger,
        nullable=True,
        comment="Total prompt tokens used across LLM calls for this document"
    )

    token_out = Column(
        BigInteger,
        nullable=True,
        comment="Total completion tokens used across LLM calls for this document"
    )

    cost_thb = Column(
        Float,
        nullable=True,
        comment="Estimated total cost in Thai Baht for LLM processing"
    )

    total_pages = Column(
        BigInteger,
        nullable=True,
        comment="Total number of pages (for PDFs)"
    )
    
    total_words = Column(
        BigInteger,
        nullable=True,
        comment="Total word count in document"
    )

    # ── Fine-tuning dataset consent & provenance ─────────────────────────
    # PDPA: consent is opt-in (default False). Only documents with
    # consent_for_training=True are eligible for the training-dataset export.
    consent_for_training = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
        comment="Teacher consent to use this document for model fine-tuning (PDPA opt-in)"
    )
    source_type = Column(
        String(20),
        nullable=True,
        comment="KRU source category: exam | lesson_plan"
    )

    # Relationships
    project = relationship(
        "Project",
        back_populates="documents"
    )
    
    text_chunks = relationship(
        "TextChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )
    
    sros = relationship(
        "SRO",
        back_populates="document",
        cascade="all, delete-orphan"
    )
    
    extraction_runs = relationship(
        "ExtractionRun",
        back_populates="document",
        cascade="all, delete-orphan"
    )
    
    # Constraints and indexes
    __table_args__ = (
        CheckConstraint('file_size > 0', name='check_file_size_positive'),
        CheckConstraint('total_pages >= 0', name='check_total_pages_non_negative'),
        CheckConstraint('total_words >= 0', name='check_total_words_non_negative'),
        Index('idx_document_project_status', 'project_id', 'processing_status'),
        Index('idx_document_project_upload', 'project_id', 'created_at'),
        Index('idx_document_file_hash', 'file_hash'),
        Index('idx_document_filename', 'filename'),
    )
    
    def __repr__(self):
        """String representation of the document"""
        return f"<Document(id={self.id}, filename={self.filename}, project_id={self.project_id})>"
    
    def update_status(self, new_status: ProcessingStatus, error_message: str = None):
        """Update document processing status"""
        self.processing_status = new_status
        if error_message:
            self.error_message = error_message
        elif new_status != ProcessingStatus.FAILED:
            self.error_message = None
    
    def get_metadata(self, key: str, default=None):
        """Get a specific metadata value"""
        if not self.doc_metadata:
            self.doc_metadata = {}
        return self.doc_metadata.get(key, default)
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata value"""
        if not self.doc_metadata:
            self.doc_metadata = {}
        self.doc_metadata[key] = value
    
    def is_processing_complete(self) -> bool:
        """Check if processing is complete"""
        return self.processing_status == ProcessingStatus.COMPLETED
    
    def is_processing_failed(self) -> bool:
        """Check if processing has failed"""
        return self.processing_status == ProcessingStatus.FAILED
    
    def get_file_size_mb(self) -> float:
        """Get file size in megabytes"""
        return self.file_size / (1024 * 1024)
    
    def to_dict(self, include_sensitive=False):
        """Convert document to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove file path if not needed
            data.pop('file_path', None)
        return data
