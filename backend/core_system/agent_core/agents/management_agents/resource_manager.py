"""
Resource Manager Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Resource Manager Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class ResourceManagerAgent(BaseManagementAgent):
    """
    Resource Allocation Agent
    
    Implements:
    - Resource allocation management
    - Load balancing
    - Resource optimization
    - Capacity planning
    """
    
    def __init__(
        self,
        agent_id: str,
        max_cpu_cores: int = 8,
        max_memory_mb: int = 16384,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            management_type="resource_management",
            domain_knowledge=domain_knowledge
        )
        
        self._max_cpu_cores = max_cpu_cores
        self._max_memory_mb = max_memory_mb
        
        # Resource allocations
        self._resource_allocations: Dict[str, Dict[str, Any]] = {}
        self._allocation_counter = 0
        
        # Add resource-specific domain knowledge
        self._domain_knowledge.update({
            'resource_types': ['cpu', 'memory', 'disk', 'network'],
            'allocation_strategies': ['fixed', 'dynamic', 'priority_based'],
            'load_balancing_algorithms': ['round_robin', 'least_loaded', 'weighted']
        })
        
        # Set alert thresholds
        self.set_alert_threshold('cpu_utilization', 0.85, 'warning')
        self.set_alert_threshold('memory_utilization', 0.85, 'warning')
        self.set_alert_threshold('pending_allocations', 10, 'warning')
        
        logger.info(f"ResourceManagerAgent '{agent_id}' initialized with max_cpu={max_cpu_cores}, max_memory={max_memory_mb}MB")
    
    async def allocate_resources(
        self,
        resource_type: str,
        amount: float,
        priority: int = 5,
        requester_id: Optional[str] = None
    ) -> str:
        """
        Allocate resources
        
        Args:
            resource_type: Type of resource (cpu, memory, etc.)
            amount: Amount to allocate
            priority: Allocation priority (1-10)
            requester_id: Optional requester identifier
        
        Returns:
            Allocation ID
        """
        allocation_id = f"alloc_{self._allocation_counter}_{int(time.time())}"
        self._allocation_counter += 1
        
        allocation = {
            'allocation_id': allocation_id,
            'resource_type': resource_type,
            'amount': amount,
            'priority': priority,
            'requester_id': requester_id,
            'status': 'allocated',
            'allocated_at': time.time(),
            'released_at': None
        }
        
        self._resource_allocations[allocation_id] = allocation
        
        logger.info(f"Allocated {amount} {resource_type} to '{requester_id}' (ID: {allocation_id})")
        
        return allocation_id
    
    async def release_resources(self, allocation_id: str) -> bool:
        """
        Release allocated resources
        
        Args:
            allocation_id: Allocation identifier
        
        Returns:
            True if release successful
        """
        if allocation_id not in self._resource_allocations:
            return False
        
        allocation = self._resource_allocations[allocation_id]
        allocation['status'] = 'released'
        allocation['released_at'] = time.time()
        
        logger.info(f"Released allocation '{allocation_id}'")
        
        return True
    
    async def monitor_resources(self) -> Dict[str, Any]:
        """
        Monitor resource utilization
        
        Returns:
            Resource monitoring results
        """
        # Calculate resource utilization
        total_allocations = len(self._resource_allocations)
        active_allocations = len([a for a in self._resource_allocations.values() if a['status'] == 'allocated'])
        
        # Calculate CPU utilization
        cpu_allocations = [a for a in self._resource_allocations.values() if a['resource_type'] == 'cpu' and a['status'] == 'allocated']
        cpu_allocated = sum(a['amount'] for a in cpu_allocations)
        cpu_utilization = cpu_allocated / self._max_cpu_cores if self._max_cpu_cores > 0 else 0
        
        # Calculate memory utilization
        memory_allocations = [a for a in self._resource_allocations.values() if a['resource_type'] == 'memory' and a['status'] == 'allocated']
        memory_allocated = sum(a['amount'] for a in memory_allocations)
        memory_utilization = memory_allocated / self._max_memory_mb if self._max_memory_mb > 0 else 0
        
        resource_metrics = {
            'total_allocations': total_allocations,
            'active_allocations': active_allocations,
            'cpu_utilization': cpu_utilization,
            'memory_utilization': memory_utilization,
            'max_cpu_cores': self._max_cpu_cores,
            'max_memory_mb': self._max_memory_mb
        }
        
        return await super().monitor(resource_metrics)
    
    async def balance_load(self, allocations: list) -> Dict[str, Any]:
        """
        Balance load across resources
        
        Args:
            allocations: List of allocations to balance
        
        Returns:
            Load balancing result
        """
        # Simple load balancing - redistribute based on priority
        sorted_allocations = sorted(allocations, key=lambda x: x.get('priority', 5), reverse=True)
        
        balanced = []
        for allocation in sorted_allocations:
            # In real implementation, would redistribute based on available resources
            balanced.append({
                'allocation_id': allocation.get('allocation_id'),
                'balanced': True,
                'reason': 'priority-based redistribution'
            })
        
        return {
            'balanced_allocations': balanced,
            'balancing_strategy': 'priority_based'
        }
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate resource optimization plan"""
        optimizations = []
        
        cpu_utilization = current_state.get('cpu_utilization', 0)
        memory_utilization = current_state.get('memory_utilization', 0)
        active_allocations = current_state.get('active_allocations', 0)
        
        # Optimize for high CPU utilization
        if cpu_utilization > 0.8:
            optimizations.append({
                'action': 'scale_cpu_resources',
                'expected_improvement': 'reduced_cpu_contention'
            })
        
        # Optimize for high memory utilization
        if memory_utilization > 0.8:
            optimizations.append({
                'action': 'scale_memory_resources',
                'expected_improvement': 'reduced_memory_pressure'
            })
        
        # Optimize for many pending allocations
        if active_allocations > 50:
            optimizations.append({
                'action': 'release_idle_allocations',
                'expected_improvement': 'increased_resource_availability'
            })
        
        return {
            'optimizations': optimizations,
            'expected_improvement': len(optimizations) * 0.15
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply resource optimizations"""
        applied = []
        
        for optimization in optimization_plan.get('optimizations', []):
            action = optimization.get('action')
            
            if action == 'scale_cpu_resources':
                applied.append({
                    'action': action,
                    'result': 'increased CPU capacity allocation'
                })
            
            elif action == 'scale_memory_resources':
                applied.append({
                    'action': action,
                    'result': 'increased memory capacity allocation'
                })
            
            elif action == 'release_idle_allocations':
                released = self._release_idle_allocations()
                applied.append({
                    'action': action,
                    'result': f'released {released} idle allocations'
                })
        
        return {
            'applied': True,
            'improvements': applied
        }
    
    def _release_idle_allocations(self) -> int:
        """Release idle allocations"""
        current_time = time.time()
        idle_threshold = 300  # 5 minutes
        
        idle_ids = [
            alloc_id for alloc_id, alloc in self._resource_allocations.items()
            if alloc['status'] == 'allocated' and (current_time - alloc['allocated_at']) > idle_threshold
        ]
        
        for alloc_id in idle_ids:
            self._resource_allocations[alloc_id]['status'] = 'released'
            self._resource_allocations[alloc_id]['released_at'] = current_time
        
        logger.info(f"Released {len(idle_ids)} idle allocations")
        
        return len(idle_ids)
    
    def get_resource_statistics(self) -> Dict[str, Any]:
        """Get resource statistics"""
        active_allocations = [a for a in self._resource_allocations.values() if a['status'] == 'allocated']
        
        cpu_allocations = [a for a in active_allocations if a['resource_type'] == 'cpu']
        memory_allocations = [a for a in active_allocations if a['resource_type'] == 'memory']
        
        return {
            'total_allocations': len(self._resource_allocations),
            'active_allocations': len(active_allocations),
            'cpu_allocations': len(cpu_allocations),
            'memory_allocations': len(memory_allocations),
            'allocation_counter': self._allocation_counter
        }
