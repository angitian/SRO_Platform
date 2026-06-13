# Domain Schema Master Documentation

## Overview
This document defines the master schema for the SRO system, establishing the "iron rules" that all plugins must follow to ensure data consistency and interoperability. This schema enables the synthesis system to work seamlessly with data from multiple plugins (Research, KRU, etc.).

## Core Domain Objects

### 1. SRODomain Object

#### Primary SRO Entity
```python
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

class RelationshipType(Enum):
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
    ANTAGONIZES = "antagonizes_with"

class EntityType(Enum):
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

@dataclass
class SRODomain:
    """Master SRO object - all plugins must conform to this structure"""
    # Core identifiers
    id: Optional[int] = None
    uuid: Optional[str] = None
    
    # Core SRO components (REQUIRED)
    subject: str = ""
    relationship: RelationshipType = RelationshipType.AFFECTS
    object: str = ""
    
    # Context and evidence
    context: str = ""
    source_chunk_id: Optional[int] = None
    source_document_id: Optional[int] = None
    section: Optional[str] = None  # Abstract, Methods, Results, etc.
    
    # Confidence and quality metrics
    confidence: float = 0.7  # 0.0 to 1.0
    quality_score: float = 0.7  # 0.0 to 1.0
    
    # Entity classification
    subject_type: EntityType = EntityType.UNKNOWN
    object_type: EntityType = EntityType.UNKNOWN
    
    # Temporal and spatial information
    temporal_context: Optional[str] = None  # "during treatment", "after exposure"
    spatial_context: Optional[str] = None   # "in nucleus", "in cytoplasm"
    
    # Statistical information
    statistical_significance: Optional[Dict[str, Any]] = None
    effect_size: Optional[Dict[str, Any]] = None
    
    # Metadata
    extraction_method: str = "ai_extraction"
    extracted_by: str = "sro_system"
    extraction_timestamp: datetime = None
    validated: bool = False
    validation_timestamp: Optional[datetime] = None
    
    # Plugin-specific extensions (flexible for different domains)
    domain_specific: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.extraction_timestamp is None:
            self.extraction_timestamp = datetime.now()
        if self.domain_specific is None:
            self.domain_specific = {}
    
    def validate(self) -> List[str]:
        """Validate SRO against master schema rules"""
        errors = []
        
        # Required fields
        if not self.subject.strip():
            errors.append("Subject cannot be empty")
        if not self.object.strip():
            errors.append("Object cannot be empty")
        
        # Confidence bounds
        if not 0.0 <= self.confidence <= 1.0:
            errors.append("Confidence must be between 0.0 and 1.0")
        
        # Quality bounds
        if not 0.0 <= self.quality_score <= 1.0:
            errors.append("Quality score must be between 0.0 and 1.0")
        
        # Relationship type validation
        if not isinstance(self.relationship, RelationshipType):
            errors.append("Relationship must be a valid RelationshipType enum")
        
        return errors
```

### 2. Document Metadata Schema

#### Unified Document Metadata
```python
@dataclass
class DocumentMetadata:
    """Standardized document metadata for all plugins"""
    # Core identifiers
    id: Optional[int] = None
    source_id: Optional[int] = None
    file_hash: Optional[str] = None
    
    # Bibliographic information
    title: str = ""
    authors: List[str] = None
    publication_year: Optional[int] = None
    journal_name: Optional[str] = None
    doi: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    
    # Content classification
    abstract: Optional[str] = None
    keywords: List[str] = None
    paper_type: str = "research_paper"  # research_paper, review, conference, thesis
    
    # Processing information
    total_chunks: int = 0
    processed_chunks: int = 0
    status: str = "pending"  # pending, processing, completed, failed
    
    # Quality metrics
    quality_score: float = 0.0
    extraction_metadata: Dict[str, Any] = None
    
    # Timestamps
    created_at: datetime = None
    updated_at: datetime = None
    
    def __post_init__(self):
        if self.authors is None:
            self.authors = []
        if self.keywords is None:
            self.keywords = []
        if self.extraction_metadata is None:
            self.extraction_metadata = {}
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()
```

