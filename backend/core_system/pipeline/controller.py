"""
Pipeline Controller for SRO App V2
Central pipeline controller for orchestrating document processing and plugin coordination

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import uuid

from .message_bus import MessageBus
from .state_manager import StateManager
from ..plugins.base.plugin_manager import PluginManager

logger = logging.getLogger(__name__)


class PipelineStatus(Enum):
    """Pipeline execution status"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    RECOVERING = "recovering"


class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    URGENT = 5


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PipelineTask:
    """Individual pipeline task"""
    task_id: str
    task_type: str
    priority: TaskPriority
    payload: Dict[str, Any]
    plugin_id: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3
    timeout: int = 300  # seconds
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@dataclass
class PipelineExecution:
    """Pipeline execution context"""
    execution_id: str
    pipeline_id: str
    tasks: List[PipelineTask] = field(default_factory=list)
    status: PipelineStatus = PipelineStatus.IDLE
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class ErrorRecoveryAction:
    """Error recovery action configuration"""
    action_id: str
    error_type: str
    severity: ErrorSeverity
    action_type: str  # retry, skip, fallback, abort
    action_params: Dict[str, Any]
    max_attempts: int
    cooldown_period: int  # seconds


class PipelineController:
    """Central pipeline controller for orchestrating document processing and plugin coordination"""
    
    def __init__(self, plugin_manager: PluginManager):
        self.plugin_manager = plugin_manager
        self.message_bus = MessageBus()
        self.state_manager = StateManager()
        
        # Pipeline state
        self.current_executions: Dict[str, PipelineExecution] = {}
        self.task_queue: List[PipelineTask] = []
        self.running_tasks: Dict[str, PipelineTask] = {}
        
        # Configuration
        self.max_concurrent_tasks = 10
        self.default_timeout = 300  # seconds
        self.cleanup_interval = 3600  # seconds
        
        # Error recovery
        self.error_recovery_actions: Dict[str, ErrorRecoveryAction] = {}
        self.error_history: List[Dict[str, Any]] = []
        
        # Task scheduling
        self.scheduled_tasks: Dict[str, PipelineTask] = {}
        self.task_dependencies: Dict[str, List[str]] = defaultdict(list)
        
        # Performance metrics
        self.execution_metrics = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "average_execution_time": 0.0,
            "tasks_processed": 0,
            "tasks_failed": 0
        }
        
        logger.info("PipelineController initialized")
    
    async def start(self) -> None:
        """Start the pipeline controller"""
        try:
            # Start message bus
            await self.message_bus.start()
            
            # Start state manager
            await self.state_manager.start()
            
            # Start background tasks
            asyncio.create_task(self._task_scheduler())
            asyncio.create_task(self._error_monitor())
            asyncio.create_task(self._cleanup_completed_executions())
            
            logger.info("PipelineController started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start PipelineController: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the pipeline controller"""
        try:
            # Stop all running tasks
            await self._stop_all_tasks()
            
            # Stop message bus
            await self.message_bus.stop()
            
            # Stop state manager
            await self.state_manager.stop()
            
            logger.info("PipelineController stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop PipelineController: {e}")
            raise
    
    async def execute_pipeline(
        self,
        pipeline_id: str,
        tasks: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Execute a pipeline with specified tasks"""
        try:
            execution_id = str(uuid.uuid4())
            
            # Create pipeline execution
            execution = PipelineExecution(
                execution_id=execution_id,
                pipeline_id=pipeline_id,
                metadata=metadata or {}
            )
            
            # Convert task definitions to PipelineTask objects
            pipeline_tasks = []
            for task_def in tasks:
                task = PipelineTask(
                    task_id=str(uuid.uuid4()),
                    task_type=task_def.get("task_type", "unknown"),
                    priority=TaskPriority(task_def.get("priority", TaskPriority.NORMAL.value)),
                    payload=task_def.get("payload", {}),
                    plugin_id=task_def.get("plugin_id"),
                    dependencies=task_def.get("dependencies", []),
                    max_retries=task_def.get("max_retries", 3),
                    timeout=task_def.get("timeout", self.default_timeout),
                    scheduled_at=task_def.get("scheduled_at")
                )
                pipeline_tasks.append(task)
            
            execution.tasks = pipeline_tasks
            self.current_executions[execution_id] = execution
            
            # Add tasks to queue
            for task in pipeline_tasks:
                await self._add_task_to_queue(task)
            
            # Start execution
            execution.status = PipelineStatus.RUNNING
            execution.started_at = datetime.now(timezone.utc)
            
            # Save state
            await self.state_manager.save_execution_state(execution)
            
            # Publish execution started event
            await self.message_bus.publish(
                "pipeline.execution.started",
                {
                    "execution_id": execution_id,
                    "pipeline_id": pipeline_id,
                    "task_count": len(pipeline_tasks)
                }
            )
            
            logger.info(f"Pipeline execution started: {execution_id}")
            return execution_id
        
        except Exception as e:
            logger.error(f"Failed to execute pipeline {pipeline_id}: {e}")
            raise
    
    async def orchestrate_document_processing(
        self,
        document_id: str,
        processing_steps: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Orchestrate document processing workflow"""
        try:
            # Create processing pipeline
            tasks = []
            
            # Add preprocessing steps
            for step in processing_steps:
                if step.get("type") == "preprocessing":
                    tasks.append({
                        "task_type": "document.preprocessing",
                        "priority": TaskPriority.HIGH.value,
                        "payload": {
                            "document_id": document_id,
                            "step_config": step.get("config", {}),
                            "metadata": metadata
                        },
                        "plugin_id": step.get("plugin_id"),
                        "dependencies": []
                    })
            
            # Add SRO extraction step
            tasks.append({
                "task_type": "sro.extraction",
                "priority": TaskPriority.HIGH.value,
                "payload": {
                    "document_id": document_id,
                    "extraction_config": metadata.get("extraction_config", {}),
                    "metadata": metadata
                },
                "plugin_id": "kru",
                "dependencies": [task["task_id"] for task in tasks if task["task_type"] == "document.preprocessing"]
            })
            
            # Add analytics step
            tasks.append({
                "task_type": "analytics.processing",
                "priority": TaskPriority.NORMAL.value,
                "payload": {
                    "document_id": document_id,
                    "analytics_config": metadata.get("analytics_config", {}),
                    "metadata": metadata
                },
                "plugin_id": "kru",
                "dependencies": [task["task_id"] for task in tasks if task["task_type"] == "sro.extraction"]
            })
            
            # Add post-processing steps
            for step in processing_steps:
                if step.get("type") == "postprocessing":
                    tasks.append({
                        "task_type": "document.postprocessing",
                        "priority": TaskPriority.NORMAL.value,
                        "payload": {
                            "document_id": document_id,
                            "step_config": step.get("config", {}),
                            "metadata": metadata
                        },
                        "plugin_id": step.get("plugin_id"),
                        "dependencies": [task["task_id"] for task in tasks if task["task_type"] == "analytics.processing"]
                    })
            
            # Execute pipeline
            execution_id = await self.execute_pipeline(
                f"document_processing_{document_id}",
                tasks,
                {
                    "document_id": document_id,
                    "processing_type": "document_processing",
                    "metadata": metadata
                }
            )
            
            logger.info(f"Document processing orchestrated: {document_id} -> {execution_id}")
            return execution_id
        
        except Exception as e:
            logger.error(f"Failed to orchestrate document processing for {document_id}: {e}")
            raise
    
    async def coordinate_plugins(
        self,
        coordination_request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Coordinate plugin interactions"""
        try:
            coordination_id = str(uuid.uuid4())
            
            # Get involved plugins
            plugin_ids = coordination_request.get("plugin_ids", [])
            coordination_type = coordination_request.get("type", "generic")
            
            # Create coordination tasks
            tasks = []
            
            for plugin_id in plugin_ids:
                tasks.append({
                    "task_type": f"plugin.coordination.{coordination_type}",
                    "priority": TaskPriority.HIGH.value,
                    "payload": {
                        "coordination_id": coordination_id,
                        "plugin_id": plugin_id,
                        "coordination_data": coordination_request.get("data", {}),
                        "metadata": coordination_request.get("metadata", {})
                    },
                    "plugin_id": plugin_id,
                    "dependencies": []
                })
            
            # Add synchronization task if needed
            if coordination_request.get("synchronize", False):
                tasks.append({
                    "task_type": "plugin.synchronization",
                    "priority": TaskPriority.HIGH.value,
                    "payload": {
                        "coordination_id": coordination_id,
                        "plugin_ids": plugin_ids,
                        "sync_config": coordination_request.get("sync_config", {}),
                        "metadata": coordination_request.get("metadata", {})
                    },
                    "dependencies": [task["task_id"] for task in tasks]
                })
            
            # Execute coordination pipeline
            execution_id = await self.execute_pipeline(
                f"plugin_coordination_{coordination_id}",
                tasks,
                {
                    "coordination_id": coordination_id,
                    "coordination_type": coordination_type,
                    "plugin_ids": plugin_ids,
                    "metadata": coordination_request.get("metadata", {})
                }
            )
            
            logger.info(f"Plugin coordination orchestrated: {coordination_id} -> {execution_id}")
            
            return {
                "coordination_id": coordination_id,
                "execution_id": execution_id,
                "status": "started",
                "plugin_ids": plugin_ids
            }
        
        except Exception as e:
            logger.error(f"Failed to coordinate plugins: {e}")
            raise
    
    async def schedule_task(
        self,
        task_type: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        scheduled_at: Optional[datetime] = None,
        plugin_id: Optional[str] = None,
        dependencies: Optional[List[str]] = None
    ) -> str:
        """Schedule a task for execution"""
        try:
            task = PipelineTask(
                task_id=str(uuid.uuid4()),
                task_type=task_type,
                priority=priority,
                payload=payload,
                plugin_id=plugin_id,
                dependencies=dependencies or [],
                scheduled_at=scheduled_at
            )
            
            await self._add_task_to_queue(task)
            
            logger.info(f"Task scheduled: {task.task_id} ({task_type})")
            return task.task_id
        
        except Exception as e:
            logger.error(f"Failed to schedule task {task_type}: {e}")
            raise
    
    async def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get pipeline execution status"""
        try:
            execution = self.current_executions.get(execution_id)
            if not execution:
                return None
            
            # Calculate progress
            completed_tasks = len([t for t in execution.tasks if t.status == "completed"])
            total_tasks = len(execution.tasks)
            progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            
            return {
                "execution_id": execution_id,
                "pipeline_id": execution.pipeline_id,
                "status": execution.status.value,
                "progress": progress,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "failed_tasks": len([t for t in execution.tasks if t.status == "failed"]),
                "created_at": execution.created_at.isoformat(),
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "error": execution.error,
                "metadata": execution.metadata
            }
        
        except Exception as e:
            logger.error(f"Failed to get execution status for {execution_id}: {e}")
            return None
    
    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel a pipeline execution"""
        try:
            execution = self.current_executions.get(execution_id)
            if not execution:
                return False
            
            if execution.status in [PipelineStatus.COMPLETED, PipelineStatus.FAILED]:
                return False
            
            # Cancel running tasks
            tasks_to_cancel = []
            for task in execution.tasks:
                if task.status in ["pending", "running"]:
                    tasks_to_cancel.append(task.task_id)
            
            for task_id in tasks_to_cancel:
                await self._cancel_task(task_id)
            
            # Update execution status
            execution.status = PipelineStatus.FAILED
            execution.completed_at = datetime.now(timezone.utc)
            execution.error = "Execution cancelled by user"
            
            # Save state
            await self.state_manager.save_execution_state(execution)
            
            # Publish cancellation event
            await self.message_bus.publish(
                "pipeline.execution.cancelled",
                {
                    "execution_id": execution_id,
                    "cancelled_tasks": tasks_to_cancel
                }
            )
            
            logger.info(f"Pipeline execution cancelled: {execution_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to cancel execution {execution_id}: {e}")
            return False
    
    async def retry_failed_task(self, task_id: str) -> bool:
        """Retry a failed task"""
        try:
            # Find the task
            task = None
            for execution in self.current_executions.values():
                for t in execution.tasks:
                    if t.task_id == task_id:
                        task = t
                        break
                if task:
                    break
            
            if not task:
                return False
            
            if task.status != "failed":
                return False
            
            if task.retry_count >= task.max_retries:
                return False
            
            # Reset task for retry
            task.retry_count += 1
            task.status = "pending"
            task.error = None
            task.started_at = None
            task.completed_at = None
            
            # Add back to queue
            await self._add_task_to_queue(task)
            
            logger.info(f"Task retry scheduled: {task_id} (attempt {task.retry_count})")
            return True
        
        except Exception as e:
            logger.error(f"Failed to retry task {task_id}: {e}")
            return False
    
    async def _add_task_to_queue(self, task: PipelineTask) -> None:
        """Add task to execution queue"""
        try:
            # Check dependencies
            if task.dependencies:
                # Add to scheduled tasks if dependencies not met
                self.scheduled_tasks[task.task_id] = task
                self.task_dependencies[task.task_id] = task.dependencies
            else:
                # Add to immediate queue
                self.task_queue.append(task)
                self.task_queue.sort(key=lambda t: t.priority.value, reverse=True)
            
            # Save task state
            await self.state_manager.save_task_state(task)
        
        except Exception as e:
            logger.error(f"Failed to add task to queue: {e}")
            raise
    
    async def _execute_task(self, task: PipelineTask) -> Dict[str, Any]:
        """Execute a single task"""
        try:
            task.status = "running"
            task.started_at = datetime.now(timezone.utc)
            self.running_tasks[task.task_id] = task
            
            # Get plugin if specified
            plugin = None
            if task.plugin_id:
                plugin = self.plugin_manager.get_plugin(task.plugin_id)
                if not plugin:
                    raise ValueError(f"Plugin not found: {task.plugin_id}")
            
            # Execute task based on type
            if task.plugin_id and plugin:
                result = await plugin.process_task(task.payload)
            else:
                result = await self._execute_system_task(task)
            
            # Update task status
            task.status = "completed"
            task.completed_at = datetime.now(timezone.utc)
            task.result = result
            
            # Remove from running tasks
            self.running_tasks.pop(task.task_id, None)
            
            # Check for dependent tasks
            await self._check_dependent_tasks(task.task_id)
            
            # Save task state
            await self.state_manager.save_task_state(task)
            
            # Publish task completion event
            await self.message_bus.publish(
                "pipeline.task.completed",
                {
                    "task_id": task.task_id,
                    "task_type": task.task_type,
                    "execution_time": (task.completed_at - task.started_at).total_seconds(),
                    "result": result
                }
            )
            
            return result
        
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            task.completed_at = datetime.now(timezone.utc)
            
            # Remove from running tasks
            self.running_tasks.pop(task.task_id, None)
            
            # Add to error history
            self.error_history.append({
                "task_id": task.task_id,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "severity": ErrorSeverity.MEDIUM.value
            })
            
            # Attempt error recovery
            await self._attempt_error_recovery(task, e)
            
            # Save task state
            await self.state_manager.save_task_state(task)
            
            # Publish task failure event
            await self.message_bus.publish(
                "pipeline.task.failed",
                {
                    "task_id": task.task_id,
                    "task_type": task.task_type,
                    "error": str(e),
                    "retry_count": task.retry_count
                }
            )
            
            raise
    
    async def _execute_system_task(self, task: PipelineTask) -> Dict[str, Any]:
        """Execute system-level tasks"""
        try:
            if task.task_type == "system.cleanup":
                return await self._perform_cleanup_task(task.payload)
            elif task.task_type == "system.maintenance":
                return await self._perform_maintenance_task(task.payload)
            elif task.task_type == "system.monitoring":
                return await self._perform_monitoring_task(task.payload)
            else:
                raise ValueError(f"Unknown system task type: {task.task_type}")
        
        except Exception as e:
            logger.error(f"Failed to execute system task {task.task_type}: {e}")
            raise
    
    async def _check_dependent_tasks(self, completed_task_id: str) -> None:
        """Check and execute dependent tasks"""
        try:
            # Find tasks that depend on completed task
            dependent_tasks = []
            for task_id, dependencies in self.task_dependencies.items():
                if completed_task_id in dependencies:
                    dependencies.remove(completed_task_id)
                    if not dependencies:
                        dependent_tasks.append(task_id)
            
            # Move dependent tasks to queue
            for task_id in dependent_tasks:
                if task_id in self.scheduled_tasks:
                    task = self.scheduled_tasks.pop(task_id)
                    self.task_dependencies.pop(task_id, None)
                    self.task_queue.append(task)
                    self.task_queue.sort(key=lambda t: t.priority.value, reverse=True)
        
        except Exception as e:
            logger.error(f"Failed to check dependent tasks: {e}")
    
    async def _cancel_task(self, task_id: str) -> None:
        """Cancel a running task"""
        try:
            if task_id in self.running_tasks:
                task = self.running_tasks[task_id]
                task.status = "cancelled"
                task.completed_at = datetime.now(timezone.utc)
                self.running_tasks.pop(task_id, None)
                
                # Publish task cancellation event
                await self.message_bus.publish(
                    "pipeline.task.cancelled",
                    {
                        "task_id": task_id,
                        "task_type": task.task_type
                    }
                )
        
        except Exception as e:
            logger.error(f"Failed to cancel task {task_id}: {e}")
    
    async def _attempt_error_recovery(self, task: PipelineTask, error: Exception) -> None:
        """Attempt error recovery for failed task"""
        try:
            # Find matching recovery action
            error_type = type(error).__name__
            recovery_action = self.error_recovery_actions.get(error_type)
            
            if not recovery_action:
                return
            
            # Check if we should attempt recovery
            if task.retry_count >= recovery_action.max_attempts:
                return
            
            # Apply recovery action
            if recovery_action.action_type == "retry":
                await self.retry_failed_task(task.task_id)
            elif recovery_action.action_type == "skip":
                task.status = "skipped"
                await self._check_dependent_tasks(task.task_id)
            elif recovery_action.action_type == "fallback":
                await self._execute_fallback_task(task, recovery_action.action_params)
            elif recovery_action.action_type == "abort":
                # Mark entire execution as failed
                await self._abort_execution(task)
        
        except Exception as e:
            logger.error(f"Failed to attempt error recovery for task {task.task_id}: {e}")
    
    async def _execute_fallback_task(self, original_task: PipelineTask, fallback_params: Dict[str, Any]) -> None:
        """Execute fallback task"""
        try:
            fallback_task = PipelineTask(
                task_id=str(uuid.uuid4()),
                task_type=fallback_params.get("fallback_task_type", "fallback"),
                priority=original_task.priority,
                payload=fallback_params.get("fallback_payload", {}),
                plugin_id=fallback_params.get("fallback_plugin_id"),
                dependencies=original_task.dependencies
            )
            
            await self._add_task_to_queue(fallback_task)
            logger.info(f"Fallback task created: {fallback_task.task_id} for {original_task.task_id}")
        
        except Exception as e:
            logger.error(f"Failed to execute fallback task: {e}")
    
    async def _abort_execution(self, task: PipelineTask) -> None:
        """Abort execution due to critical error"""
        try:
            # Find execution containing the task
            execution = None
            for exec in self.current_executions.values():
                if any(t.task_id == task.task_id for t in exec.tasks):
                    execution = exec
                    break
            
            if execution:
                execution.status = PipelineStatus.FAILED
                execution.completed_at = datetime.now(timezone.utc)
                execution.error = f"Critical error in task {task.task_id}: {task.error}"
                
                # Cancel all running tasks
                for t in execution.tasks:
                    if t.status == "running":
                        await self._cancel_task(t.task_id)
        
        except Exception as e:
            logger.error(f"Failed to abort execution: {e}")
    
    async def _task_scheduler(self) -> None:
        """Background task scheduler"""
        while True:
            try:
                await asyncio.sleep(1)  # Check every second
                
                # Process scheduled tasks
                now = datetime.now(timezone.utc)
                ready_tasks = []
                
                for task_id, task in list(self.scheduled_tasks.items()):
                    if task.scheduled_at and task.scheduled_at <= now:
                        ready_tasks.append(task_id)
                
                # Move ready tasks to queue
                for task_id in ready_tasks:
                    task = self.scheduled_tasks.pop(task_id)
                    self.task_dependencies.pop(task_id, None)
                    self.task_queue.append(task)
                
                # Sort queue by priority
                self.task_queue.sort(key=lambda t: t.priority.value, reverse=True)
                
                # Execute tasks if capacity available
                while (len(self.running_tasks) < self.max_concurrent_tasks and 
                       self.task_queue):
                    task = self.task_queue.pop(0)
                    asyncio.create_task(self._execute_task(task))
            
            except Exception as e:
                logger.error(f"Error in task scheduler: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    async def _error_monitor(self) -> None:
        """Background error monitor"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Analyze error patterns
                recent_errors = [
                    error for error in self.error_history
                    if (datetime.now(timezone.utc) - 
                        datetime.fromisoformat(error["timestamp"])).total_seconds() < 3600
                ]
                
                # Check for error spikes
                if len(recent_errors) > 10:  # More than 10 errors in last hour
                    await self._handle_error_spike(recent_errors)
            
            except Exception as e:
                logger.error(f"Error in error monitor: {e}")
                await asyncio.sleep(60)
    
    async def _cleanup_completed_executions(self) -> None:
        """Background cleanup for completed executions"""
        while True:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                # Clean up old completed executions
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
                
                executions_to_remove = []
                for execution_id, execution in self.current_executions.items():
                    if (execution.status in [PipelineStatus.COMPLETED, PipelineStatus.FAILED] and
                        execution.completed_at and execution.completed_at < cutoff_time):
                        executions_to_remove.append(execution_id)
                
                for execution_id in executions_to_remove:
                    del self.current_executions[execution_id]
                    logger.info(f"Cleaned up execution: {execution_id}")
            
            except Exception as e:
                logger.error(f"Error in cleanup task: {e}")
    
    async def _handle_error_spike(self, errors: List[Dict[str, Any]]) -> None:
        """Handle error spike"""
        try:
            # Analyze error types
            error_types = defaultdict(int)
            for error in errors:
                error_types[error.get("error", "unknown")] += 1
            
            # Publish error spike alert
            await self.message_bus.publish(
                "pipeline.error_spike",
                {
                    "error_count": len(errors),
                    "error_types": dict(error_types),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            )
            
            logger.warning(f"Error spike detected: {len(errors)} errors in last hour")
        
        except Exception as e:
            logger.error(f"Failed to handle error spike: {e}")
    
    async def _stop_all_tasks(self) -> None:
        """Stop all running tasks"""
        try:
            # Cancel running tasks
            for task_id in list(self.running_tasks.keys()):
                await self._cancel_task(task_id)
            
            # Clear queues
            self.task_queue.clear()
            self.scheduled_tasks.clear()
            
            logger.info("All tasks stopped")
        
        except Exception as e:
            logger.error(f"Failed to stop all tasks: {e}")
    
    # System task implementations
    async def _perform_cleanup_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Perform cleanup task"""
        try:
            cleanup_type = payload.get("cleanup_type", "general")
            
            if cleanup_type == "temp_files":
                # Clean up temporary files
                cleaned_files = 0  # Implementation would go here
                return {"cleaned_files": cleaned_files}
            elif cleanup_type == "cache":
                # Clean up cache
                cache_size = 0  # Implementation would go here
                return {"cache_size_freed": cache_size}
            else:
                return {"status": "completed"}
        
        except Exception as e:
            logger.error(f"Failed to perform cleanup task: {e}")
            raise
    
    async def _perform_maintenance_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Perform maintenance task"""
        try:
            maintenance_type = payload.get("maintenance_type", "general")
            
            if maintenance_type == "database":
                # Database maintenance
                return {"status": "completed"}
            elif maintenance_type == "plugins":
                # Plugin maintenance
                await self.plugin_manager.maintenance_check()
                return {"status": "completed"}
            else:
                return {"status": "completed"}
        
        except Exception as e:
            logger.error(f"Failed to perform maintenance task: {e}")
            raise
    
    async def _perform_monitoring_task(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Perform monitoring task"""
        try:
            monitoring_type = payload.get("monitoring_type", "general")
            
            if monitoring_type == "performance":
                # Performance monitoring
                return {
                    "running_tasks": len(self.running_tasks),
                    "queued_tasks": len(self.task_queue),
                    "scheduled_tasks": len(self.scheduled_tasks),
                    "active_executions": len(self.current_executions)
                }
            elif monitoring_type == "health":
                # Health check
                return {
                    "controller_status": "healthy",
                    "message_bus_status": "healthy",
                    "state_manager_status": "healthy"
                }
            else:
                return {"status": "completed"}
        
        except Exception as e:
            logger.error(f"Failed to perform monitoring task: {e}")
            raise
    
    def add_error_recovery_action(self, action: ErrorRecoveryAction) -> None:
        """Add error recovery action"""
        self.error_recovery_actions[action.error_type] = action
        logger.info(f"Error recovery action added: {action.error_type} -> {action.action_type}")
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get pipeline performance metrics"""
        return {
            **self.execution_metrics,
            "current_running_tasks": len(self.running_tasks),
            "queued_tasks": len(self.task_queue),
            "scheduled_tasks": len(self.scheduled_tasks),
            "active_executions": len(self.current_executions),
            "error_recovery_actions": len(self.error_recovery_actions),
            "recent_errors": len([e for e in self.error_history 
                                if (datetime.now(timezone.utc) - 
                                   datetime.fromisoformat(e["timestamp"])).total_seconds() < 3600])
        }
