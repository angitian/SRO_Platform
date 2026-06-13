"""
SRO Model for SRO App V2
"""

from sqlalchemy import Column, String, Text, Float, ForeignKey, Enum, Index, CheckConstraint, Boolean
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


# Enums from DOMAIN_SCHEMA_MASTER.md
class RelationshipType(str, enum.Enum):
    """Standardized relationship types for all domains"""
    CAUSES = "causes"
    INHIBITS = "inhibits"
    ACTIVATES = "activates"
    REGULATES = "regulates"
    INCREASES = "increases"
    DECREASES = "decreases"
    CORRELATES_WITH = "correlates_with"
    BINDS_TO = "binds_to"
    INTERACTS_WITH = "interacts_with"
    AFFECTS = "affects"
    DEPENDS_ON = "depends_on"
    COMPETES_WITH = "competes_with"
    SYNERGIZES_WITH = "synergizes_with"
    ANTAGONIZES_WITH = "antagonizes_with"


class EntityType(str, enum.Enum):
    """Standardized entity types across all domains"""
    GENE = "gene"
    PROTEIN = "protein"
    DISEASE = "disease"
    CHEMICAL = "chemical"
    TREATMENT = "treatment"
    SPECIES = "species"
    ECOSYSTEM = "ecosystem"
    ENVIRONMENTAL_FACTOR = "environmental_factor"
    BEHAVIOR = "behavior"
    CONCEPT = "concept"
    UNKNOWN = "unknown"


class SRO(BaseModel):
    """Subject-Relationship-Object model following SRODomain structure"""
    
    __tablename__ = "sros"
    
    # Core SRO fields (from SRODomain object)
    subject = Column(
        String(500),
        nullable=False,
        index=True,
        comment="Subject entity in the SRO relationship"
    )
    
    relationship_type = Column(
        Enum(RelationshipType),
        nullable=False,
        index=True,
        comment="Type of relationship between subject and object"
    )
    
    object = Column(
        String(500),
        nullable=False,
        index=True,
        comment="Object entity in the SRO relationship"
    )
    
    context = Column(
        Text,
        nullable=True,
        comment="Supporting evidence or context for the SRO"
    )
    
    confidence = Column(
        Float,
        nullable=False,
        default=0.7,
        index=True,
        comment="Confidence score (0.0 to 1.0)"
    )
    
    # Classification fields (from EntityType enum)
    subject_type = Column(
        Enum(EntityType),
        nullable=False,
        default=EntityType.UNKNOWN,
        index=True,
        comment="Type of the subject entity"
    )
    
    object_type = Column(
        Enum(EntityType),
        nullable=False,
        default=EntityType.UNKNOWN,
        index=True,
        comment="Type of the object entity"
    )
    
    # Statistical information
    statistical_significance = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Statistical significance data (p-value, confidence intervals, etc.)"
    )
    
    effect_size = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Effect size data (Cohen's d, odds ratio, etc.)"
    )
    
    # Entity references
    subject_entity_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="Subject entity reference (temporarily no foreign key)"
    )
    
    object_entity_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="Object entity reference (temporarily no foreign key)"
    )
    
    # Source information
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Source document ID"
    )
    
    extraction_run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("extraction_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Extraction run that produced this SRO"
    )
    
    plugin_type = Column(
        Enum(PluginType),
        nullable=True,
        index=True,
        comment="Plugin type that extracted this SRO (denormalized for performance)"
    )
    
    text_chunk_id = Column(
        UUID(as_uuid=True),
        ForeignKey("text_chunks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Source text chunk ID"
    )
    
    section = Column(
        String(100),
        nullable=True,
        index=True,
        comment="Document section where SRO was found"
    )
    
    # Quality and validation
    is_validated = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether this SRO has been validated"
    )
    
    validation_score = Column(
        Float,
        nullable=True,
        comment="Validation score from quality assessment"
    )
    
    # Relationships
    document = relationship(
        "Document",
        back_populates="sros"
    )
    
    extraction_run = relationship(
        "ExtractionRun",
        back_populates="sros"
    )
    
    text_chunk = relationship(
        "TextChunk",
        back_populates="sros"
    )
    
    # subject_entity = relationship(
    #     "Entity",
    #     foreign_keys="SRO.subject_entity_id",
    #     back_populates="subject_sros"
    # )
    
    # object_entity = relationship(
    #     "Entity",
    #     foreign_keys="SRO.object_entity_id",
    #     back_populates="object_sros"
    # )
    
    # knowledge_graph_edges = relationship(
    #     "KnowledgeGraph",
    #     back_populates="sro",
    #     cascade="all, delete-orphan"
    # )
    
    # Constraints and indexes
    __table_args__ = (
        CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_confidence_range'),
        CheckConstraint('validation_score >= 0.0 AND validation_score <= 1.0', name='check_validation_score_range'),
        Index('idx_sro_subject_object', 'subject', 'object'),
        Index('idx_sro_relationship_type', 'relationship_type', 'subject_type', 'object_type'),
        Index('idx_sro_confidence', 'confidence'),
        Index('idx_sro_document_section', 'document_id', 'section'),
        Index('idx_sro_chunk_confidence', 'text_chunk_id', 'confidence'),
        Index('idx_sro_subject_type', 'subject_type'),
        Index('idx_sro_object_type', 'object_type'),
    )
    
    def __repr__(self):
        """String representation of the SRO"""
        return f"<SRO(id={self.id}, subject={self.subject}, relationship={self.relationship_type}, object={self.object})>"
    
    def get_statistical_data(self, key: str, default=None):
        """Get statistical significance data"""
        if not self.statistical_significance:
            return default
        return self.statistical_significance.get(key, default)
    
    def set_statistical_data(self, key: str, value):
        """Set statistical significance data"""
        if not self.statistical_significance:
            self.statistical_significance = {}
        self.statistical_significance[key] = value
    
    def get_effect_size_data(self, key: str, default=None):
        """Get effect size data"""
        if not self.effect_size:
            return default
        return self.effect_size.get(key, default)
    
    def set_effect_size_data(self, key: str, value):
        """Set effect size data"""
        if not self.effect_size:
            self.effect_size = {}
        self.effect_size[key] = value
    
    def is_high_confidence(self, threshold: float = 0.8) -> bool:
        """Check if SRO has high confidence"""
        return self.confidence >= threshold
    
    def is_statistically_significant(self, p_value_threshold: float = 0.05) -> bool:
        """Check if SRO is statistically significant"""
        p_value = self.get_statistical_data('p_value')
        if p_value is None:
            return False
        return p_value <= p_value_threshold
    
    def to_dict(self, include_sensitive=False):
        """Convert SRO to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove sensitive data if needed
            pass
        return data
