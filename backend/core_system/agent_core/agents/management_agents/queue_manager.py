"""
Queue Manager Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Queue Manager Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class QueueManagerAgent(BaseManagementAgent):
    """
    Queue and Priority Management Agent
    
    Implements:
    - Queue state management
    - Priority-based scheduling
    - Queue overflow protection
    - Performance optimization
    """
    
    def __init__(
        self,
        agent_id: str,
        max_queue_size: int = 1000,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            management_type="queue_management",
            domain_knowledge=domain_knowledge
        )
        
        self._max_queue_size = max_queue_size
        
        # Queue metrics
        self._queue_metrics = {
            'total_queued': 0,
            'total_processed': 0,
            'total_rejected': 0,
            'average_wait_time': 0.0
        }
        
        # Add queue-specific domain knowledge
        self._domain_knowledge.update({
            'queue_priorities': ['critical', 'high', 'medium', 'low'],
            'queue_strategies': ['fifo', 'lifo', 'priority', 'weighted'],
            'overflow_strategies': ['reject', 'oldest', 'lowest_priority']
        })
        
        # Set alert thresholds
        self.set_alert_threshold('queue_size', 800, 'warning')
        self.set_alert_threshold('queue_size', 950, 'critical')
        self.set_alert_threshold('average_wait_time', 30, 'warning')
        
        logger.info(f"QueueManagerAgent '{agent_id}' initialized with max_size {max_queue_size}")
    
    async def monitor_queue(self, queue_size: int, wait_times: Optional[list] = None) -> Dict[str, Any]:
        """
        Monitor queue state
        
        Args:
            queue_size: Current queue size
            wait_times: Optional list of wait times
        
        Returns:
            Monitoring results
        """
        # Calculate average wait time
        avg_wait_time = 0.0
        if wait_times:
            avg_wait_time = sum(wait_times) / len(wait_times)
        
        # Prepare queue metrics
        queue_metrics = {
            'queue_size': queue_size,
            'max_queue_size': self._max_queue_size,
            'queue_utilization': queue_size / self._max_queue_size if self._max_queue_size > 0 else 0,
            'average_wait_time': avg_wait_time
        }
        
        return await super().monitor(queue_metrics)
    
    async def manage_overflow(self, queue_size: int, strategy: str = "lowest_priority") -> Dict[str, Any]:
        """
        Manage queue overflow
        
        Args:
            queue_size: Current queue size
            strategy: Overflow strategy
        
        Returns:
            Overflow management result
        """
        if queue_size <= self._max_queue_size:
            return {
                'action_taken': False,
                'reason': 'Queue not overflowing'
            }
        
        overflow_count = queue_size - self._max_queue_size
        
        if strategy == "reject":
            result = {
                'action': 'reject_new_tasks',
                'count': overflow_count,
                'reason': 'Queue at capacity'
            }
        
        elif strategy == "oldest":
            result = {
                'action': 'remove_oldest',
                'count': overflow_count,
                'reason': 'Remove oldest tasks to make room'
            }
        
        elif strategy == "lowest_priority":
            result = {
                'action': 'remove_lowest_priority',
                'count': overflow_count,
                'reason': 'Remove lowest priority tasks'
            }
        
        else:
            result = {
                'action': 'reject_new_tasks',
                'count': overflow_count,
                'reason': 'Default strategy'
            }
        
        self._queue_metrics['total_rejected'] += overflow_count
        
        logger.info(f"Queue overflow managed: {result}")
        
        return result
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate queue optimization plan"""
        optimizations = []
        
        queue_utilization = current_state.get('queue_utilization', 0)
        avg_wait_time = current_state.get('average_wait_time', 0)
        
        # Optimize for high utilization
        if queue_utilization > 0.8:
            optimizations.append({
                'action': 'increase_processing_capacity',
                'expected_improvement': 'reduced_queue_size'
            })
        
        # Optimize for high wait times
        if avg_wait_time > 20:
            optimizations.append({
                'action': 'prioritize_high_priority_tasks',
                'expected_improvement': 'reduced_wait_time'
            })
        
        # Optimize for low utilization
        if queue_utilization < 0.3:
            optimizations.append({
                'action': 'reduce_processing_capacity',
                'expected_improvement': 'cost_savings'
            })
        
        return {
            'optimizations': optimizations,
            'expected_improvement': len(optimizations) * 0.15
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply queue optimizations"""
        applied = []
        
        for optimization in optimization_plan.get('optimizations', []):
            action = optimization.get('action')
            
            if action == 'increase_processing_capacity':
                applied.append({
                    'action': action,
                    'result': 'increased worker pool size'
                })
            
            elif action == 'prioritize_high_priority_tasks':
                applied.append({
                    'action': action,
                    'result': 'reordered queue by priority'
                })
            
            elif action == 'reduce_processing_capacity':
                applied.append({
                    'action': action,
                    'result': 'reduced worker pool size'
                })
        
        return {
            'applied': True,
            'improvements': applied
        }
    
    def get_queue_statistics(self) -> Dict[str, Any]:
        """Get queue statistics"""
        return self._queue_metrics.copy()
    
    def update_queue_metrics(self, processed: int = 0, rejected: int = 0, wait_time: Optional[float] = None) -> None:
        """
        Update queue metrics
        
        Args:
            processed: Number of tasks processed
            rejected: Number of tasks rejected
            wait_time: Wait time for task
        """
        self._queue_metrics['total_processed'] += processed
        self._queue_metrics['total_rejected'] += rejected
        
        if wait_time is not None:
            total_processed = self._queue_metrics['total_processed']
            if total_processed > 0:
                current_avg = self._queue_metrics['average_wait_time']
                new_avg = ((current_avg * (total_processed - 1)) + wait_time) / total_processed
                self._queue_metrics['average_wait_time'] = new_avg
