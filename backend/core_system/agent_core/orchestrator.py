"""
Multi-Agent Orchestrator for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Multi-Agent Orchestrator
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.2: สร้าง Multi-Agent Coordination
"""

import asyncio
import time
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class MultiAgentOrchestrator:
    """
    Multi-Agent Orchestrator
    
    Implements:
    - Agent communication protocols
    - Task distribution logic
    - Result aggregation
    - Conflict resolution
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self._max_concurrent_tasks = max_concurrent_tasks
        
        # Agent registry
        self._agents: Dict[str, Any] = {}
        
        # Task management
        self._active_tasks: Dict[str, Dict[str, Any]] = {}
        self._task_counter = 0
        
        # Communication protocols
        self._protocols: Dict[str, Dict[str, Any]] = {}
        
        # Result aggregation
        self._results: List[Dict[str, Any]] = []
        
        # Conflict tracking
        self._conflicts: List[Dict[str, Any]] = []
        
        logger.info(f"MultiAgentOrchestrator initialized with max_concurrent_tasks={max_concurrent_tasks}")
    
    def register_agent(self, agent_id: str, agent: Any, capabilities: Optional[Dict[str, Any]] = None) -> None:
        """
        Register an agent
        
        Args:
            agent_id: Agent identifier
            agent: Agent instance
            capabilities: Optional agent capabilities
        """
        self._agents[agent_id] = {
            'agent': agent,
            'capabilities': capabilities or {},
            'status': 'idle',
            'task_count': 0
        }
        
        logger.info(f"Registered agent '{agent_id}' with orchestrator")
    
    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister an agent
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            True if agent was unregistered
        """
        if agent_id in self._agents:
            del self._agents[agent_id]
            logger.info(f"Unregistered agent '{agent_id}'")
            return True
        return False
    
    def define_protocol(self, protocol_name: str, protocol_config: Dict[str, Any]) -> None:
        """
        Define a communication protocol
        
        Args:
            protocol_name: Protocol name
            protocol_config: Protocol configuration
        """
        self._protocols[protocol_name] = protocol_config
        logger.debug(f"Defined protocol '{protocol_name}'")
    
    async def distribute_task(
        self,
        task_data: Dict[str, Any],
        target_agents: Optional[List[str]] = None,
        protocol: Optional[str] = None
    ) -> str:
        """
        Distribute a task to agents
        
        Args:
            task_data: Task data
            target_agents: Optional list of target agent IDs
            protocol: Optional protocol to use
        
        Returns:
            Task ID
        """
        task_id = f"task_{self._task_counter}_{int(time.time())}"
        self._task_counter += 1
        
        # Select target agents
        if target_agents:
            selected_agents = [aid for aid in target_agents if aid in self._agents]
        else:
            # Select all available agents
            selected_agents = list(self._agents.keys())
        
        if not selected_agents:
            raise ValueError("No available agents for task distribution")
        
        # Create task
        task = {
            'task_id': task_id,
            'task_data': task_data,
            'target_agents': selected_agents,
            'protocol': protocol,
            'status': 'pending',
            'created_at': time.time(),
            'results': {}
        }
        
        self._active_tasks[task_id] = task
        
        logger.info(f"Distributed task '{task_id}' to {len(selected_agents)} agents")
        
        return task_id
    
    async def execute_task(self, task_id: str) -> Dict[str, Any]:
        """
        Execute a distributed task
        
        Args:
            task_id: Task identifier
        
        Returns:
            Task execution result
        """
        task = self._active_tasks.get(task_id)
        if not task:
            return {
                'success': False,
                'error': 'Task not found'
            }
        
        task['status'] = 'executing'
        
        # Execute task on each target agent
        execution_tasks = []
        for agent_id in task['target_agents']:
            execution_tasks.append(self._execute_on_agent(agent_id, task))
        
        # Wait for all executions
        results = await asyncio.gather(*execution_tasks, return_exceptions=True)
        
        # Aggregate results
        aggregated_result = await self._aggregate_results(task_id, results)
        
        # Check for conflicts
        conflicts = self._detect_conflicts(aggregated_result)
        
        # Resolve conflicts if any
        if conflicts:
            resolved_result = await self._resolve_conflicts(aggregated_result, conflicts)
            aggregated_result = resolved_result
        
        task['status'] = 'completed'
        task['results'] = aggregated_result
        task['completed_at'] = time.time()
        
        # Add to results history
        self._results.append({
            'task_id': task_id,
            'result': aggregated_result,
            'timestamp': time.time()
        })
        
        return {
            'success': True,
            'task_id': task_id,
            'result': aggregated_result,
            'conflicts_resolved': len(conflicts) if conflicts else 0
        }
    
    async def _execute_on_agent(self, agent_id: str, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute task on a specific agent
        
        Args:
            agent_id: Agent identifier
            task: Task data
        
        Returns:
            Agent execution result
        """
        agent_info = self._agents.get(agent_id)
        if not agent_info:
            return {
                'agent_id': agent_id,
                'success': False,
                'error': 'Agent not found'
            }
        
        agent = agent_info['agent']
        agent_info['status'] = 'busy'
        agent_info['task_count'] += 1
        
        try:
            # Check concurrency limit
            busy_count = sum(1 for a in self._agents.values() if a['status'] == 'busy')
            while busy_count >= self._max_concurrent_tasks:
                await asyncio.sleep(0.1)
                busy_count = sum(1 for a in self._agents.values() if a['status'] == 'busy')
            
            # Execute task (placeholder - actual implementation depends on agent interface)
            result = await self._communicate_with_agent(agent, task['task_data'], task.get('protocol'))
            
            return {
                'agent_id': agent_id,
                'success': True,
                'result': result
            }
        
        except Exception as e:
            logger.error(f"Error executing task on agent '{agent_id}': {e}")
            return {
                'agent_id': agent_id,
                'success': False,
                'error': str(e)
            }
        
        finally:
            agent_info['status'] = 'idle'
    
    async def _communicate_with_agent(
        self,
        agent: Any,
        task_data: Dict[str, Any],
        protocol: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Communicate with agent using specified protocol
        
        Args:
            agent: Agent instance
            task_data: Task data
            protocol: Optional protocol to use
        
        Returns:
            Communication result
        """
        # Placeholder for actual agent communication
        # In real implementation, would use agent's process method or custom protocol
        
        if hasattr(agent, 'process'):
            return await agent.process(task_data)
        
        return {
            'status': 'processed',
            'data': task_data
        }
    
    async def _aggregate_results(self, task_id: str, agent_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate results from multiple agents
        
        Args:
            task_id: Task identifier
            agent_results: List of agent results
        
        Returns:
            Aggregated result
        """
        successful_results = [r for r in agent_results if isinstance(r, dict) and r.get('success')]
        failed_results = [r for r in agent_results if isinstance(r, dict) and not r.get('success')]
        
        aggregated = {
            'task_id': task_id,
            'total_agents': len(agent_results),
            'successful_agents': len(successful_results),
            'failed_agents': len(failed_results),
            'agent_results': successful_results,
            'failed_results': failed_results,
            'aggregated_data': {}
        }
        
        # Simple aggregation - collect all successful results
        for result in successful_results:
            agent_id = result.get('agent_id')
            result_data = result.get('result', {})
            aggregated['aggregated_data'][agent_id] = result_data
        
        return aggregated
    
    def _detect_conflicts(self, aggregated_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect conflicts in aggregated results
        
        Args:
            aggregated_result: Aggregated results
        
        Returns:
            List of detected conflicts
        """
        conflicts = []
        agent_results = aggregated_result.get('aggregated_data', {})
        
        # Simple conflict detection - check for contradictory values
        result_values = list(agent_results.values())
        
        for i, result1 in enumerate(result_values):
            for result2 in result_values[i+1:]:
                if self._are_contradictory(result1, result2):
                    conflicts.append({
                        'agent1': list(agent_results.keys())[i],
                        'agent2': list(agent_results.keys())[result_values.index(result2)],
                        'conflict_type': 'contradiction',
                        'value1': result1,
                        'value2': result2
                    })
        
        return conflicts
    
    def _are_contradictory(self, result1: Dict[str, Any], result2: Dict[str, Any]) -> bool:
        """
        Check if two results are contradictory
        
        Args:
            result1: First result
            result2: Second result
        
        Returns:
            True if contradictory
        """
        # Simple contradiction check
        if result1 == result2:
            return False
        
        # Check for opposite boolean values
        for key in result1:
            if key in result2:
                val1 = result1[key]
                val2 = result2[key]
                if isinstance(val1, bool) and isinstance(val2, bool) and val1 != val2:
                    return True
        
        return False
    
    async def _resolve_conflicts(
        self,
        aggregated_result: Dict[str, Any],
        conflicts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Resolve conflicts in aggregated results
        
        Args:
            aggregated_result: Aggregated results
            conflicts: List of conflicts
        
        Returns:
            Resolved result
        """
        resolved = aggregated_result.copy()
        resolved['conflicts_resolved'] = []
        
        for conflict in conflicts:
            # Simple resolution: prioritize agent with lower ID
            agent1 = conflict['agent1']
            agent2 = conflict['agent2']
            
            if agent1 < agent2:
                resolved_agent = agent1
                rejected_agent = agent2
            else:
                resolved_agent = agent2
                rejected_agent = agent1
            
            # Update result to remove conflicting value from rejected agent
            resolved['aggregated_data'][rejected_agent] = {
                'conflict_resolved': True,
                'conflict_with': resolved_agent,
                'original_data': resolved['aggregated_data'][rejected_agent]
            }
            
            resolved['conflicts_resolved'].append({
                'conflict': conflict,
                'resolution': f'Prioritized {resolved_agent} over {rejected_agent}'
            })
        
        logger.info(f"Resolved {len(conflicts)} conflicts in task")
        
        return resolved
    
    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all agents"""
        return {
            agent_id: {
                'status': info['status'],
                'task_count': info['task_count'],
                'capabilities': info['capabilities']
            }
            for agent_id, info in self._agents.items()
        }
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get task status
        
        Args:
            task_id: Task identifier
        
        Returns:
            Task status or None if not found
        """
        task = self._active_tasks.get(task_id)
        if task:
            return {
                'task_id': task['task_id'],
                'status': task['status'],
                'target_agents': task['target_agents'],
                'created_at': task['created_at'],
                'completed_at': task.get('completed_at')
            }
        return None
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks"""
        return [
            self.get_task_status(task_id)
            for task_id in self._active_tasks
            if self.get_task_status(task_id)
        ]
