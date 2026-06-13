"""
SRO and Knowledge Graph Schemas for SRO App V2
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

from .base import BaseSchema
from ..models.sro import RelationshipType, EntityType
from ..models.knowledge_graph import GraphType, Direction


# SRO Schemas
class SROBase(BaseModel):
    """Base SRO schema with common fields"""
    
    subject: str = Field(..., min_length=1, max_length=500, description="Subject entity")
    relationship: RelationshipType = Field(..., description="Relationship type")
    object: str = Field(..., min_length=1, max_length=500, description="Object entity")
    context: Optional[str] = Field(None, description="Supporting context")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    subject_type: EntityType = Field(..., description="Subject entity type")
    object_type: EntityType = Field(..., description="Object entity type")
    statistical_significance: Optional[Dict[str, Any]] = Field(None, description="Statistical significance data")
    effect_size: Optional[Dict[str, Any]] = Field(None, description="Effect size data")
    section: Optional[str] = Field(None, max_length=100, description="Document section")
    
    @validator('subject', 'object')
    def validate_entities(cls, v):
        """Validate subject and object strings"""
        if not v.strip():
            raise ValueError('Subject and object cannot be empty')
        return v.strip()


class SROCreate(SROBase):
    """Schema for creating a new SRO"""
    
    document_id: Optional[UUID] = Field(None, description="Source document ID")
    text_chunk_id: Optional[UUID] = Field(None, description="Source text chunk ID")


class SROUpdate(BaseModel):
    """Schema for updating SRO information"""
    
    subject: Optional[str] = Field(None, min_length=1, max_length=500, description="Subject entity")
    relationship: Optional[RelationshipType] = Field(None, description="Relationship type")
    object: Optional[str] = Field(None, min_length=1, max_length=500, description="Object entity")
    context: Optional[str] = Field(None, description="Supporting context")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    subject_type: Optional[EntityType] = Field(None, description="Subject entity type")
    object_type: Optional[EntityType] = Field(None, description="Object entity type")
    statistical_significance: Optional[Dict[str, Any]] = Field(None, description="Statistical significance data")
    effect_size: Optional[Dict[str, Any]] = Field(None, description="Effect size data")
    section: Optional[str] = Field(None, max_length=100, description="Document section")
    is_validated: Optional[bool] = Field(None, description="Validation status")
    validation_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Validation score")
    
    @validator('subject', 'object')
    def validate_entities(cls, v):
        """Validate subject and object strings if provided"""
        if v is not None:
            if not v.strip():
                raise ValueError('Subject and object cannot be empty')
            return v.strip()
        return v


class SRORead(BaseSchema):
    """Schema for reading SRO information"""
    
    subject: str = Field(..., description="Subject entity")
    relationship: RelationshipType = Field(..., description="Relationship type")
    object: str = Field(..., description="Object entity")
    context: Optional[str] = Field(None, description="Supporting context")
    confidence: float = Field(..., description="Confidence score")
    subject_type: EntityType = Field(..., description="Subject entity type")
    object_type: EntityType = Field(..., description="Object entity type")
    statistical_significance: Optional[Dict[str, Any]] = Field(None, description="Statistical significance data")
    effect_size: Optional[Dict[str, Any]] = Field(None, description="Effect size data")
    document_id: Optional[UUID] = Field(None, description="Source document ID")
    text_chunk_id: Optional[UUID] = Field(None, description="Source text chunk ID")
    section: Optional[str] = Field(None, description="Document section")
    is_validated: bool = Field(..., description="Validation status")
    validation_score: Optional[float] = Field(None, description="Validation score")


class SROReadMinimal(BaseModel):
    """Minimal SRO schema for lists"""
    
    id: UUID = Field(..., description="SRO ID")
    subject: str = Field(..., description="Subject entity")
    relationship: RelationshipType = Field(..., description="Relationship type")
    object: str = Field(..., description="Object entity")
    confidence: float = Field(..., description="Confidence score")
    created_at: datetime = Field(..., description="Creation timestamp")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat()
        }


# Entity Schemas
class EntityBase(BaseModel):
    """Base entity schema with common fields"""
    
    entity_name: str = Field(..., min_length=1, max_length=500, description="Original entity name")
    canonical_name: str = Field(..., min_length=1, max_length=500, description="Canonical name")
    entity_type: EntityType = Field(..., description="Entity type")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    aliases: Optional[List[str]] = Field(None, description="List of aliases")
    synonyms: Optional[List[str]] = Field(None, description="List of synonyms")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Entity metadata")
    description: Optional[str] = Field(None, description="Entity description")
    external_ids: Optional[Dict[str, str]] = Field(None, description="External database IDs")
    
    @validator('entity_name', 'canonical_name')
    def validate_names(cls, v):
        """Validate entity names"""
        if not v.strip():
            raise ValueError('Entity names cannot be empty')
        return v.strip()


class EntityCreate(EntityBase):
    """Schema for creating a new entity"""
    
    source_documents: Optional[List[UUID]] = Field(None, description="Source document IDs")
    first_seen: Optional[str] = Field(None, description="First seen location")


class EntityUpdate(BaseModel):
    """Schema for updating entity information"""
    
    entity_name: Optional[str] = Field(None, min_length=1, max_length=500, description="Original entity name")
    canonical_name: Optional[str] = Field(None, min_length=1, max_length=500, description="Canonical name")
    entity_type: Optional[EntityType] = Field(None, description="Entity type")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    is_standardized: Optional[bool] = Field(None, description="Standardization status")
    aliases: Optional[List[str]] = Field(None, description="List of aliases")
    synonyms: Optional[List[str]] = Field(None, description="List of synonyms")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Entity metadata")
    description: Optional[str] = Field(None, description="Entity description")
    external_ids: Optional[Dict[str, str]] = Field(None, description="External database IDs")
    is_curated: Optional[bool] = Field(None, description="Curation status")
    curator_notes: Optional[str] = Field(None, description="Curator notes")
    
    @validator('entity_name', 'canonical_name')
    def validate_names(cls, v):
        """Validate entity names if provided"""
        if v is not None:
            if not v.strip():
                raise ValueError('Entity names cannot be empty')
            return v.strip()
        return v


class EntityRead(BaseSchema):
    """Schema for reading entity information"""
    
    entity_name: str = Field(..., description="Original entity name")
    canonical_name: str = Field(..., description="Canonical name")
    entity_type: EntityType = Field(..., description="Entity type")
    confidence: float = Field(..., description="Confidence score")
    is_standardized: bool = Field(..., description="Standardization status")
    aliases: Optional[List[str]] = Field(None, description="List of aliases")
    synonyms: Optional[List[str]] = Field(None, description="List of synonyms")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Entity metadata")
    description: Optional[str] = Field(None, description="Entity description")
    external_ids: Optional[Dict[str, str]] = Field(None, description="External database IDs")
    source_documents: Optional[List[UUID]] = Field(None, description="Source document IDs")
    first_seen: Optional[str] = Field(None, description="First seen location")
    is_curated: bool = Field(..., description="Curation status")
    curator_notes: Optional[str] = Field(None, description="Curator notes")


class EntityReadMinimal(BaseModel):
    """Minimal entity schema for lists"""
    
    id: UUID = Field(..., description="Entity ID")
    entity_name: str = Field(..., description="Original entity name")
    canonical_name: str = Field(..., description="Canonical name")
    entity_type: EntityType = Field(..., description="Entity type")
    confidence: float = Field(..., description="Confidence score")
    is_standardized: bool = Field(..., description="Standardization status")
    
    class Config:
        from_attributes = True
        json_encoders = {
            UUID: lambda v: str(v)
        }


# Knowledge Graph Schemas
class KnowledgeGraphBase(BaseModel):
    """Base knowledge graph schema with common fields"""
    
    sro_id: UUID = Field(..., description="Source SRO ID")
    subject_entity_id: UUID = Field(..., description="Subject entity ID")
    object_entity_id: UUID = Field(..., description="Object entity ID")
    weight: float = Field(..., ge=0.0, description="Edge weight")
    direction: Direction = Field(..., description="Edge direction")
    graph_type: GraphType = Field(..., description="Graph type")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    context: Optional[Dict[str, Any]] = Field(None, description="Edge context")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Edge metadata")
    temporal_context: Optional[Dict[str, Any]] = Field(None, description="Temporal context")
    spatial_context: Optional[Dict[str, Any]] = Field(None, description="Spatial context")
    evidence_count: float = Field(..., ge=0.0, description="Evidence count")
    source_documents: Optional[Dict[str, Any]] = Field(None, description="Source documents")


class KnowledgeGraphCreate(KnowledgeGraphBase):
    """Schema for creating a new knowledge graph edge"""
    
    pass


class KnowledgeGraphUpdate(BaseModel):
    """Schema for updating knowledge graph edge"""
    
    weight: Optional[float] = Field(None, ge=0.0, description="Edge weight")
    direction: Optional[Direction] = Field(None, description="Edge direction")
    graph_type: Optional[GraphType] = Field(None, description="Graph type")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    is_validated: Optional[bool] = Field(None, description="Validation status")
    context: Optional[Dict[str, Any]] = Field(None, description="Edge context")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Edge metadata")
    temporal_context: Optional[Dict[str, Any]] = Field(None, description="Temporal context")
    spatial_context: Optional[Dict[str, Any]] = Field(None, description="Spatial context")
    evidence_count: Optional[float] = Field(None, ge=0.0, description="Evidence count")


class KnowledgeGraphRead(BaseSchema):
    """Schema for reading knowledge graph edge"""
    
    sro_id: UUID = Field(..., description="Source SRO ID")
    subject_entity_id: UUID = Field(..., description="Subject entity ID")
    object_entity_id: UUID = Field(..., description="Object entity ID")
    weight: float = Field(..., description="Edge weight")
    direction: Direction = Field(..., description="Edge direction")
    graph_type: GraphType = Field(..., description="Graph type")
    confidence: float = Field(..., description="Confidence score")
    is_validated: bool = Field(..., description="Validation status")
    context: Optional[Dict[str, Any]] = Field(None, description="Edge context")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Edge metadata")
    temporal_context: Optional[Dict[str, Any]] = Field(None, description="Temporal context")
    spatial_context: Optional[Dict[str, Any]] = Field(None, description="Spatial context")
    evidence_count: float = Field(..., description="Evidence count")
    source_documents: Optional[Dict[str, Any]] = Field(None, description="Source documents")


# Combined Schemas
class SROWithEntities(SRORead):
    """SRO schema with related entities"""
    
    subject_entity: Optional[EntityReadMinimal] = Field(None, description="Subject entity")
    object_entity: Optional[EntityReadMinimal] = Field(None, description="Object entity")


class EntityWithSROs(EntityRead):
    """Entity schema with related SROs"""
    
    subject_sros: Optional[List[SROReadMinimal]] = Field(None, description="SROs where entity is subject")
    object_sros: Optional[List[SROReadMinimal]] = Field(None, description="SROs where entity is object")


class GraphEdge(BaseModel):
    """Graph edge for visualization"""
    
    source: UUID = Field(..., description="Source entity ID")
    target: UUID = Field(..., description="Target entity ID")
    weight: float = Field(..., description="Edge weight")
    relationship: RelationshipType = Field(..., description="Relationship type")
    confidence: float = Field(..., description="Confidence score")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v)
        }


class GraphNode(BaseModel):
    """Graph node for visualization"""
    
    id: UUID = Field(..., description="Entity ID")
    name: str = Field(..., description="Entity name")
    type: EntityType = Field(..., description="Entity type")
    confidence: float = Field(..., description="Entity confidence")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v)
        }


class GraphData(BaseModel):
    """Complete graph data for visualization"""
    
    nodes: List[GraphNode] = Field(..., description="Graph nodes")
    edges: List[GraphEdge] = Field(..., description="Graph edges")
    
    class Config:
        json_encoders = {
            UUID: lambda v: str(v)
        }
