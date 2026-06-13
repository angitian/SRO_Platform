"""
I/O Manager for SRO App V2
I/O optimization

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
class IOSnapshot:
    """I/O usage snapshot"""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    disk_read_bytes: int = 0
    disk_write_bytes: int = 0
    disk_read_count: int = 0
    disk_write_count: int = 0
    disk_read_time_ms: int = 0
    disk_write_time_ms: int = 0
    network_sent_bytes: int = 0
    network_recv_bytes: int = 0
    network_sent_count: int = 0
    network_recv_count: int = 0


@dataclass
class IOAlert:
    """I/O usage alert"""
    alert_type: str
    message: str
    threshold: float
    current: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class IOManager:
    """I/O optimization"""
    
    def __init__(self, warning_threshold: float = 80, critical_threshold: float = 90):
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.snapshots: List[IOSnapshot] = []
        self.alerts: List[IOAlert] = []
        self.max_snapshots = 1000
        self.monitoring_enabled = True
        self.monitor_interval = 10
        self.monitor_task: Optional[asyncio.Task] = None
        self.callbacks: List[callable] = []
        self.lock = threading.Lock()
        self._last_disk_io = None
        self._last_network_io = None
        logger.info("IOManager initialized")
    
    async def start(self) -> None:
        """Start I/O monitoring"""
        if self.monitoring_enabled:
            self.monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("I/O monitoring started")
    
    async def stop(self) -> None:
        """Stop I/O monitoring"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
            logger.info("I/O monitoring stopped")
    
    def get_current_usage(self) -> IOSnapshot:
        """Get current I/O usage"""
        try:
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            network_io = psutil.net_io_counters()
            
            snapshot = IOSnapshot(
                disk_read_bytes=disk_io.read_bytes if disk_io else 0,
                disk_write_bytes=disk_io.write_bytes if disk_io else 0,
                disk_read_count=disk_io.read_count if disk_io else 0,
                disk_write_count=disk_io.write_count if disk_io else 0,
                disk_read_time_ms=disk_io.read_time if disk_io else 0,
                disk_write_time_ms=disk_io.write_time if disk_io else 0,
                network_sent_bytes=network_io.bytes_sent if network_io else 0,
                network_recv_bytes=network_io.bytes_recv if network_io else 0,
                network_sent_count=network_io.packets_sent if network_io else 0,
                network_recv_count=network_io.packets_recv if network_io else 0
            )
            
            # Store snapshot
            with self.lock:
                self.snapshots.append(snapshot)
                if len(self.snapshots) > self.max_snapshots:
                    self.snapshots.pop(0)
            
            return snapshot
        
        except Exception as e:
            logger.error(f"Error getting I/O usage: {e}")
            return IOSnapshot()
    
    def get_io_history(self, limit: int = 100) -> List[IOSnapshot]:
        """Get I/O usage history"""
        with self.lock:
            return self.snapshots[-limit:]
    
    def get_io_rate(self) -> Dict[str, float]:
        """Calculate I/O rate (bytes per second)"""
        if len(self.snapshots) < 2:
            return {"disk_read_rate": 0, "disk_write_rate": 0, "network_sent_rate": 0, "network_recv_rate": 0}
        
        recent = self.snapshots[-2:]
        latest = recent[1]
        previous = recent[0]
        
        time_diff = (latest.timestamp - previous.timestamp).total_seconds()
        if time_diff == 0:
            time_diff = 1
        
        disk_read_rate = (latest.disk_read_bytes - previous.disk_read_bytes) / time_diff
        disk_write_rate = (latest.disk_write_bytes - previous.disk_write_bytes) / time_diff
        network_sent_rate = (latest.network_sent_bytes - previous.network_sent_bytes) / time_diff
        network_recv_rate = (latest.network_recv_bytes - previous.network_recv_bytes) / time_diff
        
        return {
            "disk_read_rate": max(0, disk_read_rate),
            "disk_write_rate": max(0, disk_write_rate),
            "network_sent_rate": max(0, network_sent_rate),
            "network_recv_rate": max(0, network_recv_rate)
        }
    
    def get_disk_usage(self) -> Dict[str, Any]:
        """Get disk usage statistics"""
        try:
            disk = psutil.disk_usage('/')
            return {
                "total_gb": disk.total / (1024**3),
                "used_gb": disk.used / (1024**3),
                "free_gb": disk.free / (1024**3),
                "used_percentage": disk.percent
            }
        except Exception as e:
            logger.error(f"Error getting disk usage: {e}")
            return {}
    
    def check_thresholds(self) -> List[IOAlert]:
        """Check if I/O thresholds are exceeded"""
        alerts = []
        disk_usage = self.get_disk_usage()
        
        if disk_usage.get("used_percentage", 0) >= self.critical_threshold:
            alert = IOAlert(
                alert_type="critical",
                message=f"Critical disk usage: {disk_usage.get('used_percentage', 0):.1f}%",
                threshold=self.critical_threshold,
                current=disk_usage.get("used_percentage", 0)
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        elif disk_usage.get("used_percentage", 0) >= self.warning_threshold:
            alert = IOAlert(
                alert_type="warning",
                message=f"High disk usage: {disk_usage.get('used_percentage', 0):.1f}%",
                threshold=self.warning_threshold,
                current=disk_usage.get("used_percentage", 0)
            )
            alerts.append(alert)
            self.alerts.append(alert)
        
        return alerts
    
    def get_alerts(self, alert_type: Optional[str] = None) -> List[IOAlert]:
        """Get I/O alerts"""
        if alert_type:
            return [a for a in self.alerts if a.alert_type == alert_type]
        return self.alerts
    
    def clear_alerts(self) -> None:
        """Clear all alerts"""
        self.alerts.clear()
    
    def register_callback(self, callback: callable) -> None:
        """Register callback for I/O alerts"""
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
    
    async def _notify_callbacks(self, alert: IOAlert) -> None:
        """Notify callbacks of alerts"""
        for callback in self.callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(alert)
                else:
                    callback(alert)
            except Exception as e:
                logger.error(f"Error in callback: {e}")
    
    def get_io_report(self) -> Dict[str, Any]:
        """Get comprehensive I/O report"""
        snapshot = self.get_current_usage()
        rates = self.get_io_rate()
        disk_usage = self.get_disk_usage()
        alerts = self.get_alerts()
        
        return {
            "disk_io": {
                "read_bytes": snapshot.disk_read_bytes,
                "write_bytes": snapshot.disk_write_bytes,
                "read_count": snapshot.disk_read_count,
                "write_count": snapshot.disk_write_count
            },
            "disk_usage": disk_usage,
            "network_io": {
                "sent_bytes": snapshot.network_sent_bytes,
                "recv_bytes": snapshot.network_recv_bytes,
                "sent_count": snapshot.network_sent_count,
                "recv_count": snapshot.network_recv_count
            },
            "io_rates": rates,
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
    
    def optimize_io(self) -> Dict[str, Any]:
        """I/O optimization recommendations"""
        recommendations = []
        disk_usage = self.get_disk_usage()
        rates = self.get_io_rate()
        
        if disk_usage.get("used_percentage", 0) > 80:
            recommendations.append("Disk space is running low")
            recommendations.append("Consider cleaning old logs and temporary files")
            recommendations.append("Implement log rotation and archiving")
        
        if rates.get("disk_write_rate", 0) > 50 * 1024 * 1024:  # 50 MB/s
            recommendations.append("High disk write rate detected")
            recommendations.append("Consider batching write operations")
            recommendations.append("Implement write buffering")
        
        if rates.get("network_sent_rate", 0) > 100 * 1024 * 1024:  # 100 MB/s
            recommendations.append("High network output detected")
            recommendations.append("Consider data compression")
            recommendations.append("Implement request throttling")
        
        return {
            "recommendations": recommendations,
            "disk_usage_percentage": disk_usage.get("used_percentage", 0),
            "disk_write_rate_mb_s": rates.get("disk_write_rate", 0) / (1024 * 1024),
            "network_sent_rate_mb_s": rates.get("network_sent_rate", 0) / (1024 * 1024)
        }
