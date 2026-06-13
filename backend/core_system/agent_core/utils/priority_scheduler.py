"""
Priority Scheduler for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Priority Scheduling
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.1: สร้าง Global Request Queue
"""

import time
import threading
import heapq
import asyncio
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


class RequestPriority(str, Enum):
    """Request priority levels"""
    CRITICAL = "CRITICAL"  # Highest priority, immediate processing
    HIGH = "HIGH"  # High priority
    MEDIUM = "MEDIUM"  # Normal priority
    LOW = "LOW"  # Low priority
    BACKGROUND = "BACKGROUND"  # Lowest priority


@dataclass(order=True)
class ScheduledTask:
    """Scheduled task with priority"""
    priority: int = field(compare=True)
    created_at: float = field(compare=True)
    deadline: Optional[float] = field(default=None, compare=True)
    task_id: str = field(compare=False)
    callback: Callable = field(compare=False)
    data: Dict[str, Any] = field(default_factory=dict, compare=False)
    retry_count: int = field(default=0, compare=False)
    max_retries: int = field(default=3, compare=False)
    
    def __post_init__(self):
        if self.deadline is None:
            self.deadline = float('inf')


@dataclass
class SchedulerStats:
    """Scheduler statistics"""
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    current_queue_size: int = 0
    average_wait_time: float = 0.0
    average_execution_time: float = 0.0
    tasks_by_priority: Dict[str, int] = field(default_factory=dict)


