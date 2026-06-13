"""
Scoring Engine Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Scoring Engine Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class ScoringEngineAgent(BaseProcessingAgent):
    """
    Scoring and Evaluation Specialist Agent
    
    Implements:
    - Multi-dimensional scoring
    - Weighted evaluation
    - Comparative analysis
    - Performance benchmarking
    """
    
    def __init__(
        self,
        agent_id: str,
        scoring_model: Optional[str] = None,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            processing_type="scoring_engine",
            domain_knowledge=domain_knowledge
        )
        
        self._scoring_model = scoring_model or "weighted_sum"
        
        # Add scoring-specific domain knowledge
        self._domain_knowledge.update({
            'scoring_models': ['weighted_sum', 'fuzzy_logic', 'machine_learning', 'rule_based'],
            'scoring_dimensions': ['quality', 'relevance', 'completeness', 'accuracy'],
            'normalization_methods': ['min_max', 'z_score', 'percentile'],
            'aggregation_methods': ['sum', 'average', 'max', 'geometric_mean']
        })
        
        logger.info(f"ScoringEngineAgent '{agent_id}' initialized with model '{scoring_model}'")
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate scoring engine input"""
        errors = []
        
        if 'items' not in data:
            errors.append("Missing 'items' field in input")
        
        if 'items' in data and not isinstance(data['items'], list):
            errors.append("'items' must be a list")
        
        if 'criteria' not in data:
            errors.append("Missing 'criteria' field in input")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply scoring algorithm"""
        items = data.get('items', [])
        criteria = data.get('criteria', {})
        scoring_model = data.get('scoring_model', self._scoring_model)
        
        # Score items
        scored_items = self._score_items(items, criteria, scoring_model)
        
        # Rank items
        ranked_items = self._rank_items(scored_items)
        
        # Calculate statistics
        statistics = self._calculate_statistics(scored_items)
        
        return {
            'scored_items': scored_items,
            'ranked_items': ranked_items,
            'statistics': statistics,
            'scoring_model': scoring_model,
            'criteria': criteria
        }
    
    def _score_items(self, items: list, criteria: Dict[str, Any], scoring_model: str) -> list:
        """
        Score items based on criteria
        
        Args:
            items: Items to score
            criteria: Scoring criteria
            scoring_model: Scoring model to use
        
        Returns:
            Scored items
        """
        scored = []
        
        for item in items:
            # Calculate score for each criterion
            criterion_scores = {}
            for criterion_name, criterion_config in criteria.items():
                score = self._calculate_criterion_score(item, criterion_name, criterion_config)
                criterion_scores[criterion_name] = score
            
            # Calculate overall score
            overall_score = self._calculate_overall_score(criterion_scores, scoring_model)
            
            item_copy = item.copy() if isinstance(item, dict) else {'value': item}
            item_copy['criterion_scores'] = criterion_scores
            item_copy['overall_score'] = overall_score
            item_copy['scoring_model'] = scoring_model
            
            scored.append(item_copy)
        
        return scored
    
    def _calculate_criterion_score(self, item: Any, criterion_name: str, criterion_config: Dict[str, Any]) -> float:
        """
        Calculate score for a specific criterion
        
        Args:
            item: Item to score
            criterion_name: Name of criterion
            criterion_config: Criterion configuration
        
        Returns:
            Criterion score (0-1)
        """
        # Extract item value for criterion
        if isinstance(item, dict):
            value = item.get(criterion_name, 0)
        else:
            value = item
        
        # Normalize value to 0-1 range
        weight = criterion_config.get('weight', 1.0)
        max_value = criterion_config.get('max_value', 100)
        
        if isinstance(value, (int, float)):
            normalized = min(max(value / max_value, 0.0), 1.0)
        else:
            normalized = 0.5  # Default for non-numeric values
        
        return normalized * weight
    
    def _calculate_overall_score(self, criterion_scores: Dict[str, float], scoring_model: str) -> float:
        """
        Calculate overall score from criterion scores
        
        Args:
            criterion_scores: Dictionary of criterion scores
            scoring_model: Scoring model to use
        
        Returns:
            Overall score (0-1)
        """
        if not criterion_scores:
            return 0.0
        
        if scoring_model == 'weighted_sum':
            # Weighted sum (normalize by total weight)
            total_score = sum(criterion_scores.values())
            total_weight = sum(1.0 for _ in criterion_scores)
            return total_score / total_weight if total_weight > 0 else 0.0
        
        elif scoring_model == 'average':
            # Simple average
            return sum(criterion_scores.values()) / len(criterion_scores)
        
        elif scoring_model == 'max':
            # Maximum score
            return max(criterion_scores.values())
        
        else:
            # Default to weighted sum
            total_score = sum(criterion_scores.values())
            total_weight = sum(1.0 for _ in criterion_scores)
            return total_score / total_weight if total_weight > 0 else 0.0
    
    def _rank_items(self, scored_items: list) -> list:
        """
        Rank items by score
        
        Args:
            scored_items: Scored items to rank
        
        Returns:
            Ranked items
        """
        # Sort by overall score (descending)
        ranked = sorted(scored_items, key=lambda x: x.get('overall_score', 0.0), reverse=True)
        
        # Add rank
        for i, item in enumerate(ranked):
            item['rank'] = i + 1
        
        return ranked
    
    def _calculate_statistics(self, scored_items: list) -> Dict[str, Any]:
        """
        Calculate scoring statistics
        
        Args:
            scored_items: Scored items
        
        Returns:
            Statistics dictionary
        """
        if not scored_items:
            return {
                'mean_score': 0.0,
                'median_score': 0.0,
                'std_dev': 0.0,
                'min_score': 0.0,
                'max_score': 0.0
            }
        
        scores = [item.get('overall_score', 0.0) for item in scored_items]
        
        # Calculate statistics
        mean_score = sum(scores) / len(scores)
        sorted_scores = sorted(scores)
        median_score = sorted_scores[len(sorted_scores) // 2]
        min_score = min(scores)
        max_score = max(scores)
        
        # Calculate standard deviation
        variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)
        std_dev = variance ** 0.5
        
        return {
            'mean_score': mean_score,
            'median_score': median_score,
            'std_dev': std_dev,
            'min_score': min_score,
            'max_score': max_score,
            'item_count': len(scored_items)
        }
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Perform quality assurance on scoring"""
        statistics = result.get('statistics', {})
        scored_items = result.get('scored_items', [])
        
        issues = []
        
        # Check for low variance (all items scored similarly)
        std_dev = statistics.get('std_dev', 0.0)
        if std_dev < 0.1:
            issues.append("Low variance in scores - items may not be well differentiated")
        
        # Check for extreme scores
        max_score = statistics.get('max_score', 0.0)
        if max_score < 0.5:
            issues.append("Maximum score is low - scoring may be too strict")
        
        # Check for empty results
        if not scored_items:
            issues.append("No items scored")
        
        # Calculate quality score
        quality_score = 1.0
        if issues:
            quality_score -= 0.15 * len(issues)
        
        return {
            'score': max(quality_score, 0.0),
            'issues': issues,
            'score_variance_acceptable': std_dev >= 0.1,
            'items_scored': len(scored_items) > 0
        }
