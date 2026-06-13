"""
CPU Manager for SRO App V2
CPU usage optimization

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import psutil
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timezone
import asyncio
import threading

logger = logging.getLogger(__name__)


@dataclass
class CPUSnapshot:
    """CPU usage snapshot"""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    cpu_count: int = 0
    cpu_usage_percentage: float = 0
    per_cpu_usage: List[float] = field(default_factory=list)
    load_average_1m: float = 0
    load_average_5m: float = 0
    load_average_15m: float = 0


@dataclass
class CPUAlert:
    """CPU usage alert"""
    alert_type: str
    message: str
    threshold: float
    current: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class CPUManager:
    """CPU usage optimization"""
    
    def __init__(self, warning_threshold: float = 80, critical_threshold: float = 90):
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.snapshots: List[CPUSnapshot] = []
        self.alerts: List[CPUAlert] = []
        self.max_snapshots = 1000
        self.monitoring_enabled = True
        self.monitor_interval = 5
        self.monitor_task: Optional[asyncio.Task] = None
        self.callbacks: List[callable] = []
        self.lock = threading.Lock()
        logger.info("CPUManager initialized")
    
    async def start(self) -> None:
        """Start CPU monitoring"""
        if self.monitoring_enabled:
            self.monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("CPU monitoring started")
    
    async def stop(self) -> None:
        """Stop CPU monitoring"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
            logger.info("CPU monitoring stopped")
    
    def get_current_usage(self) -> CPUSnapshot:
        """Get current CPU usage"""
        try:
            cpu_count = psutil.cpu_count()
            cpu_usage = psutil.cpu_percent(interval=0.1)
            per_cpu = psutil.cpu_percent(interval=0.1, percpu=True)
            
            # Load averages (Unix only)
            try:
                load1, load5, load15 = psutil.getloadavg()
            except (AttributeError, OSError):
                load1, load5, load15 = 0, 0, 0
            
            snapshot = CPUSnapshot(
                cpu_count=cpu_count,
                cpu_usage_percentage=cpu_usage,
                per_cpu_usage=per_cpu,
                load_average_1m=load1,
                load_average_5m=load5,
                load_average_15m=load15
            )
            
            # Store snapshot
            with self.lock:
                self.snapshots.append(snapshot)
                if len(self.snapshots) > self.max_snapshots:
                    self.snapshots.pop(0)
            
            return snapshot
        
        except Exception as e:
            logger.error(f"Error getting CPU usage: {e}")
            return CPUSnapshot()
    
    def get_cpu_history(self, limit: int = 100) -> List[CPUSnapshot]:
        """Get CPU usage history"""
        with self.lock:
            return self.snapshots[-limit:]
    
    def get_cpu_trend(self) -> Dict[str, Any]:
        """Analyze CPU usage trend"""
        if len(self.snapshots) < 2:
            return {"trend": "insufficient_data"}
        
        recent = self.snapshots[-10:]
        avg_usage = sum(s.cpu_usage_percentage for s in recent) / len(recent)
        first = recent[0].cpu_usage_percentage
        last = recent[-1].cpu_usage_percentage
        change = last - first
        
        if change > 5:
            trend = "increasing"
        elif change < -5:
            trend = "decreasing"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "average_usage": avg_usage,
            "change_percentage": change,
            "current": last
        }
    
    def check_thresholds(self) -> List[CPUAlert]:
        """Check if CPU thresholds are exceeded"""
        alerts = []
        snapshot = self.get_current_usage()
        
        if snapshot.cpu_usage_percentage >= self.critical_threshold:
            alert = CPUAlert(
                alert_type="critical",
                message=f"Critical CPU usage: {snapshot.cpu_usage_percentage:.1f}%",
                threshold=self.critical_threshold,
                current=snapshot.cpu_usage_percentage
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        elif snapshot.cpu_usage_percentage >= self.warning_threshold:
            alert = CPUAlert(
                alert_type="warning",
                message=f"High CPU usage: {snapshot.cpu_usage_percentage:.1f}%",
                threshold=self.warning_threshold,
                current=snapshot.cpu_usage_percentage
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        return alerts
    
    def get_alerts(self, alert_type: Optional[str] = None) -> List[CPUAlert]:
        """Get CPU alerts"""
        if alert_type:
            return [a for a in self.alerts if a.alert_type == alert_type]
        return self.alerts
    
    def clear_alerts(self) -> None:
        """Clear all alerts"""
        self.alerts.clear()
    
    def register_callback(self, callback: callable) -> None:
        """Register callback for CPU alerts"""
        self.callbacks.append(callback)
    
    async def _monitor_loop(self) -> None:
        """Background monitoring loop"""
        while True:
            try:
                await asyncio.sleep(self.monitor_interval)
                
                self.get_current_usage()
                alerts = self.check_thresholds()
                
                # Notify callbacks on alerts
                for alert in alerts:
                    await self._notify_callbacks(alert)
            
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
    
    async def _notify_callbacks(self, alert: CPUAlert) -> None:
        """Notify callbacks of alerts"""
        for callback in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(alert)
                else:
                    callback(alert)
            except Exception as e:
                logger.error(f"Error in callback: {e}")
    
    def get_cpu_report(self) -> Dict[str, Any]:
        """Get comprehensive CPU report"""
        snapshot = self.get_current_usage()
        trend = self.get_cpu_trend()
        alerts = self.get_alerts()
        
        return {
            "cpu_info": {
                "cpu_count": snapshot.cpu_count,
                "cpu_usage_percentage": snapshot.cpu_usage_percentage,
                "per_cpu_usage": snapshot.per_cpu_usage
            },
            "load_average": {
                "1m": snapshot.load_average_1m,
                "5m": snapshot.load_average_5m,
                "15m": snapshot.load_average_15m
            },
            "trend": trend,
            "alerts": [
                {
                    "type": a.alert_type,
                    "message": a.message,
                    "threshold": a.threshold,
                    "current": a.current,
                    "timestamp": a.timestamp.isoformat()
                }
                for a in alerts[-10:]
            ]
        }
    
    def optimize_cpu_usage(self) -> Dict[str, Any]:
        """CPU usage optimization recommendations"""
        recommendations = []
        snapshot = self.get_current_usage()
        
        if snapshot.cpu_usage_percentage > 80:
            recommendations.append("Consider reducing concurrent tasks")
            recommendations.append("Implement task queuing and throttling")
        
        if snapshot.load_average_1m > snapshot.cpu_count:
            recommendations.append("System load exceeds CPU capacity")
            recommendations.append("Consider horizontal scaling")
        
        if len(snapshot.per_cpu_usage) > 0:
            max_core = max(snapshot.per_cpu_usage)
            min_core = min(snapshot.per_cpu_usage)
            if max_core - min_core > 30:
                recommendations.append("Unbalanced CPU usage detected")
                recommendations.append("Consider load balancing across cores")
        
        return {
            "recommendations": recommendations,
            "current_usage": snapshot.cpu_usage_percentage,
            "load_average": snapshot.load_average_1m
        }
