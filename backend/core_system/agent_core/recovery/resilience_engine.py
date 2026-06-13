"""
Resilience Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Resilience Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.2: สร้าง Recovery Strategies
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ResilienceMetric(Enum):
    """Resilience metric types"""
    UPTIME = "uptime"
    MTTR = "mttr"  # Mean Time To Recovery
    MTBF = "mtbf"  # Mean Time Between Failures
    ERROR_RATE = "error_rate"
    RECOVERY_RATE = "recovery_rate"


@dataclass
class ResilienceScore:
    """Resilience score for a component"""
    component_id: str
    score: float  # 0-100
    metrics: Dict[str, float]
    timestamp: float


@dataclass
class ResilienceTest:
    """Resilience test definition"""
    test_id: str
    name: str
    test_type: str
    parameters: Dict[str, Any]
    last_run: Optional[float] = None
    last_result: Optional[Dict[str, Any]] = None


class ResilienceEngine:
    """
    Resilience Engine for system resilience management
    
    Implements:
    - System resilience metrics
    - Resilience testing
    - Resilience improvement
    - Resilience reporting
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Resilience scores
        self._scores: Dict[str, ResilienceScore] = {}
        
        # Resilience tests
        self._tests: Dict[str, ResilienceTest] = {}
        
        # Historical metrics
        self._metric_history: List[Dict[str, Any]] = []
        
        # Improvement suggestions
        self._improvements: List[Dict[str, Any]] = []
        
        # Baseline metrics
        self._baseline_metrics: Dict[str, float] = {}
        
        logger.info(f"ResilienceEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def calculate_resilience_score(
        self,
        component_id: str,
        metrics: Dict[str, float]
    ) -> ResilienceScore:
        """
        Calculate resilience score for a component
        
        Args:
            component_id: Component identifier
            metrics: Component metrics
        
        Returns:
            Resilience score
        """
        # Calculate weighted score
        score = 0.0
        
        # Uptime (weight: 0.4)
        uptime = metrics.get('uptime', 0)
        score += uptime * 0.4
        
        # Recovery rate (weight: 0.3)
        recovery_rate = metrics.get('recovery_rate', 0)
        score += recovery_rate * 0.3
        
        # Error rate (inverse, weight: 0.2)
        error_rate = metrics.get('error_rate', 0)
        score += (1.0 - min(error_rate, 1.0)) * 0.2
        
        # MTTR (inverse, weight: 0.1)
        mttr = metrics.get('mttr', 0)
        mttr_score = max(0, 1.0 - mttr / 3600.0)  # Normalize to hours
        score += mttr_score * 0.1
        
        # Clamp score
        score = max(0, min(100, score * 100))
        
        # Create score object
        resilience_score = ResilienceScore(
            component_id=component_id,
            score=score,
            metrics=metrics,
            timestamp=time.time()
        )
        
        self._scores[component_id] = resilience_score
        
        logger.debug(f"Calculated resilience score for '{component_id}': {score:.2f}")
        
        return resilience_score
    
    def get_resilience_score(self, component_id: str) -> Optional[ResilienceScore]:
        """
        Get resilience score for a component
        
        Args:
            component_id: Component identifier
        
        Returns:
            Resilience score or None
        """
        return self._scores.get(component_id)
    
    def get_all_scores(self) -> Dict[str, ResilienceScore]:
        """Get all resilience scores"""
        return self._scores.copy()
    
    def get_system_resilience(self) -> float:
        """
        Calculate overall system resilience
        
        Returns:
            System resilience score (0-100)
        """
        if not self._scores:
            return 0.0
        
        total_score = sum(s.score for s in self._scores.values())
        return total_score / len(self._scores)
    
    def register_test(self, test: ResilienceTest) -> None:
        """
        Register a resilience test
        
        Args:
            test: Test to register
        """
        self._tests[test.test_id] = test
        logger.debug(f"Registered resilience test '{test.test_id}'")
    
    def unregister_test(self, test_id: str) -> bool:
        """
        Unregister a resilience test
        
        Args:
            test_id: Test identifier
        
        Returns:
            True if test was unregistered
        """
        if test_id in self._tests:
            del self._tests[test_id]
            logger.debug(f"Unregistered resilience test '{test_id}'")
            return True
        return False
    
    async def run_test(self, test_id: str) -> Dict[str, Any]:
        """
        Run a resilience test
        
        Args:
            test_id: Test identifier
        
        Returns:
            Test result
        """
        test = self._tests.get(test_id)
        
        if not test:
            return {
                'success': False,
                'error': 'Test not found'
            }
        
        logger.info(f"Running resilience test '{test_id}'")
        
        # Simulate test execution
        start_time = time.time()
        
        # In real implementation, this would execute actual tests
        result = {
            'success': True,
            'duration': time.time() - start_time,
            'test_type': test.test_type,
            'parameters': test.parameters,
            'timestamp': time.time()
        }
        
        # Update test
        test.last_run = time.time()
        test.last_result = result
        
        return result
    
    async def run_all_tests(self) -> List[Dict[str, Any]]:
        """
        Run all registered resilience tests
        
        Returns:
            List of test results
        """
        results = []
        
        for test_id in self._tests:
            result = await self.run_test(test_id)
            results.append(result)
        
        return results
    
    def generate_improvements(self) -> List[Dict[str, Any]]:
        """
        Generate resilience improvement suggestions
        
        Returns:
            List of improvement suggestions
        """
        improvements = []
        
        for component_id, score in self._scores.items():
            if score.score < 70:
                improvements.append({
                    'component_id': component_id,
                    'current_score': score.score,
                    'suggestion': 'Implement additional fallback mechanisms',
                    'priority': 'high' if score.score < 50 else 'medium'
                })
            
            if score.metrics.get('error_rate', 0) > 0.1:
                improvements.append({
                    'component_id': component_id,
                    'current_score': score.score,
                    'suggestion': 'Improve error handling and retry logic',
                    'priority': 'high'
                })
            
            if score.metrics.get('mttr', 0) > 300:  # 5 minutes
                improvements.append({
                    'component_id': component_id,
                    'current_score': score.score,
                    'suggestion': 'Optimize recovery procedures',
                    'priority': 'medium'
                })
        
        self._improvements = improvements
        
        return improvements
    
    def get_improvements(self) -> List[Dict[str, Any]]:
        """Get improvement suggestions"""
        return self._improvements.copy()
    
    def set_baseline_metrics(self, metrics: Dict[str, float]) -> None:
        """
        Set baseline metrics for comparison
        
        Args:
            metrics: Baseline metrics
        """
        self._baseline_metrics = metrics
        logger.debug("Set baseline metrics")
    
    def compare_to_baseline(self, current_metrics: Dict[str, float]) -> Dict[str, Any]:
        """
        Compare current metrics to baseline
        
        Args:
            current_metrics: Current metrics
        
        Returns:
            Comparison result
        """
        comparison = {}
        
        for key, baseline_value in self._baseline_metrics.items():
            current_value = current_metrics.get(key)
            
            if current_value is not None:
                change = current_value - baseline_value
                change_percent = (change / baseline_value * 100) if baseline_value != 0 else 0
                
                comparison[key] = {
                    'baseline': baseline_value,
                    'current': current_value,
                    'change': change,
                    'change_percent': change_percent,
                    'improved': change > 0 if key == 'uptime' or key == 'recovery_rate' else change < 0
                }
        
        return comparison
    
    def record_metric_snapshot(self, metrics: Dict[str, float]) -> None:
        """
        Record a metric snapshot for historical tracking
        
        Args:
            metrics: Current metrics
        """
        snapshot = {
            'timestamp': time.time(),
            'metrics': metrics.copy(),
            'system_resilience': self.get_system_resilience()
        }
        
        self._metric_history.append(snapshot)
        
        # Keep history manageable
        if len(self._metric_history) > 1000:
            self._metric_history.pop(0)
    
    def get_metric_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get metric history
        
        Args:
            limit: Maximum number of entries
        
        Returns:
            Metric history
        """
        return self._metric_history[-limit:]
    
    def generate_resilience_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive resilience report
        
        Returns:
            Resilience report
        """
        return {
            'timestamp': time.time(),
            'system_resilience': self.get_system_resilience(),
            'component_scores': {
                cid: score.score
                for cid, score in self._scores.items()
            },
            'improvements': self._improvements,
            'test_results': {
                tid: test.last_result
                for tid, test in self._tests.items()
                if test.last_result
            },
            'baseline_comparison': self.compare_to_baseline(
                self._get_aggregate_metrics()
            )
        }
    
    def _get_aggregate_metrics(self) -> Dict[str, float]:
        """Get aggregate metrics across all components"""
        if not self._scores:
            return {}
        
        aggregate = {}
        
        for score in self._scores.values():
            for key, value in score.metrics.items():
                if key not in aggregate:
                    aggregate[key] = 0
                aggregate[key] += value
        
        # Average
        count = len(self._scores)
        for key in aggregate:
            aggregate[key] /= count
        
        return aggregate
