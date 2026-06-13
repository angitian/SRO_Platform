"""
Text Chunk Model for SRO App V2
"""

from sqlalchemy import Column, String, Text, ForeignKey, BigInteger, Enum, Index, CheckConstraint, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum
from typing import Dict, List, Optional, Union, Any

from .base import BaseModel


class ChunkType(str, enum.Enum):
    """Text chunk type enumeration"""
    ABSTRACT = "abstract"
    INTRODUCTION = "introduction"
    METHODS = "methods"
    RESULTS = "results"
    DISCUSSION = "discussion"
    CONCLUSION = "conclusion"
    REFERENCES = "references"
    APPENDIX = "appendix"
    GENERAL = "general"


class ProcessingStatus(str, enum.Enum):
    """Chunk processing status enumeration"""
    CREATED = "created"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING = "pending"


class TextChunk(BaseModel):
    """Text chunk model for managing document text segments"""
    
    __tablename__ = "text_chunks"
    
    # Document relationship
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Document ID this chunk belongs to"
    )
    
    # Extraction run relationship
    extraction_run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("extraction_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Extraction run that produced this chunk"
    )
    
    # Chunk identification
    chunk_index = Column(
        BigInteger,
        nullable=False,
        comment="Sequential index of the chunk within the document"
    )
    
    # Content information
    content = Column(
        Text,
        nullable=False,
        comment="Text content of the chunk"
    )
    
    word_count = Column(
        BigInteger,
        nullable=False,
        comment="Number of words in the chunk"
    )
    
    character_count = Column(
        BigInteger,
        nullable=False,
        comment="Number of characters in the chunk"
    )
    
    # Classification
    section = Column(
        String(100),
        nullable=True,
        index=True,
        comment="Document section this chunk belongs to"
    )
    
    chunk_type = Column(
        Enum(ChunkType),
        nullable=False,
        default=ChunkType.GENERAL,
        index=True,
        comment="Type of content in this chunk"
    )
    
    # Processing status
    processing_status = Column(
        Enum(ProcessingStatus),
        nullable=False,
        default=ProcessingStatus.CREATED,
        index=True,
        comment="Current processing status"
    )
    
    error_message = Column(
        Text,
        nullable=True,
        comment="Error message if processing failed"
    )
    
    # Metadata
    chunk_metadata = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Chunk metadata as JSON"
    )
    
    # Position information
    start_page = Column(
        BigInteger,
        nullable=True,
        comment="Starting page number in the document"
    )
    
    end_page = Column(
        BigInteger,
        nullable=True,
        comment="Ending page number in the document"
    )
    
    start_char = Column(
        BigInteger,
        nullable=True,
        comment="Starting character position in the document"
    )
    
    end_char = Column(
        BigInteger,
        nullable=True,
        comment="Ending character position in the document"
    )
    
    # Relationships
    document = relationship(
        "Document",
        back_populates="text_chunks"
    )
    
    extraction_run = relationship(
        "ExtractionRun",
        back_populates="text_chunks"
    )
    
    sros = relationship(
        "SRO",
        back_populates="text_chunk",
        cascade="all, delete-orphan"
    )
    
    # Constraints and indexes
    __table_args__ = (
        CheckConstraint('chunk_index >= 0', name='check_chunk_index_non_negative'),
        CheckConstraint('word_count >= 0', name='check_word_count_non_negative'),
        CheckConstraint('character_count >= 0', name='check_character_count_non_negative'),
        CheckConstraint('start_page >= 0', name='check_start_page_non_negative'),
        CheckConstraint('end_page >= 0', name='check_end_page_non_negative'),
        CheckConstraint('start_char >= 0', name='check_start_char_non_negative'),
        CheckConstraint('end_char >= 0', name='check_end_char_non_negative'),
        UniqueConstraint('document_id', 'chunk_index', name='uq_document_chunk_index'),
        Index('idx_chunk_document_status', 'document_id', 'processing_status'),
        Index('idx_chunk_document_type', 'document_id', 'chunk_type'),
        Index('idx_chunk_document_section', 'document_id', 'section'),
        Index('idx_chunk_created_at', 'created_at'),
    )
    
    def __repr__(self):
        """String representation of the text chunk"""
        return f"<TextChunk(id={self.id}, document_id={self.document_id}, chunk_index={self.chunk_index})>"
    
    def update_status(self, new_status: ProcessingStatus, error_message: str = None):
        """Update chunk processing status"""
        self.processing_status = new_status
        if error_message:
            self.error_message = error_message
        elif new_status != ProcessingStatus.FAILED:
            self.error_message = None
    
    def get_metadata(self, key: str, default=None):
        """Get a specific metadata value"""
        if not self.chunk_metadata:
            self.chunk_metadata = {}
        return self.chunk_metadata.get(key, default)
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata value"""
        if not self.chunk_metadata:
            self.chunk_metadata = {}
        self.chunk_metadata[key] = value
    
    def is_processing_complete(self) -> bool:
        """Check if processing is complete"""
        return self.processing_status == ProcessingStatus.COMPLETED
    
    def is_processing_failed(self) -> bool:
        """Check if processing has failed"""
        return self.processing_status == ProcessingStatus.FAILED
    
    def get_word_density(self) -> float:
        """Get word density (words per character)"""
        if self.character_count == 0:
            return 0.0
        return self.word_count / self.character_count
    
    def to_dict(self, include_content=False):
        """Convert text chunk to dictionary"""
        data = super().to_dict()
        if not include_content:
            # Optionally exclude content for performance
            data.pop('content', None)
        return data
