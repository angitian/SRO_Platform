"""
Ensemble Extractor for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Ensemble Extractor
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.1: สร้าง Enhanced SRO Extraction
"""

import time
from typing import Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class AggregationMethod(str, Enum):
    """Aggregation methods for ensemble"""
    WEIGHTED_AVERAGE = "weighted_average"
    MAJORITY_VOTE = "majority_vote"
    BEST_CONFIDENCE = "best_confidence"
    CONSENSUS = "consensus"


class ConflictResolution(str, Enum):
    """Conflict resolution strategies"""
    PRIORITY = "priority"
    COMPROMISE = "compromise"
    MERGE = "merge"
    DISCARD = "discard"


@dataclass
class ModelResult:
    """Result from a single model"""
    model_id: str
    sros: List[Dict[str, Any]]
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class EnsembleExtractor:
    """
    Ensemble Extractor for multiple model integration
    
    Implements:
    - Multiple model integration
    - Result aggregation
    - Conflict resolution
    - Quality scoring
    """
    
    def __init__(self, extractor_id: str):
        self._extractor_id = extractor_id
        
        # Model results storage
        self._model_results: List[ModelResult] = []
        
        # Aggregation configuration
        self._aggregation_config = {
            'method': AggregationMethod.WEIGHTED_AVERAGE,
            'conflict_resolution': ConflictResolution.PRIORITY,
            'min_agreement': 0.5
        }
        
        # Model weights
        self._model_weights: Dict[str, float] = {}
        
        # Quality scoring
        self._quality_threshold = 0.7
        
        logger.info(f"EnsembleExtractor '{extractor_id}' initialized")
    
    def get_extractor_id(self) -> str:
        """Get extractor ID"""
        return self._extractor_id
    
    def set_model_weight(self, model_id: str, weight: float) -> None:
        """
        Set weight for a model
        
        Args:
            model_id: Model identifier
            weight: Model weight (0-1)
        """
        self._model_weights[model_id] = max(0.0, min(1.0, weight))
        logger.debug(f"Set weight for model '{model_id}': {weight}")
    
    def add_model_result(self, result: ModelResult) -> None:
        """
        Add result from a model
        
        Args:
            result: Model result to add
        """
        self._model_results.append(result)
        logger.debug(f"Added result from model '{result.model_id}'")
    
    def clear_results(self) -> None:
        """Clear all model results"""
        self._model_results.clear()
        logger.debug("Cleared all model results")
    
    async def aggregate_results(self) -> Dict[str, Any]:
        """
        Aggregate results from all models
        
        Returns:
            Aggregated result
        """
        if not self._model_results:
            return {
                'success': False,
                'error': 'No model results to aggregate'
            }
        
        method = self._aggregation_config['method']
        
        if method == AggregationMethod.WEIGHTED_AVERAGE:
            result = self._weighted_average_aggregation()
        elif method == AggregationMethod.MAJORITY_VOTE:
            result = self._majority_vote_aggregation()
        elif method == AggregationMethod.BEST_CONFIDENCE:
            result = self._best_confidence_aggregation()
        elif method == AggregationMethod.CONSENSUS:
            result = self._consensus_aggregation()
        else:
            result = self._weighted_average_aggregation()
        
        # Apply conflict resolution
        resolved_result = self._resolve_conflicts(result)
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(resolved_result)
        
        return {
            'success': True,
            'aggregated_sros': resolved_result['sros'],
            'confidence': resolved_result['confidence'],
            'quality_score': quality_score,
            'models_used': len(self._model_results),
            'aggregation_method': method.value
        }
    
    def _weighted_average_aggregation(self) -> Dict[str, Any]:
        """Weighted average aggregation"""
        # Group SROs by text
        sro_groups: Dict[str, List[Dict[str, Any]]] = {}
        
        for result in self._model_results:
            weight = self._model_weights.get(result.model_id, 1.0)
            sros = result.sros
            
            for sro in sros:
                text = sro.get('text', '')
                if text not in sro_groups:
                    sro_groups[text] = []
                
                sro_groups[text].append({
                    'sro': sro,
                    'weight': weight,
                    'confidence': sro.get('confidence', 0.5)
                })
        
        # Calculate weighted average for each group
        aggregated_sros = []
        for text, group in sro_groups.items():
            total_weight = sum(item['weight'] for item in group)
            weighted_confidence = sum(
                item['confidence'] * item['weight'] for item in group
            ) / total_weight if total_weight > 0 else 0.0
            
            aggregated_sros.append({
                'text': text,
                'confidence': weighted_confidence,
                'support_count': len(group),
                'sources': [item['sro'].get('model_id', '') for item in group]
            })
        
        # Overall confidence
        overall_confidence = sum(r.confidence for r in self._model_results) / len(self._model_results)
        
        return {
            'sros': aggregated_sros,
            'confidence': overall_confidence
        }
    
    def _majority_vote_aggregation(self) -> Dict[str, Any]:
        """Majority vote aggregation"""
        # Count occurrences of each SRO
        sro_counts: Dict[str, Dict[str, Any]] = {}
        
        for result in self._model_results:
            sros = result.sros
            for sro in sros:
                text = sro.get('text', '')
                if text not in sro_counts:
                    sro_counts[text] = {
                        'count': 0,
                        'confidences': [],
                        'sros': []
                    }
                
                sro_counts[text]['count'] += 1
                sro_counts[text]['confidences'].append(sro.get('confidence', 0.5))
                sro_counts[text]['sros'].append(sro)
        
        # Keep SROs with majority support
        threshold = len(self._model_results) * self._aggregation_config['min_agreement']
        aggregated_sros = []
        
        for text, data in sro_counts.items():
            if data['count'] >= threshold:
                avg_confidence = sum(data['confidences']) / len(data['confidences'])
                aggregated_sros.append({
                    'text': text,
                    'confidence': avg_confidence,
                    'support_count': data['count'],
                    'sources': [sro.get('model_id', '') for sro in data['sros']]
                })
        
        overall_confidence = sum(r.confidence for r in self._model_results) / len(self._model_results)
        
        return {
            'sros': aggregated_sros,
            'confidence': overall_confidence
        }
    
    def _best_confidence_aggregation(self) -> Dict[str, Any]:
        """Best confidence aggregation"""
        # Select result with highest confidence
        best_result = max(self._model_results, key=lambda r: r.confidence)
        
        return {
            'sros': best_result.sros,
            'confidence': best_result.confidence,
            'selected_model': best_result.model_id
        }
    
    def _consensus_aggregation(self) -> Dict[str, Any]:
        """Consensus aggregation"""
        # First use majority vote
        majority_result = self._majority_vote_aggregation()
        
        # If no consensus, fall back to weighted average
        if not majority_result['sros']:
            return self._weighted_average_aggregation()
        
        return majority_result
    
    def _resolve_conflicts(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve conflicts in aggregated results
        
        Args:
            result: Aggregated result
        
        Returns:
            Result with resolved conflicts
        """
        sros = result['sros']
        resolution_method = self._aggregation_config['conflict_resolution']
        
        if resolution_method == ConflictResolution.PRIORITY:
            return self._resolve_by_priority(sros, result['confidence'])
        elif resolution_method == ConflictResolution.COMPROMISE:
            return self._resolve_by_compromise(sros, result['confidence'])
        elif resolution_method == ConflictResolution.MERGE:
            return self._resolve_by_merge(sros, result['confidence'])
        elif resolution_method == ConflictResolution.DISCARD:
            return self._resolve_by_discard(sros, result['confidence'])
        else:
            return self._resolve_by_priority(sros, result['confidence'])
    
    def _resolve_by_priority(self, sros: List[Dict[str, Any]], confidence: float) -> Dict[str, Any]:
        """Resolve conflicts by priority (highest confidence wins)"""
        # Sort by confidence
        sorted_sros = sorted(sros, key=lambda x: x.get('confidence', 0.0), reverse=True)
        
        return {
            'sros': sorted_sros,
            'confidence': confidence
        }
    
    def _resolve_by_compromise(self, sros: List[Dict[str, Any]], confidence: float) -> Dict[str, Any]:
        """Resolve conflicts by compromise"""
        # Keep all SROs but adjust confidence
        for sro in sros:
            original_confidence = sro.get('confidence', 0.5)
            sro['confidence'] = original_confidence * 0.9  # Slightly reduce
        
        return {
            'sros': sros,
            'confidence': confidence * 0.9
        }
    
    def _resolve_by_merge(self, sros: List[Dict[str, Any]], confidence: float) -> Dict[str, Any]:
        """Resolve conflicts by merging similar SROs"""
        # Group similar SROs
        merged = []
        seen_texts = set()
        
        for sro in sros:
            text = sro.get('text', '')
            # Simple similarity check
            similar_found = False
            for seen_text in seen_texts:
                if self._are_similar(text, seen_text):
                    similar_found = True
                    break
            
            if not similar_found:
                merged.append(sro)
                seen_texts.add(text)
        
        return {
            'sros': merged,
            'confidence': confidence
        }
    
    def _resolve_by_discard(self, sros: List[Dict[str, Any]], confidence: float) -> Dict[str, Any]:
        """Resolve conflicts by discarding low-confidence SROs"""
        filtered = [sro for sro in sros if sro.get('confidence', 0.0) >= self._quality_threshold]
        
        return {
            'sros': filtered,
            'confidence': confidence
        }
    
    def _are_similar(self, text1: str, text2: str) -> bool:
        """Check if two texts are similar"""
        # Simple similarity check
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return False
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        similarity = len(intersection) / len(union) if union else 0.0
        
        return similarity > 0.7
    
    def _calculate_quality_score(self, result: Dict[str, Any]) -> float:
        """
        Calculate quality score for result
        
        Args:
            result: Aggregated result
        
        Returns:
            Quality score (0-1)
        """
        sros = result['sros']
        confidence = result['confidence']
        
        if not sros:
            return 0.0
        
        # Factors: confidence, sro count, support consistency
        avg_confidence = sum(sro.get('confidence', 0.0) for sro in sros) / len(sros)
        
        support_scores = []
        for sro in sros:
            support_count = sro.get('support_count', 1)
            max_support = len(self._model_results)
            support_score = support_count / max_support if max_support > 0 else 0.0
            support_scores.append(support_score)
        
        avg_support = sum(support_scores) / len(support_scores) if support_scores else 0.0
        
        # Combine factors
        quality = (avg_confidence * 0.5) + (avg_support * 0.3) + (confidence * 0.2)
        
        return quality
    
    def configure_aggregation(
        self,
        method: AggregationMethod,
        conflict_resolution: ConflictResolution,
        min_agreement: float
    ) -> None:
        """
        Configure aggregation parameters
        
        Args:
            method: Aggregation method
            conflict_resolution: Conflict resolution strategy
            min_agreement: Minimum agreement threshold
        """
        self._aggregation_config = {
            'method': method,
            'conflict_resolution': conflict_resolution,
            'min_agreement': min_agreement
        }
        logger.info(f"Updated aggregation config for extractor '{self._extractor_id}'")
