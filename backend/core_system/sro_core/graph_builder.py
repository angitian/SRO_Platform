"""
Knowledge Graph Builder for SRO App V2

Reference: docs/DOMAIN_SCHEMA_MASTER.md - Entity Standardization, Knowledge Graph Integration Rules
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from enum import Enum
import networkx as nx
import numpy as np
from datetime import datetime, timezone

from app.models.knowledge_graph import SRO
from app.models.entity import EntityType

logger = logging.getLogger(__name__)


@dataclass
class GraphEdge:
    """Represents an edge in the knowledge graph"""
    source_id: str
    target_id: str
    relationship_type: str
    weight: float
    confidence: float
    metadata: Dict[str, Any]
    created_at: datetime


@dataclass
class GraphNode:
    """Represents a node in the knowledge graph"""
    entity_id: str
    canonical_name: str
    entity_type: EntityType
    aliases: List[str]
    properties: Dict[str, Any]
    confidence: float
    created_at: datetime


class EntityType(Enum):
    """Entity types for knowledge graph"""
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    CONCEPT = "concept"
    METHOD = "method"
    TOOL = "tool"
    OUTCOME = "outcome"
    PROCESS = "process"
    RESOURCE = "resource"
    UNKNOWN = "unknown"


class RelationshipType(Enum):
    """Relationship types for knowledge graph"""
    CAUSES = "causes"
    INFLUENCES = "influences"
    ENABLES = "enables"
    REQUIRES = "requires"
    PART_OF = "part_of"
    RELATED_TO = "related_to"
    CONTRADICTS = "contradicts"
    SUPPORTS = "supports"
    PRECEDES = "precedes"
    FOLLOWS = "follows"


class EntityStandardizer:
    """Entity standardization logic based on DOMAIN_SCHEMA_MASTER.md"""
    
    def __init__(self):
        # Standardization rules from DOMAIN_SCHEMA_MASTER.md
        self.standardization_rules = {
            "person": {
                "patterns": [
                    r"(?:Dr|Prof|Mr|Mrs|Ms)\.?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)",
                    r"([A-Z][a-z]+\s+[A-Z]\.\s*[A-Z][a-z]+)",
                    r"([A-Z][a-z]+,\s*[A-Z]\.\s*[A-Z][a-z]+)"
                ],
                "stopwords": {"the", "a", "an", "of", "in", "on", "at", "by", "for"},
                "min_length": 2,
                "max_length": 100
            },
            "organization": {
                "patterns": [
                    r"([A-Z][a-z]+\s+(?:University|College|Institute|Company|Corp|Inc|Ltd))",
                    r"([A-Z]+\s+(?:Department|Ministry|Agency|Bureau))",
                    r"((?:The\s+)?[A-Z][a-z]+\s+(?:School|Hospital|Clinic))"
                ],
                "stopwords": {"the", "a", "an", "of", "in", "on", "at", "by", "for"},
                "min_length": 3,
                "max_length": 200
            },
            "location": {
                "patterns": [
                    r"([A-Z][a-z]+,\s*[A-Z]{2})",
                    r"([A-Z][a-z]+\s+(?:City|State|Country|Province|Region))",
                    r"((?:The\s+)?[A-Z][a-z]+\s+(?:River|Mountain|Lake|Ocean))"
                ],
                "stopwords": {"the", "a", "an", "of", "in", "on", "at", "by", "for"},
                "min_length": 2,
                "max_length": 150
            }
        }
        
        # Common entity mappings for standardization
        self.entity_mappings = {
            # Person mappings
            "john doe": "John Doe",
            "jane smith": "Jane Smith",
            "dr smith": "Dr. Smith",
            "prof johnson": "Prof. Johnson",
            
            # Organization mappings
            "harvard": "Harvard University",
            "mit": "Massachusetts Institute of Technology",
            "who": "World Health Organization",
            "cdc": "Centers for Disease Control and Prevention",
            
            # Location mappings
            "nyc": "New York City",
            "la": "Los Angeles",
            "usa": "United States",
            "uk": "United Kingdom"
        }
    
    def standardize_entity_name(self, entity_name: str, entity_type: EntityType) -> str:
        """Standardize entity name according to rules"""
        if not entity_name:
            return entity_name
        
        # Convert to lowercase for processing
        name_lower = entity_name.lower().strip()
        
        # Check for direct mappings first
        if name_lower in self.entity_mappings:
            return self.entity_mappings[name_lower]
        
        # Apply type-specific standardization
        type_rules = self.standardization_rules.get(entity_type.value, {})
        
        # Remove extra whitespace and normalize
        standardized = " ".join(entity_name.split())
        
        # Title case for proper nouns
        if entity_type in [EntityType.PERSON, EntityType.ORGANIZATION, EntityType.LOCATION]:
            standardized = standardized.title()
        
        # Remove common stopwords at the beginning
        words = standardized.split()
        if words and words[0].lower() in type_rules.get("stopwords", set()):
            standardized = " ".join(words[1:])
        
        # Validate length
        min_len = type_rules.get("min_length", 1)
        max_len = type_rules.get("max_length", 200)
        
        if len(standardized) < min_len:
            return entity_name  # Return original if too short
        
        if len(standardized) > max_len:
            standardized = standardized[:max_len].strip()
        
        return standardized
    
    def detect_entity_type(self, entity_name: str, context: Optional[str] = None) -> EntityType:
        """Detect entity type based on name and context"""
        name_lower = entity_name.lower()
        
        # Check for person indicators
        person_indicators = {"dr", "prof", "mr", "mrs", "ms", "md", "phd"}
        if any(indicator in name_lower for indicator in person_indicators):
            return EntityType.PERSON
        
        # Check for organization indicators
        org_indicators = {"university", "college", "institute", "company", "corp", "inc", "ltd", 
                         "department", "ministry", "agency", "bureau", "organization"}
        if any(indicator in name_lower for indicator in org_indicators):
            return EntityType.ORGANIZATION
        
        # Check for location indicators
        loc_indicators = {"city", "state", "country", "province", "region", "river", "mountain", "lake", "ocean"}
        if any(indicator in name_lower for indicator in loc_indicators):
            return EntityType.LOCATION
        
        # Check for method/process indicators
        method_indicators = {"method", "process", "procedure", "technique", "approach", "strategy"}
        if any(indicator in name_lower for indicator in method_indicators):
            return EntityType.METHOD
        
        # Check for tool indicators
        tool_indicators = {"tool", "software", "system", "platform", "application", "device"}
        if any(indicator in name_lower for indicator in tool_indicators):
            return EntityType.TOOL
        
        # Check for outcome indicators
        outcome_indicators = {"result", "outcome", "effect", "impact", "consequence", "finding"}
        if any(indicator in name_lower for indicator in outcome_indicators):
            return EntityType.OUTCOME
        
        # Default to concept if no specific type detected
        return EntityType.CONCEPT


class WeightCalculator:
    """Weight calculation algorithms for graph edges"""
    
    def __init__(self):
        # Base weights for different relationship types
        self.base_weights = {
            RelationshipType.CAUSES: 0.9,
            RelationshipType.INFLUENCES: 0.7,
            RelationshipType.ENABLES: 0.8,
            RelationshipType.REQUIRES: 0.6,
            RelationshipType.PART_OF: 0.5,
            RelationshipType.RELATED_TO: 0.3,
            RelationshipType.CONTRADICTS: 0.8,
            RelationshipType.SUPPORTS: 0.7,
            RelationshipType.PRECEDES: 0.6,
            RelationshipType.FOLLOWS: 0.6
        }
        
        # Confidence multipliers
        self.confidence_multipliers = {
            "direct_extraction": 1.0,
            "inferred": 0.7,
            "hypothesized": 0.4,
            "external_source": 0.8
        }
    
    def calculate_edge_weight(
        self, 
        relationship_type: RelationshipType,
        confidence: float,
        source_confidence: float,
        target_confidence: float,
        evidence_count: int = 1,
        context_strength: float = 1.0
    ) -> float:
        """Calculate weight for graph edge"""
        # Get base weight for relationship type
        base_weight = self.base_weights.get(relationship_type, 0.5)
        
        # Adjust by confidence scores
        avg_confidence = (confidence + source_confidence + target_confidence) / 3
        
        # Adjust by evidence count (diminishing returns)
        evidence_multiplier = min(1.0, 0.7 + (0.3 * np.log(evidence_count + 1)))
        
        # Apply context strength
        final_weight = base_weight * avg_confidence * evidence_multiplier * context_strength
        
        # Ensure weight is between 0 and 1
        return max(0.0, min(1.0, final_weight))
    
    def calculate_node_centrality_weight(
        self, 
        node_degree: int, 
        total_nodes: int, 
        avg_degree: float
    ) -> float:
        """Calculate centrality-based weight for node"""
        if total_nodes <= 1:
            return 1.0
        
        # Normalized degree centrality
        degree_centrality = node_degree / (total_nodes - 1)
        
        # Compare to average
        centrality_ratio = node_degree / avg_degree if avg_degree > 0 else 1.0
        
        # Combine centrality measures
        centrality_weight = (degree_centrality + np.log(centrality_ratio + 1) / np.log(10)) / 2
        
        return max(0.0, min(1.0, centrality_weight))


class KnowledgeGraphBuilder:
    """Main knowledge graph builder class"""
    
    def __init__(self):
        self.standardizer = EntityStandardizer()
        self.weight_calculator = WeightCalculator()
        self.graph = nx.DiGraph()
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: Dict[str, GraphEdge] = {}
        self.entity_aliases: Dict[str, Set[str]] = {}
        self.canonical_mapping: Dict[str, str] = {}
        
    async def build_graph_from_sros(self, sros: List[SRO]) -> Dict[str, Any]:
        """Build knowledge graph from SRO triples"""
        logger.info(f"Building knowledge graph from {len(sros)} SROs")
        
        # Process each SRO
        for sro in sros:
            await self._process_sro(sro)
        
        # Consolidate graph
        await self._consolidate_graph()
        
        # Calculate graph metrics
        metrics = await self._calculate_graph_metrics()
        
        logger.info(f"Built graph with {len(self.nodes)} nodes and {len(self.edges)} edges")
        
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "metrics": metrics,
            "graph_data": await self._serialize_graph()
        }
    
    async def _process_sro(self, sro: SRO):
        """Process individual SRO and add to graph"""
        # Process subject entity
        subject_node = await self._create_or_update_node(
            sro.subject_entity.name,
            sro.subject_entity.type
        )
        
        # Process object entity
        object_node = await self._create_or_update_node(
            sro.object_entity.name,
            sro.object_entity.type
        )
        
        # Create edge between entities
        await self._create_edge(
            subject_node.entity_id,
            object_node.entity_id,
            sro.relationship_type,
            sro.confidence,
            sro.metadata or {}
        )
    
    async def _create_or_update_node(
        self, 
        entity_name: str, 
        entity_type: EntityType
    ) -> GraphNode:
        """Create or update graph node"""
        # Detect entity type if not provided
        if entity_type == EntityType.UNKNOWN:
            entity_type = self.standardizer.detect_entity_type(entity_name)
        
        # Standardize entity name
        canonical_name = self.standardizer.standardize_entity_name(entity_name, entity_type)
        
        # Generate entity ID
        entity_id = f"{entity_type.value}_{canonical_name.lower().replace(' ', '_')}"
        
        # Check if node already exists
        if entity_id in self.nodes:
            existing_node = self.nodes[entity_id]
            # Add alias if different
            if entity_name.lower() != canonical_name.lower():
                existing_node.aliases.append(entity_name)
                self.entity_aliases[entity_id].add(entity_name.lower())
            return existing_node
        
        # Create new node
        node = GraphNode(
            entity_id=entity_id,
            canonical_name=canonical_name,
            entity_type=entity_type,
            aliases=[entity_name],
            properties={},
            confidence=1.0,
            created_at=datetime.now(timezone.utc)
        )
        
        # Add to data structures
        self.nodes[entity_id] = node
        self.graph.add_node(entity_id, **node.__dict__)
        self.entity_aliases[entity_id] = {entity_name.lower()}
        self.canonical_mapping[entity_name.lower()] = entity_id
        
        return node
    
    async def _create_edge(
        self,
        source_id: str,
        target_id: str,
        relationship_type: str,
        confidence: float,
        metadata: Dict[str, Any]
    ):
        """Create edge between nodes"""
        # Convert relationship type to enum
        try:
            rel_type = RelationshipType(relationship_type.lower())
        except ValueError:
            rel_type = RelationshipType.RELATED_TO
        
        # Get source and target nodes
        source_node = self.nodes.get(source_id)
        target_node = self.nodes.get(target_id)
        
        if not source_node or not target_node:
            logger.warning(f"Cannot create edge: missing nodes {source_id} -> {target_id}")
            return
        
        # Calculate edge weight
        weight = self.weight_calculator.calculate_edge_weight(
            rel_type,
            confidence,
            source_node.confidence,
            target_node.confidence,
            evidence_count=metadata.get("evidence_count", 1),
            context_strength=metadata.get("context_strength", 1.0)
        )
        
        # Create edge
        edge_id = f"{source_id}_{target_id}_{rel_type.value}"
        
        edge = GraphEdge(
            source_id=source_id,
            target_id=target_id,
            relationship_type=rel_type.value,
            weight=weight,
            confidence=confidence,
            metadata=metadata,
            created_at=datetime.now(timezone.utc)
        )
        
        # Add to data structures
        self.edges[edge_id] = edge
        self.graph.add_edge(
            source_id, 
            target_id,
            relationship_type=rel_type.value,
            weight=weight,
            confidence=confidence,
            **metadata
        )
    
    async def _consolidate_graph(self):
        """Consolidate graph by merging similar nodes and edges"""
        logger.info("Consolidating knowledge graph")
        
        # Merge duplicate edges
        await self._merge_duplicate_edges()
        
        # Update node centralities
        await self._update_node_centralities()
        
        # Remove low-confidence nodes and edges
        await self._filter_low_quality_elements()
    
    async def _merge_duplicate_edges(self):
        """Merge duplicate edges between same nodes"""
        edge_groups = {}
        
        # Group edges by source-target pair
        for edge_id, edge in self.edges.items():
            key = (edge.source_id, edge.target_id)
            if key not in edge_groups:
                edge_groups[key] = []
            edge_groups[key].append(edge)
        
        # Merge each group
        for (source_id, target_id), edges in edge_groups.items():
            if len(edges) > 1:
                await self._merge_edge_group(edges)
    
    async def _merge_edge_group(self, edges: List[GraphEdge]):
        """Merge a group of edges between same nodes"""
        if not edges:
            return
        
        # Keep the edge with highest weight
        primary_edge = max(edges, key=lambda e: e.weight)
        
        # Aggregate metadata from all edges
        aggregated_metadata = {}
        evidence_count = 0
        
        for edge in edges:
            for key, value in edge.metadata.items():
                if key not in aggregated_metadata:
                    aggregated_metadata[key] = []
                aggregated_metadata[key].append(value)
            evidence_count += edge.metadata.get("evidence_count", 1)
        
        # Update primary edge
        primary_edge.metadata = aggregated_metadata
        primary_edge.metadata["evidence_count"] = evidence_count
        
        # Recalculate weight
        source_node = self.nodes.get(primary_edge.source_id)
        target_node = self.nodes.get(primary_edge.target_id)
        
        if source_node and target_node:
            rel_type = RelationshipType(primary_edge.relationship_type)
            primary_edge.weight = self.weight_calculator.calculate_edge_weight(
                rel_type,
                primary_edge.confidence,
                source_node.confidence,
                target_node.confidence,
                evidence_count=evidence_count
            )
        
        # Remove other edges
        for edge in edges:
            if edge != primary_edge:
                edge_id = f"{edge.source_id}_{edge.target_id}_{edge.relationship_type}"
                if edge_id in self.edges:
                    del self.edges[edge_id]
                if self.graph.has_edge(edge.source_id, edge.target_id):
                    self.graph.remove_edge(edge.source_id, edge.target_id)
        
        # Add merged edge back
        edge_id = f"{primary_edge.source_id}_{primary_edge.target_id}_{primary_edge.relationship_type}"
        self.edges[edge_id] = primary_edge
        self.graph.add_edge(
            primary_edge.source_id,
            primary_edge.target_id,
            relationship_type=primary_edge.relationship_type,
            weight=primary_edge.weight,
            confidence=primary_edge.confidence,
            **primary_edge.metadata
        )
    
    async def _update_node_centralities(self):
        """Update node centrality measures"""
        if len(self.graph.nodes) == 0:
            return
        
        # Calculate various centrality measures
        degree_centrality = nx.degree_centrality(self.graph)
        betweenness_centrality = nx.betweenness_centrality(self.graph)
        closeness_centrality = nx.closeness_centrality(self.graph)
        
        # Update nodes with centrality information
        for node_id in self.nodes:
            node = self.nodes[node_id]
            node.properties.update({
                "degree_centrality": degree_centrality.get(node_id, 0.0),
                "betweenness_centrality": betweenness_centrality.get(node_id, 0.0),
                "closeness_centrality": closeness_centrality.get(node_id, 0.0)
            })
    
    async def _filter_low_quality_elements(self):
        """Remove low-confidence nodes and edges"""
        # Define thresholds
        min_edge_weight = 0.3
        min_node_confidence = 0.5
        
        # Remove low-weight edges
        edges_to_remove = []
        for edge_id, edge in self.edges.items():
            if edge.weight < min_edge_weight:
                edges_to_remove.append(edge_id)
        
        for edge_id in edges_to_remove:
            edge = self.edges[edge_id]
            if self.graph.has_edge(edge.source_id, edge.target_id):
                self.graph.remove_edge(edge.source_id, edge.target_id)
            del self.edges[edge_id]
        
        # Remove isolated nodes
        nodes_to_remove = []
        for node_id, node in self.nodes.items():
            if node.confidence < min_node_confidence or self.graph.degree(node_id) == 0:
                nodes_to_remove.append(node_id)
        
        for node_id in nodes_to_remove:
            if self.graph.has_node(node_id):
                self.graph.remove_node(node_id)
            del self.nodes[node_id]
            if node_id in self.entity_aliases:
                del self.entity_aliases[node_id]
    
    async def _calculate_graph_metrics(self) -> Dict[str, Any]:
        """Calculate graph metrics"""
        if len(self.graph.nodes) == 0:
            return {}
        
        metrics = {
            "node_count": len(self.graph.nodes),
            "edge_count": len(self.graph.edges),
            "density": nx.density(self.graph),
            "is_connected": nx.is_connected(self.graph.to_undirected()),
            "average_clustering": nx.average_clustering(self.graph.to_undirected()),
            "average_path_length": None,
            "diameter": None
        }
        
        # Calculate path length and diameter for connected graphs
        if metrics["is_connected"]:
            try:
                metrics["average_path_length"] = nx.average_shortest_path_length(self.graph.to_undirected())
                metrics["diameter"] = nx.diameter(self.graph.to_undirected())
            except nx.NetworkXError:
                pass
        
        # Calculate degree distribution
        degrees = dict(self.graph.degree())
        if degrees:
            degree_values = list(degrees.values())
            metrics.update({
                "average_degree": np.mean(degree_values),
                "max_degree": max(degree_values),
                "min_degree": min(degree_values)
            })
        
        return metrics
    
    async def _serialize_graph(self) -> Dict[str, Any]:
        """Serialize graph to dictionary format"""
        return {
            "nodes": [
                {
                    "id": node_id,
                    "name": node.canonical_name,
                    "type": node.entity_type.value,
                    "aliases": node.aliases,
                    "properties": node.properties,
                    "confidence": node.confidence
                }
                for node_id, node in self.nodes.items()
            ],
            "edges": [
                {
                    "source": edge.source_id,
                    "target": edge.target_id,
                    "relationship": edge.relationship_type,
                    "weight": edge.weight,
                    "confidence": edge.confidence,
                    "metadata": edge.metadata
                }
                for edge in self.edges.values()
            ]
        }
    
    def get_entity_by_name(self, entity_name: str) -> Optional[GraphNode]:
        """Get entity by name (including aliases)"""
        name_lower = entity_name.lower()
        
        # Check canonical mapping first
        if name_lower in self.canonical_mapping:
            entity_id = self.canonical_mapping[name_lower]
            return self.nodes.get(entity_id)
        
        # Search through aliases
        for entity_id, aliases in self.entity_aliases.items():
            if name_lower in aliases:
                return self.nodes.get(entity_id)
        
        return None
    
    def get_related_entities(
        self, 
        entity_name: str, 
        relationship_type: Optional[str] = None,
        max_depth: int = 2
    ) -> List[Dict[str, Any]]:
        """Get entities related to a given entity"""
        entity = self.get_entity_by_name(entity_name)
        if not entity:
            return []
        
        related = []
        visited = set()
        queue = [(entity.entity_id, 0)]
        
        while queue and len(related) < 100:  # Limit results
            current_id, depth = queue.pop(0)
            
            if current_id in visited or depth > max_depth:
                continue
            
            visited.add(current_id)
            
            # Get neighbors
            for neighbor_id in self.graph.neighbors(current_id):
                if neighbor_id not in visited:
                    edge_data = self.graph.get_edge_data(current_id, neighbor_id)
                    
                    if relationship_type is None or edge_data.get("relationship_type") == relationship_type:
                        neighbor_node = self.nodes.get(neighbor_id)
                        if neighbor_node:
                            related.append({
                                "entity_id": neighbor_id,
                                "name": neighbor_node.canonical_name,
                                "type": neighbor_node.entity_type.value,
                                "relationship": edge_data.get("relationship_type"),
                                "weight": edge_data.get("weight", 0.0),
                                "confidence": edge_data.get("confidence", 0.0),
                                "depth": depth + 1
                            })
                    
                    queue.append((neighbor_id, depth + 1))
        
        # Sort by weight and depth
        related.sort(key=lambda x: (-x["weight"], x["depth"]))
        
        return related
