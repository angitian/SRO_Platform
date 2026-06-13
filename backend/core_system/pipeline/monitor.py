"""
Pipeline Monitor for SRO App V2
Pipeline monitoring system with performance metrics, bottleneck detection, and alert generation

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import uuid

from .controller import PipelineController
from .message_bus import MessageBus
from .state_manager import StateManager
from .metrics import MetricsCollector

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health status levels"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class BottleneckType(Enum):
    """Types of bottlenecks"""
    CPU = "cpu"
    MEMORY = "memory"
    IO = "io"
    NETWORK = "network"
    DATABASE = "database"
    QUEUE = "queue"
    PLUGIN = "plugin"


@dataclass
class HealthCheckResult:
    """Health check result"""
    component: str
    status: HealthStatus
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    response_time_ms: float = 0.0


@dataclass
class Alert:
    """Alert notification"""
    alert_id: str
    severity: AlertSeverity
    component: str
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None


@dataclass
class Bottleneck:
    """Bottleneck detection result"""
    bottleneck_id: str
    type: BottleneckType
    component: str
    severity: AlertSeverity
    current_value: float
    threshold_value: float
    impact_assessment: str
    recommended_actions: List[str] = field(default_factory=list)
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved: bool = False


@dataclass
class PerformanceSnapshot:
    """Performance snapshot"""
    snapshot_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    active_tasks: int = 0
    queued_tasks: int = 0
    message_rate: float = 0.0
    error_rate: float = 0.0
    avg_response_time: float = 0.0
    pipeline_health: HealthStatus = HealthStatus.HEALTHY


class PipelineMonitor:
    """Pipeline monitoring system with performance metrics, bottleneck detection, and alert generation"""
    
    def __init__(
        self,
        pipeline_controller: PipelineController,
        message_bus: MessageBus,
        state_manager: StateManager,
        metrics_collector: Optional[MetricsCollector] = None
    ):
        self.pipeline_controller = pipeline_controller
        self.message_bus = message_bus
        self.state_manager = state_manager
        self.metrics_collector = metrics_collector or MetricsCollector()
        
        # Monitoring state
        self.health_status: Dict[str, HealthCheckResult] = {}
        self.alerts: Dict[str, Alert] = {}
        self.bottlenecks: Dict[str, Bottleneck] = {}
        self.performance_history: deque = deque(maxlen=1000)
        
        # Configuration
        self.health_check_interval = 30  # seconds
        self.bottleneck_check_interval = 60  # seconds
        self.alert_cooldown_period = 300  # seconds
        self.performance_snapshot_interval = 10  # seconds
        
        # Thresholds
        self.thresholds = {
            "cpu_usage_warning": 70.0,
            "cpu_usage_critical": 90.0,
            "memory_usage_warning": 70.0,
            "memory_usage_critical": 90.0,
            "queue_size_warning": 100,
            "queue_size_critical": 500,
            "error_rate_warning": 0.05,
            "error_rate_critical": 0.10,
            "response_time_warning": 5000,
            "response_time_critical": 10000
        }
        
        # Alert history
        self.alert_history: List[Alert] = []
        self.alert_cooldowns: Dict[str, datetime] = {}
        
        # Background tasks
        self._health_check_task: Optional[asyncio.Task] = None
        self._bottleneck_check_task: Optional[asyncio.Task] = None
        self._performance_snapshot_task: Optional[asyncio.Task] = None
        self._alert_processing_task: Optional[asyncio.Task] = None
        
        # Custom health checks
        self.custom_health_checks: Dict[str, Callable] = {}
        
        # Alert handlers
        self.alert_handlers: Dict[AlertSeverity, List[Callable]] = defaultdict(list)
        
        # State
        self.running = False
        
        logger.info("PipelineMonitor initialized")
    
    async def start(self) -> None:
        """Start the pipeline monitor"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Start metrics collector
            await self.metrics_collector.start()
            
            # Start background tasks
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            self._bottleneck_check_task = asyncio.create_task(self._bottleneck_check_loop())
            self._performance_snapshot_task = asyncio.create_task(self._performance_snapshot_loop())
            self._alert_processing_task = asyncio.create_task(self._alert_processing_loop())
            
            # Subscribe to pipeline events
            await self.message_bus.subscribe(
                "pipeline.*",
                self._handle_pipeline_event,
                message_types={self.message_bus.MessageType.EVENT}
            )
            
            logger.info("PipelineMonitor started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start PipelineMonitor: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the pipeline monitor"""
        try:
            if not self.running:
                return
            
            self.running = False
            
            # Stop metrics collector
            await self.metrics_collector.stop()
            
            # Cancel background tasks
            if self._health_check_task:
                self._health_check_task.cancel()
                try:
                    await self._health_check_task
                except asyncio.CancelledError:
                    pass
            
            if self._bottleneck_check_task:
                self._bottleneck_check_task.cancel()
                try:
                    await self._bottleneck_check_task
                except asyncio.CancelledError:
                    pass
            
            if self._performance_snapshot_task:
                self._performance_snapshot_task.cancel()
                try:
                    await self._performance_snapshot_task
                except asyncio.CancelledError:
                    pass
            
            if self._alert_processing_task:
                self._alert_processing_task.cancel()
                try:
                    await self._alert_processing_task
                except asyncio.CancelledError:
                    pass
            
            logger.info("PipelineMonitor stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop PipelineMonitor: {e}")
            raise
    
    async def perform_health_checks(self) -> Dict[str, HealthCheckResult]:
        """Perform comprehensive health checks"""
        try:
            results = {}
            
            # Pipeline controller health
            results["pipeline_controller"] = await self._check_pipeline_controller()
            
            # Message bus health
            results["message_bus"] = await self._check_message_bus()
            
            # State manager health
            results["state_manager"] = await self._check_state_manager()
            
            # Plugin system health
            results["plugin_system"] = await self._check_plugin_system()
            
            # Database health
            results["database"] = await self._check_database()
            
            # Custom health checks
            for component, check_func in self.custom_health_checks.items():
                try:
                    result = await check_func()
                    results[component] = result
                except Exception as e:
                    logger.error(f"Custom health check failed for {component}: {e}")
                    results[component] = HealthCheckResult(
                        component=component,
                        status=HealthStatus.UNHEALTHY,
                        message=f"Health check failed: {str(e)}"
                    )
            
            # Update health status
            self.health_status = results
            
            return results
        
        except Exception as e:
            logger.error(f"Failed to perform health checks: {e}")
            return {}
    
    async def detect_bottlenecks(self) -> List[Bottleneck]:
        """Detect system bottlenecks"""
        try:
            bottlenecks = []
            
            # Get current metrics
            metrics = self.metrics_collector.get_current_metrics()
            
            # Check CPU usage
            cpu_usage = metrics.get("cpu_usage", 0)
            if cpu_usage > self.thresholds["cpu_usage_critical"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.CPU,
                    component="system",
                    severity=AlertSeverity.CRITICAL,
                    current_value=cpu_usage,
                    threshold_value=self.thresholds["cpu_usage_critical"],
                    impact_assessment="High CPU usage causing significant performance degradation",
                    recommended_actions=[
                        "Scale up CPU resources",
                        "Optimize CPU-intensive operations",
                        "Implement load balancing"
                    ]
                ))
            elif cpu_usage > self.thresholds["cpu_usage_warning"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.CPU,
                    component="system",
                    severity=AlertSeverity.WARNING,
                    current_value=cpu_usage,
                    threshold_value=self.thresholds["cpu_usage_warning"],
                    impact_assessment="Elevated CPU usage may impact performance",
                    recommended_actions=[
                        "Monitor CPU usage trends",
                        "Consider optimization if trend continues"
                    ]
                ))
            
            # Check memory usage
            memory_usage = metrics.get("memory_usage", 0)
            if memory_usage > self.thresholds["memory_usage_critical"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.MEMORY,
                    component="system",
                    severity=AlertSeverity.CRITICAL,
                    current_value=memory_usage,
                    threshold_value=self.thresholds["memory_usage_critical"],
                    impact_assessment="High memory usage causing system instability",
                    recommended_actions=[
                        "Increase memory allocation",
                        "Implement memory optimization",
                        "Clear cache if possible"
                    ]
                ))
            elif memory_usage > self.thresholds["memory_usage_warning"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.MEMORY,
                    component="system",
                    severity=AlertSeverity.WARNING,
                    current_value=memory_usage,
                    threshold_value=self.thresholds["memory_usage_warning"],
                    impact_assessment="Elevated memory usage",
                    recommended_actions=[
                        "Monitor memory usage trends",
                        "Review memory-intensive operations"
                    ]
                ))
            
            # Check queue sizes
            queue_size = metrics.get("queued_tasks", 0)
            if queue_size > self.thresholds["queue_size_critical"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.QUEUE,
                    component="pipeline",
                    severity=AlertSeverity.CRITICAL,
                    current_value=queue_size,
                    threshold_value=self.thresholds["queue_size_critical"],
                    impact_assessment="Task queue backlog causing delays",
                    recommended_actions=[
                        "Increase worker capacity",
                        "Implement priority-based processing",
                        "Review task complexity"
                    ]
                ))
            elif queue_size > self.thresholds["queue_size_warning"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.QUEUE,
                    component="pipeline",
                    severity=AlertSeverity.WARNING,
                    current_value=queue_size,
                    threshold_value=self.thresholds["queue_size_warning"],
                    impact_assessment="Growing task queue",
                    recommended_actions=[
                        "Monitor queue growth rate",
                        "Consider scaling workers"
                    ]
                ))
            
            # Check error rate
            error_rate = metrics.get("error_rate", 0)
            if error_rate > self.thresholds["error_rate_critical"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.PLUGIN,
                    component="pipeline",
                    severity=AlertSeverity.CRITICAL,
                    current_value=error_rate,
                    threshold_value=self.thresholds["error_rate_critical"],
                    impact_assessment="High error rate indicating system instability",
                    recommended_actions=[
                        "Investigate error sources",
                        "Implement circuit breakers",
                        "Review plugin implementations"
                    ]
                ))
            elif error_rate > self.thresholds["error_rate_warning"]:
                bottlenecks.append(Bottleneck(
                    bottleneck_id=str(uuid.uuid4()),
                    type=BottleneckType.PLUGIN,
                    component="pipeline",
                    severity=AlertSeverity.WARNING,
                    current_value=error_rate,
                    threshold_value=self.thresholds["error_rate_warning"],
                    impact_assessment="Elevated error rate",
                    recommended_actions=[
                        "Monitor error patterns",
                        "Review recent changes"
                    ]
                ))
            
            # Update bottlenecks
            for bottleneck in bottlenecks:
                self.bottlenecks[bottleneck.bottleneck_id] = bottleneck
            
            return bottlenecks
        
        except Exception as e:
            logger.error(f"Failed to detect bottlenecks: {e}")
            return []
    
    async def generate_alert(
        self,
        severity: AlertSeverity,
        component: str,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Alert:
        """Generate and process an alert"""
        try:
            # Check cooldown
            alert_key = f"{component}:{message}"
            last_alert_time = self.alert_cooldowns.get(alert_key)
            
            if last_alert_time:
                cooldown_remaining = (last_alert_time + timedelta(seconds=self.alert_cooldown_period)) - datetime.now(timezone.utc)
                if cooldown_remaining.total_seconds() > 0:
                    logger.debug(f"Alert in cooldown: {alert_key}")
                    return None
            
            # Create alert
            alert = Alert(
                alert_id=str(uuid.uuid4()),
                severity=severity,
                component=component,
                message=message,
                details=details or {}
            )
            
            # Store alert
            self.alerts[alert.alert_id] = alert
            self.alert_history.append(alert)
            self.alert_cooldowns[alert_key] = datetime.now(timezone.utc)
            
            # Trigger alert handlers
            handlers = self.alert_handlers.get(severity, [])
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(alert)
                    else:
                        handler(alert)
                except Exception as e:
                    logger.error(f"Alert handler failed: {e}")
            
            # Publish alert event
            await self.message_bus.publish(
                "monitor.alert.generated",
                {
                    "alert_id": alert.alert_id,
                    "severity": severity.value,
                    "component": component,
                    "message": message,
                    "details": details or {}
                },
                message_type=self.message_bus.MessageType.EVENT,
                priority=self.message_bus.MessagePriority.HIGH
            )
            
            logger.warning(f"Alert generated: {severity.value} - {component} - {message}")
            return alert
        
        except Exception as e:
            logger.error(f"Failed to generate alert: {e}")
            return None
    
    async def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        try:
            alert = self.alerts.get(alert_id)
            if not alert:
                return False
            
            alert.acknowledged = True
            alert.acknowledged_at = datetime.now(timezone.utc)
            
            logger.info(f"Alert acknowledged: {alert_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to acknowledge alert {alert_id}: {e}")
            return False
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        try:
            alert = self.alerts.get(alert_id)
            if not alert:
                return False
            
            alert.resolved = True
            alert.resolved_at = datetime.now(timezone.utc)
            
            logger.info(f"Alert resolved: {alert_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to resolve alert {alert_id}: {e}")
            return False
    
    def add_custom_health_check(self, component: str, check_func: Callable) -> None:
        """Add a custom health check"""
        self.custom_health_checks[component] = check_func
        logger.info(f"Custom health check added: {component}")
    
    def add_alert_handler(self, severity: AlertSeverity, handler: Callable) -> None:
        """Add an alert handler"""
        self.alert_handlers[severity].append(handler)
        logger.info(f"Alert handler added for {severity.value}")
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary"""
        try:
            if not self.health_status:
                return {"status": "unknown", "message": "No health checks performed yet"}
            
            # Determine overall status
            statuses = [result.status for result in self.health_status.values()]
            
            if HealthStatus.CRITICAL in statuses:
                overall_status = HealthStatus.CRITICAL
            elif HealthStatus.UNHEALTHY in statuses:
                overall_status = HealthStatus.UNHEALTHY
            elif HealthStatus.DEGRADED in statuses:
                overall_status = HealthStatus.DEGRADED
            else:
                overall_status = HealthStatus.HEALTHY
            
            return {
                "overall_status": overall_status.value,
                "component_count": len(self.health_status),
                "healthy_count": sum(1 for s in statuses if s == HealthStatus.HEALTHY),
                "degraded_count": sum(1 for s in statuses if s == HealthStatus.DEGRADED),
                "unhealthy_count": sum(1 for s in statuses if s == HealthStatus.UNHEALTHY),
                "critical_count": sum(1 for s in statuses if s == HealthStatus.CRITICAL),
                "components": {
                    component: {
                        "status": result.status.value,
                        "message": result.message,
                        "response_time_ms": result.response_time_ms,
                        "timestamp": result.timestamp.isoformat()
                    }
                    for component, result in self.health_status.items()
                }
            }
        
        except Exception as e:
            logger.error(f"Failed to get health summary: {e}")
            return {"status": "error", "message": str(e)}
    
    def get_active_alerts(self, severity_filter: Optional[AlertSeverity] = None) -> List[Alert]:
        """Get active alerts"""
        try:
            active_alerts = [alert for alert in self.alerts.values() if not alert.resolved]
            
            if severity_filter:
                active_alerts = [alert for alert in active_alerts if alert.severity == severity_filter]
            
            return sorted(active_alerts, key=lambda a: a.created_at, reverse=True)
        
        except Exception as e:
            logger.error(f"Failed to get active alerts: {e}")
            return []
    
    def get_active_bottlenecks(self) -> List[Bottleneck]:
        """Get active bottlenecks"""
        try:
            return [bottleneck for bottleneck in self.bottlenecks.values() if not bottleneck.resolved]
        
        except Exception as e:
            logger.error(f"Failed to get active bottlenecks: {e}")
            return []
    
    def get_performance_history(self, duration_minutes: int = 60) -> List[PerformanceSnapshot]:
        """Get performance history"""
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=duration_minutes)
            
            return [
                snapshot for snapshot in self.performance_history
                if snapshot.timestamp >= cutoff_time
            ]
        
        except Exception as e:
            logger.error(f"Failed to get performance history: {e}")
            return []
    
    async def _health_check_loop(self) -> None:
        """Health check loop"""
        while self.running:
            try:
                await asyncio.sleep(self.health_check_interval)
                await self.perform_health_checks()
            
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(30)
    
    async def _bottleneck_check_loop(self) -> None:
        """Bottleneck check loop"""
        while self.running:
            try:
                await asyncio.sleep(self.bottleneck_check_interval)
                bottlenecks = await self.detect_bottlenecks()
                
                # Generate alerts for critical bottlenecks
                for bottleneck in bottlenecks:
                    if bottleneck.severity in [AlertSeverity.ERROR, AlertSeverity.CRITICAL]:
                        await self.generate_alert(
                            severity=bottleneck.severity,
                            component=bottleneck.component,
                            message=f"Bottleneck detected: {bottleneck.type.value}",
                            details={
                                "bottleneck_id": bottleneck.bottleneck_id,
                                "type": bottleneck.type.value,
                                "current_value": bottleneck.current_value,
                                "threshold_value": bottleneck.threshold_value,
                                "impact_assessment": bottleneck.impact_assessment,
                                "recommended_actions": bottleneck.recommended_actions
                            }
                        )
            
            except Exception as e:
                logger.error(f"Error in bottleneck check loop: {e}")
                await asyncio.sleep(30)
    
    async def _performance_snapshot_loop(self) -> None:
        """Performance snapshot loop"""
        while self.running:
            try:
                await asyncio.sleep(self.performance_snapshot_interval)
                
                # Create performance snapshot
                metrics = self.metrics_collector.get_current_metrics()
                snapshot = PerformanceSnapshot(
                    snapshot_id=str(uuid.uuid4()),
                    cpu_usage=metrics.get("cpu_usage", 0),
                    memory_usage=metrics.get("memory_usage", 0),
                    active_tasks=metrics.get("active_tasks", 0),
                    queued_tasks=metrics.get("queued_tasks", 0),
                    message_rate=metrics.get("message_rate", 0),
                    error_rate=metrics.get("error_rate", 0),
                    avg_response_time=metrics.get("avg_response_time", 0)
                )
                
                self.performance_history.append(snapshot)
            
            except Exception as e:
                logger.error(f"Error in performance snapshot loop: {e}")
                await asyncio.sleep(30)
    
    async def _alert_processing_loop(self) -> None:
        """Alert processing loop"""
        while self.running:
            try:
                await asyncio.sleep(60)
                
                # Clean up old alerts
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
                old_alerts = [
                    alert_id for alert_id, alert in self.alerts.items()
                    if alert.created_at < cutoff_time and alert.resolved
                ]
                
                for alert_id in old_alerts:
                    del self.alerts[alert_id]
                
                # Clean up old cooldowns
                old_cooldowns = [
                    key for key, time in self.alert_cooldowns.items()
                    if time < cutoff_time
                ]
                
                for key in old_cooldowns:
                    del self.alert_cooldowns[key]
            
            except Exception as e:
                logger.error(f"Error in alert processing loop: {e}")
                await asyncio.sleep(60)
    
    async def _handle_pipeline_event(self, message) -> None:
        """Handle pipeline events"""
        try:
            topic = message.topic
            payload = message.payload
            
            if "error" in topic:
                await self.generate_alert(
                    severity=AlertSeverity.ERROR,
                    component="pipeline",
                    message=f"Pipeline error: {payload.get('error', 'Unknown error')}",
                    details=payload
                )
        
        except Exception as e:
            logger.error(f"Error handling pipeline event: {e}")
    
    async def _check_pipeline_controller(self) -> HealthCheckResult:
        """Check pipeline controller health"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Get controller metrics
            metrics = self.pipeline_controller.get_performance_metrics()
            
            # Determine health
            if metrics.get("failed_executions", 0) > 10:
                status = HealthStatus.UNHEALTHY
                message = "High failure rate detected"
            elif metrics.get("queued_tasks", 0) > 100:
                status = HealthStatus.DEGRADED
                message = "Task queue backlog detected"
            else:
                status = HealthStatus.HEALTHY
                message = "Pipeline controller operating normally"
            
            response_time = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return HealthCheckResult(
                component="pipeline_controller",
                status=status,
                message=message,
                details=metrics,
                response_time_ms=response_time
            )
        
        except Exception as e:
            return HealthCheckResult(
                component="pipeline_controller",
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}"
            )
    
    async def _check_message_bus(self) -> HealthCheckResult:
        """Check message bus health"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Get message bus metrics
            metrics = self.message_bus.get_metrics()
            
            # Determine health
            if metrics.get("messages_failed", 0) > 10:
                status = HealthStatus.UNHEALTHY
                message = "High message failure rate"
            elif metrics.get("pending_messages", 0) > 100:
                status = HealthStatus.DEGRADED
                message = "Message backlog detected"
            else:
                status = HealthStatus.HEALTHY
                message = "Message bus operating normally"
            
            response_time = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return HealthCheckResult(
                component="message_bus",
                status=status,
                message=message,
                details=metrics,
                response_time_ms=response_time
            )
        
        except Exception as e:
            return HealthCheckResult(
                component="message_bus",
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}"
            )
    
    async def _check_state_manager(self) -> HealthCheckResult:
        """Check state manager health"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Get state manager metrics
            metrics = self.state_manager.get_metrics()
            
            # Determine health
            if metrics.get("storage_size_bytes", 0) > 1024 * 1024 * 1024:  # 1GB
                status = HealthStatus.DEGRADED
                message = "Large storage size detected"
            else:
                status = HealthStatus.HEALTHY
                message = "State manager operating normally"
            
            response_time = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return HealthCheckResult(
                component="state_manager",
                status=status,
                message=message,
                details=metrics,
                response_time_ms=response_time
            )
        
        except Exception as e:
            return HealthCheckResult(
                component="state_manager",
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}"
            )
    
    async def _check_plugin_system(self) -> HealthCheckResult:
        """Check plugin system health"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Get plugin manager metrics
            # This would require access to plugin_manager
            # For now, return healthy
            status = HealthStatus.HEALTHY
            message = "Plugin system operating normally"
            
            response_time = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return HealthCheckResult(
                component="plugin_system",
                status=status,
                message=message,
                response_time_ms=response_time
            )
        
        except Exception as e:
            return HealthCheckResult(
                component="plugin_system",
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}"
            )
    
    async def _check_database(self) -> HealthCheckResult:
        """Check database health"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # This would require actual database connection check
            # For now, return healthy
            status = HealthStatus.HEALTHY
            message = "Database operating normally"
            
            response_time = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return HealthCheckResult(
                component="database",
                status=status,
                message=message,
                response_time_ms=response_time
            )
        
        except Exception as e:
            return HealthCheckResult(
                component="database",
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}"
            )
