"""
Efficiency Analyzer for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Efficiency Analyzer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.2: สร้าง Request Optimization
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class EfficiencyMetrics:
    """Efficiency metrics"""
    total_tokens: int
    input_tokens: int
    output_tokens: int
    cost_per_token: float
    total_cost: float
    efficiency_score: float


@dataclass
class Recommendation:
    """Improvement recommendation"""
    category: str
    description: str
    priority: str
    estimated_savings: float


class EfficiencyAnalyzer:
    """
    Efficiency Analyzer for token optimization analysis
    
    Implements:
    - Token efficiency metrics
    - Cost optimization
    - Performance analysis
    - Improvement recommendations
    """
    
    def __init__(self, analyzer_id: str):
        self._analyzer_id = analyzer_id
        
        # Cost configuration (per 1K tokens)
        self._cost_config = {
            'input': 0.003,  # $0.003 per 1K input tokens
            'output': 0.006  # $0.006 per 1K output tokens
        }
        
        # Historical data
        self._history: List[Dict[str, Any]] = []
        
        # Baseline metrics
        self._baseline: Optional[EfficiencyMetrics] = None
        
        logger.info(f"EfficiencyAnalyzer '{analyzer_id}' initialized")
    
    def get_analyzer_id(self) -> str:
        """Get analyzer ID"""
        return self._analyzer_id
    
    def calculate_metrics(
        self,
        input_tokens: int,
        output_tokens: int
    ) -> EfficiencyMetrics:
        """
        Calculate efficiency metrics
        
        Args:
            input_tokens: Input token count
            output_tokens: Output token count
        
        Returns:
            Efficiency metrics
        """
        total_tokens = input_tokens + output_tokens
        
        # Calculate cost
        input_cost = (input_tokens / 1000) * self._cost_config['input']
        output_cost = (output_tokens / 1000) * self._cost_config['output']
        total_cost = input_cost + output_cost
        
        # Calculate efficiency score (higher is better)
        # Based on token ratio and cost efficiency
        if total_tokens == 0:
            efficiency_score = 0.0
        else:
            output_ratio = output_tokens / total_tokens
            # Ideal output ratio is around 0.3-0.5
            ratio_score = 1.0 - abs(output_ratio - 0.4)
            efficiency_score = max(0, ratio_score)
        
        metrics = EfficiencyMetrics(
            total_tokens=total_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_per_token=total_cost / total_tokens if total_tokens > 0 else 0.0,
            total_cost=total_cost,
            efficiency_score=efficiency_score
        )
        
        # Record in history
        self._record_history(metrics)
        
        return metrics
    
    def _record_history(self, metrics: EfficiencyMetrics) -> None:
        """
        Record metrics in history
        
        Args:
            metrics: Metrics to record
        """
        record = {
            'timestamp': time.time(),
            'total_tokens': metrics.total_tokens,
            'input_tokens': metrics.input_tokens,
            'output_tokens': metrics.output_tokens,
            'total_cost': metrics.total_cost,
            'efficiency_score': metrics.efficiency_score
        }
        
        self._history.append(record)
        
        # Keep history manageable
        if len(self._history) > 1000:
            self._history.pop(0)
    
    def set_baseline(self, metrics: EfficiencyMetrics) -> None:
        """
        Set baseline metrics for comparison
        
        Args:
            metrics: Baseline metrics
        """
        self._baseline = metrics
        logger.debug("Set baseline metrics")
    
    def compare_to_baseline(self, current: EfficiencyMetrics) -> Dict[str, Any]:
        """
        Compare current metrics to baseline
        
        Args:
            current: Current metrics
        
        Returns:
            Comparison result
        """
        if not self._baseline:
            return {'error': 'No baseline set'}
        
        token_diff = current.total_tokens - self._baseline.total_tokens
        cost_diff = current.total_cost - self._baseline.total_cost
        efficiency_diff = current.efficiency_score - self._baseline.efficiency_score
        
        return {
            'token_change': token_diff,
            'token_change_percent': (token_diff / self._baseline.total_tokens * 100) if self._baseline.total_tokens > 0 else 0.0,
            'cost_change': cost_diff,
            'cost_change_percent': (cost_diff / self._baseline.total_cost * 100) if self._baseline.total_cost > 0 else 0.0,
            'efficiency_change': efficiency_diff,
            'improved': token_diff < 0 and efficiency_diff > 0
        }
    
    def analyze_performance(self, time_window: float = 3600.0) -> Dict[str, Any]:
        """
        Analyze performance over time window
        
        Args:
            time_window: Time window in seconds
        
        Returns:
            Performance analysis
        """
        cutoff_time = time.time() - time_window
        
        # Filter history
        recent_records = [
            r for r in self._history
            if r['timestamp'] >= cutoff_time
        ]
        
        if not recent_records:
            return {'error': 'No data in time window'}
        
        # Calculate aggregates
        total_requests = len(recent_records)
        total_tokens = sum(r['total_tokens'] for r in recent_records)
        total_cost = sum(r['total_cost'] for r in recent_records)
        avg_efficiency = sum(r['efficiency_score'] for r in recent_records) / total_requests
        
        # Calculate trends
        if len(recent_records) >= 2:
            first_half = recent_records[:len(recent_records)//2]
            second_half = recent_records[len(recent_records)//2:]
            
            first_avg_tokens = sum(r['total_tokens'] for r in first_half) / len(first_half)
            second_avg_tokens = sum(r['total_tokens'] for r in second_half) / len(second_half)
            
            token_trend = (second_avg_tokens - first_avg_tokens) / first_avg_tokens if first_avg_tokens > 0 else 0.0
        else:
            token_trend = 0.0
        
        return {
            'time_window': time_window,
            'total_requests': total_requests,
            'total_tokens': total_tokens,
            'total_cost': total_cost,
            'avg_tokens_per_request': total_tokens / total_requests,
            'avg_cost_per_request': total_cost / total_requests,
            'avg_efficiency': avg_efficiency,
            'token_trend': token_trend
        }
    
    def generate_recommendations(self, metrics: EfficiencyMetrics) -> List[Recommendation]:
        """
        Generate improvement recommendations
        
        Args:
            metrics: Current metrics
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Check token efficiency
        if metrics.efficiency_score < 0.5:
            recommendations.append(Recommendation(
                category='efficiency',
                description='Consider using context summarization to reduce input tokens',
                priority='high',
                estimated_savings=0.3
            ))
        
        # Check output ratio
        output_ratio = metrics.output_tokens / metrics.total_tokens if metrics.total_tokens > 0 else 0
        if output_ratio > 0.6:
            recommendations.append(Recommendation(
                category='output',
                description='Output tokens are high, consider response compression',
                priority='medium',
                estimated_savings=0.2
            ))
        
        # Check cost
        if metrics.total_cost > 0.1:
            recommendations.append(Recommendation(
                category='cost',
                description='Consider batch processing to reduce per-request overhead',
                priority='medium',
                estimated_savings=0.15
            ))
        
        # Check for optimization opportunities
        if metrics.total_tokens > 4000:
            recommendations.append(Recommendation(
                category='optimization',
                description='Request exceeds 4K tokens, enable request optimization',
                priority='high',
                estimated_savings=0.25
            ))
        
        return recommendations
    
    def get_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get historical data
        
        Args:
            limit: Maximum number of entries
        
        Returns:
            Historical data
        """
        return self._history[-limit:]
    
    def set_cost_config(self, config: Dict[str, float]) -> None:
        """
        Set cost configuration
        
        Args:
            config: Cost configuration
        """
        self._cost_config.update(config)
        logger.debug(f"Updated cost config: {config}")
    
    def get_cost_config(self) -> Dict[str, float]:
        """Get current cost configuration"""
        return self._cost_config.copy()
