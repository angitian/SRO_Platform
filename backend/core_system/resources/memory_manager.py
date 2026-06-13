"""
Memory Manager for SRO App V2
Memory usage monitoring and optimization

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import gc
import psutil
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timezone
import asyncio
import threading

logger = logging.getLogger(__name__)


@dataclass
class MemorySnapshot:
    """Memory usage snapshot"""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    total_memory_gb: float = 0
    available_memory_gb: float = 0
    used_memory_gb: float = 0
    used_percentage: float = 0
    process_memory_mb: float = 0
    process_percentage: float = 0


@dataclass
class MemoryAlert:
    """Memory usage alert"""
    alert_type: str
    message: str
    threshold: float
    current: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class MemoryManager:
    """Memory usage monitoring and optimization"""
    
    def __init__(self, warning_threshold: float = 80, critical_threshold: float = 90):
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.snapshots: List[MemorySnapshot] = []
        self.alerts: List[MemoryAlert] = []
        self.max_snapshots = 1000
        self.monitoring_enabled = True
        self.monitor_interval = 10
        self.monitor_task: Optional[asyncio.Task] = None
        self.callbacks: List[callable] = []
        self.lock = threading.Lock()
        logger.info("MemoryManager initialized")
    
    async def start(self) -> None:
        """Start memory monitoring"""
        if self.monitoring_enabled:
            self.monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("Memory monitoring started")
    
    async def stop(self) -> None:
        """Stop memory monitoring"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
            logger.info("Memory monitoring stopped")
    
    def get_current_usage(self) -> MemorySnapshot:
        """Get current memory usage"""
        try:
            # System memory
            mem = psutil.virtual_memory()
            total_gb = mem.total / (1024**3)
            available_gb = mem.available / (1024**3)
            used_gb = mem.used / (1024**3)
            used_percentage = mem.percent
            
            # Process memory
            process = psutil.Process()
            process_mb = process.memory_info().rss / (1024**2)
            process_percentage = (process_mb * 1024 / total_gb) / 10
            
            snapshot = MemorySnapshot(
                total_memory_gb=total_gb,
                available_memory_gb=available_gb,
                used_memory_gb=used_gb,
                used_percentage=used_percentage,
                process_memory_mb=process_mb,
                process_percentage=process_percentage
            )
            
            # Store snapshot
            with self.lock:
                self.snapshots.append(snapshot)
                if len(self.snapshots) > self.max_snapshots:
                    self.snapshots.pop(0)
            
            return snapshot
        
        except Exception as e:
            logger.error(f"Error getting memory usage: {e}")
            return MemorySnapshot()
    
    def get_memory_history(self, limit: int = 100) -> List[MemorySnapshot]:
        """Get memory usage history"""
        with self.lock:
            return self.snapshots[-limit:]
    
    def get_memory_trend(self) -> Dict[str, Any]:
        """Analyze memory usage trend"""
        if len(self.snapshots) < 2:
            return {"trend": "insufficient_data"}
        
        recent = self.snapshots[-10:]
        avg_usage = sum(s.used_percentage for s in recent) / len(recent)
        first = recent[0].used_percentage
        last = recent[-1].used_percentage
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
    
    async def force_garbage_collection(self) -> Dict[str, int]:
        """Force garbage collection"""
        try:
            collected = gc.collect()
            logger.info(f"Garbage collection freed {collected} objects")
            return {"collected_objects": collected}
        except Exception as e:
            logger.error(f"Error in garbage collection: {e}")
            return {"collected_objects": 0}
    
    def check_thresholds(self) -> List[MemoryAlert]:
        """Check if memory thresholds are exceeded"""
        alerts = []
        snapshot = self.get_current_usage()
        
        if snapshot.used_percentage >= self.critical_threshold:
            alert = MemoryAlert(
                alert_type="critical",
                message=f"Critical memory usage: {snapshot.used_percentage:.1f}%",
                threshold=self.critical_threshold,
                current=snapshot.used_percentage
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        elif snapshot.used_percentage >= self.warning_threshold:
            alert = MemoryAlert(
                alert_type="warning",
                message=f"High memory usage: {snapshot.used_percentage:.1f}%",
                threshold=self.warning_threshold,
                current=snapshot.used_percentage
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        return alerts
    
    def get_alerts(self, alert_type: Optional[str] = None) -> List[MemoryAlert]:
        """Get memory alerts"""
        if alert_type:
            return [a for a in self.alerts if a.alert_type == alert_type]
        return self.alerts
    
    def clear_alerts(self) -> None:
        """Clear all alerts"""
        self.alerts.clear()
    
    def register_callback(self, callback: callable) -> None:
        """Register callback for memory alerts"""
        self.callbacks.append(callback)
    
    async def _monitor_loop(self) -> None:
        """Background monitoring loop"""
        while True:
            try:
                await asyncio.sleep(self.monitor_interval)
                
                snapshot = self.get_current_usage()
                alerts = self.check_thresholds()
                
                # Notify callbacks on alerts
                for alert in alerts:
                    await self._notify_callbacks(alert)
                
                # Auto garbage collection if critical
                if snapshot.used_percentage >= self.critical_threshold:
                    await self.force_garbage_collection()
            
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
    
    async def _notify_callbacks(self, alert: MemoryAlert) -> None:
        """Notify callbacks of alerts"""
        for callback in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(alert)
                else:
                    callback(alert)
            except Exception as e:
                logger.error(f"Error in callback: {e}")
    
    def get_memory_report(self) -> Dict[str, Any]:
        """Get comprehensive memory report"""
        snapshot = self.get_current_usage()
        trend = self.get_memory_trend()
        alerts = self.get_alerts()
        
        return {
            "current_usage": {
                "total_gb": snapshot.total_memory_gb,
                "available_gb": snapshot.available_memory_gb,
                "used_gb": snapshot.used_memory_gb,
                "used_percentage": snapshot.used_percentage
            },
            "process_usage": {
                "memory_mb": snapshot.process_memory_mb,
                "percentage": snapshot.process_percentage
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
