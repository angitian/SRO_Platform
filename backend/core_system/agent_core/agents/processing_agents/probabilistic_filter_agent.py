"""
Probabilistic Filter Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Probabilistic Filter Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class ProbabilisticFilterAgent(BaseProcessingAgent):
    """
    Probabilistic Filtering Specialist Agent
    
    Implements:
    - Probabilistic filtering algorithms
    - Bayesian inference
    - Uncertainty quantification
    - Risk assessment
    """
    
    def __init__(
        self,
        agent_id: str,
        filter_type: Optional[str] = None,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            processing_type="probabilistic_filter",
            domain_knowledge=domain_knowledge
        )
        
        self._filter_type = filter_type or "bayesian"
        
        # Add probabilistic-specific domain knowledge
        self._domain_knowledge.update({
            'filter_types': ['bayesian', 'monte_carlo', 'markov', 'fuzzy'],
            'probability_distributions': ['normal', 'binomial', 'poisson', 'exponential'],
            'uncertainty_measures': ['confidence_interval', 'standard_deviation', 'variance'],
            'risk_levels': ['low', 'medium', 'high', 'critical']
        })
        
        logger.info(f"ProbabilisticFilterAgent '{agent_id}' initialized with type '{filter_type}'")
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate probabilistic filtering input"""
        errors = []
        
        if 'items' not in data:
            errors.append("Missing 'items' field in input")
        
        if 'items' in data and not isinstance(data['items'], list):
            errors.append("'items' must be a list")
        
        if 'threshold' not in data:
            errors.append("Missing 'threshold' field in input")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply probabilistic filtering algorithm"""
        items = data.get('items', [])
        threshold = data.get('threshold', 0.5)
        filter_type = data.get('filter_type', self._filter_type)
        
        # Apply probabilistic filtering
        filtered_items = self._apply_filter(items, threshold, filter_type)
        
        # Calculate uncertainty
        uncertainty = self._calculate_uncertainty(filtered_items)
        
        # Assess risk
        risk_assessment = self._assess_risk(filtered_items)
        
        return {
            'filtered_items': filtered_items,
            'original_count': len(items),
            'filtered_count': len(filtered_items),
            'uncertainty': uncertainty,
            'risk_assessment': risk_assessment,
            'filter_type': filter_type
        }
    
    def _apply_filter(self, items: list, threshold: float, filter_type: str) -> list:
        """
        Apply probabilistic filter to items
        
        Args:
            items: Items to filter
            threshold: Probability threshold
            filter_type: Type of filter to apply
        
        Returns:
            Filtered items
        """
        filtered = []
        
        for item in items:
            # Calculate probability for item
            probability = self._calculate_item_probability(item, filter_type)
            
            # Apply threshold
            if probability >= threshold:
                item['probability'] = probability
                item['passed_filter'] = True
                filtered.append(item)
            else:
                item['probability'] = probability
                item['passed_filter'] = False
        
        return filtered
    
    def _calculate_item_probability(self, item: Any, filter_type: str) -> float:
        """
        Calculate probability for item
        
        Args:
            item: Item to calculate probability for
            filter_type: Type of filter
        
        Returns:
            Probability score (0-1)
        """
        if filter_type == 'bayesian':
            return self._bayesian_probability(item)
        elif filter_type == 'monte_carlo':
            return self._monte_carlo_probability(item)
        else:
            return self._bayesian_probability(item)
    
    def _bayesian_probability(self, item: Any) -> float:
        """Calculate Bayesian probability"""
        # Simplified Bayesian calculation
        # In real implementation, use proper Bayesian inference
        if isinstance(item, dict):
            # Use item attributes for probability
            score = 0.5
            if 'confidence' in item:
                score = item['confidence']
            elif 'score' in item:
                score = item['score']
            return min(max(score, 0.0), 1.0)
        return 0.5
    
    def _monte_carlo_probability(self, item: Any) -> float:
        """Calculate Monte Carlo probability"""
        # Simplified Monte Carlo simulation
        # In real implementation, run actual Monte Carlo simulation
        import random
        
        if isinstance(item, dict):
            # Use random sampling
            samples = [random.random() for _ in range(100)]
            probability = sum(samples) / len(samples)
            return probability
        return 0.5
    
    def _calculate_uncertainty(self, items: list) -> Dict[str, Any]:
        """
        Calculate uncertainty metrics
        
        Args:
            items: Filtered items
        
        Returns:
            Uncertainty metrics
        """
        if not items:
            return {
                'confidence_interval': [0, 0],
                'standard_deviation': 0.0,
                'variance': 0.0
            }
        
        probabilities = [item.get('probability', 0.5) for item in items]
        
        # Calculate statistics
        mean_prob = sum(probabilities) / len(probabilities)
        variance = sum((p - mean_prob) ** 2 for p in probabilities) / len(probabilities)
        std_dev = variance ** 0.5
        
        # Calculate confidence interval (95%)
        confidence_interval = [
            max(0.0, mean_prob - 1.96 * std_dev),
            min(1.0, mean_prob + 1.96 * std_dev)
        ]
        
        return {
            'confidence_interval': confidence_interval,
            'standard_deviation': std_dev,
            'variance': variance,
            'mean_probability': mean_prob
        }
    
    def _assess_risk(self, items: list) -> Dict[str, Any]:
        """
        Assess risk of filtered items
        
        Args:
            items: Filtered items
        
        Returns:
            Risk assessment
        """
        if not items:
            return {
                'risk_level': 'low',
                'risk_score': 0.0
            }
        
        probabilities = [item.get('probability', 0.5) for item in items]
        
        # Calculate risk score (lower probability = higher risk)
        avg_prob = sum(probabilities) / len(probabilities)
        risk_score = 1.0 - avg_prob
        
        # Determine risk level
        if risk_score < 0.25:
            risk_level = 'low'
        elif risk_score < 0.5:
            risk_level = 'medium'
        elif risk_score < 0.75:
            risk_level = 'high'
        else:
            risk_level = 'critical'
        
        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'item_count': len(items)
        }
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Perform quality assurance on probabilistic filtering"""
        uncertainty = result.get('uncertainty', {})
        risk_assessment = result.get('risk_assessment', {})
        
        issues = []
        
        # Check for high uncertainty
        std_dev = uncertainty.get('standard_deviation', 0.0)
        if std_dev > 0.3:
            issues.append("High uncertainty in filtering")
        
        # Check for high risk
        risk_level = risk_assessment.get('risk_level', '')
        if risk_level in ['high', 'critical']:
            issues.append(f"High risk level: {risk_level}")
        
        # Calculate quality score
        quality_score = 1.0
        if issues:
            quality_score -= 0.15 * len(issues)
        
        return {
            'score': max(quality_score, 0.0),
            'issues': issues,
            'uncertainty_acceptable': std_dev <= 0.3,
            'risk_acceptable': risk_level not in ['high', 'critical']
        }
