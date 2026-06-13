"""
System Coordinator for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - System Coordinator
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class SystemHealth(str, Enum):
    """System health status"""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    CRITICAL = "CRITICAL"
    RECOVERING = "RECOVERING"


@dataclass
class SystemConfig:
    """System coordinator configuration"""
    enable_auto_optimization: bool = True
    enable_auto_recovery: bool = True
    optimization_interval_seconds: int = 60
    health_check_interval_seconds: int = 30
    alert_threshold_critical: int = 5
    alert_threshold_degraded: int = 3


class SystemCoordinator:
    """
    System Coordinator for managing management agents
    
    Implements:
    - System-wide monitoring
    - Resource optimization
    - Load balancing
    - System health management
    """
    
    def __init__(self, config: Optional[SystemConfig] = None):
        self._config = config or SystemConfig()
        self._management_agents: Dict[str, BaseManagementAgent] = {}
        self._system_metrics: Dict[str, Any] = {}
        self._health_status = SystemHealth.HEALTHY
        self._alerts: List[Dict[str, Any]] = []
        
        # Performance tracking
        self._optimization_history = []
        self._recovery_history = []
        
        logger.info("SystemCoordinator initialized")
    
    def register_agent(self, agent: BaseManagementAgent) -> None:
        """
        Register a management agent
        
        Args:
            agent: Management agent to register
        """
        self._management_agents[agent.get_agent_id()] = agent
        logger.info(f"Registered management agent '{agent.get_agent_id()}'")
    
    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister a management agent
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            True if agent was unregistered
        """
        if agent_id in self._management_agents:
            del self._management_agents[agent_id]
            logger.info(f"Unregistered management agent '{agent_id}'")
            return True
        return False
    
    async def monitor_system(self) -> Dict[str, Any]:
        """
        Monitor system-wide metrics
        
        Returns:
            System monitoring results
        """
        monitoring_results = {}
        
        # Collect monitoring data from all agents
        for agent_id, agent in self._management_agents.items():
            try:
                # Get monitoring data from agent
                monitoring_data = agent.get_monitoring_data()
                monitoring_results[agent_id] = monitoring_data
            except Exception as e:
                logger.error(f"Error monitoring agent '{agent_id}': {e}")
                monitoring_results[agent_id] = {'error': str(e)}
        
        # Update system metrics
        self._system_metrics = {
            'timestamp': time.time(),
            'agent_count': len(self._management_agents),
            'agent_results': monitoring_results
        }
        
        # Assess system health
        health_assessment = self._assess_system_health(monitoring_results)
        
        # Generate system alerts
        self._generate_system_alerts(monitoring_results)
        
        return {
            'system_metrics': self._system_metrics,
            'health_status': health_assessment['status'].value,
            'health_score': health_assessment['score'],
            'alerts': self._alerts,
            'agent_count': len(self._management_agents)
        }
    
    def _assess_system_health(self, monitoring_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess overall system health
        
        Args:
            monitoring_results: Monitoring results from all agents
        
        Returns:
            Health assessment
        """
        critical_count = 0
        degraded_count = 0
        total_score = 0.0
        
        for agent_id, result in monitoring_results.items():
            if 'error' in result:
                critical_count += 1
            else:
                # Check for alerts
                alerts = result.get('alerts', [])
                critical_alerts = [a for a in alerts if a.get('severity') == 'critical']
                warning_alerts = [a for a in alerts if a.get('severity') == 'warning']
                
                if critical_alerts:
                    critical_count += 1
                elif warning_alerts:
                    degraded_count += 1
                
                # Calculate score (0-1)
                total_score += 1.0 - (len(alerts) * 0.1)
        
        # Determine overall health
        if critical_count >= self._config.alert_threshold_critical:
            health_status = SystemHealth.CRITICAL
        elif degraded_count >= self._config.alert_threshold_degraded:
            health_status = SystemHealth.DEGRADED
        else:
            health_status = SystemHealth.HEALTHY
        
        # Calculate overall score
        if self._management_agents:
            overall_score = total_score / len(self._management_agents)
        else:
            overall_score = 0.0
        
        self._health_status = health_status
        
        return {
            'status': health_status,
            'score': max(overall_score, 0.0),
            'critical_count': critical_count,
            'degraded_count': degraded_count
        }
    
    def _generate_system_alerts(self, monitoring_results: Dict[str, Any]) -> None:
        """Generate system-wide alerts"""
        self._alerts = []
        
        for agent_id, result in monitoring_results.items():
            if 'error' in result:
                self._alerts.append({
                    'agent_id': agent_id,
                    'severity': 'critical',
                    'message': f"Agent '{agent_id}' monitoring failed",
                    'error': result['error'],
                    'timestamp': time.time()
                })
            else:
                agent_alerts = result.get('alerts', [])
                for alert in agent_alerts:
                    self._alerts.append({
                        'agent_id': agent_id,
                        'severity': alert.get('severity', 'info'),
                        'message': alert.get('metric_name', 'Unknown metric'),
                        'value': alert.get('value'),
                        'threshold': alert.get('threshold'),
                        'timestamp': alert.get('timestamp', time.time())
                    })
        
        # Sort by severity
        severity_order = {'critical': 0, 'error': 1, 'warning': 2, 'info': 3}
        self._alerts.sort(key=lambda x: severity_order.get(x['severity'], 99))
    
    async def optimize_system(self) -> Dict[str, Any]:
        """
        Optimize system-wide resources
        
        Returns:
            Optimization results
        """
        if not self._config.enable_auto_optimization:
            return {
                'action': 'skipped',
                'reason': 'Auto-optimization disabled'
            }
        
        optimization_results = {}
        
        # Optimize each agent
        for agent_id, agent in self._management_agents.items():
            try:
                # Get current state from monitoring data
                monitoring_data = agent.get_monitoring_data()
                current_state = monitoring_data.get('metrics', {})
                
                # Optimize
                result = await agent.optimize(current_state)
                optimization_results[agent_id] = result
            except Exception as e:
                logger.error(f"Error optimizing agent '{agent_id}': {e}")
                optimization_results[agent_id] = {'error': str(e)}
        
        # Track optimization history
        self._optimization_history.append({
            'timestamp': time.time(),
            'results': optimization_results
        })
        
        # Keep last 100 optimizations
        if len(self._optimization_history) > 100:
            self._optimization_history.pop(0)
        
        return {
            'optimization_results': optimization_results,
            'agents_optimized': len(optimization_results),
            'timestamp': time.time()
        }
    
    async def balance_load(self) -> Dict[str, Any]:
        """
        Balance load across system resources
        
        Returns:
            Load balancing results
        """
        load_balancing_results = {}
        
        # Collect resource allocations from all agents
        all_allocations = []
        
        for agent_id, agent in self._management_agents.items():
            try:
                # Get agent-specific allocations
                if hasattr(agent, '_resource_allocations'):
                    allocations = list(agent._resource_allocations.values())
                    all_allocations.extend(allocations)
            except Exception as e:
                logger.error(f"Error getting allocations from agent '{agent_id}': {e}")
        
        # Balance load
        if all_allocations:
            # Use resource manager if available
            resource_manager = self._management_agents.get('resource_manager')
            if resource_manager and hasattr(resource_manager, 'balance_load'):
                result = await resource_manager.balance_load(all_allocations)
                load_balancing_results = result
            else:
                load_balancing_results = {
                    'status': 'skipped',
                    'reason': 'No resource manager available'
                }
        else:
            load_balancing_results = {
                'status': 'skipped',
                'reason': 'No allocations to balance'
            }
        
        return load_balancing_results
    
    async def recover_system(self) -> Dict[str, Any]:
        """
        Attempt system recovery
        
        Returns:
            Recovery results
        """
        if not self._config.enable_auto_recovery:
            return {
                'action': 'skipped',
                'reason': 'Auto-recovery disabled'
            }
        
        if self._health_status not in [SystemHealth.CRITICAL, SystemHealth.DEGRADED]:
            return {
                'action': 'skipped',
                'reason': 'System not in recovery state'
            }
        
        self._health_status = SystemHealth.RECOVERING
        
        recovery_results = {}
        
        # Attempt recovery for each agent
        for agent_id, agent in self._management_agents.items():
            try:
                # Agent-specific recovery logic
                if hasattr(agent, 'clear_alerts'):
                    agent.clear_alerts()
                
                recovery_results[agent_id] = {
                    'status': 'recovered',
                    'action': 'cleared alerts'
                }
            except Exception as e:
                logger.error(f"Error recovering agent '{agent_id}': {e}")
                recovery_results[agent_id] = {'error': str(e)}
        
        # Track recovery history
        self._recovery_history.append({
            'timestamp': time.time(),
            'results': recovery_results,
            'previous_health': self._health_status.value
        })
        
        # Reassess health
        monitoring_results = {}
        for agent_id, agent in self._management_agents.items():
            try:
                monitoring_data = agent.get_monitoring_data()
                monitoring_results[agent_id] = monitoring_data
            except Exception as e:
                monitoring_results[agent_id] = {'error': str(e)}
        
        health_assessment = self._assess_system_health(monitoring_results)
        
        return {
            'recovery_results': recovery_results,
            'previous_health': 'RECOVERING',
            'new_health': health_assessment['status'].value,
            'health_score': health_assessment['score'],
            'timestamp': time.time()
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        return {
            'health_status': self._health_status.value,
            'registered_agents': len(self._management_agents),
            'active_alerts': len(self._alerts),
            'optimization_count': len(self._optimization_history),
            'recovery_count': len(self._recovery_history),
            'config': {
                'enable_auto_optimization': self._config.enable_auto_optimization,
                'enable_auto_recovery': self._config.enable_auto_recovery,
                'optimization_interval_seconds': self._config.optimization_interval_seconds
            }
        }
    
    def get_alerts(self, severity: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get system alerts
        
        Args:
            severity: Optional severity filter
        
        Returns:
            List of alerts
        """
        if severity:
            return [alert for alert in self._alerts if alert.get('severity') == severity]
        return self._alerts.copy()
    
    def clear_alerts(self) -> None:
        """Clear all system alerts"""
        self._alerts.clear()
        logger.info("Cleared all system alerts")
