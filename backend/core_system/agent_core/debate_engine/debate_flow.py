"""
Debate Flow for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate Flow
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.1: สร้าง Recursive Debate Engine
"""

import asyncio
import time
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class FlowState(str, Enum):
    """Flow state"""
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    INTERRUPTED = "INTERRUPTED"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


@dataclass
class AgendaItem:
    """Agenda item for debate flow"""
    item_id: str
    title: str
    description: str
    priority: int = 5
    estimated_duration: int = 60
    status: str = "pending"
    dependencies: List[str] = field(default_factory=list)


@dataclass
class FlowMetrics:
    """Flow performance metrics"""
    total_items: int = 0
    completed_items: int = 0
    interrupted_items: int = 0
    total_duration: float = 0.0
    average_item_duration: float = 0.0


class DebateFlow:
    """
    Debate Flow Control
    
    Implements:
    - Debate flow control
    - Dynamic agenda management
    - Interruption handling
    - Flow optimization
    """
    
    def __init__(self, flow_id: str, session_id: str):
        self._flow_id = flow_id
        self._session_id = session_id
        self._state = FlowState.IDLE
        self._created_at = time.time()
        self._started_at: Optional[float] = None
        self._completed_at: Optional[float] = None
        
        # Agenda management
        self._agenda: List[AgendaItem] = []
        self._current_item_index = 0
        self._agenda_counter = 0
        
        # Flow control
        self._interruption_handlers: Dict[str, Callable] = {}
        self._flow_hooks: Dict[str, List[Callable]] = {
            'before_item': [],
            'after_item': [],
            'on_interruption': [],
            'on_completion': []
        }
        
        # Metrics
        self._metrics = FlowMetrics()
        
        logger.info(f"DebateFlow '{flow_id}' created for session '{session_id}'")
    
    def get_flow_id(self) -> str:
        """Get flow ID"""
        return self._flow_id
    
    def get_session_id(self) -> str:
        """Get session ID"""
        return self._session_id
    
    def get_state(self) -> FlowState:
        """Get flow state"""
        return self._state
    
    def set_state(self, state: FlowState) -> None:
        """
        Set flow state
        
        Args:
            state: New flow state
        """
        self._state = state
        logger.debug(f"Flow '{self._flow_id}' state changed to {state}")
    
    def add_agenda_item(
        self,
        title: str,
        description: str,
        priority: int = 5,
        estimated_duration: int = 60,
        dependencies: Optional[List[str]] = None
    ) -> str:
        """
        Add agenda item
        
        Args:
            title: Item title
            description: Item description
            priority: Item priority (1-10)
            estimated_duration: Estimated duration in seconds
            dependencies: Optional list of dependency item IDs
        
        Returns:
            Item ID
        """
        item_id = f"item_{self._agenda_counter}_{int(time.time())}"
        self._agenda_counter += 1
        
        item = AgendaItem(
            item_id=item_id,
            title=title,
            description=description,
            priority=priority,
            estimated_duration=estimated_duration,
            dependencies=dependencies or []
        )
        
        self._agenda.append(item)
        self._metrics.total_items += 1
        
        logger.debug(f"Added agenda item '{item_id}' to flow '{self._flow_id}'")
        
        return item_id
    
    def remove_agenda_item(self, item_id: str) -> bool:
        """
        Remove agenda item
        
        Args:
            item_id: Item identifier
        
        Returns:
            True if item was removed
        """
        for i, item in enumerate(self._agenda):
            if item.item_id == item_id:
                self._agenda.pop(i)
                self._metrics.total_items -= 1
                logger.debug(f"Removed agenda item '{item_id}' from flow '{self._flow_id}'")
                return True
        return False
    
    def get_agenda(self) -> List[AgendaItem]:
        """Get current agenda"""
        return self._agenda.copy()
    
    def optimize_agenda(self) -> None:
        """Optimize agenda by priority and dependencies"""
        # Sort by priority (higher priority first)
        self._agenda.sort(key=lambda x: x.priority, reverse=True)
        
        # Reorder to satisfy dependencies
        optimized = []
        processed = set()
        
        while len(optimized) < len(self._agenda):
            for item in self._agenda:
                if item.item_id in processed:
                    continue
                
                # Check if dependencies are satisfied
                dependencies_satisfied = all(
                    dep_id in processed for dep_id in item.dependencies
                )
                
                if dependencies_satisfied:
                    optimized.append(item)
                    processed.add(item.item_id)
            
            # If no progress, break to avoid infinite loop
            if len(optimized) == len(processed):
                break
        
        self._agenda = optimized
        logger.info(f"Optimized agenda for flow '{self._flow_id}'")
    
    async def start_flow(self) -> Dict[str, Any]:
        """
        Start debate flow
        
        Returns:
            Flow start result
        """
        if self._state != FlowState.IDLE:
            return {
                'success': False,
                'error': f'Cannot start flow in state {self._state}'
            }
        
        if not self._agenda:
            return {
                'success': False,
                'error': 'No agenda items to process'
            }
        
        # Optimize agenda before starting
        self.optimize_agenda()
        
        self.set_state(FlowState.RUNNING)
        self._started_at = time.time()
        
        logger.info(f"Started flow '{self._flow_id}' with {len(self._agenda)} agenda items")
        
        return {
            'success': True,
            'flow_id': self._flow_id,
            'agenda_count': len(self._agenda),
            'started_at': self._started_at
        }
    
    async def process_next_item(self) -> Dict[str, Any]:
        """
        Process next agenda item
        
        Returns:
            Item processing result
        """
        if self._state != FlowState.RUNNING:
            return {
                'success': False,
                'error': f'Cannot process item in state {self._state}'
            }
        
        if self._current_item_index >= len(self._agenda):
            await self.complete_flow()
            return {
                'success': False,
                'error': 'No more agenda items',
                'flow_completed': True
            }
        
        item = self._agenda[self._current_item_index]
        
        # Execute before item hooks
        await self._execute_hooks('before_item', item)
        
        # Process item
        start_time = time.time()
        
        try:
            # Simulate item processing
            await asyncio.sleep(0.1)  # Placeholder for actual processing
            
            item.status = "completed"
            self._metrics.completed_items += 1
            
            duration = time.time() - start_time
            self._metrics.total_duration += duration
            
            # Execute after item hooks
            await self._execute_hooks('after_item', item)
            
            self._current_item_index += 1
            
            logger.debug(f"Completed agenda item '{item.item_id}' in flow '{self._flow_id}'")
            
            return {
                'success': True,
                'item_id': item.item_id,
                'title': item.title,
                'duration': duration,
                'current_index': self._current_item_index
            }
        
        except Exception as e:
            logger.error(f"Error processing item '{item.item_id}': {e}")
            item.status = "error"
            self._metrics.interrupted_items += 1
            self.set_state(FlowState.ERROR)
            
            return {
                'success': False,
                'error': str(e),
                'item_id': item.item_id
            }
    
    async def pause_flow(self) -> bool:
        """
        Pause flow
        
        Returns:
            True if flow was paused
        """
        if self._state == FlowState.RUNNING:
            self.set_state(FlowState.PAUSED)
            logger.info(f"Paused flow '{self._flow_id}'")
            return True
        return False
    
    async def resume_flow(self) -> bool:
        """
        Resume flow
        
        Returns:
            True if flow was resumed
        """
        if self._state == FlowState.PAUSED:
            self.set_state(FlowState.RUNNING)
            logger.info(f"Resumed flow '{self._flow_id}'")
            return True
        return False
    
    async def interrupt_flow(self, reason: str = "user_interrupted") -> Dict[str, Any]:
        """
        Interrupt flow
        
        Args:
            reason: Reason for interruption
        
        Returns:
            Interruption result
        """
        if self._state not in [FlowState.RUNNING, FlowState.PAUSED]:
            return {
                'success': False,
                'error': f'Cannot interrupt flow in state {self._state}'
            }
        
        self.set_state(FlowState.INTERRUPTED)
        
        # Execute interruption hooks
        await self._execute_hooks('on_interruption', {'reason': reason})
        
        # Call interruption handler if exists
        if reason in self._interruption_handlers:
            handler = self._interruption_handlers[reason]
            await handler()
        
        logger.warning(f"Interrupted flow '{self._flow_id}' due to: {reason}")
        
        return {
            'success': True,
            'reason': reason,
            'current_item_index': self._current_item_index
        }
    
    def register_interruption_handler(self, reason: str, handler: Callable) -> None:
        """
        Register interruption handler
        
        Args:
            reason: Interruption reason
            handler: Handler function
        """
        self._interruption_handlers[reason] = handler
        logger.debug(f"Registered interruption handler for '{reason}' in flow '{self._flow_id}'")
    
    def register_hook(self, hook_name: str, handler: Callable) -> None:
        """
        Register flow hook
        
        Args:
            hook_name: Hook name (before_item, after_item, on_interruption, on_completion)
            handler: Handler function
        """
        if hook_name in self._flow_hooks:
            self._flow_hooks[hook_name].append(handler)
            logger.debug(f"Registered hook '{hook_name}' in flow '{self._flow_id}'")
    
    async def _execute_hooks(self, hook_name: str, context: Dict[str, Any]) -> None:
        """
        Execute hooks for a given hook name
        
        Args:
            hook_name: Hook name
            context: Hook context
        """
        if hook_name in self._flow_hooks:
            for hook in self._flow_hooks[hook_name]:
                try:
                    await hook(context)
                except Exception as e:
                    logger.error(f"Error executing hook '{hook_name}': {e}")
    
    async def complete_flow(self) -> Dict[str, Any]:
        """
        Complete flow
        
        Returns:
            Flow completion result
        """
        if self._state not in [FlowState.RUNNING, FlowState.PAUSED]:
            return {
                'success': False,
                'error': f'Cannot complete flow in state {self._state}'
            }
        
        self.set_state(FlowState.COMPLETED)
        self._completed_at = time.time()
        
        # Calculate average item duration
        if self._metrics.completed_items > 0:
            self._metrics.average_item_duration = (
                self._metrics.total_duration / self._metrics.completed_items
            )
        
        # Execute completion hooks
        await self._execute_hooks('on_completion', {'metrics': self._metrics})
        
        logger.info(f"Completed flow '{self._flow_id}'")
        
        return {
            'success': True,
            'flow_id': self._flow_id,
            'metrics': {
                'total_items': self._metrics.total_items,
                'completed_items': self._metrics.completed_items,
                'interrupted_items': self._metrics.interrupted_items,
                'total_duration': self._metrics.total_duration,
                'average_item_duration': self._metrics.average_item_duration
            },
            'completed_at': self._completed_at
        }
    
    def get_metrics(self) -> FlowMetrics:
        """Get flow metrics"""
        return self._metrics
    
    def get_current_item(self) -> Optional[AgendaItem]:
        """Get current agenda item"""
        if self._current_item_index < len(self._agenda):
            return self._agenda[self._current_item_index]
        return None
    
    def get_flow_summary(self) -> Dict[str, Any]:
        """Get flow summary"""
        return {
            'flow_id': self._flow_id,
            'session_id': self._session_id,
            'state': self._state.value,
            'agenda_count': len(self._agenda),
            'current_item_index': self._current_item_index,
            'metrics': {
                'total_items': self._metrics.total_items,
                'completed_items': self._metrics.completed_items,
                'interrupted_items': self._metrics.interrupted_items,
                'total_duration': self._metrics.total_duration,
                'average_item_duration': self._metrics.average_item_duration
            },
            'created_at': self._created_at,
            'started_at': self._started_at,
            'completed_at': self._completed_at
        }
