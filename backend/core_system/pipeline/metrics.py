"""
Metrics Collector for SRO App V2
Real-time metrics collection, historical data analysis, performance trends, and capacity planning

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
import psutil
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import statistics
import uuid

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class AggregationType(Enum):
    """Aggregation types for metrics"""
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    PERCENTILE = "percentile"


@dataclass
class Metric:
    """Metric data point"""
    metric_id: str
    name: str
    metric_type: MetricType
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricAggregation:
    """Aggregated metric data"""
    aggregation_id: str
    metric_name: str
    aggregation_type: AggregationType
    value: float
    start_time: datetime
    end_time: datetime
    sample_count: int
    labels: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceTrend:
    """Performance trend analysis"""
    trend_id: str
    metric_name: str
    trend_direction: str  # increasing, decreasing, stable, volatile
    trend_percentage: float
    confidence: float
    start_time: datetime
    end_time: datetime
    data_points: List[float] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class CapacityPrediction:
    """Capacity planning prediction"""
    prediction_id: str
    metric_name: str
    current_value: float
    predicted_value: float
    prediction_horizon_hours: int
    confidence: float
    recommended_actions: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class MetricsCollector:
    """Real-time metrics collection, historical data analysis, and performance trends"""
    
    def __init__(self, retention_hours: int = 24):
        self.retention_hours = retention_hours
        
        # Metric storage
        self.metrics: Dict[str, List[Metric]] = defaultdict(list)
        self.current_metrics: Dict[str, float] = {}
        
        # Historical data
        self.historical_data: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10000))
        
        # Aggregations
        self.aggregations: Dict[str, List[MetricAggregation]] = defaultdict(list)
        
        # Performance trends
        self.trends: Dict[str, PerformanceTrend] = {}
        
        # Capacity predictions
        self.predictions: Dict[str, CapacityPrediction] = {}
        
        # Configuration
        self.collection_interval = 5  # seconds
        self.aggregation_interval = 60  # seconds
        self.trend_analysis_interval = 300  # seconds
        self.capacity_prediction_interval = 3600  # seconds
        
        # Performance metrics
        self.metrics_metrics = {
            "metrics_collected": 0,
            "aggregations_performed": 0,
            "trends_analyzed": 0,
            "predictions_generated": 0,
            "last_collection_time": None
        }
        
        # Background tasks
        self._collection_task: Optional[asyncio.Task] = None
        self._aggregation_task: Optional[asyncio.Task] = None
        self._trend_analysis_task: Optional[asyncio.Task] = None
        self._capacity_prediction_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # State
        self.running = False
        
        logger.info("MetricsCollector initialized")
    
    async def start(self) -> None:
        """Start the metrics collector"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Start background tasks
            self._collection_task = asyncio.create_task(self._collection_loop())
            self._aggregation_task = asyncio.create_task(self._aggregation_loop())
            self._trend_analysis_task = asyncio.create_task(self._trend_analysis_loop())
            self._capacity_prediction_task = asyncio.create_task(self._capacity_prediction_loop())
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            logger.info("MetricsCollector started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start MetricsCollector: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the metrics collector"""
        try:
            if not self.running:
                return
            
            self.running = False
            
            # Cancel background tasks
            if self._collection_task:
                self._collection_task.cancel()
                try:
                    await self._collection_task
                except asyncio.CancelledError:
                    pass
            
            if self._aggregation_task:
                self._aggregation_task.cancel()
                try:
                    await self._aggregation_task
                except asyncio.CancelledError:
                    pass
            
            if self._trend_analysis_task:
                self._trend_analysis_task.cancel()
                try:
                    await self._trend_analysis_task
                except asyncio.CancelledError:
                    pass
            
            if self._capacity_prediction_task:
                self._capacity_prediction_task.cancel()
                try:
                    await self._capacity_prediction_task
                except asyncio.CancelledError:
                    pass
            
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            logger.info("MetricsCollector stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop MetricsCollector: {e}")
            raise
    
    async def record_metric(
        self,
        name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        labels: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Record a metric"""
        try:
            metric = Metric(
                metric_id=str(uuid.uuid4()),
                name=name,
                metric_type=metric_type,
                value=value,
                labels=labels or {},
                metadata=metadata or {}
            )
            
            # Store metric
            self.metrics[name].append(metric)
            self.historical_data[name].append((metric.timestamp, metric.value))
            self.current_metrics[name] = value
            
            # Update metrics
            self.metrics_metrics["metrics_collected"] += 1
            self.metrics_metrics["last_collection_time"] = datetime.now(timezone.utc).isoformat()
            
            return metric.metric_id
        
        except Exception as e:
            logger.error(f"Failed to record metric {name}: {e}")
            raise
    
    def get_current_metrics(self) -> Dict[str, float]:
        """Get current metric values"""
        return self.current_metrics.copy()
    
    def get_metric_history(
        self,
        metric_name: str,
        duration_minutes: int = 60
    ) -> List[Tuple[datetime, float]]:
        """Get metric history for a specific duration"""
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=duration_minutes)
            
            history = self.historical_data.get(metric_name, deque())
            return [
                (timestamp, value)
                for timestamp, value in history
                if timestamp >= cutoff_time
            ]
        
        except Exception as e:
            logger.error(f"Failed to get metric history for {metric_name}: {e}")
            return []
    
    async def aggregate_metric(
        self,
        metric_name: str,
        aggregation_type: AggregationType,
        duration_minutes: int = 60,
        labels: Optional[Dict[str, str]] = None
    ) -> Optional[MetricAggregation]:
        """Aggregate metric data"""
        try:
            history = self.get_metric_history(metric_name, duration_minutes)
            
            if not history:
                return None
            
            values = [value for _, value in history]
            timestamps = [timestamp for timestamp, _ in history]
            
            # Calculate aggregation
            if aggregation_type == AggregationType.SUM:
                aggregated_value = sum(values)
            elif aggregation_type == AggregationType.AVG:
                aggregated_value = statistics.mean(values)
            elif aggregation_type == AggregationType.MIN:
                aggregated_value = min(values)
            elif aggregation_type == AggregationType.MAX:
                aggregated_value = max(values)
            elif aggregation_type == AggregationType.COUNT:
                aggregated_value = len(values)
            elif aggregation_type == AggregationType.PERCENTILE:
                aggregated_value = statistics.quantiles(values, n=100)[95] if len(values) >= 100 else max(values)
            else:
                return None
            
            aggregation = MetricAggregation(
                aggregation_id=str(uuid.uuid4()),
                metric_name=metric_name,
                aggregation_type=aggregation_type,
                value=aggregated_value,
                start_time=min(timestamps),
                end_time=max(timestamps),
                sample_count=len(values),
                labels=labels or {}
            )
            
            self.aggregations[metric_name].append(aggregation)
            self.metrics_metrics["aggregations_performed"] += 1
            
            return aggregation
        
        except Exception as e:
            logger.error(f"Failed to aggregate metric {metric_name}: {e}")
            return None
    
    async def analyze_trend(
        self,
        metric_name: str,
        duration_minutes: int = 60,
        min_data_points: int = 10
    ) -> Optional[PerformanceTrend]:
        """Analyze performance trend for a metric"""
        try:
            history = self.get_metric_history(metric_name, duration_minutes)
            
            if len(history) < min_data_points:
                return None
            
            values = [value for _, value in history]
            timestamps = [timestamp for timestamp, _ in history]
            
            # Calculate trend
            if len(values) >= 3:
                # Use linear regression to determine trend
                x = list(range(len(values)))
                y = values
                
                # Simple linear regression
                n = len(values)
                sum_x = sum(x)
                sum_y = sum(y)
                sum_xy = sum(x[i] * y[i] for i in range(n))
                sum_x_squared = sum(x[i] ** 2 for i in range(n))
                
                slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x_squared - sum_x ** 2)
                intercept = (sum_y - slope * sum_x) / n
                
                # Determine trend direction
                if slope > 0.01:
                    trend_direction = "increasing"
                elif slope < -0.01:
                    trend_direction = "decreasing"
                else:
                    trend_direction = "stable"
                
                # Calculate trend percentage
                if values[0] != 0:
                    trend_percentage = ((values[-1] - values[0]) / values[0]) * 100
                else:
                    trend_percentage = 0
                
                # Calculate confidence (based on R-squared)
                y_mean = statistics.mean(y)
                ss_total = sum((yi - y_mean) ** 2 for yi in y)
                ss_residual = sum((y[i] - (slope * x[i] + intercept)) ** 2 for i in range(n))
                r_squared = 1 - (ss_residual / ss_total) if ss_total > 0 else 0
                confidence = r_squared
                
                # Generate recommendations
                recommendations = []
                if trend_direction == "increasing" and trend_percentage > 20:
                    recommendations.append("Monitor resource usage closely")
                    recommendations.append("Consider scaling if trend continues")
                elif trend_direction == "decreasing" and trend_percentage < -20:
                    recommendations.append("Investigate potential issues")
                    recommendations.append("Review recent changes")
                elif trend_direction == "stable":
                    recommendations.append("Continue monitoring")
                
                trend = PerformanceTrend(
                    trend_id=str(uuid.uuid4()),
                    metric_name=metric_name,
                    trend_direction=trend_direction,
                    trend_percentage=trend_percentage,
                    confidence=confidence,
                    start_time=min(timestamps),
                    end_time=max(timestamps),
                    data_points=values,
                    recommendations=recommendations
                )
                
                self.trends[metric_name] = trend
                self.metrics_metrics["trends_analyzed"] += 1
                
                return trend
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to analyze trend for {metric_name}: {e}")
            return None
    
    async def predict_capacity(
        self,
        metric_name: str,
        prediction_horizon_hours: int = 24
    ) -> Optional[CapacityPrediction]:
        """Predict capacity requirements"""
        try:
            # Get historical data
            history = self.get_metric_history(metric_name, 168)  # 7 days
            
            if len(history) < 24:  # Need at least 24 data points
                return None
            
            values = [value for _, value in history]
            
            # Simple prediction using moving average and trend
            recent_values = values[-24:]  # Last 24 hours
            moving_avg = statistics.mean(recent_values)
            
            # Calculate growth rate
            if len(values) >= 48:
                older_values = values[-48:-24]
                growth_rate = (moving_avg - statistics.mean(older_values)) / statistics.mean(older_values)
            else:
                growth_rate = 0.01  # Default 1% growth
            
            # Predict future value
            predicted_value = moving_avg * (1 + growth_rate) ** prediction_horizon_hours
            current_value = values[-1]
            
            # Calculate confidence based on variance
            variance = statistics.variance(recent_values) if len(recent_values) > 1 else 0
            confidence = max(0, min(1, 1 - variance / (moving_avg ** 2 + 1)))
            
            # Generate recommendations
            recommendations = []
            if predicted_value > current_value * 1.5:
                recommendations.append("Consider scaling up resources")
                recommendations.append("Review capacity planning")
            elif predicted_value > current_value * 1.2:
                recommendations.append("Monitor capacity closely")
                recommendations.append("Prepare for potential scaling")
            else:
                recommendations.append("Current capacity adequate")
            
            prediction = CapacityPrediction(
                prediction_id=str(uuid.uuid4()),
                metric_name=metric_name,
                current_value=current_value,
                predicted_value=predicted_value,
                prediction_horizon_hours=prediction_horizon_hours,
                confidence=confidence,
                recommended_actions=recommendations
            )
            
            self.predictions[metric_name] = prediction
            self.metrics_metrics["predictions_generated"] += 1
            
            return prediction
        
        except Exception as e:
            logger.error(f"Failed to predict capacity for {metric_name}: {e}")
            return None
    
    def get_all_trends(self) -> Dict[str, PerformanceTrend]:
        """Get all performance trends"""
        return self.trends.copy()
    
    def get_all_predictions(self) -> Dict[str, CapacityPrediction]:
        """Get all capacity predictions"""
        return self.predictions.copy()
    
    def get_aggregations(
        self,
        metric_name: str,
        duration_minutes: int = 60
    ) -> List[MetricAggregation]:
        """Get aggregations for a metric"""
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=duration_minutes)
            
            aggregations = self.aggregations.get(metric_name, [])
            return [
                agg for agg in aggregations
                if agg.end_time >= cutoff_time
            ]
        
        except Exception as e:
            logger.error(f"Failed to get aggregations for {metric_name}: {e}")
            return []
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get metrics collection summary"""
        try:
            return {
                **self.metrics_metrics,
                "total_metrics": len(self.metrics),
                "total_historical_points": sum(len(data) for data in self.historical_data.values()),
                "total_aggregations": sum(len(aggs) for aggs in self.aggregations.values()),
                "total_trends": len(self.trends),
                "total_predictions": len(self.predictions)
            }
        
        except Exception as e:
            logger.error(f"Failed to get metrics summary: {e}")
            return {}
    
    async def _collection_loop(self) -> None:
        """Metrics collection loop"""
        while self.running:
            try:
                await asyncio.sleep(self.collection_interval)
                
                # Collect system metrics
                await self._collect_system_metrics()
                
                # Collect pipeline metrics
                await self._collect_pipeline_metrics()
            
            except Exception as e:
                logger.error(f"Error in metrics collection loop: {e}")
                await asyncio.sleep(10)
    
    async def _aggregation_loop(self) -> None:
        """Aggregation loop"""
        while self.running:
            try:
                await asyncio.sleep(self.aggregation_interval)
                
                # Aggregate key metrics
                for metric_name in self.current_metrics.keys():
                    await self.aggregate_metric(metric_name, AggregationType.AVG)
                    await self.aggregate_metric(metric_name, AggregationType.MAX)
            
            except Exception as e:
                logger.error(f"Error in aggregation loop: {e}")
                await asyncio.sleep(30)
    
    async def _trend_analysis_loop(self) -> None:
        """Trend analysis loop"""
        while self.running:
            try:
                await asyncio.sleep(self.trend_analysis_interval)
                
                # Analyze trends for key metrics
                for metric_name in self.current_metrics.keys():
                    await self.analyze_trend(metric_name)
            
            except Exception as e:
                logger.error(f"Error in trend analysis loop: {e}")
                await asyncio.sleep(60)
    
    async def _capacity_prediction_loop(self) -> None:
        """Capacity prediction loop"""
        while self.running:
            try:
                await asyncio.sleep(self.capacity_prediction_interval)
                
                # Generate predictions for key metrics
                for metric_name in ["cpu_usage", "memory_usage", "queued_tasks"]:
                    if metric_name in self.current_metrics:
                        await self.predict_capacity(metric_name)
            
            except Exception as e:
                logger.error(f"Error in capacity prediction loop: {e}")
                await asyncio.sleep(60)
    
    async def _cleanup_loop(self) -> None:
        """Cleanup loop for old data"""
        while self.running:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=self.retention_hours)
                
                # Clean up old metrics
                for metric_name, metrics in self.metrics.items():
                    self.metrics[metric_name] = [
                        metric for metric in metrics
                        if metric.timestamp >= cutoff_time
                    ]
                
                # Clean up old historical data
                for metric_name, history in self.historical_data.items():
                    while history and history[0][0] < cutoff_time:
                        history.popleft()
                
                # Clean up old aggregations
                for metric_name, aggregations in self.aggregations.items():
                    self.aggregations[metric_name] = [
                        agg for agg in aggregations
                        if agg.end_time >= cutoff_time
                    ]
                
                logger.info("Metrics cleanup completed")
            
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
    async def _collect_system_metrics(self) -> None:
        """Collect system metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            await self.record_metric("cpu_usage", cpu_percent, MetricType.GAUGE)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            await self.record_metric("memory_usage", memory_percent, MetricType.GAUGE)
            await self.record_metric("memory_used_mb", memory.used / 1024 / 1024, MetricType.GAUGE)
            await self.record_metric("memory_available_mb", memory.available / 1024 / 1024, MetricType.GAUGE)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            await self.record_metric("disk_usage", disk_percent, MetricType.GAUGE)
            await self.record_metric("disk_used_gb", disk.used / 1024 / 1024 / 1024, MetricType.GAUGE)
            await self.record_metric("disk_free_gb", disk.free / 1024 / 1024 / 1024, MetricType.GAUGE)
            
            # Network I/O
            network = psutil.net_io_counters()
            await self.record_metric("network_bytes_sent", network.bytes_sent, MetricType.COUNTER)
            await self.record_metric("network_bytes_recv", network.bytes_recv, MetricType.COUNTER)
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    async def _collect_pipeline_metrics(self) -> None:
        """Collect pipeline-specific metrics"""
        try:
            # These would be collected from the pipeline controller
            # For now, we'll use placeholder values
            
            # Active tasks
            await self.record_metric("active_tasks", 0, MetricType.GAUGE)
            
            # Queued tasks
            await self.record_metric("queued_tasks", 0, MetricType.GAUGE)
            
            # Message rate
            await self.record_metric("message_rate", 0, MetricType.GAUGE)
            
            # Error rate
            await self.record_metric("error_rate", 0, MetricType.GAUGE)
            
            # Average response time
            await self.record_metric("avg_response_time", 0, MetricType.GAUGE)
            
        except Exception as e:
            logger.error(f"Failed to collect pipeline metrics: {e}")
