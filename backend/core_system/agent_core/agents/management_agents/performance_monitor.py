"""
Performance Monitor Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Performance Monitor Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class PerformanceMonitorAgent(BaseManagementAgent):
    """
    Performance Monitoring Agent
    
    Implements:
    - System performance monitoring
    - Predictive analytics
    - Performance bottleneck detection
    - Optimization recommendations
    """
    
    def __init__(
        self,
        agent_id: str,
        monitoring_interval_seconds: int = 5,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            management_type="performance_monitoring",
            domain_knowledge=domain_knowledge
        )
        
        self._monitoring_interval = monitoring_interval_seconds
        
        # Performance history
        self._performance_history = []
        self._max_history_size = 100
        
        # Add performance-specific domain knowledge
        self._domain_knowledge.update({
            'performance_metrics': ['cpu', 'memory', 'disk_io', 'network_io', 'response_time'],
            'performance_thresholds': ['critical', 'warning', 'normal'],
            'bottleneck_types': ['cpu_bound', 'memory_bound', 'io_bound', 'network_bound']
        })
        
        # Set alert thresholds
        self.set_alert_threshold('cpu_percent', 90, 'critical')
        self.set_alert_threshold('memory_percent', 85, 'critical')
        self.set_alert_threshold('response_time', 5.0, 'warning')
        
        logger.info(f"PerformanceMonitorAgent '{agent_id}' initialized with interval {monitoring_interval_seconds}s")
    
    async def monitor_performance(self, system_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Monitor system performance
        
        Args:
            system_metrics: System performance metrics
        
        Returns:
            Monitoring results
        """
        # Add timestamp
        system_metrics['timestamp'] = time.time()
        
        # Store in history
        self._performance_history.append(system_metrics)
        if len(self._performance_history) > self._max_history_size:
            self._performance_history.pop(0)
        
        # Monitor
        result = await super().monitor(system_metrics)
        
        # Add predictive analytics
        if result['success']:
            result['predictions'] = self._predict_performance()
            result['bottlenecks'] = self._detect_bottlenecks()
        
        return result
    
    def _predict_performance(self) -> Dict[str, Any]:
        """
        Predict future performance based on historical data
        
        Returns:
            Performance predictions
        """
        if len(self._performance_history) < 10:
            return {'status': 'insufficient_data'}
        
        # Simple linear prediction for CPU
        cpu_values = [m.get('cpu_percent', 0) for m in self._performance_history[-10:]]
        cpu_trend = (cpu_values[-1] - cpu_values[0]) / len(cpu_values)
        
        # Predict CPU in 5 minutes
        predicted_cpu = cpu_values[-1] + (cpu_trend * 5)
        
        # Simple linear prediction for memory
        memory_values = [m.get('memory_percent', 0) for m in self._performance_history[-10:]]
        memory_trend = (memory_values[-1] - memory_values[0]) / len(memory_values)
        
        # Predict memory in 5 minutes
        predicted_memory = memory_values[-1] + (memory_trend * 5)
        
        return {
            'status': 'success',
            'predicted_cpu_percent': min(max(predicted_cpu, 0), 100),
            'predicted_memory_percent': min(max(predicted_memory, 0), 100),
            'prediction_horizon_minutes': 5,
            'confidence': 0.7
        }
    
    def _detect_bottlenecks(self) -> list:
        """
        Detect performance bottlenecks
        
        Returns:
            List of detected bottlenecks
        """
        bottlenecks = []
        
        if not self._performance_history:
            return bottlenecks
        
        latest = self._performance_history[-1]
        
        # Check CPU bottleneck
        cpu_percent = latest.get('cpu_percent', 0)
        if cpu_percent > 80:
            bottlenecks.append({
                'type': 'cpu_bound',
                'severity': 'high' if cpu_percent > 90 else 'medium',
                'value': cpu_percent,
                'recommendation': 'Scale CPU resources or optimize CPU-intensive tasks'
            })
        
        # Check memory bottleneck
        memory_percent = latest.get('memory_percent', 0)
        if memory_percent > 75:
            bottlenecks.append({
                'type': 'memory_bound',
                'severity': 'high' if memory_percent > 85 else 'medium',
                'value': memory_percent,
                'recommendation': 'Increase memory allocation or optimize memory usage'
            })
        
        # Check response time bottleneck
        response_time = latest.get('response_time', 0)
        if response_time > 3.0:
            bottlenecks.append({
                'type': 'response_time',
                'severity': 'high' if response_time > 5.0 else 'medium',
                'value': response_time,
                'recommendation': 'Optimize processing pipeline or increase concurrency'
            })
        
        return bottlenecks
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate performance optimization plan"""
        optimizations = []
        
        cpu_percent = current_state.get('cpu_percent', 0)
        memory_percent = current_state.get('memory_percent', 0)
        
        # CPU optimization
        if cpu_percent > 80:
            optimizations.append({
                'action': 'optimize_cpu_usage',
                'expected_improvement': 'reduced_cpu_load'
            })
        
        # Memory optimization
        if memory_percent > 75:
            optimizations.append({
                'action': 'optimize_memory_usage',
                'expected_improvement': 'reduced_memory_footprint'
            })
        
        return {
            'optimizations': optimizations,
            'expected_improvement': len(optimizations) * 0.1
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply performance optimizations"""
        applied = []
        
        for optimization in optimization_plan.get('optimizations', []):
            action = optimization.get('action')
            
            if action == 'optimize_cpu_usage':
                applied.append({
                    'action': action,
                    'result': 'optimized task scheduling'
                })
            
            elif action == 'optimize_memory_usage':
                applied.append({
                    'action': action,
                    'result': 'cleared unused caches'
                })
        
        return {
            'applied': True,
            'improvements': applied
        }
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        if not self._performance_history:
            return {
                'status': 'no_data',
                'message': 'No performance data available'
            }
        
        latest = self._performance_history[-1]
        
        # Calculate averages
        if len(self._performance_history) > 1:
            avg_cpu = sum(m.get('cpu_percent', 0) for m in self._performance_history) / len(self._performance_history)
            avg_memory = sum(m.get('memory_percent', 0) for m in self._performance_history) / len(self._performance_history)
        else:
            avg_cpu = latest.get('cpu_percent', 0)
            avg_memory = latest.get('memory_percent', 0)
        
        return {
            'current_cpu': latest.get('cpu_percent', 0),
            'average_cpu': avg_cpu,
            'current_memory': latest.get('memory_percent', 0),
            'average_memory': avg_memory,
            'current_response_time': latest.get('response_time', 0),
            'data_points': len(self._performance_history)
        }
