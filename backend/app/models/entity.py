"""
Entity Model for SRO App V2
"""

from sqlalchemy import Column, String, Text, Float, Enum, Index, CheckConstraint, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy import JSON
import enum

from typing import Dict, List, Optional, Any

from .base import BaseModel


# EntityType enum from DOMAIN_SCHEMA_MASTER.md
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


class Entity(BaseModel):
    """Entity model for standardized entity management"""
    
    __tablename__ = "entities"
    
    # Core entity fields
    entity_name = Column(
        String(500),
        nullable=False,
        index=True,
        comment="Original entity name as found in text"
    )
    
    canonical_name = Column(
        String(500),
        nullable=False,
        index=True,
        comment="Standardized canonical name for the entity"
    )
    
    entity_type = Column(
        Enum(EntityType),
        nullable=False,
        default=EntityType.UNKNOWN,
        index=True,
        comment="Type of entity according to EntityType enum"
    )
    
    # Confidence and quality
    confidence = Column(
        Float,
        nullable=False,
        default=0.7,
        index=True,
        comment="Confidence score for entity identification (0.0 to 1.0)"
    )
    
    is_standardized = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether the entity has been standardized"
    )
    
    # Aliases and synonyms
    aliases = Column(
        JSON,
        nullable=True,
        default=list,
        comment="List of alternative names and aliases as JSON"
    )
    
    synonyms = Column(
        JSON,
        nullable=True,
        default=list,
        comment="List of known synonyms as JSON"
    )
    
    # Metadata and classification
    entity_metadata = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Entity metadata as JSON"
    )
    
    description = Column(
        Text,
        nullable=True,
        comment="Entity description or definition"
    )
    
    # External references
    external_ids = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="External database IDs (e.g., UniProt, PubChem, etc.)"
    )
    
    # Source information
    source_documents = Column(
        JSON,
        nullable=True,
        default=list,
        comment="List of source document IDs as JSON"
    )
    
    first_seen = Column(
        String(100),
        nullable=True,
        comment="First document section where entity was seen"
    )
    
    # Validation and curation
    is_curated = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether the entity has been manually curated"
    )
    
    curator_notes = Column(
        Text,
        nullable=True,
        comment="Notes from entity curation"
    )
    
    # Relationships (temporarily disabled for testing)
    # subject_sros = relationship(
    #     "SRO",
    #     foreign_keys="SRO.subject_entity_id",
    #     back_populates="subject_entity"
    # )
    
    # object_sros = relationship(
    #     "SRO",
    #     foreign_keys="SRO.object_entity_id",
    #     back_populates="object_entity"
    # )
    
    # subject_knowledge_graph_edges = relationship(
    #     "KnowledgeGraph",
    #     foreign_keys="KnowledgeGraph.subject_entity_id",
    #     back_populates="subject_entity"
    # )
    
    # object_knowledge_graph_edges = relationship(
    #     "KnowledgeGraph",
    #     foreign_keys="KnowledgeGraph.object_entity_id",
    #     back_populates="object_entity"
    # )
    
    # Constraints and indexes
    __table_args__ = (
        CheckConstraint('confidence >= 0.0 AND confidence <= 1.0', name='check_entity_confidence_range'),
        Index('idx_entity_canonical_type', 'canonical_name', 'entity_type'),
        Index('idx_entity_name_type', 'entity_name', 'entity_type'),
        Index('idx_entity_confidence', 'confidence'),
        Index('idx_entity_standardized', 'is_standardized'),
        Index('idx_entity_curated', 'is_curated'),
        Index('idx_entity_canonical_name', 'canonical_name'),
    )
    
    def __repr__(self):
        """String representation of the entity"""
        return f"<Entity(id={self.id}, name={self.entity_name}, type={self.entity_type})>"
    
    def add_alias(self, alias: str):
        """Add an alias to the entity"""
        if not self.aliases:
            self.aliases = []
        if alias not in self.aliases:
            self.aliases.append(alias)
    
    def remove_alias(self, alias: str):
        """Remove an alias from the entity"""
        if self.aliases and alias in self.aliases:
            self.aliases.remove(alias)
    
    def add_synonym(self, synonym: str):
        """Add a synonym to the entity"""
        if not self.synonyms:
            self.synonyms = []
        if synonym not in self.synonyms:
            self.synonyms.append(synonym)
    
    def get_metadata(self, key: str, default=None):
        """Get a specific metadata value"""
        if not self.entity_metadata:
            self.entity_metadata = {}
        return self.entity_metadata.get(key, default)
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata value"""
        if not self.entity_metadata:
            self.entity_metadata = {}
        self.entity_metadata[key] = value
    
    def get_external_id(self, database: str, default=None):
        """Get external ID for a specific database"""
        if not self.external_ids:
            return default
        return self.external_ids.get(database, default)
    
    def set_external_id(self, database: str, external_id: str):
        """Set external ID for a specific database"""
        if not self.external_ids:
            self.external_ids = {}
        self.external_ids[database] = external_id
    
    def is_high_confidence(self, threshold: float = 0.8) -> bool:
        """Check if entity has high confidence"""
        return self.confidence >= threshold
    
    def standardize(self, canonical_name: str):
        """Mark entity as standardized with canonical name"""
        self.canonical_name = canonical_name
        self.is_standardized = True
    
    def add_source_document(self, document_id: UUID):
        """Add a source document ID"""
        if not self.source_documents:
            self.source_documents = []
        if document_id not in self.source_documents:
            self.source_documents.append(document_id)
    
    def to_dict(self, include_sensitive=False):
        """Convert entity to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove curator notes if not needed
            data.pop('curator_notes', None)
        return data
    
    @classmethod
    def create_from_text(cls, entity_name: str, entity_type: EntityType, confidence: float = 0.7):
        """Create entity from text with basic standardization"""
        # Apply basic standardization logic from DOMAIN_SCHEMA_MASTER.md
        canonical_name = entity_name.strip().lower()
        
        # Remove common prefixes/suffixes based on entity type
        if entity_type == EntityType.GENE:
            canonical_name = canonical_name.replace('gene', '').strip()
        elif entity_type == EntityType.PROTEIN:
            canonical_name = canonical_name.replace('protein', '').strip()
        
        return cls(
            entity_name=entity_name,
            canonical_name=canonical_name,
            entity_type=entity_type,
            confidence=confidence
        )