## Database Schema Master

### 1. PostgreSQL Schema (Production)

#### Core Tables
```sql
-- Core Projects Table
CREATE TABLE core_projects (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    project_name VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Sources Table (Documents)
CREATE TABLE sources (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    plugin_id INTEGER NOT NULL,
    file_hash VARCHAR(255) UNIQUE,
    filename VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    category VARCHAR(100) DEFAULT 'document',
    metadata_json JSONB,
    total_chunks INTEGER DEFAULT 0,
    processed_chunks INTEGER DEFAULT 0,
    status VARCHAR(50) DEFAULT 'pending',
    error_msg TEXT,
    last_processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);

-- Text Chunks Table
CREATE TABLE res_chunks (
    id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    word_count INTEGER DEFAULT 0,
    section VARCHAR(100),
    chunk_type VARCHAR(50) DEFAULT 'text',
    status VARCHAR(50) DEFAULT 'pending',
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES sources(id),
    UNIQUE(source_id, chunk_index)
);

-- SROs Table (Main Knowledge Graph)
CREATE TABLE res_sros (
    id SERIAL PRIMARY KEY,
    uuid UUID DEFAULT gen_random_uuid() UNIQUE,
    source_id INTEGER NOT NULL,
    chunk_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    
    -- Core SRO components
    subject TEXT NOT NULL,
    relationship VARCHAR(100) NOT NULL,
    object TEXT NOT NULL,
    context TEXT,
    
    -- Classification
    subject_type VARCHAR(50) DEFAULT 'unknown',
    object_type VARCHAR(50) DEFAULT 'unknown',
    
    -- Quality metrics
    confidence DECIMAL(3,2) DEFAULT 0.70,
    quality_score DECIMAL(3,2) DEFAULT 0.70,
    
    -- Context information
    section VARCHAR(100),
    temporal_context TEXT,
    spatial_context TEXT,
    
    -- Statistical information
    statistical_significance JSONB,
    effect_size JSONB,
    
    -- Metadata
    extraction_method VARCHAR(100) DEFAULT 'ai_extraction',
    extracted_by VARCHAR(100) DEFAULT 'sro_system',
    extraction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    validated BOOLEAN DEFAULT FALSE,
    validation_timestamp TIMESTAMP,
    
    -- Plugin extensions
    domain_specific JSONB,
    
    -- Indexes for performance
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (chunk_id) REFERENCES res_chunks(id)
);

-- Entity Standardization Table
CREATE TABLE core_entities (
    id SERIAL PRIMARY KEY,
    entity_name VARCHAR(500) NOT NULL UNIQUE,
    entity_type VARCHAR(50) NOT NULL,
    canonical_name VARCHAR(500) NOT NULL,
    aliases JSONB DEFAULT '[]',
    domain VARCHAR(100) DEFAULT 'general',
    confidence DECIMAL(3,2) DEFAULT 0.80,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Entity Aliases Table
CREATE TABLE entity_aliases (
    id SERIAL PRIMARY KEY,
    entity_id INTEGER NOT NULL,
    alias VARCHAR(500) NOT NULL,
    source VARCHAR(100),
    confidence DECIMAL(3,2) DEFAULT 0.80,
    FOREIGN KEY (entity_id) REFERENCES core_entities(id),
    UNIQUE(entity_id, alias)
);

-- Knowledge Graph Edges (Enhanced SRO relationships)
CREATE TABLE knowledge_graph (
    id SERIAL PRIMARY KEY,
    sro_id INTEGER NOT NULL,
    subject_entity_id INTEGER,
    object_entity_id INTEGER,
    relationship_type VARCHAR(100) NOT NULL,
    weight DECIMAL(5,3) DEFAULT 1.000,
    direction VARCHAR(20) DEFAULT 'directed',  -- directed, undirected, bidirectional
    graph_type VARCHAR(50) DEFAULT 'causal',  -- causal, correlational, hierarchical
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sro_id) REFERENCES res_sros(id),
    FOREIGN KEY (subject_entity_id) REFERENCES core_entities(id),
    FOREIGN KEY (object_entity_id) REFERENCES core_entities(id)
);

-- Synthesis Results Table
CREATE TABLE synthesis_results (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL,
    synthesis_type VARCHAR(100) NOT NULL,  -- summary, insights, patterns
    content JSONB NOT NULL,
    confidence DECIMAL(3,2) DEFAULT 0.70,
    source_sros JSONB,  -- Array of SRO IDs used
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES core_projects(id)
);
```

