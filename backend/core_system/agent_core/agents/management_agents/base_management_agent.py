"""
Base Management Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Base Management Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from ...base_agent import BaseAgent
from ..agent_capabilities import AgentCapabilities, CapabilityType

logger = logging.getLogger(__name__)


class BaseManagementAgent(BaseAgent):
    """
    Base class for management agents
    
    Implements:
    - Real-time monitoring
    - Predictive analytics
    - Automated optimization
    - Alert generation
    - System recovery
    """
    
    def __init__(
        self,
        agent_id: str,
        management_type: str,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            agent_type="MANAGEMENT"
        )
        
        self._management_type = management_type
        self._domain_knowledge = domain_knowledge or {}
        self._capabilities = AgentCapabilities(agent_id)
        
        # Initialize management-specific capabilities
        self._initialize_management_capabilities()
        
        # Monitoring data
        self._monitoring_data = {
            'metrics': {},
            'alerts': [],
            'trends': {}
        }
        
        # Alert thresholds
        self._alert_thresholds = {}
        
        logger.info(f"BaseManagementAgent '{agent_id}' created with type '{management_type}'")
    
    def _initialize_management_capabilities(self) -> None:
        """Initialize management-specific capabilities"""
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._management_type}_monitoring",
                capability_type=CapabilityType.MONITORING,
                enabled=True,
                priority=9,
                resource_cost=0.5,
                max_concurrent=10
            )
        )
        
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._management_type}_optimization",
                capability_type=CapabilityType.OPTIMIZATION,
                enabled=True,
                priority=8,
                resource_cost=1.0,
                max_concurrent=5
            )
        )
    
    def get_management_type(self) -> str:
        """Get management type"""
        return self._management_type
    
    def get_domain_knowledge(self) -> Dict[str, Any]:
        """Get domain knowledge"""
        return self._domain_knowledge
    
    def add_domain_knowledge(self, key: str, value: Any) -> None:
        """
        Add domain knowledge
        
        Args:
            key: Knowledge key
            value: Knowledge value
        """
        self._domain_knowledge[key] = value
        logger.debug(f"Added domain knowledge '{key}' to agent '{self._agent_id}'")
    
    def set_alert_threshold(self, metric_name: str, threshold: float, severity: str = "warning") -> None:
        """
        Set alert threshold for a metric
        
        Args:
            metric_name: Name of metric
            threshold: Threshold value
            severity: Alert severity (info, warning, error, critical)
        """
        self._alert_thresholds[metric_name] = {
            'threshold': threshold,
            'severity': severity
        }
        logger.debug(f"Set alert threshold for '{metric_name}': {threshold} ({severity})")
    
    async def monitor(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Monitor system metrics
        
        Args:
            metrics: System metrics to monitor
        
        Returns:
            Monitoring results
        """
        start_time = time.time()
        
        try:
            # Store metrics
            self._monitoring_data['metrics'].update(metrics)
            
            # Check for alerts
            alerts = self._check_alerts(metrics)
            
            # Analyze trends
            trends = self._analyze_trends(metrics)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(metrics, alerts)
            
            monitoring_time = time.time() - start_time
            
            return {
                'success': True,
                'metrics': metrics,
                'alerts': alerts,
                'trends': trends,
                'recommendations': recommendations,
                'monitoring_time': monitoring_time,
                'agent_id': self._agent_id
            }
        
        except Exception as e:
            logger.error(f"Error monitoring metrics: {e}")
            return {
                'success': False,
                'error': str(e),
                'agent_id': self._agent_id
            }
    
    def _check_alerts(self, metrics: Dict[str, Any]) -> list:
        """
        Check metrics against alert thresholds
        
        Args:
            metrics: System metrics
        
        Returns:
            List of alerts
        """
        alerts = []
        
        for metric_name, threshold_config in self._alert_thresholds.items():
            if metric_name in metrics:
                value = metrics[metric_name]
                threshold = threshold_config['threshold']
                severity = threshold_config['severity']
                
                # Check if threshold exceeded
                if value > threshold:
                    alert = {
                        'metric_name': metric_name,
                        'value': value,
                        'threshold': threshold,
                        'severity': severity,
                        'timestamp': time.time()
                    }
                    alerts.append(alert)
                    logger.warning(f"Alert: {metric_name} = {value} > {threshold}")
        
        return alerts
    
    def _analyze_trends(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze trends in metrics
        
        Args:
            metrics: System metrics
        
        Returns:
            Trend analysis
        """
        trends = {}
        
        # Simple trend analysis - compare with previous values
        for metric_name, value in metrics.items():
            if metric_name in self._monitoring_data['metrics']:
                previous_value = self._monitoring_data['metrics'][metric_name]
                
                if isinstance(value, (int, float)) and isinstance(previous_value, (int, float)):
                    change = value - previous_value
                    percent_change = (change / previous_value * 100) if previous_value != 0 else 0
                    
                    trends[metric_name] = {
                        'change': change,
                        'percent_change': percent_change,
                        'direction': 'increasing' if change > 0 else 'decreasing' if change < 0 else 'stable'
                    }
        
        self._monitoring_data['trends'] = trends
        
        return trends
    
    def _generate_recommendations(self, metrics: Dict[str, Any], alerts: list) -> list:
        """
        Generate recommendations based on metrics and alerts
        
        Args:
            metrics: System metrics
            alerts: Generated alerts
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Generate recommendations based on alerts
        for alert in alerts:
            metric_name = alert['metric_name']
            severity = alert['severity']
            
            recommendation = {
                'metric': metric_name,
                'severity': severity,
                'action': self._get_recommendation_action(metric_name, severity),
                'priority': self._get_recommendation_priority(severity)
            }
            recommendations.append(recommendation)
        
        return recommendations
    
    def _get_recommendation_action(self, metric_name: str, severity: str) -> str:
        """Get recommended action for metric"""
        # Override in subclasses
        return f"Investigate {metric_name} ({severity})"
    
    def _get_recommendation_priority(self, severity: str) -> str:
        """Get recommendation priority"""
        priority_map = {
            'critical': 'high',
            'error': 'high',
            'warning': 'medium',
            'info': 'low'
        }
        return priority_map.get(severity, 'low')
    
    async def optimize(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Optimize system based on current state
        
        Args:
            current_state: Current system state
        
        Returns:
            Optimization result
        """
        start_time = time.time()
        
        try:
            # Generate optimization plan
            optimization_plan = self._generate_optimization_plan(current_state)
            
            # Apply optimizations
            optimization_result = await self._apply_optimizations(optimization_plan)
            
            optimization_time = time.time() - start_time
            
            return {
                'success': True,
                'optimization_plan': optimization_plan,
                'result': optimization_result,
                'optimization_time': optimization_time,
                'agent_id': self._agent_id
            }
        
        except Exception as e:
            logger.error(f"Error optimizing system: {e}")
            return {
                'success': False,
                'error': str(e),
                'agent_id': self._agent_id
            }
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate optimization plan based on current state
        
        Args:
            current_state: Current system state
        
        Returns:
            Optimization plan
        """
        # Override in subclasses
        return {
            'optimizations': [],
            'expected_improvement': 0.0
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply optimizations
        
        Args:
            optimization_plan: Optimization plan to apply
        
        Returns:
            Optimization result
        """
        # Override in subclasses
        return {
            'applied': True,
            'improvements': []
        }
    
    def get_monitoring_data(self) -> Dict[str, Any]:
        """Get monitoring data"""
        return self._monitoring_data.copy()
    
    def get_alerts(self, severity: Optional[str] = None) -> list:
        """
        Get alerts
        
        Args:
            severity: Optional severity filter
        
        Returns:
            List of alerts
        """
        if severity:
            return [alert for alert in self._monitoring_data['alerts'] if alert.get('severity') == severity]
        return self._monitoring_data['alerts'].copy()
    
    def clear_alerts(self) -> None:
        """Clear all alerts"""
        self._monitoring_data['alerts'].clear()
        logger.info(f"Cleared alerts for agent '{self._agent_id}'")
