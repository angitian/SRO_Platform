"""
Parameter Optimizer for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Parameter Optimization
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.3: สร้าง Configuration Management
"""

import time
import threading
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class OptimizationStatus(str, Enum):
    """Optimization status"""
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class ParameterSet:
    """Set of parameters to optimize"""
    name: str
    parameters: Dict[str, Any]
    performance_score: float = 0.0
    test_count: int = 0
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)


@dataclass
class ABTestVariant:
    """A/B test variant"""
    name: str
    parameters: Dict[str, Any]
    traffic_split: float = 0.5  # Percentage of traffic (0-1)
    metrics: Dict[str, float] = field(default_factory=dict)
    is_winner: bool = False


@dataclass
class OptimizationResult:
    """Optimization result"""
    parameter_set: ParameterSet
    improvement: float
    confidence: float
    recommendation: str
    timestamp: float = field(default_factory=time.time)


class ParameterOptimizer:
    """
    Parameter Optimizer for automatic parameter tuning
    
    Implements:
    - Automatic parameter tuning
    - Performance-based optimization
    - A/B testing framework
    - Recommendation system
    """
    
    def __init__(self, tuning_interval: int = 300):
        self._tuning_interval = tuning_interval  # seconds
        self._parameter_history: List[ParameterSet] = []
        self._ab_tests: Dict[str, List[ABTestVariant]] = {}
        self._current_status = OptimizationStatus.IDLE
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Optimization settings
        self._min_improvement_threshold = 0.05  # 5% improvement
        self._min_confidence_threshold = 0.8  # 80% confidence
        self._max_history_size = 100
        
        logger.info(f"ParameterOptimizer initialized with tuning_interval={tuning_interval}s")
    
    def tune_parameters(
        self,
        current_parameters: Dict[str, Any],
        performance_metrics: Dict[str, float],
        optimization_target: str = "throughput"
    ) -> Optional[OptimizationResult]:
        """
        Tune parameters based on performance metrics
        
        Args:
            current_parameters: Current parameter values
            performance_metrics: Current performance metrics
            optimization_target: Target metric to optimize (throughput, latency, error_rate)
        
        Returns:
            Optimization result with recommendations
        """
        with self._lock:
            self._current_status = OptimizationStatus.RUNNING
        
        try:
            # Calculate current performance score
            current_score = self._calculate_performance_score(performance_metrics, optimization_target)
            
            # Save current parameter set
            current_set = ParameterSet(
                name=f"param_{len(self._parameter_history)}",
                parameters=current_parameters.copy(),
                performance_score=current_score
            )
            
            with self._lock:
                self._parameter_history.append(current_set)
                
                # Keep history within limit
                if len(self._parameter_history) > self._max_history_size:
                    self._parameter_history = self._parameter_history[-self._max_history_size:]
            
            # Generate candidate parameters
            candidates = self._generate_candidates(current_parameters)
            
            # Evaluate candidates
            best_candidate = None
            best_score = current_score
            
            for candidate in candidates:
                candidate_score = self._estimate_candidate_score(candidate, current_score, optimization_target)
                
                if candidate_score > best_score:
                    best_candidate = candidate
                    best_score = candidate_score
            
            # Calculate improvement
            if best_candidate:
                improvement = (best_score - current_score) / current_score if current_score > 0 else 0
                confidence = self._calculate_confidence(len(self._parameter_history))
                
                # Only recommend if improvement is significant
                if improvement >= self._min_improvement_threshold and confidence >= self._min_confidence_threshold:
                    recommendation = f"Recommended: {best_candidate}"
                    
                    result = OptimizationResult(
                        parameter_set=ParameterSet(
                            name="optimized",
                            parameters=best_candidate,
                            performance_score=best_score
                        ),
                        improvement=improvement,
                        confidence=confidence,
                        recommendation=recommendation
                    )
                    
                    logger.info(f"Optimization found: {improvement:.1%} improvement with {confidence:.1%} confidence")
                    return result
            
            logger.info("No significant improvement found")
            return None
        
        except Exception as e:
            logger.error(f"Error during parameter tuning: {e}")
            with self._lock:
                self._current_status = OptimizationStatus.FALED
            return None
        
        finally:
            with self._lock:
                self._current_status = OptimizationStatus.IDLE
    
    def _calculate_performance_score(self, metrics: Dict[str, float], target: str) -> float:
        """
        Calculate performance score based on metrics
        
        Args:
            metrics: Performance metrics
            target: Target metric to optimize
        
        Returns:
            Performance score (0-1)
        """
        if target == "throughput":
            # Higher throughput is better
            throughput = metrics.get('throughput', 0)
            # Normalize to 0-1 range (assuming max throughput of 1000 req/s)
            return min(throughput / 1000.0, 1.0)
        
        elif target == "latency":
            # Lower latency is better
            latency = metrics.get('latency', 1.0)
            # Normalize to 0-1 range (assuming max latency of 10s)
            return max(1.0 - latency / 10.0, 0.0)
        
        elif target == "error_rate":
            # Lower error rate is better
            error_rate = metrics.get('error_rate', 0.0)
            # Normalize to 0-1 range (error rate 0-1)
            return max(1.0 - error_rate, 0.0)
        
        else:
            # Default: weighted average
            throughput_score = min(metrics.get('throughput', 0) / 1000.0, 1.0)
            latency_score = max(1.0 - metrics.get('latency', 1.0) / 10.0, 0.0)
            error_score = max(1.0 - metrics.get('error_rate', 0.0), 0.0)
            
            return (throughput_score * 0.4 + latency_score * 0.3 + error_score * 0.3)
    
    def _generate_candidates(self, current_parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate candidate parameter sets
        
        Args:
            current_parameters: Current parameter values
        
        Returns:
            List of candidate parameter sets
        """
        candidates = []
        
        # Generate candidates by varying key parameters
        key_parameters = [
            'max_concurrent_tasks',
            'tpm_target_percentage',
            'circuit_breaker_failure_threshold',
            'queue_max_size'
        ]
        
        for param in key_parameters:
            if param in current_parameters:
                current_value = current_parameters[param]
                
                # Generate variations
                if isinstance(current_value, (int, float)):
                    # Increase by 10%
                    candidate = current_parameters.copy()
                    candidate[param] = current_value * 1.1
                    candidates.append(candidate)
                    
                    # Decrease by 10%
                    candidate = current_parameters.copy()
                    candidate[param] = current_value * 0.9
                    candidates.append(candidate)
        
        return candidates
    
    def _estimate_candidate_score(
        self,
        candidate: Dict[str, Any],
        current_score: float,
        target: str
    ) -> float:
        """
        Estimate candidate parameter score
        
        Args:
            candidate: Candidate parameters
            current_score: Current performance score
            target: Optimization target
        
        Returns:
            Estimated performance score
        """
        # Simple heuristic: assume 5% improvement for parameter changes
        # In a real implementation, this would use machine learning or historical data
        return current_score * 1.05
    
    def _calculate_confidence(self, sample_size: int) -> float:
        """
        Calculate confidence based on sample size
        
        Args:
            sample_size: Number of samples
        
        Returns:
            Confidence score (0-1)
        """
        # More samples = higher confidence
        # Use a simple sigmoid function
        return min(sample_size / 20.0, 1.0)
    
    def create_ab_test(
        self,
        test_name: str,
        control_parameters: Dict[str, Any],
        variant_parameters: Dict[str, Any],
        traffic_split: float = 0.5
    ) -> bool:
        """
        Create an A/B test
        
        Args:
            test_name: Name of the test
            control_parameters: Control group parameters
            variant_parameters: Variant group parameters
            traffic_split: Traffic split for variant (0-1)
        
        Returns:
            True if test was created successfully
        """
        with self._lock:
            if test_name in self._ab_tests:
                logger.warning(f"A/B test '{test_name}' already exists")
                return False
            
            variants = [
                ABTestVariant(
                    name="control",
                    parameters=control_parameters,
                    traffic_split=1.0 - traffic_split
                ),
                ABTestVariant(
                    name="variant",
                    parameters=variant_parameters,
                    traffic_split=traffic_split
                )
            ]
            
            self._ab_tests[test_name] = variants
            logger.info(f"A/B test '{test_name}' created with traffic split: {traffic_split:.1%}")
            return True
    
    def update_ab_test_metrics(
        self,
        test_name: str,
        variant_name: str,
        metrics: Dict[str, float]
    ) -> bool:
        """
        Update A/B test metrics
        
        Args:
            test_name: Name of the test
            variant_name: Name of the variant
            metrics: Performance metrics
        
        Returns:
            True if metrics were updated successfully
        """
        with self._lock:
            if test_name not in self._ab_tests:
                logger.warning(f"A/B test '{test_name}' not found")
                return False
            
            for variant in self._ab_tests[test_name]:
                if variant.name == variant_name:
                    variant.metrics = metrics
                    logger.debug(f"Updated metrics for variant '{variant_name}' in test '{test_name}'")
                    return True
            
            logger.warning(f"Variant '{variant_name}' not found in test '{test_name}'")
            return False
    
    def analyze_ab_test(self, test_name: str) -> Optional[Dict[str, Any]]:
        """
        Analyze A/B test results
        
        Args:
            test_name: Name of the test
        
        Returns:
            Analysis results or None if test not found
        """
        with self._lock:
            if test_name not in self._ab_tests:
                logger.warning(f"A/B test '{test_name}' not found")
                return None
            
            variants = self._ab_tests[test_name]
            
            if len(variants) < 2:
                logger.warning(f"A/B test '{test_name}' has insufficient variants")
                return None
            
            # Compare variants
            control = variants[0]
            variant = variants[1]
            
            if not control.metrics or not variant.metrics:
                logger.warning(f"A/B test '{test_name}' has incomplete metrics")
                return None
            
            # Calculate improvement
            control_score = self._calculate_performance_score(control.metrics, "throughput")
            variant_score = self._calculate_performance_score(variant.metrics, "throughput")
            
            improvement = (variant_score - control_score) / control_score if control_score > 0 else 0
            
            # Determine winner
            if improvement > 0:
                variant.is_winner = True
                winner = variant.name
            else:
                control.is_winner = True
                winner = control.name
            
            result = {
                "test_name": test_name,
                "control_score": control_score,
                "variant_score": variant_score,
                "improvement": improvement,
                "winner": winner,
                "recommendation": f"Use {winner}" if improvement != 0 else "No significant difference"
            }
            
            logger.info(f"A/B test '{test_name}' analysis: {improvement:.1%} improvement, winner: {winner}")
            return result
    
    def end_ab_test(self, test_name: str) -> Optional[Dict[str, Any]]:
        """
        End an A/B test and get final results
        
        Args:
            test_name: Name of the test
        
        Returns:
            Final test results or None if test not found
        """
        with self._lock:
            if test_name not in self._ab_tests:
                logger.warning(f"A/B test '{test_name}' not found")
                return None
            
            # Analyze test
            results = self.analyze_ab_test(test_name)
            
            # Remove test
            del self._ab_tests[test_name]
            
            logger.info(f"A/B test '{test_name}' ended")
            return results
    
    def get_recommendations(self) -> List[Dict[str, Any]]:
        """
        Get parameter recommendations based on historical data
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        with self._lock:
            if len(self._parameter_history) < 2:
                return recommendations
            
            # Find best performing parameter set
            best_set = max(self._parameter_history, key=lambda x: x.performance_score)
            
            # Generate recommendation
            recommendations.append({
                "type": "parameter_optimization",
                "parameters": best_set.parameters,
                "expected_performance": best_set.performance_score,
                "confidence": self._calculate_confidence(len(self._parameter_history)),
                "reason": "Best historical performance"
            })
        
        return recommendations
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get optimizer status
        
        Returns:
            Status information
        """
        with self._lock:
            return {
                "status": self._current_status.value,
                "parameter_history_size": len(self._parameter_history),
                "active_ab_tests": len(self._ab_tests),
                "tuning_interval": self._tuning_interval,
                "min_improvement_threshold": self._min_improvement_threshold,
                "min_confidence_threshold": self._min_confidence_threshold
            }
    
    def reset(self) -> None:
        """Reset optimizer state"""
        with self._lock:
            self._parameter_history.clear()
            self._ab_tests.clear()
            self._current_status = OptimizationStatus.IDLE
        
        logger.info("ParameterOptimizer reset")
