"""
Knowledge Graph Model for SRO App V2
"""

from sqlalchemy import Column, Float, ForeignKey, Enum, Index, CheckConstraint, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum

from typing import Dict, List, Optional, Any

from .base import BaseModel


class GraphType(str, enum.Enum):
    """Knowledge graph type enumeration"""
    CAUSAL = "causal"
    INTERACTION = "interaction"
    REGULATORY = "regulatory"
    CORRELATION = "correlation"
    HIERARCHICAL = "hierarchical"
    TEMPORAL = "temporal"
    SPATIAL = "spatial"
    FUNCTIONAL = "functional"
    MIXED = "mixed"


class Direction(str, enum.Enum):
    """Edge direction enumeration"""
    DIRECTED = "directed"
    UNDIRECTED = "undirected"
    BIDIRECTIONAL = "bidirectional"


class KnowledgeGraph(BaseModel):
    """Knowledge graph model for managing SRO relationships as graph edges"""
    
    __tablename__ = "knowledge_graph"
    
    # Core relationship fields
    sro_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sros.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Source SRO ID"
    )
    
    subject_entity_id = Column(
        UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Subject entity ID"
    )
    
    object_entity_id = Column(
        UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Object entity ID"
    )
    
    # Graph properties
    weight = Column(
        Float,
        nullable=False,
        default=1.0,
        index=True,
        comment="Edge weight representing relationship strength"
    )
    
    direction = Column(
        Enum(Direction),
        nullable=False,
        default=Direction.DIRECTED,
        index=True,
        comment="Direction of the relationship"
    )
    
    graph_type = Column(
        Enum(GraphType),
        nullable=False,
        default=GraphType.MIXED,
        index=True,
        comment="Type of graph this edge belongs to"
    )
    
    # Confidence and quality
    confidence = Column(
        Float,
        nullable=False,
        default=0.7,
        index=True,
        comment="Confidence score for this graph edge (0.0 to 1.0)"
    )
    
    is_validated = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether this edge has been validated"
    )
    
    # Context and metadata
    context = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Additional context information for this edge"
    )
    
    edge_metadata = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Edge metadata as JSON"
    )
    
    # Temporal information
    temporal_context = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Temporal context (time-based relationships)"
    )
    
    spatial_context = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Spatial context (location-based relationships)"
    )
    
    # Evidence and sources
    evidence_count = Column(
        Float,
        nullable=False,
        default=1.0,
        comment="Number of evidence sources supporting this edge"
    )
    
    source_documents = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Source document information"
    )
    
    # Relationships
    # sro = relationship(
    #     "SRO",
    #     back_populates="knowledge_graph_edges"
    # )
    
    __table_args__ = (
        CheckConstraint('weight >= 0.0', name='check_weight_non_negative'),
        CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_graph_confidence_range'),
        CheckConstraint('evidence_count >= 0.0', name='check_evidence_count_non_negative'),
        # Unique constraint to prevent duplicate edges
        Index('uq_knowledge_graph_edge', 'subject_entity_id', 'object_entity_id', 'sro_id', unique=True),
        # Performance indexes
        Index('idx_kg_subject_object', 'subject_entity_id', 'object_entity_id'),
        Index('idx_kg_weight_confidence', 'weight', 'confidence'),
        Index('idx_kg_graph_type', 'graph_type', 'direction'),
        Index('idx_kg_validated', 'is_validated', 'confidence'),
        Index('idx_kg_evidence', 'evidence_count'),
    )
    
    def __repr__(self):
        """String representation of the knowledge graph edge"""
        return f"<KnowledgeGraph(id={self.id}, subject={self.subject_entity_id}, object={self.object_entity_id}, weight={self.weight})>"
    
    def get_context(self, key: str, default=None):
        """Get a specific context value"""
        if not self.context:
            return default
        return self.context.get(key, default)
    
    def set_context(self, key: str, value):
        """Set a specific context value"""
        if not self.context:
            self.context = {}
        self.context[key] = value
    
    def get_metadata(self, key: str, default=None):
        """Get a specific metadata value"""
        if not self.edge_metadata:
            self.edge_metadata = {}
        return self.edge_metadata.get(key, default)
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata value"""
        if not self.edge_metadata:
            self.edge_metadata = {}
        self.edge_metadata[key] = value
    
    def get_temporal_context(self, key: str, default=None):
        """Get a specific temporal context value"""
        if not self.temporal_context:
            return default
        return self.temporal_context.get(key, default)
    
    def set_temporal_context(self, key: str, value):
        """Set a specific temporal context value"""
        if not self.temporal_context:
            self.temporal_context = {}
        self.temporal_context[key] = value
    
    def is_high_weight(self, threshold: float = 0.8) -> bool:
        """Check if edge has high weight"""
        return self.weight >= threshold
    
    def is_high_confidence(self, threshold: float = 0.8) -> bool:
        """Check if edge has high confidence"""
        return self.confidence >= threshold
    
    def strengthen_edge(self, additional_weight: float = 0.1):
        """Strengthen the edge by adding weight and evidence"""
        self.weight += additional_weight
        self.evidence_count += 1.0
    
    def validate_edge(self, validator_confidence: float = 0.9):
        """Validate the edge with given confidence"""
        self.is_validated = True
        self.confidence = validator_confidence
    
    def to_dict(self, include_sensitive=False):
        """Convert knowledge graph edge to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove sensitive data if needed
            pass
        return data
    
    @classmethod
    def create_from_sro(cls, sro, subject_entity_id: UUID, object_entity_id: UUID, weight: float = 1.0):
        """Create knowledge graph edge from SRO"""
        # Determine graph type based on relationship
        graph_type_mapping = {
            "causes": GraphType.CAUSAL,
            "inhibits": GraphType.REGULATORY,
            "activates": GraphType.REGULATORY,
            "regulates": GraphType.REGULATORY,
            "increases": GraphType.CORRELATION,
            "decreases": GraphType.CORRELATION,
            "correlates_with": GraphType.CORRELATION,
            "binds_to": GraphType.INTERACTION,
            "interacts_with": GraphType.INTERACTION,
            "affects": GraphType.FUNCTIONAL,
            "depends_on": GraphType.HIERARCHICAL,
            "competes_with": GraphType.INTERACTION,
            "synergizes_with": GraphType.INTERACTION,
            "antagonizes_with": GraphType.INTERACTION,
        }
        
        graph_type = graph_type_mapping.get(sro.relationship_type.value, GraphType.MIXED)
        
        return cls(
            sro_id=sro.id,
            subject_entity_id=subject_entity_id,
            object_entity_id=object_entity_id,
            weight=weight,
            direction=Direction.DIRECTED,
            graph_type=graph_type,
            confidence=sro.confidence,
            context={"original_relationship": sro.relationship_type.value}
        )