#### Indexes for Performance
```sql
-- Performance indexes
CREATE INDEX idx_sros_subject ON res_sros(subject);
CREATE INDEX idx_sros_object ON res_sros(object);
CREATE INDEX idx_sros_relationship ON res_sros(relationship);
CREATE INDEX idx_sros_project ON res_sros(project_id);
CREATE INDEX idx_sros_confidence ON res_sros(confidence);
CREATE INDEX idx_sros_subject_type ON res_sros(subject_type);
CREATE INDEX idx_sros_object_type ON res_sros(object_type);

-- Knowledge graph indexes
CREATE INDEX idx_kg_subject ON knowledge_graph(subject_entity_id);
CREATE INDEX idx_kg_object ON knowledge_graph(object_entity_id);
CREATE INDEX idx_kg_relationship ON knowledge_graph(relationship_type);
CREATE INDEX idx_kg_weight ON knowledge_graph(weight);

-- Full-text search indexes
CREATE INDEX idx_sros_context_fts ON res_sros USING gin(to_tsvector('english', context));
CREATE INDEX idx_entities_fts ON core_entities USING gin(to_tsvector('english', entity_name || ' ' || canonical_name));

-- JSONB indexes
CREATE INDEX idx_sros_stats ON res_sros USING gin(statistical_significance);
CREATE INDEX idx_sros_domain ON res_sros USING gin(domain_specific);
```

### 2. SQLite Schema (Development)

#### SQLite-Compatible Schema
```sql
-- SQLite uses similar structure but with SQLite-specific types
CREATE TABLE core_projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    project_name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'active',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Note: SQLite uses TEXT for timestamps and JSON for JSONB equivalent
CREATE TABLE res_sros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid TEXT DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))) UNIQUE,
    source_id INTEGER NOT NULL,
    chunk_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    relationship TEXT NOT NULL,
    object TEXT NOT NULL,
    context TEXT,
    subject_type TEXT DEFAULT 'unknown',
    object_type TEXT DEFAULT 'unknown',
    confidence REAL DEFAULT 0.70,
    quality_score REAL DEFAULT 0.70,
    section TEXT,
    temporal_context TEXT,
    spatial_context TEXT,
    statistical_significance TEXT,  -- JSON string
    effect_size TEXT,  -- JSON string
    extraction_method TEXT DEFAULT 'ai_extraction',
    extracted_by TEXT DEFAULT 'sro_system',
    extraction_timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
    validated INTEGER DEFAULT 0,
    validation_timestamp TEXT,
    domain_specific TEXT,  -- JSON string
    FOREIGN KEY (source_id) REFERENCES sources(id),
    FOREIGN KEY (chunk_id) REFERENCES res_chunks(id)
);
```

## Knowledge Graph Integration Rules

### 1. Entity Standardization Pipeline

