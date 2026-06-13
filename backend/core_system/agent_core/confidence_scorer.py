"""
Confidence Scorer for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Confidence Scorer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.3: สร้าง Confidence Scoring System
"""

import time
from typing import Dict, Any, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class ConfidenceScore:
    """Confidence score result"""
    score: float
    uncertainty: float
    factors: Dict[str, float]
    method: str
    timestamp: float


class ConfidenceScorer:
    """
    Confidence Scorer with multi-factor scoring
    
    Implements:
    - Multi-factor scoring
    - Ensemble scoring methods
    - Calibration algorithms
    - Uncertainty quantification
    """
    
    def __init__(self, scorer_id: str):
        self._scorer_id = scorer_id
        
        # Factor weights
        self._factor_weights = {
            'evidence_strength': 0.3,
            'source_reliability': 0.25,
            'consistency': 0.25,
            'contextual': 0.2
        }
        
        # Ensemble methods
        self._ensemble_methods = ['weighted_average', 'geometric_mean', 'min_max']
        
        # Calibration data
        self._calibration_data: Dict[str, List[float]] = {}
        
        # Scoring statistics
        self._scoring_stats = {
            'total_scores': 0,
            'average_score': 0.0,
            'average_uncertainty': 0.0
        }
        
        logger.info(f"ConfidenceScorer '{scorer_id}' initialized")
    
    def get_scorer_id(self) -> str:
        """Get scorer ID"""
        return self._scorer_id
    
    def set_factor_weight(self, factor: str, weight: float) -> None:
        """
        Set weight for a scoring factor
        
        Args:
            factor: Factor name
            weight: Weight value (0-1)
        """
        self._factor_weights[factor] = max(0.0, min(1.0, weight))
        logger.debug(f"Set weight for factor '{factor}': {weight}")
    
    def calculate_confidence(
        self,
        factors: Dict[str, float],
        method: str = "weighted_average"
    ) -> ConfidenceScore:
        """
        Calculate confidence score from factors
        
        Args:
            factors: Dictionary of factor scores
            method: Scoring method to use
        
        Returns:
            Confidence score result
        """
        self._scoring_stats['total_scores'] += 1
        
        # Calculate weighted score
        if method == "weighted_average":
            score = self._weighted_average(factors)
        elif method == "geometric_mean":
            score = self._geometric_mean(factors)
        elif method == "min_max":
            score = self._min_max(factors)
        else:
            score = self._weighted_average(factors)
        
        # Quantify uncertainty
        uncertainty = self._quantify_uncertainty(factors)
        
        # Apply calibration
        calibrated_score = self._apply_calibration(score)
        
        # Update statistics
        self._update_statistics(calibrated_score, uncertainty)
        
        result = ConfidenceScore(
            score=calibrated_score,
            uncertainty=uncertainty,
            factors=factors,
            method=method,
            timestamp=time.time()
        )
        
        logger.debug(f"Calculated confidence: {calibrated_score:.3f} (uncertainty: {uncertainty:.3f})")
        
        return result
    
    def _weighted_average(self, factors: Dict[str, float]) -> float:
        """Calculate weighted average of factors"""
        total_weight = 0.0
        weighted_sum = 0.0
        
        for factor, value in factors.items():
            weight = self._factor_weights.get(factor, 0.0)
            weighted_sum += value * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def _geometric_mean(self, factors: Dict[str, float]) -> float:
        """Calculate geometric mean of factors"""
        product = 1.0
        count = 0
        
        for factor, value in factors.items():
            if value > 0:
                product *= value
                count += 1
        
        if count == 0:
            return 0.0
        
        return product ** (1.0 / count)
    
    def _min_max(self, factors: Dict[str, float]) -> float:
        """Calculate min-max score"""
        if not factors:
            return 0.0
        
        min_val = min(factors.values())
        max_val = max(factors.values())
        
        return (min_val + max_val) / 2.0
    
    def _quantify_uncertainty(self, factors: Dict[str, float]) -> float:
        """
        Quantify uncertainty from factor variance
        
        Args:
            factors: Factor scores
        
        Returns:
            Uncertainty score (0-1)
        """
        if not factors:
            return 1.0
        
        values = list(factors.values())
        mean = sum(values) / len(values)
        
        # Calculate variance
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        
        # Normalize to 0-1 range
        uncertainty = min(variance, 1.0)
        
        return uncertainty
    
    def _apply_calibration(self, score: float) -> float:
        """
        Apply calibration to score
        
        Args:
            score: Raw confidence score
        
        Returns:
            Calibrated score
        """
        if not self._calibration_data:
            return score
        
        # Simple calibration: adjust based on historical bias
        avg_calibration = sum(self._calibration_data.values()) / len(self._calibration_data)
        calibrated = score * avg_calibration
        
        return max(0.0, min(1.0, calibrated))
    
    def add_calibration_point(self, method: str, calibration_factor: float) -> None:
        """
        Add calibration point
        
        Args:
            method: Scoring method
            calibration_factor: Calibration factor
        """
        self._calibration_data[method] = calibration_factor
        logger.debug(f"Added calibration point for method '{method}': {calibration_factor}")
    
    def _update_statistics(self, score: float, uncertainty: float) -> None:
        """
        Update scoring statistics
        
        Args:
            score: Confidence score
            uncertainty: Uncertainty score
        """
        total = self._scoring_stats['total_scores']
        
        # Update average score
        current_avg = self._scoring_stats['average_score']
        new_avg = ((current_avg * (total - 1)) + score) / total
        self._scoring_stats['average_score'] = new_avg
        
        # Update average uncertainty
        current_uncertainty = self._scoring_stats['average_uncertainty']
        new_uncertainty = ((current_uncertainty * (total - 1)) + uncertainty) / total
        self._scoring_stats['average_uncertainty'] = new_uncertainty
    
    def ensemble_score(
        self,
        scores: List[ConfidenceScore],
        method: str = "weighted_average"
    ) -> ConfidenceScore:
        """
        Combine multiple confidence scores using ensemble method
        
        Args:
            scores: List of confidence scores
            method: Ensemble method
        
        Returns:
            Ensemble confidence score
        """
        if not scores:
            return ConfidenceScore(
                score=0.0,
                uncertainty=1.0,
                factors={},
                method=method,
                timestamp=time.time()
            )
        
        # Extract scores
        score_values = [s.score for s in scores]
        uncertainties = [s.uncertainty for s in scores]
        
        # Combine scores
        if method == "weighted_average":
            combined_score = sum(score_values) / len(score_values)
        elif method == "geometric_mean":
            product = 1.0
            for s in score_values:
                if s > 0:
                    product *= s
            combined_score = product ** (1.0 / len(score_values))
        elif method == "min_max":
            combined_score = (min(score_values) + max(score_values)) / 2.0
        else:
            combined_score = sum(score_values) / len(score_values)
        
        # Combine uncertainties
        combined_uncertainty = sum(uncertainties) / len(uncertainties)
        
        # Combine factors
        combined_factors = {}
        for score in scores:
            for factor, value in score.factors.items():
                if factor not in combined_factors:
                    combined_factors[factor] = []
                combined_factors[factor].append(value)
        
        avg_factors = {k: sum(v) / len(v) for k, v in combined_factors.items()}
        
        return ConfidenceScore(
            score=combined_score,
            uncertainty=combined_uncertainty,
            factors=avg_factors,
            method=f"ensemble_{method}",
            timestamp=time.time()
        )
    
    def get_scoring_stats(self) -> Dict[str, Any]:
        """Get scoring statistics"""
        return self._scoring_stats.copy()
    
    def get_factor_weights(self) -> Dict[str, float]:
        """Get current factor weights"""
        return self._factor_weights.copy()
    
    def reset_stats(self) -> None:
        """Reset scoring statistics"""
        self._scoring_stats = {
            'total_scores': 0,
            'average_score': 0.0,
            'average_uncertainty': 0.0
        }
        logger.info(f"Reset scoring stats for scorer '{self._scorer_id}'")
