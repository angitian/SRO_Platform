"""
Metrics Dashboard for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Metrics Dashboard
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.1: สร้าง Performance Monitor สำหรับ PostgreSQL
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class DashboardWidget:
    """Dashboard widget definition"""
    widget_id: str
    widget_type: str
    title: str
    metric_name: str
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertConfiguration:
    """Alert configuration"""
    alert_id: str
    metric_name: str
    condition: str
    threshold: float
    severity: str
    enabled: bool = True


class MetricsDashboard:
    """
    Metrics Dashboard with PostgreSQL data
    
    Implements:
    - Real-time dashboard data from PostgreSQL
    - PostgreSQL interactive visualizations
    - PostgreSQL custom metrics
    - PostgreSQL alert configurations
    """
    
    def __init__(self, dashboard_id: str, performance_monitor: Optional[Any] = None):
        self._dashboard_id = dashboard_id
        self._performance_monitor = performance_monitor
        
        # Dashboard widgets
        self._widgets: Dict[str, DashboardWidget] = {}
        
        # Alert configurations
        self._alerts: Dict[str, AlertConfiguration] = {}
        
        # Dashboard data cache
        self._data_cache: Dict[str, Any] = {}
        
        # Custom metrics
        self._custom_metrics: Dict[str, callable] = {}
        
        # Initialize default widgets
        self._initialize_default_widgets()
        
        logger.info(f"MetricsDashboard '{dashboard_id}' initialized")
    
    def get_dashboard_id(self) -> str:
        """Get dashboard ID"""
        return self._dashboard_id
    
    def _initialize_default_widgets(self) -> None:
        """Initialize default dashboard widgets"""
        default_widgets = [
            DashboardWidget(
                widget_id="conn_count",
                widget_type="gauge",
                title="Active Connections",
                metric_name="active_connections",
                config={'min': 0, 'max': 100}
            ),
            DashboardWidget(
                widget_id="query_time",
                widget_type="line_chart",
                title="Average Query Time",
                metric_name="avg_query_time",
                config={'unit': 'seconds'}
            ),
            DashboardWidget(
                widget_id="cache_hit",
                widget_type="percentage",
                title="Cache Hit Ratio",
                metric_name="cache_hit_ratio",
                config={'min': 0, 'max': 1}
            ),
            DashboardWidget(
                widget_id="cpu_usage",
                widget_type="gauge",
                title="CPU Usage",
                metric_name="cpu_usage",
                config={'min': 0, 'max': 100, 'unit': '%'}
            ),
            DashboardWidget(
                widget_id="slow_queries",
                widget_type="counter",
                title="Slow Queries",
                metric_name="slow_queries",
                config={}
            )
        ]
        
        for widget in default_widgets:
            self._widgets[widget.widget_id] = widget
    
    def add_widget(self, widget: DashboardWidget) -> None:
        """
        Add a widget to the dashboard
        
        Args:
            widget: Widget to add
        """
        self._widgets[widget.widget_id] = widget
        logger.debug(f"Added widget '{widget.widget_id}' to dashboard")
    
    def remove_widget(self, widget_id: str) -> bool:
        """
        Remove a widget from the dashboard
        
        Args:
            widget_id: Widget identifier
        
        Returns:
            True if widget was removed
        """
        if widget_id in self._widgets:
            del self._widgets[widget_id]
            logger.debug(f"Removed widget '{widget_id}' from dashboard")
            return True
        return False
    
    def get_widget(self, widget_id: str) -> Optional[DashboardWidget]:
        """
        Get a widget by ID
        
        Args:
            widget_id: Widget identifier
        
        Returns:
            Widget or None if not found
        """
        return self._widgets.get(widget_id)
    
    async def get_dashboard_data(self) -> Dict[str, Any]:
        """
        Get real-time dashboard data
        
        Returns:
            Dashboard data
        """
        data = {
            'dashboard_id': self._dashboard_id,
            'timestamp': time.time(),
            'widgets': {}
        }
        
        # Collect data for each widget
        for widget_id, widget in self._widgets.items():
            widget_data = await self._get_widget_data(widget)
            data['widgets'][widget_id] = widget_data
        
        # Update cache
        self._data_cache = data
        
        return data
    
    async def _get_widget_data(self, widget: DashboardWidget) -> Dict[str, Any]:
        """
        Get data for a specific widget
        
        Args:
            widget: Widget to get data for
        
        Returns:
            Widget data
        """
        if self._performance_monitor:
            # Get metric history from performance monitor
            history = self._performance_monitor.get_metric_history(widget.metric_name, limit=50)
            
            if history:
                values = [m.value for m in history]
                current_value = values[-1] if values else 0
                
                return {
                    'widget_id': widget.widget_id,
                    'widget_type': widget.widget_type,
                    'title': widget.title,
                    'current_value': current_value,
                    'history': values,
                    'config': widget.config
                }
        
        # Fallback to custom metric or simulated data
        if widget.metric_name in self._custom_metrics:
            current_value = self._custom_metrics[widget.metric_name]()
        else:
            current_value = 0.0
        
        return {
            'widget_id': widget.widget_id,
            'widget_type': widget.widget_type,
            'title': widget.title,
            'current_value': current_value,
            'history': [],
            'config': widget.config
        }
    
    def add_custom_metric(self, metric_name: str, metric_func: callable) -> None:
        """
        Add a custom metric function
        
        Args:
            metric_name: Name of the metric
            metric_func: Function to calculate the metric
        """
        self._custom_metrics[metric_name] = metric_func
        logger.debug(f"Added custom metric '{metric_name}'")
    
    def remove_custom_metric(self, metric_name: str) -> bool:
        """
        Remove a custom metric
        
        Args:
            metric_name: Name of the metric
        
        Returns:
            True if metric was removed
        """
        if metric_name in self._custom_metrics:
            del self._custom_metrics[metric_name]
            logger.debug(f"Removed custom metric '{metric_name}'")
            return True
        return False
    
    def add_alert(self, alert: AlertConfiguration) -> None:
        """
        Add an alert configuration
        
        Args:
            alert: Alert configuration to add
        """
        self._alerts[alert.alert_id] = alert
        logger.debug(f"Added alert '{alert.alert_id}'")
    
    def remove_alert(self, alert_id: str) -> bool:
        """
        Remove an alert configuration
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            True if alert was removed
        """
        if alert_id in self._alerts:
            del self._alerts[alert_id]
            logger.debug(f"Removed alert '{alert_id}'")
            return True
        return False
    
    def check_alerts(self, current_metrics: Dict[str, float]) -> List[Dict[str, Any]]:
        """
        Check alert conditions against current metrics
        
        Args:
            current_metrics: Current metric values
        
        Returns:
            List of triggered alerts
        """
        triggered_alerts = []
        
        for alert_id, alert in self._alerts.items():
            if not alert.enabled:
                continue
            
            metric_value = current_metrics.get(alert.metric_name)
            if metric_value is None:
                continue
            
            triggered = False
            
            if alert.condition == 'greater_than':
                triggered = metric_value > alert.threshold
            elif alert.condition == 'less_than':
                triggered = metric_value < alert.threshold
            elif alert.condition == 'equals':
                triggered = metric_value == alert.threshold
            
            if triggered:
                triggered_alerts.append({
                    'alert_id': alert_id,
                    'metric_name': alert.metric_name,
                    'current_value': metric_value,
                    'threshold': alert.threshold,
                    'condition': alert.condition,
                    'severity': alert.severity,
                    'timestamp': time.time()
                })
        
        return triggered_alerts
    
    def enable_alert(self, alert_id: str) -> bool:
        """
        Enable an alert
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            True if alert was enabled
        """
        if alert_id in self._alerts:
            self._alerts[alert_id].enabled = True
            logger.debug(f"Enabled alert '{alert_id}'")
            return True
        return False
    
    def disable_alert(self, alert_id: str) -> bool:
        """
        Disable an alert
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            True if alert was disabled
        """
        if alert_id in self._alerts:
            self._alerts[alert_id].enabled = False
            logger.debug(f"Disabled alert '{alert_id}'")
            return True
        return False
    
    def get_all_widgets(self) -> List[DashboardWidget]:
        """Get all dashboard widgets"""
        return list(self._widgets.values())
    
    def get_all_alerts(self) -> List[AlertConfiguration]:
        """Get all alert configurations"""
        return list(self._alerts.values())
    
    def get_dashboard_config(self) -> Dict[str, Any]:
        """Get dashboard configuration"""
        return {
            'dashboard_id': self._dashboard_id,
            'widgets': [w.widget_id for w in self._widgets.values()],
            'alerts': [a.alert_id for a in self._alerts.values()],
            'custom_metrics': list(self._custom_metrics.keys())
        }
    
    def get_cached_data(self) -> Dict[str, Any]:
        """Get cached dashboard data"""
        return self._data_cache.copy()
