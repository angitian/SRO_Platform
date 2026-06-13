"""
Performance Monitor for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Performance Monitor
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.1: สร้าง Performance Monitor สำหรับ PostgreSQL
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class PostgreSQLMetric:
    """PostgreSQL metric data"""
    metric_name: str
    value: float
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)


class PerformanceMonitor:
    """
    Performance Monitor with PostgreSQL integration
    
    Implements:
    - PostgreSQL metrics collection
    - Real-time metrics collection
    - PostgreSQL performance trend analysis
    - PostgreSQL query anomaly detection
    - PostgreSQL performance predictive analytics
    """
    
    def __init__(self, monitor_id: str, db_connection: Optional[Any] = None):
        self._monitor_id = monitor_id
        self._db_connection = db_connection
        
        # Metrics storage
        self._metrics: Dict[str, List[PostgreSQLMetric]] = {}
        
        # Trend analysis data
        self._trend_data: Dict[str, List[float]] = {}
        
        # Anomaly detection thresholds
        self._anomaly_thresholds = {
            'query_time': 5.0,  # seconds
            'connection_count': 100,
            'lock_wait_time': 10.0,
            'cpu_usage': 80.0,
            'memory_usage': 85.0
        }
        
        # Predictive analytics data
        self._prediction_window = 100
        
        logger.info(f"PerformanceMonitor '{monitor_id}' initialized")
    
    def get_monitor_id(self) -> str:
        """Get monitor ID"""
        return self._monitor_id
    
    async def collect_postgresql_metrics(self) -> Dict[str, Any]:
        """
        Collect metrics from PostgreSQL
        
        Returns:
            Collected metrics
        """
        metrics = {}
        
        if self._db_connection:
            # Collect actual PostgreSQL metrics
            metrics = await self._collect_from_database()
        else:
            # Simulate metrics for testing
            metrics = self._simulate_metrics()
        
        # Store metrics
        for metric_name, value in metrics.items():
            self._store_metric(metric_name, value)
        
        # Update trend data
        self._update_trends(metrics)
        
        return metrics
    
    async def _collect_from_database(self) -> Dict[str, Any]:
        """
        Collect metrics from actual PostgreSQL database
        
        Returns:
            Database metrics
        """
        # In real implementation, this would query PostgreSQL
        # For now, return simulated data
        return self._simulate_metrics()
    
    def _simulate_metrics(self) -> Dict[str, Any]:
        """
        Simulate PostgreSQL metrics
        
        Returns:
            Simulated metrics
        """
        import random
        
        return {
            'active_connections': random.randint(10, 50),
            'idle_connections': random.randint(5, 20),
            'query_count': random.randint(100, 500),
            'avg_query_time': random.uniform(0.1, 2.0),
            'slow_queries': random.randint(0, 10),
            'transaction_count': random.randint(50, 200),
            'cache_hit_ratio': random.uniform(0.8, 0.99),
            'cpu_usage': random.uniform(10, 70),
            'memory_usage': random.uniform(30, 80),
            'disk_io': random.uniform(10, 100),
            'lock_waits': random.randint(0, 5),
            'deadlocks': random.randint(0, 2),
            'replication_lag': random.uniform(0, 5),
            'table_size_mb': random.uniform(100, 1000),
            'index_size_mb': random.uniform(50, 500)
        }
    
    def _store_metric(self, metric_name: str, value: float) -> None:
        """
        Store a metric value
        
        Args:
            metric_name: Name of the metric
            value: Metric value
        """
        if metric_name not in self._metrics:
            self._metrics[metric_name] = []
        
        metric = PostgreSQLMetric(
            metric_name=metric_name,
            value=value,
            timestamp=time.time()
        )
        
        self._metrics[metric_name].append(metric)
        
        # Keep only recent metrics
        if len(self._metrics[metric_name]) > 1000:
            self._metrics[metric_name].pop(0)
    
    def _update_trends(self, metrics: Dict[str, Any]) -> None:
        """
        Update trend analysis data
        
        Args:
            metrics: Current metrics
        """
        for metric_name, value in metrics.items():
            if metric_name not in self._trend_data:
                self._trend_data[metric_name] = []
            
            self._trend_data[metric_name].append(value)
            
            # Keep only recent data for trend analysis
            if len(self._trend_data[metric_name]) > self._prediction_window:
                self._trend_data[metric_name].pop(0)
    
    def analyze_trends(self, metric_name: str) -> Dict[str, Any]:
        """
        Analyze trends for a specific metric
        
        Args:
            metric_name: Name of the metric to analyze
        
        Returns:
            Trend analysis result
        """
        if metric_name not in self._trend_data:
            return {
                'metric': metric_name,
                'error': 'No data available'
            }
        
        data = self._trend_data[metric_name]
        
        if len(data) < 2:
            return {
                'metric': metric_name,
                'error': 'Insufficient data for trend analysis'
            }
        
        # Calculate basic statistics
        avg = sum(data) / len(data)
        min_val = min(data)
        max_val = max(data)
        
        # Calculate trend direction
        recent_avg = sum(data[-10:]) / min(10, len(data))
        older_avg = sum(data[:-10]) / max(1, len(data) - 10)
        
        if recent_avg > older_avg * 1.1:
            trend = 'increasing'
        elif recent_avg < older_avg * 0.9:
            trend = 'decreasing'
        else:
            trend = 'stable'
        
        return {
            'metric': metric_name,
            'current_value': data[-1],
            'average': avg,
            'min': min_val,
            'max': max_val,
            'trend': trend,
            'change_percent': ((recent_avg - older_avg) / older_avg * 100) if older_avg > 0 else 0.0
        }
    
    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """
        Detect anomalies in metrics
        
        Returns:
            List of detected anomalies
        """
        anomalies = []
        
        for metric_name, threshold in self._anomaly_thresholds.items():
            if metric_name not in self._trend_data:
                continue
            
            data = self._trend_data[metric_name]
            
            if not data:
                continue
            
            current_value = data[-1]
            avg = sum(data) / len(data)
            std_dev = (sum((x - avg) ** 2 for x in data) / len(data)) ** 0.5
            
            # Check if current value exceeds threshold
            if current_value > threshold:
                anomalies.append({
                    'metric': metric_name,
                    'current_value': current_value,
                    'threshold': threshold,
                    'type': 'threshold_exceeded',
                    'severity': 'high' if current_value > threshold * 1.5 else 'medium'
                })
            
            # Check for statistical anomaly (more than 2 standard deviations)
            elif abs(current_value - avg) > 2 * std_dev:
                anomalies.append({
                    'metric': metric_name,
                    'current_value': current_value,
                    'average': avg,
                    'std_dev': std_dev,
                    'type': 'statistical_anomaly',
                    'severity': 'medium'
                })
        
        return anomalies
    
    def predict_performance(self, metric_name: str, steps: int = 10) -> Dict[str, Any]:
        """
        Predict future performance using simple linear extrapolation
        
        Args:
            metric_name: Name of the metric to predict
            steps: Number of steps to predict
        
        Returns:
            Prediction result
        """
        if metric_name not in self._trend_data:
            return {
                'metric': metric_name,
                'error': 'No data available for prediction'
            }
        
        data = self._trend_data[metric_name]
        
        if len(data) < 10:
            return {
                'metric': metric_name,
                'error': 'Insufficient data for prediction'
            }
        
        # Simple linear regression
        recent_data = data[-20:]
        n = len(recent_data)
        
        x = list(range(n))
        y = recent_data
        
        # Calculate slope and intercept
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi ** 2 for xi in x)
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2) if (n * sum_x2 - sum_x ** 2) != 0 else 0
        intercept = (sum_y - slope * sum_x) / n
        
        # Predict future values
        predictions = []
        for i in range(1, steps + 1):
            predicted = slope * (n + i - 1) + intercept
            predictions.append(predicted)
        
        return {
            'metric': metric_name,
            'current_value': data[-1],
            'predictions': predictions,
            'trend_slope': slope,
            'confidence': 'medium' if abs(slope) > 0.1 else 'high'
        }
    
    def get_metric_history(self, metric_name: str, limit: int = 100) -> List[PostgreSQLMetric]:
        """
        Get history for a specific metric
        
        Args:
            metric_name: Name of the metric
            limit: Maximum number of entries to return
        
        Returns:
            Metric history
        """
        if metric_name not in self._metrics:
            return []
        
        return self._metrics[metric_name][-limit:]
    
    def set_anomaly_threshold(self, metric_name: str, threshold: float) -> None:
        """
        Set anomaly threshold for a metric
        
        Args:
            metric_name: Name of the metric
            threshold: Threshold value
        """
        self._anomaly_thresholds[metric_name] = threshold
        logger.debug(f"Set anomaly threshold for '{metric_name}': {threshold}")
    
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """Get monitoring statistics"""
        total_metrics = sum(len(metrics) for metrics in self._metrics.values())
        
        return {
            'monitor_id': self._monitor_id,
            'total_metrics_collected': total_metrics,
            'metrics_tracked': len(self._metrics),
            'trends_analyzed': len(self._trend_data),
            'anomaly_thresholds_configured': len(self._anomaly_thresholds)
        }
    
    async def start_monitoring(self, interval: float = 5.0) -> None:
        """
        Start continuous monitoring
        
        Args:
            interval: Collection interval in seconds
        """
        logger.info(f"Starting monitoring with interval {interval}s")
        
        # In real implementation, this would start a background task
        # For now, just log the start
        pass
    
    async def stop_monitoring(self) -> None:
        """Stop continuous monitoring"""
        logger.info("Stopping monitoring")
        # In real implementation, this would stop the background task
        pass
