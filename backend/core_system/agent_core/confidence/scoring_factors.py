"""
Scoring Factors for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Scoring Factors
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.3: สร้าง Confidence Scoring System
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class ScoringFactors:
    """
    Scoring Factors Manager
    
    Implements:
    - Evidence strength scoring
    - Source reliability scoring
    - Consistency scoring
    - Contextual scoring
    """
    
    def __init__(self):
        # Source reliability registry
        self._source_reliability: Dict[str, float] = {}
        
        # Evidence strength patterns
        self._evidence_patterns: Dict[str, List[str]] = {}
        
        # Context weights
        self._context_weights: Dict[str, float] = {}
        
        # Initialize default values
        self._initialize_defaults()
        
        logger.info("ScoringFactors initialized with default values")
    
    def _initialize_defaults(self) -> None:
        """Initialize default scoring values"""
        # Default source reliability scores
        self._source_reliability = {
            'peer_reviewed': 0.95,
            'academic': 0.90,
            'official': 0.85,
            'verified': 0.80,
            'user_generated': 0.50,
            'unverified': 0.30
        }
        
        # Evidence strength patterns
        self._evidence_patterns = {
            'strong': [
                'proven', 'demonstrated', 'confirmed', 'validated',
                'established', 'verified', 'documented'
            ],
            'moderate': [
                'suggests', 'indicates', 'implies', 'points to',
                'likely', 'probable', 'evidence'
            ],
            'weak': [
                'possibly', 'might', 'could', 'may',
                'uncertain', 'unclear', 'speculative'
            ]
        }
        
        # Context weights
        self._context_weights = {
            'domain_expertise': 0.3,
            'temporal_relevance': 0.25,
            'geographical_relevance': 0.2,
            'cultural_relevance': 0.15,
            'technical_accuracy': 0.1
        }
    
    def calculate_evidence_strength(self, text: str) -> float:
        """
        Calculate evidence strength from text
        
        Args:
            text: Text to analyze
        
        Returns:
            Evidence strength score (0-1)
        """
        text_lower = text.lower()
        
        # Count pattern matches
        strong_count = sum(1 for pattern in self._evidence_patterns['strong'] if pattern in text_lower)
        moderate_count = sum(1 for pattern in self._evidence_patterns['moderate'] if pattern in text_lower)
        weak_count = sum(1 for pattern in self._evidence_patterns['weak'] if pattern in text_lower)
        
        # Calculate weighted score
        total_patterns = strong_count + moderate_count + weak_count
        if total_patterns == 0:
            return 0.5  # Default moderate strength
        
        weighted_score = (
            (strong_count * 1.0) +
            (moderate_count * 0.7) +
            (weak_count * 0.3)
        ) / total_patterns
        
        return weighted_score
    
    def calculate_source_reliability(self, source: str, source_type: str) -> float:
        """
        Calculate source reliability score
        
        Args:
            source: Source identifier
            source_type: Type of source
        
        Returns:
            Reliability score (0-1)
        """
        # Get base reliability from type
        base_reliability = self._source_reliability.get(source_type, 0.5)
        
        # Adjust based on source-specific history (if available)
        source_specific = self._source_reliability.get(source, base_reliability)
        
        # Average the two
        reliability = (base_reliability + source_specific) / 2.0
        
        return reliability
    
    def set_source_reliability(self, source: str, reliability: float) -> None:
        """
        Set reliability score for a specific source
        
        Args:
            source: Source identifier
            reliability: Reliability score (0-1)
        """
        self._source_reliability[source] = max(0.0, min(1.0, reliability))
        logger.debug(f"Set reliability for source '{source}': {reliability}")
    
    def calculate_consistency(self, items: List[Dict[str, Any]]) -> float:
        """
        Calculate consistency score across multiple items
        
        Args:
            items: List of items to check consistency
        
        Returns:
            Consistency score (0-1)
        """
        if not items or len(items) < 2:
            return 1.0  # Single item is consistent by default
        
        # Check for consistent structure
        first_keys = set(items[0].keys())
        consistency_scores = []
        
        for item in items[1:]:
            current_keys = set(item.keys())
            
            # Key overlap
            overlap = len(first_keys.intersection(current_keys))
            total_keys = len(first_keys.union(current_keys))
            key_consistency = overlap / total_keys if total_keys > 0 else 1.0
            
            consistency_scores.append(key_consistency)
        
        # Average consistency
        avg_consistency = sum(consistency_scores) / len(consistency_scores) if consistency_scores else 1.0
        
        return avg_consistency
    
    def calculate_contextual_score(
        self,
        context: Dict[str, Any],
        expected_context: Dict[str, Any]
    ) -> float:
        """
        Calculate contextual scoring based on expected context
        
        Args:
            context: Current context
            expected_context: Expected context
        
        Returns:
            Contextual score (0-1)
        """
        total_score = 0.0
        total_weight = 0.0
        
        for factor, weight in self._context_weights.items():
            if factor in context and factor in expected_context:
                # Calculate match score
                if context[factor] == expected_context[factor]:
                    match_score = 1.0
                else:
                    # Partial match based on similarity
                    match_score = self._calculate_similarity(context[factor], expected_context[factor])
                
                total_score += match_score * weight
                total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.5
    
    def _calculate_similarity(self, value1: Any, value2: Any) -> float:
        """
        Calculate similarity between two values
        
        Args:
            value1: First value
            value2: Second value
        
        Returns:
            Similarity score (0-1)
        """
        if value1 == value2:
            return 1.0
        
        if isinstance(value1, str) and isinstance(value2, str):
            # String similarity (simple)
            words1 = set(value1.lower().split())
            words2 = set(value2.lower().split())
            
            if not words1 or not words2:
                return 0.0
            
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            
            return len(intersection) / len(union) if union else 0.0
        
        return 0.0
    
    def add_evidence_pattern(self, strength: str, pattern: str) -> None:
        """
        Add evidence pattern
        
        Args:
            strength: Pattern strength level (strong, moderate, weak)
            pattern: Pattern string
        """
        if strength not in self._evidence_patterns:
            self._evidence_patterns[strength] = []
        
        self._evidence_patterns[strength].append(pattern)
        logger.debug(f"Added '{strength}' evidence pattern: '{pattern}'")
    
    def set_context_weight(self, factor: str, weight: float) -> None:
        """
        Set weight for context factor
        
        Args:
            factor: Context factor name
            weight: Weight value (0-1)
        """
        self._context_weights[factor] = max(0.0, min(1.0, weight))
        logger.debug(f"Set weight for context factor '{factor}': {weight}")
    
    def get_source_reliability(self, source: str) -> float:
        """
        Get reliability score for source
        
        Args:
            source: Source identifier
        
        Returns:
            Reliability score
        """
        return self._source_reliability.get(source, 0.5)
    
    def get_all_source_reliabilities(self) -> Dict[str, float]:
        """Get all source reliability scores"""
        return self._source_reliability.copy()
    
    def get_context_weights(self) -> Dict[str, float]:
        """Get all context weights"""
        return self._context_weights.copy()