class PriorityScheduler:
    """
    Priority Scheduler for intelligent task prioritization
    
    Implements:
    - Intelligent task prioritization
    - Dynamic priority adjustment
    - Resource-aware scheduling
    - Deadline management
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self._max_concurrent_tasks = max_concurrent_tasks
        self._task_queue: List[ScheduledTask] = []
        self._running_tasks: Dict[str, ScheduledTask] = {}
        self._task_counter = 0
        
        # Thread safety
        self._queue_lock = threading.Lock()
        self._running_lock = threading.Lock()
        
        # Statistics
        self._stats = SchedulerStats()
        self._wait_times: List[float] = []
        self._execution_times: List[float] = []
        
        # Resource monitoring
        self._cpu_usage = 0.0
        self._memory_usage = 0.0
        self._last_resource_check = 0.0
        
        logger.info(f"PriorityScheduler initialized with max_concurrent_tasks={max_concurrent_tasks}")
    
    def submit_task(
        self,
        task_id: str,
        callback: Callable,
        data: Dict[str, Any],
        priority: RequestPriority = RequestPriority.MEDIUM,
        deadline: Optional[float] = None,
        max_retries: int = 3
    ) -> bool:
        """
        Submit a task to the scheduler
        
        Args:
            task_id: Unique task identifier
            callback: Function to execute
            data: Task data
            priority: Task priority level
            deadline: Optional deadline timestamp
            max_retries: Maximum retry attempts
        
        Returns:
            True if task was submitted successfully
        """
        # Convert priority to numeric value (lower = higher priority)
        priority_value = self._priority_to_value(priority)
        
        task = ScheduledTask(
            priority=priority_value,
            created_at=time.time(),
            deadline=deadline,
            task_id=task_id,
            callback=callback,
            data=data,
            max_retries=max_retries
        )
        
        with self._queue_lock:
            heapq.heappush(self._task_queue, task)
            self._stats.total_tasks += 1
            self._stats.current_queue_size = len(self._task_queue)
            
            # Update priority statistics
            priority_name = priority.value
            self._stats.tasks_by_priority[priority_name] = \
                self._stats.tasks_by_priority.get(priority_name, 0) + 1
        
        logger.debug(f"Task {task_id} submitted with priority {priority}")
        return True
    
    def _priority_to_value(self, priority: RequestPriority) -> int:
        """Convert priority enum to numeric value"""
        priority_map = {
            RequestPriority.CRITICAL: 0,
            RequestPriority.HIGH: 1,
            RequestPriority.MEDIUM: 2,
            RequestPriority.LOW: 3,
            RequestPriority.BACKGROUND: 4
        }
        return priority_map.get(priority, 2)
    
    def get_next_task(self) -> Optional[ScheduledTask]:
        """
        Get the next task to execute based on priority and resources
        
        Returns:
            Next task to execute, or None if no task available
        """
        with self._queue_lock:
            if not self._task_queue:
                return None
            
            # Check if we can start a new task based on resources
            if len(self._running_tasks) >= self._max_concurrent_tasks:
                return None
            
            # Check resource availability
            if not self._has_sufficient_resources():
                return None
            
            # Get the highest priority task
            task = heapq.heappop(self._task_queue)
            self._stats.current_queue_size = len(self._task_queue)
            
            # Adjust priority dynamically based on deadline
            task = self._adjust_priority_for_deadline(task)
            
            return task
    
    def _has_sufficient_resources(self) -> bool:
        """Check if system has sufficient resources for a new task"""
        current_time = time.time()
        
        # Update resource usage every 5 seconds
        if current_time - self._last_resource_check > 5:
            self._update_resource_usage()
            self._last_resource_check = current_time
        
        # Allow tasks if CPU < 80% and memory < 80%
        return self._cpu_usage < 80.0 and self._memory_usage < 80.0
    
    def _update_resource_usage(self) -> None:
        """Update resource usage statistics"""
        try:
            import psutil
            self._cpu_usage = psutil.cpu_percent(interval=1)
            memory_info = psutil.virtual_memory()
            self._memory_usage = memory_info.percent
        except ImportError:
            # If psutil is not available, assume resources are available
            self._cpu_usage = 50.0
            self._memory_usage = 50.0
        except Exception as e:
            logger.warning(f"Error updating resource usage: {e}")
            self._cpu_usage = 50.0
            self._memory_usage = 50.0
    
    def _adjust_priority_for_deadline(self, task: ScheduledTask) -> ScheduledTask:
        """
        Dynamically adjust task priority based on deadline
        
        Args:
            task: Task to adjust
        
        Returns:
            Adjusted task
        """
        if task.deadline is None or task.deadline == float('inf'):
            return task
        
        current_time = time.time()
        time_until_deadline = task.deadline - current_time
        
        # If deadline is approaching (less than 30 seconds), boost priority
        if time_until_deadline < 30:
            # Boost to CRITICAL or HIGH
            if task.priority > 1:
                task.priority = 1
                logger.debug(f"Task {task.task_id} priority boosted due to approaching deadline")
        elif time_until_deadline < 60:
            # Boost to at least MEDIUM
            if task.priority > 2:
                task.priority = 2
                logger.debug(f"Task {task.task_id} priority boosted due to deadline")
        
        return task
    
    async def execute_task(self, task: ScheduledTask) -> Any:
        """
        Execute a task
        
        Args:
            task: Task to execute
        
        Returns:
            Task result
        """
        start_time = time.time()
        wait_time = start_time - task.created_at
        
        # Mark task as running
        with self._running_lock:
            self._running_tasks[task.task_id] = task
        
        try:
            # Execute the callback
            if asyncio.iscoroutinefunction(task.callback):
                result = await task.callback(task.data)
            else:
                result = task.callback(task.data)
            
            # Update statistics
            execution_time = time.time() - start_time
            self._stats.completed_tasks += 1
            self._wait_times.append(wait_time)
            self._execution_times.append(execution_time)
            
            # Keep only last 100 measurements
            if len(self._wait_times) > 100:
                self._wait_times = self._wait_times[-100:]
            if len(self._execution_times) > 100:
                self._execution_times = self._execution_times[-100:]
            
            # Update averages
            self._stats.average_wait_time = sum(self._wait_times) / len(self._wait_times)
            self._stats.average_execution_time = sum(self._execution_times) / len(self._execution_times)
            
            logger.debug(f"Task {task.task_id} completed in {execution_time:.2f}s")
            
            return result
        
        except Exception as e:
            logger.error(f"Task {task.task_id} failed: {e}")
            self._stats.failed_tasks += 1
            
            # Retry logic
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                logger.info(f"Retrying task {task.task_id} (attempt {task.retry_count}/{task.max_retries})")
                self.submit_task(
                    task.task_id,
                    task.callback,
                    task.data,
                    RequestPriority.MEDIUM,  # Lower priority on retry
                    task.deadline,
                    task.max_retries
                )
            
            raise None
        
        finally:
            # Remove from running tasks
            with self._running_lock:
                if task.task_id in self._running_tasks:
                    del self._running_tasks[task.task_id]
    
    def get_stats(self) -> SchedulerStats:
        """Get scheduler statistics"""
        return self._stats
    
    def get_queue_status(self) -> Dict[str, Any]:
        """
        Get current queue status
        
        Returns:
            Dictionary with queue status information
        """
        with self._queue_lock:
            return {
                "queue_size": len(self._task_queue),
                "running_tasks": len(self._running_tasks),
                "max_concurrent_tasks": self._max_concurrent_tasks,
                "cpu_usage": self._cpu_usage,
                "memory_usage": self._memory_usage,
                "tasks_by_priority": self._stats.tasks_by_priority.copy()
            }
    
    def get_overdue_tasks(self) -> List[str]:
        """
        Get list of overdue tasks
        
        Returns:
            List of task IDs that have exceeded their deadline
        """
        current_time = time.time()
        overdue_tasks = []
        
        with self._queue_lock:
            for task in self._task_queue:
                if task.deadline and task.deadline < current_time:
                    overdue_tasks.append(task.task_id)
        
        return overdue_tasks
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a task from the queue
        
        Args:
            task_id: Task ID to cancel
        
        Returns:
            True if task was cancelled
        """
        with self._queue_lock:
            # Find and remove the task
            for i, task in enumerate(self._task_queue):
                if task.task_id == task_id:
                    self._task_queue.pop(i)
                    heapq.heapify(self._task_queue)
                    self._stats.current_queue_size = len(self._task_queue)
                    logger.info(f"Task {task_id} cancelled")
                    return True
        
        return False
    
    def clear_queue(self) -> int:
        """
        Clear all tasks from the queue
        
        Returns:
            Number of tasks cleared
        """
        with self._queue_lock:
            count = len(self._task_queue)
            self._task_queue.clear()
            self._stats.current_queue_size = 0
            logger.info(f"Cleared {count} tasks from queue")
            return count
    
    def reset(self) -> None:
        """Reset scheduler state"""
        with self._queue_lock:
            self._task_queue.clear()
        
        with self._running_lock:
            self._running_tasks.clear()
        
        self._stats = SchedulerStats()
        self._wait_times.clear()
        self._execution_times.clear()
        
        logger.info("PriorityScheduler reset")