#### Entity Resolution Rules
```python
class EntityStandardizer:
    """Master entity standardization for all plugins"""
    
    def __init__(self):
        self.standardization_rules = {
            # Gene/protein standardization
            'gene_patterns': [
                (r'([A-Z]{2,}\d+)', lambda m: m.group(1).upper()),  # TP53, BRCA1
                (r'p([A-Z][a-z]+)', lambda m: 'p' + m.group(1)),  # p53, p21
                (r'([A-Z][a-z]+)-(\d+)', lambda m: f"{m.group(1)}-{m.group(2)}"),  # c-Myc-1
            ],
            
            # Disease standardization
            'disease_patterns': [
                (r'(\w+)\s*disease', lambda m: m.group(1) + ' disease'),
                (r'(\w+)\s*cancer', lambda m: m.group(1) + ' cancer'),
            ],
            
            # Chemical standardization
            'chemical_patterns': [
                (r'(\d+),(\d+)-D', lambda m: f"{m.group(1)},{m.group(2)}-D"),
                (r'([A-Z][a-z]*\d*)', lambda m: m.group(1)),
            ]
        }
    
    def standardize_entity(self, entity: str, entity_type: str) -> str:
        """Standardize entity name according to domain rules"""
        if entity_type in self.standardization_rules:
            for pattern, replacement in self.standardization_rules[entity_type]:
                entity = re.sub(pattern, replacement, entity)
        
        return entity.strip()
    
    def resolve_entity(self, entity: str, entity_type: str) -> Dict[str, Any]:
        """Resolve entity to canonical form and get aliases"""
        standardized = self.standardize_entity(entity, entity_type)
        
        # Check if entity exists in database
        existing = self._find_existing_entity(standardized, entity_type)
        
        if existing:
            return {
                'canonical_name': existing['canonical_name'],
                'entity_id': existing['id'],
                'aliases': existing['aliases'],
                'confidence': existing['confidence']
            }
        else:
            # Create new entity
            return self._create_new_entity(standardized, entity_type, entity)
```

### 2. Knowledge Graph Construction Rules

#### Graph Building Principles
```python
class KnowledgeGraphBuilder:
    """Master knowledge graph construction rules"""
    
    def __init__(self):
        self.edge_weights = {
            'causes': 1.0,
            'inhibits': 0.9,
            'activates': 0.9,
            'regulates': 0.8,
            'increases': 0.7,
            'decreases': 0.7,
            'correlates_with': 0.6,
            'binds_to': 0.8,
            'interacts_with': 0.6,
            'affects': 0.5,
        }
        
        self.consolidation_rules = {
            # Merge similar relationships
            'merge_similar': True,
            'similarity_threshold': 0.8,
            
            # Weight calculation
            'weight_factors': {
                'confidence': 0.4,
                'evidence_count': 0.3,
                'recency': 0.2,
                'source_quality': 0.1
            }
        }
    
    def create_graph_edge(self, sro: SRODomain, subject_id: int, object_id: int) -> Dict[str, Any]:
        """Create standardized graph edge from SRO"""
        base_weight = self.edge_weights.get(sro.relationship.value, 0.5)
        
        # Apply confidence-based weighting
        weighted_edge = {
            'sro_id': sro.id,
            'subject_entity_id': subject_id,
            'object_entity_id': object_id,
            'relationship_type': sro.relationship.value,
            'base_weight': base_weight,
            'confidence_weighted': base_weight * sro.confidence,
            'direction': 'directed',
            'graph_type': self._determine_graph_type(sro.relationship),
            'metadata': {
                'source_confidence': sro.confidence,
                'quality_score': sro.quality_score,
                'section': sro.section,
                'temporal_context': sro.temporal_context
            }
        }
        
        return weighted_edge
    
    def consolidate_edges(self, edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Consolidate multiple edges between same entities"""
        # Group edges by subject-object-relationship triplet
        edge_groups = {}
        
        for edge in edges:
            key = (edge['subject_entity_id'], edge['object_entity_id'], edge['relationship_type'])
            if key not in edge_groups:
                edge_groups[key] = []
            edge_groups[key].append(edge)
        
        # Consolidate each group
        consolidated = []
        for key, group_edges in edge_groups.items():
            if len(group_edges) == 1:
                consolidated.append(group_edges[0])
            else:
                consolidated.append(self._merge_edges(group_edges))
        
        return consolidated
```

