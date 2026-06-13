"""
Processing Coordinator for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Processing Coordinator
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class ProcessingStatus(str, Enum):
    """Processing status"""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class ProcessingTask:
    """Processing task definition"""
    task_id: str
    task_type: str
    data: Dict[str, Any]
    agent: BaseProcessingAgent
    priority: int = 5
    status: ProcessingStatus = ProcessingStatus.PENDING
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass
class ProcessingConfig:
    """Processing coordinator configuration"""
    max_concurrent_tasks: int = 10
    enable_quality_control: bool = True
    enable_performance_optimization: bool = True
    quality_threshold: float = 0.7
    timeout_seconds: int = 300


class ProcessingCoordinator:
    """
    Processing Coordinator for managing processing agents
    
    Implements:
    - Task distribution logic
    - Result aggregation
    - Quality control
    - Performance optimization
    """
    
    def __init__(self, config: Optional[ProcessingConfig] = None):
        self._config = config or ProcessingConfig()
        self._processing_agents: Dict[str, BaseProcessingAgent] = {}
        self._task_queue: List[ProcessingTask] = []
        self._active_tasks: Dict[str, ProcessingTask] = {}
        self._completed_tasks: List[ProcessingTask] = []
        self._task_counter = 0
        
        # Performance metrics
        self._metrics = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'average_processing_time': 0.0,
            'total_processing_time': 0.0
        }
        
        logger.info("ProcessingCoordinator initialized")
    
    def register_agent(self, agent: BaseProcessingAgent) -> None:
        """
        Register a processing agent
        
        Args:
            agent: Processing agent to register
        """
        self._processing_agents[agent.get_agent_id()] = agent
        logger.info(f"Registered processing agent '{agent.get_agent_id()}'")
    
    def unregister_agent(self, agent_id: str) -> bool:
        """
        Unregister a processing agent
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            True if agent was unregistered
        """
        if agent_id in self._processing_agents:
            del self._processing_agents[agent_id]
            logger.info(f"Unregistered processing agent '{agent_id}'")
            return True
        return False
    
    async def submit_task(
        self,
        task_type: str,
        data: Dict[str, Any],
        agent_id: Optional[str] = None,
        priority: int = 5
    ) -> str:
        """
        Submit a processing task
        
        Args:
            task_type: Type of task
            data: Task data
            agent_id: Optional specific agent to use
            priority: Task priority (1-10, higher is more important)
        
        Returns:
            Task ID
        """
        # Select agent
        agent = self._select_agent(task_type, agent_id)
        if not agent:
            raise ValueError(f"No suitable agent for task type '{task_type}'")
        
        # Create task
        task_id = f"task_{self._task_counter}_{int(time.time())}"
        self._task_counter += 1
        
        task = ProcessingTask(
            task_id=task_id,
            task_type=task_type,
            data=data,
            agent=agent,
            priority=priority
        )
        
        # Add to queue
        self._task_queue.append(task)
        self._metrics['total_tasks'] += 1
        
        logger.info(f"Task '{task_id}' submitted with priority {priority}")
        
        return task_id
    
    def _select_agent(self, task_type: str, agent_id: Optional[str] = None) -> Optional[BaseProcessingAgent]:
        """
        Select agent for task
        
        Args:
            task_type: Type of task
            agent_id: Optional specific agent ID
        
        Returns:
            Selected agent or None
        """
        # If specific agent requested
        if agent_id:
            return self._processing_agents.get(agent_id)
        
        # Select agent by processing type
        for agent in self._processing_agents.values():
            if agent.get_processing_type() == task_type:
                return agent
        
        # Return first available agent if no type match
        if self._processing_agents:
            return next(iter(self._processing_agents.values()))
        
        return None
    
    async def process_tasks(self) -> Dict[str, Any]:
        """
        Process all queued tasks
        
        Returns:
            Processing results summary
        """
        # Sort queue by priority (higher priority first)
        self._task_queue.sort(key=lambda x: x.priority, reverse=True)
        
        # Process tasks concurrently
        results = []
        for task in self._task_queue:
            result = await self._process_single_task(task)
            results.append(result)
        
        # Aggregate results
        aggregated_result = self._aggregate_results(results)
        
        # Quality control
        if self._config.enable_quality_control:
            aggregated_result = self._apply_quality_control(aggregated_result)
        
        # Clear queue
        self._task_queue.clear()
        
        return aggregated_result
    
    async def _process_single_task(self, task: ProcessingTask) -> Dict[str, Any]:
        """
        Process a single task
        
        Args:
            task: Task to process
        
        Returns:
            Task result
        """
        task.status = ProcessingStatus.PROCESSING
        task.started_at = time.time()
        self._active_tasks[task.task_id] = task
        
        try:
            # Check concurrency limit
            while len(self._active_tasks) >= self._config.max_concurrent_tasks:
                await asyncio.sleep(0.1)
            
            # Process with timeout
            result = await asyncio.wait_for(
                task.agent.process(task.data),
                timeout=self._config.timeout_seconds
            )
            
            task.result = result
            task.status = ProcessingStatus.COMPLETED
            task.completed_at = time.time()
            
            # Update metrics
            processing_time = task.completed_at - task.started_at
            self._update_metrics(processing_time, success=True)
            
            logger.info(f"Task '{task.task_id}' completed successfully")
            
            return {
                'task_id': task.task_id,
                'status': 'completed',
                'result': result,
                'processing_time': processing_time
            }
        
        except asyncio.TimeoutError:
            task.status = ProcessingStatus.FAILED
            task.error = "Task timeout"
            task.completed_at = time.time()
            
            processing_time = task.completed_at - task.started_at
            self._update_metrics(processing_time, success=False)
            
            logger.error(f"Task '{task.task_id}' timed out")
            
            return {
                'task_id': task.task_id,
                'status': 'failed',
                'error': 'Task timeout',
                'processing_time': processing_time
            }
        
        except Exception as e:
            task.status = ProcessingStatus.FAILED
            task.error = str(e)
            task.completed_at = time.time()
            
            processing_time = task.completed_at - task.started_at
            self._update_metrics(processing_time, success=False)
            
            logger.error(f"Task '{task.task_id}' failed: {e}")
            
            return {
                'task_id': task.task_id,
                'status': 'failed',
                'error': str(e),
                'processing_time': processing_time
            }
        
        finally:
            # Move to completed tasks
            self._completed_tasks.append(task)
            if task.task_id in self._active_tasks:
                del self._active_tasks[task.task_id]
    
    def _aggregate_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate processing results
        
        Args:
            results: List of task results
        
        Returns:
            Aggregated results
        """
        total_tasks = len(results)
        successful_tasks = len([r for r in results if r.get('status') == 'completed'])
        failed_tasks = len([r for r in results if r.get('status') == 'failed'])
        
        # Collect all results
        all_results = [r.get('result') for r in results if r.get('result')]
        
        return {
            'total_tasks': total_tasks,
            'successful_tasks': successful_tasks,
            'failed_tasks': failed_tasks,
            'success_rate': successful_tasks / total_tasks if total_tasks > 0 else 0.0,
            'results': all_results,
            'processing_time': sum(r.get('processing_time', 0.0) for r in results)
        }
    
    def _apply_quality_control(self, aggregated_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply quality control to aggregated results
        
        Args:
            aggregated_result: Aggregated results
        
        Returns:
            Quality-controlled results
        """
        results = aggregated_result.get('results', [])
        
        # Filter results by quality score
        if self._config.enable_quality_control:
            filtered_results = []
            for result in results:
                quality_score = result.get('quality_score', 1.0)
                if quality_score >= self._config.quality_threshold:
                    filtered_results.append(result)
            
            aggregated_result['results'] = filtered_results
            aggregated_result['filtered_count'] = len(results) - len(filtered_results)
        
        return aggregated_result
    
    def _update_metrics(self, processing_time: float, success: bool) -> None:
        """
        Update processing metrics
        
        Args:
            processing_time: Time taken to process
            success: Whether processing was successful
        """
        self._metrics['total_processing_time'] += processing_time
        
        if success:
            self._metrics['completed_tasks'] += 1
        else:
            self._metrics['failed_tasks'] += 1
        
        # Calculate average
        total = self._metrics['total_tasks']
        if total > 0:
            self._metrics['average_processing_time'] = \
                self._metrics['total_processing_time'] / total
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get processing metrics"""
        return self._metrics.copy()
    
    def get_status(self) -> Dict[str, Any]:
        """Get coordinator status"""
        return {
            'registered_agents': len(self._processing_agents),
            'queued_tasks': len(self._task_queue),
            'active_tasks': len(self._active_tasks),
            'completed_tasks': len(self._completed_tasks),
            'metrics': self._metrics,
            'config': {
                'max_concurrent_tasks': self._config.max_concurrent_tasks,
                'enable_quality_control': self._config.enable_quality_control,
                'quality_threshold': self._config.quality_threshold
            }
        }
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a task
        
        Args:
            task_id: Task identifier
        
        Returns:
            True if task was cancelled
        """
        # Check queue
        for i, task in enumerate(self._task_queue):
            if task.task_id == task_id:
                task.status = ProcessingStatus.CANCELLED
                self._task_queue.pop(i)
                logger.info(f"Task '{task_id}' cancelled from queue")
                return True
        
        # Check active tasks
        if task_id in self._active_tasks:
            task = self._active_tasks[task_id]
            task.status = ProcessingStatus.CANCELLED
            logger.warning(f"Task '{task_id}' cancelled during processing")
            return True
        
        return False
    
    def clear_queue(self) -> int:
        """
        Clear all queued tasks
        
        Returns:
            Number of tasks cleared
        """
        count = len(self._task_queue)
        self._task_queue.clear()
        logger.info(f"Cleared {count} tasks from queue")
        return count
    
    def reset_metrics(self) -> None:
        """Reset processing metrics"""
        self._metrics = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'average_processing_time': 0.0,
            'total_processing_time': 0.0
        }
        logger.info("Processing metrics reset")
