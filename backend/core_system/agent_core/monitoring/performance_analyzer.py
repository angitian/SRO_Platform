"""
Performance Analyzer for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Performance Analyzer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.1: สร้าง Performance Monitor สำหรับ PostgreSQL
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class Bottleneck:
    """Performance bottleneck detection result"""
    resource: str
    severity: str
    current_value: float
    threshold: float
    impact: str
    recommendation: str


@dataclass
class OptimizationRecommendation:
    """Optimization recommendation"""
    category: str
    priority: str
    description: str
    expected_improvement: str
    implementation_effort: str


class PerformanceAnalyzer:
    """
    Performance Analyzer for PostgreSQL
    
    Implements:
    - PostgreSQL bottleneck detection
    - PostgreSQL optimization recommendations
    - PostgreSQL capacity planning
    - PostgreSQL performance forecasting
    """
    
    def __init__(self, analyzer_id: str, performance_monitor: Optional[Any] = None):
        self._analyzer_id = analyzer_id
        self._performance_monitor = performance_monitor
        
        # Bottleneck thresholds
        self._bottleneck_thresholds = {
            'cpu_usage': 80.0,
            'memory_usage': 85.0,
            'disk_io': 90.0,
            'connection_pool': 90.0,
            'query_time': 5.0,
            'lock_wait': 10.0
        }
        
        # Capacity planning data
        self._capacity_data: Dict[str, List[float]] = {}
        
        # Forecasting models
        self._forecast_models: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"PerformanceAnalyzer '{analyzer_id}' initialized")
    
    def get_analyzer_id(self) -> str:
        """Get analyzer ID"""
        return self._analyzer_id
    
    async def detect_bottlenecks(self, current_metrics: Dict[str, float]) -> List[Bottleneck]:
        """
        Detect performance bottlenecks
        
        Args:
            current_metrics: Current metric values
        
        Returns:
            List of detected bottlenecks
        """
        bottlenecks = []
        
        for resource, threshold in self._bottleneck_thresholds.items():
            current_value = current_metrics.get(resource, 0.0)
            
            if current_value >= threshold:
                severity = 'critical' if current_value >= threshold * 1.2 else 'high'
                
                bottleneck = Bottleneck(
                    resource=resource,
                    severity=severity,
                    current_value=current_value,
                    threshold=threshold,
                    impact=self._assess_impact(resource, current_value),
                    recommendation=self._generate_recommendation(resource, current_value)
                )
                
                bottlenecks.append(bottleneck)
        
        # Sort by severity
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        bottlenecks.sort(key=lambda b: severity_order.get(b.severity, 4))
        
        return bottlenecks
    
    def _assess_impact(self, resource: str, value: float) -> str:
        """
        Assess impact of a bottleneck
        
        Args:
            resource: Resource name
            value: Current value
        
        Returns:
            Impact description
        """
        impact_map = {
            'cpu_usage': 'High CPU usage may cause query delays and reduced throughput',
            'memory_usage': 'High memory usage may lead to swapping and degraded performance',
            'disk_io': 'High disk I/O may cause slow query execution and increased latency',
            'connection_pool': 'Connection pool exhaustion may cause connection failures',
            'query_time': 'Long query times indicate inefficient queries or missing indexes',
            'lock_wait': 'Long lock waits indicate contention and potential deadlocks'
        }
        
        return impact_map.get(resource, 'Performance degradation expected')
    
    def _generate_recommendation(self, resource: str, value: float) -> str:
        """
        Generate recommendation for a bottleneck
        
        Args:
            resource: Resource name
            value: Current value
        
        Returns:
            Recommendation text
        """
        recommendations = {
            'cpu_usage': 'Consider optimizing queries, adding CPU resources, or implementing query caching',
            'memory_usage': 'Review memory configuration, increase shared_buffers, or add more RAM',
            'disk_io': 'Optimize disk configuration, use SSDs, or implement write-back caching',
            'connection_pool': 'Increase connection pool size, implement connection pooling, or review application connection handling',
            'query_time': 'Analyze slow queries, add appropriate indexes, or rewrite inefficient queries',
            'lock_wait': 'Review transaction isolation levels, optimize locking strategy, or reduce transaction duration'
        }
        
        return recommendations.get(resource, 'Monitor and optimize resource usage')
    
    async def get_optimization_recommendations(
        self,
        current_metrics: Dict[str, float],
        bottlenecks: List[Bottleneck]
    ) -> List[OptimizationRecommendation]:
        """
        Get optimization recommendations
        
        Args:
            current_metrics: Current metric values
            bottlenecks: Detected bottlenecks
        
        Returns:
            List of optimization recommendations
        """
        recommendations = []
        
        # Add recommendations based on bottlenecks
        for bottleneck in bottlenecks:
            rec = OptimizationRecommendation(
                category=bottleneck.resource,
                priority=bottleneck.severity,
                description=bottleneck.recommendation,
                expected_improvement='20-40%' if bottleneck.severity == 'critical' else '10-20%',
                implementation_effort='medium'
            )
            recommendations.append(rec)
        
        # Add general recommendations based on metrics
        if current_metrics.get('cache_hit_ratio', 1.0) < 0.9:
            recommendations.append(OptimizationRecommendation(
                category='cache',
                priority='medium',
                description='Increase shared_buffers or effective_cache_size to improve cache hit ratio',
                expected_improvement='15-30%',
                implementation_effort='low'
            ))
        
        if current_metrics.get('slow_queries', 0) > 10:
            recommendations.append(OptimizationRecommendation(
                category='query_optimization',
                priority='high',
                description='Review and optimize slow queries using EXPLAIN ANALYZE',
                expected_improvement='30-50%',
                implementation_effort='high'
            ))
        
        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        recommendations.sort(key=lambda r: priority_order.get(r.priority, 4))
        
        return recommendations
    
    async def plan_capacity(self, metric_name: str, growth_rate: float = 0.1) -> Dict[str, Any]:
        """
        Plan capacity for future growth
        
        Args:
            metric_name: Metric to analyze
            growth_rate: Expected growth rate (e.g., 0.1 for 10%)
        
        Returns:
            Capacity planning result
        """
        if self._performance_monitor:
            history = self._performance_monitor.get_metric_history(metric_name, limit=30)
            
            if not history:
                return {
                    'metric': metric_name,
                    'error': 'No historical data available'
                }
            
            current_value = history[-1].value
            values = [m.value for m in history]
            
            # Calculate trend
            recent_avg = sum(values[-10:]) / min(10, len(values))
            older_avg = sum(values[:-10]) / max(1, len(values) - 10)
            current_trend = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0.0
            
            # Project future values
            projections = []
            for month in range(1, 13):
                projected = current_value * ((1 + growth_rate) ** month)
                projections.append({
                    'month': month,
                    'projected_value': projected
                })
            
            # Find when capacity will be exceeded
            capacity_threshold = current_value * 1.5  # 50% increase threshold
            capacity_exceeded_month = None
            
            for proj in projections:
                if proj['projected_value'] >= capacity_threshold:
                    capacity_exceeded_month = proj['month']
                    break
            
            return {
                'metric': metric_name,
                'current_value': current_value,
                'current_trend': current_trend,
                'growth_rate': growth_rate,
                'capacity_threshold': capacity_threshold,
                'projections': projections,
                'capacity_exceeded_month': capacity_exceeded_month,
                'recommendation': f'Plan capacity upgrade in {capacity_exceeded_month} months' if capacity_exceeded_month else 'Capacity sufficient for next 12 months'
            }
        
        return {
            'metric': metric_name,
            'error': 'No performance monitor available'
        }
    
    async def forecast_performance(
        self,
        metric_name: str,
        forecast_periods: int = 10
    ) -> Dict[str, Any]:
        """
        Forecast future performance
        
        Args:
            metric_name: Metric to forecast
            forecast_periods: Number of periods to forecast
        
        Returns:
            Forecast result
        """
        if self._performance_monitor:
            prediction = self._performance_monitor.predict_performance(metric_name, forecast_periods)
            
            if 'error' in prediction:
                return prediction
            
            # Add confidence intervals
            predictions = prediction['predictions']
            
            # Simple confidence interval (±10%)
            confidence_intervals = []
            for pred in predictions:
                lower = pred * 0.9
                upper = pred * 1.1
                confidence_intervals.append({
                    'predicted': pred,
                    'lower_bound': lower,
                    'upper_bound': upper
                })
            
            return {
                'metric': metric_name,
                'current_value': prediction['current_value'],
                'forecast_periods': forecast_periods,
                'forecasts': confidence_intervals,
                'trend_slope': prediction['trend_slope'],
                'confidence': prediction['confidence']
            }
        
        return {
            'metric': metric_name,
            'error': 'No performance monitor available'
        }
    
    def set_bottleneck_threshold(self, resource: str, threshold: float) -> None:
        """
        Set bottleneck threshold for a resource
        
        Args:
            resource: Resource name
            threshold: Threshold value
        """
        self._bottleneck_thresholds[resource] = threshold
        logger.debug(f"Set bottleneck threshold for '{resource}': {threshold}")
    
    def get_bottleneck_thresholds(self) -> Dict[str, float]:
        """Get all bottleneck thresholds"""
        return self._bottleneck_thresholds.copy()
    
    def analyze_query_patterns(self, query_stats: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze query patterns for optimization opportunities
        
        Args:
            query_stats: Query statistics from pg_stat_statements
        
        Returns:
            Query pattern analysis
        """
        if not query_stats:
            return {
                'error': 'No query statistics available'
            }
        
        # Analyze query patterns
        total_queries = len(query_stats)
        slow_queries = [q for q in query_stats if q.get('mean_exec_time', 0) > 1.0]
        frequent_queries = sorted(query_stats, key=lambda x: x.get('calls', 0), reverse=True)[:10]
        
        # Calculate statistics
        avg_exec_time = sum(q.get('mean_exec_time', 0) for q in query_stats) / total_queries if total_queries > 0 else 0.0
        total_calls = sum(q.get('calls', 0) for q in query_stats)
        
        return {
            'total_queries': total_queries,
            'slow_queries': len(slow_queries),
            'avg_exec_time': avg_exec_time,
            'total_calls': total_calls,
            'top_queries': frequent_queries,
            'optimization_candidates': slow_queries[:5]
        }
    
    def detect_lock_issues(self, lock_stats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detect lock issues from lock statistics
        
        Args:
            lock_stats: Lock statistics
        
        Returns:
            List of detected lock issues
        """
        issues = []
        
        for lock in lock_stats:
            wait_time = lock.get('wait_time', 0)
            
            if wait_time > 10.0:
                issues.append({
                    'type': 'long_lock_wait',
                    'lock_type': lock.get('lock_type', 'unknown'),
                    'wait_time': wait_time,
                    'severity': 'high',
                    'recommendation': 'Review transaction isolation level and query optimization'
                })
        
        return issues
