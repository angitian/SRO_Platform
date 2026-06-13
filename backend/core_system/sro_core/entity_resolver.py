"""
Entity Resolver for SRO App V2

Reference: docs/DOMAIN_SCHEMA_MASTER.md - Entity Standardization, Knowledge Graph Integration Rules
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from enum import Enum
from difflib import SequenceMatcher
from datetime import datetime, timezone

from app.models.entity import EntityType
from .graph_builder import EntityType as GraphEntityType, EntityStandardizer

logger = logging.getLogger(__name__)


@dataclass
class EntityMatch:
    """Represents a match between entities"""
    entity_id: str
    canonical_name: str
    entity_type: EntityType
    confidence: float
    match_type: str  # exact, fuzzy, alias, contextual
    source: str
    metadata: Dict[str, Any]


@dataclass
class AliasMapping:
    """Represents an alias mapping for an entity"""
    canonical_id: str
    canonical_name: str
    alias: str
    confidence: float
    source: str
    created_at: datetime


class MatchType(Enum):
    """Types of entity matches"""
    EXACT = "exact"
    FUZZY = "fuzzy"
    ALIAS = "alias"
    CONTEXTUAL = "contextual"
    ABBREVIATION = "abbreviation"
    VARIATION = "variation"


class EntityResolutionStrategy(Enum):
    """Strategies for entity resolution"""
    CONSERVATIVE = "conservative"  # Only high-confidence matches
    BALANCED = "balanced"         # Medium confidence threshold
    AGGRESSIVE = "aggressive"     # Lower confidence threshold, more matches


class EntityResolver:
    """Entity resolution system with alias management and canonical name mapping"""
    
    def __init__(self, strategy: EntityResolutionStrategy = EntityResolutionStrategy.BALANCED):
        self.strategy = strategy
        self.standardizer = EntityStandardizer()
        
        # Confidence thresholds based on strategy
        self.thresholds = {
            EntityResolutionStrategy.CONSERVATIVE: {
                "exact": 0.95,
                "fuzzy": 0.90,
                "alias": 0.85,
                "contextual": 0.80,
                "abbreviation": 0.85,
                "variation": 0.75
            },
            EntityResolutionStrategy.BALANCED: {
                "exact": 0.90,
                "fuzzy": 0.80,
                "alias": 0.75,
                "contextual": 0.70,
                "abbreviation": 0.75,
                "variation": 0.65
            },
            EntityResolutionStrategy.AGGRESSIVE: {
                "exact": 0.85,
                "fuzzy": 0.70,
                "alias": 0.65,
                "contextual": 0.60,
                "abbreviation": 0.65,
                "variation": 0.55
            }
        }
        
        # Entity storage
        self.entities: Dict[str, Dict[str, Any]] = {}
        self.canonical_mapping: Dict[str, str] = {}
        self.alias_mapping: Dict[str, List[AliasMapping]] = {}
        self.context_mapping: Dict[str, Set[str]] = {}
        
        # Common abbreviations and variations
        self.abbreviation_patterns = {
            # Organizations
            "who": "World Health Organization",
            "cdc": "Centers for Disease Control and Prevention",
            "nih": "National Institutes of Health",
            "fda": "Food and Drug Administration",
            "un": "United Nations",
            "eu": "European Union",
            "nasa": "National Aeronautics and Space Administration",
            
            # Academic
            "mit": "Massachusetts Institute of Technology",
            "caltech": "California Institute of Technology",
            "stanford": "Stanford University",
            "harvard": "Harvard University",
            "oxford": "University of Oxford",
            "cambridge": "University of Cambridge",
            
            # Locations
            "usa": "United States",
            "uk": "United Kingdom",
            "nyc": "New York City",
            "la": "Los Angeles",
            "sf": "San Francisco",
            "dc": "Washington DC"
        }
        
        # Common variations and misspellings
        self.variation_patterns = {
            # Person name variations
            "john doe": ["john do", "jon doe", "john doe's", "j doe"],
            "jane smith": ["jane smyth", "jane smit", "j smith", "jane smith's"],
            
            # Organization variations
            "harvard university": ["harvard", "harvard uni", "harvard college"],
            "massachusetts institute of technology": ["mit", "massachusetts tech", "mit institute"],
            
            # Location variations
            "new york city": ["new york", "nyc", "ny city", "new york city"],
            "los angeles": ["la", "los angeles", "l.a.", "city of los angeles"]
        }
        
        # Contextual patterns for entity disambiguation
        self.contextual_patterns = {
            "medical": {
                "entities": ["doctor", "patient", "hospital", "clinic", "treatment", "diagnosis"],
                "relationships": ["treats", "diagnoses", "prescribes", "operates"]
            },
            "academic": {
                "entities": ["university", "professor", "student", "research", "study"],
                "relationships": ["teaches", "researches", "studies", "publishes"]
            },
            "business": {
                "entities": ["company", "employee", "manager", "department", "project"],
                "relationships": ["manages", "works_for", "leads", "collaborates"]
            }
        }
    
    async def add_entity(
        self,
        entity_id: str,
        canonical_name: str,
        entity_type: EntityType,
        aliases: Optional[List[str]] = None,
        context: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Add an entity to the resolver"""
        try:
            # Standardize canonical name
            standardized_name = self.standardizer.standardize_entity_name(
                canonical_name, 
                GraphEntityType(entity_type.value)
            )
            
            # Store entity
            self.entities[entity_id] = {
                "canonical_name": standardized_name,
                "entity_type": entity_type,
                "aliases": aliases or [],
                "context": context,
                "metadata": metadata or {},
                "created_at": datetime.now(timezone.utc)
            }
            
            # Create canonical mappings
            canonical_key = standardized_name.lower()
            self.canonical_mapping[canonical_key] = entity_id
            
            # Add original name mapping
            original_key = canonical_name.lower()
            if original_key != canonical_key:
                self.canonical_mapping[original_key] = entity_id
            
            # Process aliases
            if aliases:
                await self._add_aliases(entity_id, standardized_name, aliases)
            
            # Add context mapping
            if context:
                await self._add_context_mapping(entity_id, context)
            
            logger.debug(f"Added entity: {standardized_name} ({entity_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add entity {canonical_name}: {e}")
            return False
    
    async def resolve_entity(
        self,
        entity_name: str,
        context: Optional[str] = None,
        entity_type_hint: Optional[EntityType] = None
    ) -> List[EntityMatch]:
        """Resolve entity name to canonical entities"""
        matches = []
        
        # Normalize input
        normalized_name = entity_name.strip().lower()
        
        # 1. Try exact match
        exact_matches = await self._exact_match(normalized_name, entity_type_hint)
        matches.extend(exact_matches)
        
        # 2. Try abbreviation match
        if not matches:
            abbrev_matches = await self._abbreviation_match(normalized_name, entity_type_hint)
            matches.extend(abbrev_matches)
        
        # 3. Try alias match
        if not matches:
            alias_matches = await self._alias_match(normalized_name, entity_type_hint)
            matches.extend(alias_matches)
        
        # 4. Try fuzzy match
        if not matches:
            fuzzy_matches = await self._fuzzy_match(normalized_name, entity_type_hint)
            matches.extend(fuzzy_matches)
        
        # 5. Try variation match
        if not matches:
            variation_matches = await self._variation_match(normalized_name, entity_type_hint)
            matches.extend(variation_matches)
        
        # 6. Try contextual match
        if not matches and context:
            contextual_matches = await self._contextual_match(
                normalized_name, context, entity_type_hint
            )
            matches.extend(contextual_matches)
        
        # Filter by confidence threshold
        threshold = self.thresholds[self.strategy]
        filtered_matches = []
        
        for match in matches:
            min_confidence = threshold.get(match.match_type, 0.5)
            if match.confidence >= min_confidence:
                filtered_matches.append(match)
        
        # Sort by confidence and relevance
        filtered_matches.sort(key=lambda x: (-x.confidence, x.match_type))
        
        return filtered_matches
    
    async def _exact_match(
        self, 
        entity_name: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try exact name matching"""
        matches = []
        
        if entity_name in self.canonical_mapping:
            entity_id = self.canonical_mapping[entity_name]
            entity_data = self.entities[entity_id]
            
            # Check type hint if provided
            if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                return []
            
            match = EntityMatch(
                entity_id=entity_id,
                canonical_name=entity_data["canonical_name"],
                entity_type=entity_data["entity_type"],
                confidence=1.0,
                match_type=MatchType.EXACT.value,
                source="canonical_mapping",
                metadata={"match_method": "exact"}
            )
            matches.append(match)
        
        return matches
    
    async def _abbreviation_match(
        self, 
        entity_name: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try abbreviation matching"""
        matches = []
        
        if entity_name in self.abbreviation_patterns:
            expanded_name = self.abbreviation_patterns[entity_name]
            expanded_lower = expanded_name.lower()
            
            if expanded_lower in self.canonical_mapping:
                entity_id = self.canonical_mapping[expanded_lower]
                entity_data = self.entities[entity_id]
                
                # Check type hint if provided
                if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                    return []
                
                match = EntityMatch(
                    entity_id=entity_id,
                    canonical_name=entity_data["canonical_name"],
                    entity_type=entity_data["entity_type"],
                    confidence=0.85,
                    match_type=MatchType.ABBREVIATION.value,
                    source="abbreviation_expansion",
                    metadata={
                        "match_method": "abbreviation",
                        "original": entity_name,
                        "expanded": expanded_name
                    }
                )
                matches.append(match)
        
        return matches
    
    async def _alias_match(
        self, 
        entity_name: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try alias matching"""
        matches = []
        
        # Search in alias mappings
        for alias_key, alias_list in self.alias_mapping.items():
            if alias_key == entity_name:
                for alias_mapping in alias_list:
                    entity_data = self.entities[alias_mapping.canonical_id]
                    
                    # Check type hint if provided
                    if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                        continue
                    
                    match = EntityMatch(
                        entity_id=alias_mapping.canonical_id,
                        canonical_name=alias_mapping.canonical_name,
                        entity_type=entity_data["entity_type"],
                        confidence=alias_mapping.confidence,
                        match_type=MatchType.ALIAS.value,
                        source="alias_mapping",
                        metadata={
                            "match_method": "alias",
                            "alias": alias_mapping.alias,
                            "source": alias_mapping.source
                        }
                    )
                    matches.append(match)
        
        return matches
    
    async def _fuzzy_match(
        self, 
        entity_name: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try fuzzy string matching"""
        matches = []
        
        best_matches = []
        
        for canonical_key, entity_id in self.canonical_mapping.items():
            entity_data = self.entities[entity_id]
            
            # Check type hint if provided
            if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                continue
            
            # Calculate similarity
            similarity = SequenceMatcher(None, entity_name, canonical_key).ratio()
            
            if similarity > 0.7:  # Minimum threshold for fuzzy matching
                best_matches.append((similarity, entity_id, entity_data))
        
        # Sort by similarity and take top matches
        best_matches.sort(key=lambda x: x[0], reverse=True)
        
        for similarity, entity_id, entity_data in best_matches[:5]:  # Top 5 matches
            match = EntityMatch(
                entity_id=entity_id,
                canonical_name=entity_data["canonical_name"],
                entity_type=entity_data["entity_type"],
                confidence=similarity * 0.9,  # Scale down slightly for fuzzy
                match_type=MatchType.FUZZY.value,
                source="fuzzy_matching",
                metadata={
                    "match_method": "fuzzy",
                    "similarity": similarity,
                    "matched_name": canonical_key
                }
            )
            matches.append(match)
        
        return matches
    
    async def _variation_match(
        self, 
        entity_name: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try variation matching"""
        matches = []
        
        for canonical_name, variations in self.variation_patterns.items():
            if entity_name in [v.lower() for v in variations]:
                canonical_lower = canonical_name.lower()
                
                if canonical_lower in self.canonical_mapping:
                    entity_id = self.canonical_mapping[canonical_lower]
                    entity_data = self.entities[entity_id]
                    
                    # Check type hint if provided
                    if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                        continue
                    
                    match = EntityMatch(
                        entity_id=entity_id,
                        canonical_name=entity_data["canonical_name"],
                        entity_type=entity_data["entity_type"],
                        confidence=0.75,
                        match_type=MatchType.VARIATION.value,
                        source="variation_patterns",
                        metadata={
                            "match_method": "variation",
                            "original": entity_name,
                            "canonical": canonical_name
                        }
                    )
                    matches.append(match)
        
        return matches
    
    async def _contextual_match(
        self, 
        entity_name: str, 
        context: str, 
        entity_type_hint: Optional[EntityType]
    ) -> List[EntityMatch]:
        """Try contextual matching"""
        matches = []
        
        # Identify context type
        context_type = self._identify_context_type(context)
        
        if not context_type:
            return matches
        
        # Get entities in this context
        context_entities = self.context_mapping.get(context_type, set())
        
        # Score entities based on context relevance
        scored_matches = []
        
        for entity_id in context_entities:
            entity_data = self.entities[entity_id]
            
            # Check type hint if provided
            if entity_type_hint and entity_data["entity_type"] != entity_type_hint:
                continue
            
            # Calculate contextual similarity
            canonical_name = entity_data["canonical_name"].lower()
            similarity = SequenceMatcher(None, entity_name, canonical_name).ratio()
            
            # Boost score based on context relevance
            context_boost = self._calculate_context_boost(entity_data, context, context_type)
            final_score = similarity * context_boost
            
            if final_score > 0.6:  # Minimum threshold for contextual matching
                scored_matches.append((final_score, entity_id, entity_data))
        
        # Sort by contextual score
        scored_matches.sort(key=lambda x: x[0], reverse=True)
        
        for score, entity_id, entity_data in scored_matches[:3]:  # Top 3 matches
            match = EntityMatch(
                entity_id=entity_id,
                canonical_name=entity_data["canonical_name"],
                entity_type=entity_data["entity_type"],
                confidence=score,
                match_type=MatchType.CONTEXTUAL.value,
                source="contextual_matching",
                metadata={
                    "match_method": "contextual",
                    "context_type": context_type,
                    "context_boost": score / SequenceMatcher(None, entity_name, entity_data["canonical_name"].lower()).ratio(),
                    "context": context
                }
            )
            matches.append(match)
        
        return matches
    
    async def _add_aliases(
        self, 
        entity_id: str, 
        canonical_name: str, 
        aliases: List[str]
    ):
        """Add aliases for an entity"""
        for alias in aliases:
            alias_key = alias.lower()
            
            if alias_key not in self.alias_mapping:
                self.alias_mapping[alias_key] = []
            
            alias_mapping = AliasMapping(
                canonical_id=entity_id,
                canonical_name=canonical_name,
                alias=alias,
                confidence=0.8,  # Default confidence for aliases
                source="user_input",
                created_at=datetime.now(timezone.utc)
            )
            
            self.alias_mapping[alias_key].append(alias_mapping)
    
    async def _add_context_mapping(self, entity_id: str, context: str):
        """Add entity to context mapping"""
        context_type = self._identify_context_type(context)
        
        if context_type:
            if context_type not in self.context_mapping:
                self.context_mapping[context_type] = set()
            self.context_mapping[context_type].add(entity_id)
    
    def _identify_context_type(self, context: str) -> Optional[str]:
        """Identify the type of context"""
        context_lower = context.lower()
        
        for context_type, patterns in self.contextual_patterns.items():
            # Check if context contains entities from this type
            entity_matches = sum(1 for entity in patterns["entities"] if entity in context_lower)
            relationship_matches = sum(1 for rel in patterns["relationships"] if rel in context_lower)
            
            if entity_matches >= 2 or relationship_matches >= 1:
                return context_type
        
        return None
    
    def _calculate_context_boost(
        self, 
        entity_data: Dict[str, Any], 
        context: str, 
        context_type: str
    ) -> float:
        """Calculate context relevance boost for an entity"""
        base_boost = 1.2  # Base boost for contextual matching
        
        # Additional boost based on entity type relevance to context
        entity_type = entity_data["entity_type"].value
        context_patterns = self.contextual_patterns.get(context_type, {})
        
        if entity_type in context_patterns.get("entities", []):
            base_boost += 0.2
        
        # Check if entity appears in context
        if entity_data["canonical_name"].lower() in context.lower():
            base_boost += 0.1
        
        return min(base_boost, 1.5)  # Cap boost at 1.5
    
    async def add_alias(
        self,
        entity_id: str,
        alias: str,
        confidence: float = 0.8,
        source: str = "manual"
    ) -> bool:
        """Add an alias for an entity"""
        try:
            if entity_id not in self.entities:
                logger.warning(f"Entity {entity_id} not found")
                return False
            
            entity_data = self.entities[entity_id]
            alias_key = alias.lower()
            
            if alias_key not in self.alias_mapping:
                self.alias_mapping[alias_key] = []
            
            alias_mapping = AliasMapping(
                canonical_id=entity_id,
                canonical_name=entity_data["canonical_name"],
                alias=alias,
                confidence=confidence,
                source=source,
                created_at=datetime.now(timezone.utc)
            )
            
            self.alias_mapping[alias_key].append(alias_mapping)
            
            # Add to entity's alias list
            if alias not in entity_data["aliases"]:
                entity_data["aliases"].append(alias)
            
            logger.debug(f"Added alias '{alias}' for entity {entity_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add alias '{alias}' for entity {entity_id}: {e}")
            return False
    
    async def merge_entities(
        self,
        primary_entity_id: str,
        secondary_entity_id: str
    ) -> bool:
        """Merge two entities, keeping primary as canonical"""
        try:
            if primary_entity_id not in self.entities or secondary_entity_id not in self.entities:
                logger.warning("One or both entities not found for merging")
                return False
            
            primary = self.entities[primary_entity_id]
            secondary = self.entities[secondary_entity_id]
            
            # Merge aliases
            for alias in secondary["aliases"]:
                if alias not in primary["aliases"]:
                    await self.add_alias(primary_entity_id, alias, confidence=0.7, source="merge")
            
            # Update canonical mappings for secondary entity
            for key, eid in list(self.canonical_mapping.items()):
                if eid == secondary_entity_id:
                    self.canonical_mapping[key] = primary_entity_id
            
            # Merge metadata
            primary["metadata"].update(secondary["metadata"])
            primary["metadata"]["merged_from"] = secondary_entity_id
            primary["metadata"]["merged_at"] = datetime.now(timezone.utc).isoformat()
            
            # Remove secondary entity
            del self.entities[secondary_entity_id]
            
            logger.info(f"Merged entity {secondary_entity_id} into {primary_entity_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to merge entities: {e}")
            return False
    
    def get_entity_statistics(self) -> Dict[str, Any]:
        """Get statistics about the entity resolver"""
        stats = {
            "total_entities": len(self.entities),
            "canonical_mappings": len(self.canonical_mapping),
            "alias_mappings": sum(len(aliases) for aliases in self.alias_mapping.values()),
            "context_mappings": {
                context: len(entities) 
                for context, entities in self.context_mapping.items()
            },
            "entity_types": {},
            "strategy": self.strategy.value
        }
        
        # Count entities by type
        for entity_data in self.entities.values():
            entity_type = entity_data["entity_type"].value
            stats["entity_types"][entity_type] = stats["entity_types"].get(entity_type, 0) + 1
        
        return stats
    
    def export_resolver_data(self) -> Dict[str, Any]:
        """Export resolver data for persistence"""
        return {
            "entities": self.entities,
            "canonical_mapping": self.canonical_mapping,
            "alias_mapping": {
                key: [
                    {
                        "canonical_id": am.canonical_id,
                        "canonical_name": am.canonical_name,
                        "alias": am.alias,
                        "confidence": am.confidence,
                        "source": am.source,
                        "created_at": am.created_at.isoformat()
                    }
                    for am in aliases
                ]
                for key, aliases in self.alias_mapping.items()
            },
            "context_mapping": {
                context: list(entities) 
                for context, entities in self.context_mapping.items()
            },
            "strategy": self.strategy.value,
            "exported_at": datetime.now(timezone.utc).isoformat()
        }
    
    async def import_resolver_data(self, data: Dict[str, Any]) -> bool:
        """Import resolver data from export"""
        try:
            self.entities = data.get("entities", {})
            self.canonical_mapping = data.get("canonical_mapping", {})
            
            # Rebuild alias mappings
            self.alias_mapping = {}
            for key, alias_list in data.get("alias_mapping", {}).items():
                self.alias_mapping[key] = []
                for alias_data in alias_list:
                    alias_mapping = AliasMapping(
                        canonical_id=alias_data["canonical_id"],
                        canonical_name=alias_data["canonical_name"],
                        alias=alias_data["alias"],
                        confidence=alias_data["confidence"],
                        source=alias_data["source"],
                        created_at=datetime.fromisoformat(alias_data["created_at"])
                    )
                    self.alias_mapping[key].append(alias_mapping)
            
            # Rebuild context mappings
            self.context_mapping = {
                context: set(entities) 
                for context, entities in data.get("context_mapping", {}).items()
            }
            
            logger.info("Successfully imported entity resolver data")
            return True
            
        except Exception as e:
            logger.error(f"Failed to import entity resolver data: {e}")
            return False