## Plugin Compliance Rules

### 1. Mandatory Plugin Interface

#### Plugin Data Contract
```python
from abc import ABC, abstractmethod

class PluginDataInterface(ABC):
    """All plugins must implement this interface"""
    
    @abstractmethod
    def extract_sros(self, document: str, metadata: Dict[str, Any]) -> List[SRODomain]:
        """Extract SROs and return standardized SRODomain objects"""
        pass
    
    @abstractmethod
    def validate_sros(self, sros: List[SRODomain]) -> List[SRODomain]:
        """Validate SROs against master schema"""
        pass
    
    @abstractmethod
    def get_domain_info(self) -> Dict[str, Any]:
        """Return domain-specific configuration"""
        pass
    
    @abstractmethod
    def transform_to_master_schema(self, plugin_data: Any) -> List[SRODomain]:
        """Transform plugin-specific data to master schema"""
        pass
```

### 2. Data Validation Rules

#### Plugin Compliance Checker
```python
class PluginComplianceChecker:
    """Ensures all plugins comply with master schema"""
    
    def __init__(self):
        self.required_fields = {
            'subject': str,
            'relationship': RelationshipType,
            'object': str,
            'confidence': (float, int),
            'quality_score': (float, int)
        }
        
        self.allowed_relationships = [rel.value for rel in RelationshipType]
        self.allowed_entity_types = [ent.value for ent in EntityType]
    
    def validate_plugin_sros(self, sros: List[SRODomain], plugin_name: str) -> Dict[str, Any]:
        """Validate plugin SROs against master schema"""
        validation_result = {
            'valid': [],
            'invalid': [],
            'warnings': [],
            'plugin': plugin_name
        }
        
        for sro in sros:
            errors = sro.validate()
            
            # Additional compliance checks
            if sro.relationship.value not in self.allowed_relationships:
                errors.append(f"Invalid relationship: {sro.relationship.value}")
            
            if sro.subject_type.value not in self.allowed_entity_types:
                errors.append(f"Invalid subject type: {sro.subject_type.value}")
            
            if sro.object_type.value not in self.allowed_entity_types:
                errors.append(f"Invalid object type: {sro.object_type.value}")
            
            # Check for empty contexts when confidence is high
            if sro.confidence > 0.9 and not sro.context.strip():
                validation_result['warnings'].append(
                    f"High confidence SRO without context: {sro.subject} -> {sro.object}"
                )
            
            if errors:
                validation_result['invalid'].append({
                    'sro': sro,
                    'errors': errors
                })
            else:
                validation_result['valid'].append(sro)
        
        return validation_result
```

## Migration and Versioning

### 1. Schema Version Management

#### Version Control System
```python
class SchemaVersionManager:
    """Manages schema versions and migrations"""
    
    def __init__(self):
        self.current_version = "2.0.0"
        self.migration_scripts = {
            "1.0.0": "migrations/v1_to_v2.sql",
            "1.5.0": "migrations/v1_5_to_v2.sql",
        }
    
    def migrate_schema(self, from_version: str, to_version: str) -> bool:
        """Migrate schema from one version to another"""
        migration_path = self._get_migration_path(from_version, to_version)
        
        if migration_path:
            return self._execute_migration(migration_path)
        else:
            logger.error(f"No migration path from {from_version} to {to_version}")
            return False
    
    def validate_schema_compliance(self, plugin_data: Dict[str, Any]) -> bool:
        """Validate plugin data against current schema"""
        # Implementation for schema validation
        pass
```

## Conclusion

The Domain Schema Master establishes the foundation for:
- **Data Consistency**: All plugins produce compatible data
- **Interoperability**: Seamless data exchange between components
- **Quality Assurance**: Built-in validation and compliance checking
- **Scalability**: Schema supports future enhancements
- **Maintainability**: Clear rules and version management

This schema ensures that the multi-agent system and synthesis engine can work with data from any plugin, maintaining system integrity while enabling domain-specific flexibility.
