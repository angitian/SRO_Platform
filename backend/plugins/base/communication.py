"""
Plugin Communication Layer for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from collections import defaultdict, deque
import threading
import time
import pickle
from pathlib import Path

from .plugin_interface import PluginMessage

logger = logging.getLogger(__name__)


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


class MessageStatus(Enum):
    """Message delivery status"""
    PENDING = "pending"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class MessageType(Enum):
    """Message types"""
    COMMAND = "command"
    QUERY = "query"
    RESPONSE = "response"
    EVENT = "event"
    NOTIFICATION = "notification"
    ERROR = "error"
    HEARTBEAT = "heartbeat"


@dataclass
class MessageEnvelope:
    """Message envelope with metadata"""
    message: PluginMessage
    priority: MessagePriority = MessagePriority.NORMAL
    status: MessageStatus = MessageStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    delivered_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    timeout: float = 30.0
    correlation_id: Optional[str] = None
    requires_response: bool = False
    response_timeout: float = 30.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MessageRoute:
    """Message routing information"""
    pattern: str
    target_plugins: Set[str]
    priority: MessagePriority
    filters: List[Callable[[MessageEnvelope], bool]] = field(default_factory=list)
    transformers: List[Callable[[MessageEnvelope], MessageEnvelope]] = field(default_factory=list)


@dataclass
class MessageStats:
    """Message statistics"""
    total_messages: int = 0
    messages_by_type: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    messages_by_status: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    messages_by_priority: Dict[int, int] = field(default_factory=lambda: defaultdict(int))
    average_delivery_time: float = 0.0
    failed_deliveries: int = 0
    queue_sizes: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class MessageQueue:
    """Priority message queue with persistence"""
    
    def __init__(self, max_size: int = 1000, persistence_enabled: bool = False):
        self.max_size = max_size
        self.persistence_enabled = persistence_enabled
        self._queues = {
            MessagePriority.CRITICAL: deque(maxlen=max_size // 4),
            MessagePriority.HIGH: deque(maxlen=max_size // 4),
            MessagePriority.NORMAL: deque(maxlen=max_size // 2),
            MessagePriority.LOW: deque(maxlen=max_size // 4)
        }
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        
        # Persistence
        if persistence_enabled:
            self._persistence_file = Path("data/message_queue.pkl")
            self._load_from_disk()
    
    def put(self, envelope: MessageEnvelope) -> bool:
        """Add message to queue"""
        with self._lock:
            # Check if queue is full
            total_size = sum(len(q) for q in self._queues.values())
            if total_size >= self.max_size:
                # Remove oldest low priority message
                if self._queues[MessagePriority.LOW]:
                    self._queues[MessagePriority.LOW].popleft()
                else:
                    return False
            
            self._queues[envelope.priority].append(envelope)
            self._not_empty.notify()
            
            if self.persistence_enabled:
                self._save_to_disk()
            
            return True
    
    def get(self, timeout: Optional[float] = None) -> Optional[MessageEnvelope]:
        """Get message from queue"""
        with self._not_empty:
            # Wait for message if queue is empty
            while not any(self._queues.values()):
                if not self._not_empty.wait(timeout):
                    return None
            
            # Get highest priority message
            for priority in [MessagePriority.CRITICAL, MessagePriority.HIGH, 
                           MessagePriority.NORMAL, MessagePriority.LOW]:
                if self._queues[priority]:
                    envelope = self._queues[priority].popleft()
                    if self.persistence_enabled:
                        self._save_to_disk()
                    return envelope
            
            return None
    
    def size(self) -> int:
        """Get total queue size"""
        with self._lock:
            return sum(len(q) for q in self._queues.values())
    
    def size_by_priority(self) -> Dict[MessagePriority, int]:
        """Get queue size by priority"""
        with self._lock:
            return {priority: len(queue) for priority, queue in self._queues.items()}
    
    def clear(self):
        """Clear all queues"""
        with self._lock:
            for queue in self._queues.values():
                queue.clear()
            if self.persistence_enabled:
                self._save_to_disk()
    
    def _save_to_disk(self):
        """Save queue to disk"""
        try:
            queue_data = {
                priority: list(queue) 
                for priority, queue in self._queues.items()
            }
            with open(self._persistence_file, 'wb') as f:
                pickle.dump(queue_data, f)
        except Exception as e:
            logger.error(f"Failed to save queue to disk: {e}")
    
    def _load_from_disk(self):
        """Load queue from disk"""
        try:
            if self._persistence_file.exists():
                with open(self._persistence_file, 'rb') as f:
                    queue_data = pickle.load(f)
                    for priority, messages in queue_data.items():
                        self._queues[priority].extend(messages)
        except Exception as e:
            logger.error(f"Failed to load queue from disk: {e}")


class PluginMessageBus:
    """Central message bus for plugin communication"""
    
    def __init__(
        self,
        max_queue_size: int = 1000,
        persistence_enabled: bool = False,
        enable_routing: bool = True,
        enable_filtering: bool = True,
        default_timeout: float = 30.0
    ):
        self.max_queue_size = max_queue_size
        self.persistence_enabled = persistence_enabled
        self.enable_routing = enable_routing
        self.enable_filtering = enable_filtering
        self.default_timeout = default_timeout
        
        # Message queues
        self._outbound_queue = MessageQueue(max_queue_size, persistence_enabled)
        self._inbound_queues: Dict[str, MessageQueue] = {}
        
        # Routing
        self._routes: List[MessageRoute] = []
        self._plugin_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        self._topic_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        
        # Message handlers
        self._message_handlers: Dict[str, Callable] = {}
        self._middleware: List[Callable[[MessageEnvelope], MessageEnvelope]] = []
        
        # Statistics
        self._stats = MessageStats()
        
        # Processing
        self._running = False
        self._workers: List[asyncio.Task] = []
        self._response_handlers: Dict[str, asyncio.Future] = {}
        
        # Locks
        self._stats_lock = threading.Lock()
        self._routes_lock = threading.Lock()
        
        logger.info("Initialized PluginMessageBus")
    
    async def start(self, num_workers: int = 4) -> bool:
        """Start message bus"""
        try:
            self._running = True
            
            # Start worker tasks
            for i in range(num_workers):
                worker = asyncio.create_task(self._message_worker(f"worker-{i}"))
                self._workers.append(worker)
            
            # Start response handler
            response_handler = asyncio.create_task(self._response_handler())
            self._workers.append(response_handler)
            
            logger.info(f"PluginMessageBus started with {num_workers} workers")
            return True
        
        except Exception as e:
            logger.error(f"Failed to start PluginMessageBus: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop message bus"""
        try:
            self._running = False
            
            # Cancel all workers
            for worker in self._workers:
                worker.cancel()
            
            # Wait for workers to finish
            await asyncio.gather(*self._workers, return_exceptions=True)
            
            # Clear queues
            self._outbound_queue.clear()
            for queue in self._inbound_queues.values():
                queue.clear()
            
            logger.info("PluginMessageBus stopped")
            return True
        
        except Exception as e:
            logger.error(f"Failed to stop PluginMessageBus: {e}")
            return False
    
    async def send_message(
        self,
        message: PluginMessage,
        priority: MessagePriority = MessagePriority.NORMAL,
        timeout: Optional[float] = None,
        requires_response: bool = False,
        response_timeout: Optional[float] = None
    ) -> Optional[Any]:
        """Send message to plugin(s)"""
        try:
            # Create envelope
            envelope = MessageEnvelope(
                message=message,
                priority=priority,
                timeout=timeout or self.default_timeout,
                requires_response=requires_response,
                response_timeout=response_timeout or self.default_timeout
            )
            
            # Update statistics
            self._update_stats("sent", envelope)
            
            # Add to outbound queue
            if not self._outbound_queue.put(envelope):
                logger.warning(f"Failed to queue message: {message.message_id}")
                return None
            
            # Handle response if required
            if requires_response:
                future = asyncio.Future()
                self._response_handlers[message.message_id] = future
                try:
                    return await asyncio.wait_for(future, response_timeout or self.default_timeout)
                except asyncio.TimeoutError:
                    self._response_handlers.pop(message.message_id, None)
                    logger.warning(f"Response timeout for message: {message.message_id}")
                    return None
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return None
    
    async def broadcast_message(
        self,
        message: PluginMessage,
        target_plugins: Optional[List[str]] = None,
        message_type: Optional[str] = None,
        priority: MessagePriority = MessagePriority.NORMAL
    ) -> int:
        """Broadcast message to multiple plugins"""
        try:
            sent_count = 0
            
            # Determine target plugins
            if target_plugins is None:
                target_plugins = list(self._plugin_subscriptions.keys())
            
            # Send to each target plugin
            for plugin_id in target_plugins:
                target_message = PluginMessage(
                    message_id=str(uuid.uuid4()),
                    sender=message.sender,
                    receiver=plugin_id,
                    message_type=message_type or message.message_type,
                    payload=message.payload.copy(),
                    priority=priority.value,
                    timestamp=datetime.now(timezone.utc)
                )
                
                if await self.send_message(target_message, priority):
                    sent_count += 1
            
            logger.debug(f"Broadcast message sent to {sent_count} plugins")
            return sent_count
        
        except Exception as e:
            logger.error(f"Failed to broadcast message: {e}")
            return 0
    
    async def subscribe_to_plugin(self, plugin_id: str, target_plugin: str) -> bool:
        """Subscribe to messages from specific plugin"""
        try:
            self._plugin_subscriptions[plugin_id].add(target_plugin)
            
            # Create inbound queue if not exists
            if target_plugin not in self._inbound_queues:
                self._inbound_queues[target_plugin] = MessageQueue(
                    self.max_queue_size, self.persistence_enabled
                )
            
            logger.debug(f"Plugin {plugin_id} subscribed to {target_plugin}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to subscribe to plugin: {e}")
            return False
    
    async def unsubscribe_from_plugin(self, plugin_id: str, target_plugin: str) -> bool:
        """Unsubscribe from messages from specific plugin"""
        try:
            self._plugin_subscriptions[plugin_id].discard(target_plugin)
            logger.debug(f"Plugin {plugin_id} unsubscribed from {target_plugin}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to unsubscribe from plugin: {e}")
            return False
    
    async def subscribe_to_topic(self, plugin_id: str, topic: str) -> bool:
        """Subscribe to messages with specific topic/type"""
        try:
            self._topic_subscriptions[topic].add(plugin_id)
            logger.debug(f"Plugin {plugin_id} subscribed to topic: {topic}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to subscribe to topic: {e}")
            return False
    
    async def unsubscribe_from_topic(self, plugin_id: str, topic: str) -> bool:
        """Unsubscribe from messages with specific topic/type"""
        try:
            self._topic_subscriptions[topic].discard(plugin_id)
            logger.debug(f"Plugin {plugin_id} unsubscribed from topic: {topic}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to unsubscribe from topic: {e}")
            return False
    
    async def register_handler(self, message_type: str, handler: Callable) -> bool:
        """Register message handler"""
        try:
            self._message_handlers[message_type] = handler
            logger.debug(f"Registered handler for message type: {message_type}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to register handler: {e}")
            return False
    
    async def add_route(
        self,
        pattern: str,
        target_plugins: List[str],
        priority: MessagePriority = MessagePriority.NORMAL,
        filters: Optional[List[Callable]] = None,
        transformers: Optional[List[Callable]] = None
    ) -> bool:
        """Add message route"""
        try:
            route = MessageRoute(
                pattern=pattern,
                target_plugins=set(target_plugins),
                priority=priority,
                filters=filters or [],
                transformers=transformers or []
            )
            
            with self._routes_lock:
                self._routes.append(route)
            
            logger.debug(f"Added route: {pattern} -> {target_plugins}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to add route: {e}")
            return False
    
    async def add_middleware(self, middleware: Callable) -> bool:
        """Add middleware to message processing pipeline"""
        try:
            self._middleware.append(middleware)
            logger.debug("Added middleware to message bus")
            return True
        
        except Exception as e:
            logger.error(f"Failed to add middleware: {e}")
            return False
    
    async def get_message(self, plugin_id: str, timeout: Optional[float] = None) -> Optional[PluginMessage]:
        """Get message for specific plugin"""
        try:
            if plugin_id not in self._inbound_queues:
                return None
            
            envelope = self._inbound_queues[plugin_id].get(timeout)
            if envelope:
                self._update_stats("received", envelope)
                return envelope.message
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to get message for plugin {plugin_id}: {e}")
            return None
    
    def get_statistics(self) -> MessageStats:
        """Get message bus statistics"""
        with self._stats_lock:
            # Update queue sizes
            self._stats.queue_sizes = {
                "outbound": self._outbound_queue.size()
            }
            for plugin_id, queue in self._inbound_queues.items():
                self._stats.queue_sizes[f"inbound_{plugin_id}"] = queue.size()
            
            return self._stats
    
    def get_queue_sizes(self) -> Dict[str, int]:
        """Get queue sizes"""
        sizes = {"outbound": self._outbound_queue.size()}
        for plugin_id, queue in self._inbound_queues.items():
            sizes[f"inbound_{plugin_id}"] = queue.size()
        return sizes
    
    async def clear_queues(self) -> bool:
        """Clear all message queues"""
        try:
            self._outbound_queue.clear()
            for queue in self._inbound_queues.values():
                queue.clear()
            
            # Reset statistics
            with self._stats_lock:
                self._stats = MessageStats()
            
            logger.info("Cleared all message queues")
            return True
        
        except Exception as e:
            logger.error(f"Failed to clear queues: {e}")
            return False
    
    async def _message_worker(self, worker_id: str):
        """Message processing worker"""
        logger.debug(f"Started message worker: {worker_id}")
        
        while self._running:
            try:
                # Get message from outbound queue
                envelope = self._outbound_queue.get(timeout=1.0)
                if envelope is None:
                    continue
                
                # Process message
                await self._process_message(envelope, worker_id)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(0.1)
        
        logger.debug(f"Stopped message worker: {worker_id}")
    
    async def _process_message(self, envelope: MessageEnvelope, worker_id: str):
        """Process individual message"""
        start_time = time.time()
        
        try:
            envelope.status = MessageStatus.PROCESSING
            
            # Apply middleware
            for middleware in self._middleware:
                try:
                    envelope = middleware(envelope)
                except Exception as e:
                    logger.error(f"Middleware error: {e}")
                    envelope.status = MessageStatus.FAILED
                    self._update_stats("failed", envelope)
                    return
            
            # Apply routing
            target_plugins = await self._resolve_routing(envelope)
            
            # Apply filters
            if self.enable_filtering:
                target_plugins = await self._apply_filters(envelope, target_plugins)
            
            # Deliver to target plugins
            delivered_count = 0
            for plugin_id in target_plugins:
                if await self._deliver_message(envelope, plugin_id):
                    delivered_count += 1
            
            # Update status
            if delivered_count > 0:
                envelope.status = MessageStatus.DELIVERED
                envelope.delivered_at = datetime.now(timezone.utc)
                self._update_stats("delivered", envelope)
            else:
                envelope.status = MessageStatus.FAILED
                self._update_stats("failed", envelope)
            
            # Log processing time
            processing_time = time.time() - start_time
            logger.debug(f"Worker {worker_id} processed message in {processing_time:.3f}s")
        
        except Exception as e:
            logger.error(f"Failed to process message: {e}")
            envelope.status = MessageStatus.FAILED
            self._update_stats("failed", envelope)
    
    async def _resolve_routing(self, envelope: MessageEnvelope) -> Set[str]:
        """Resolve message routing"""
        if not self.enable_routing:
            return {envelope.message.receiver}
        
        target_plugins = set()
        
        with self._routes_lock:
            for route in self._routes:
                if self._match_pattern(route.pattern, envelope.message.message_type):
                    target_plugins.update(route.target_plugins)
        
        # Add direct receiver if specified
        if envelope.message.receiver:
            target_plugins.add(envelope.message.receiver)
        
        # Add topic subscribers
        topic_subs = self._topic_subscriptions.get(envelope.message.message_type, set())
        target_plugins.update(topic_subs)
        
        return target_plugins
    
    async def _apply_filters(self, envelope: MessageEnvelope, target_plugins: Set[str]) -> Set[str]:
        """Apply message filters"""
        if not self.enable_filtering:
            return target_plugins
        
        filtered_plugins = set()
        
        for plugin_id in target_plugins:
            # Check plugin subscriptions
            if plugin_id in self._plugin_subscriptions:
                if envelope.message.sender in self._plugin_subscriptions[plugin_id]:
                    filtered_plugins.add(plugin_id)
            else:
                # No subscription filter, allow by default
                filtered_plugins.add(plugin_id)
        
        return filtered_plugins
    
    async def _deliver_message(self, envelope: MessageEnvelope, plugin_id: str) -> bool:
        """Deliver message to specific plugin"""
        try:
            # Create plugin-specific queue if not exists
            if plugin_id not in self._inbound_queues:
                self._inbound_queues[plugin_id] = MessageQueue(
                    self.max_queue_size, self.persistence_enabled
                )
            
            # Add to plugin's inbound queue
            if self._inbound_queues[plugin_id].put(envelope):
                # Call message handler if registered
                handler = self._message_handlers.get(envelope.message.message_type)
                if handler:
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(envelope.message)
                        else:
                            handler(envelope.message)
                    except Exception as e:
                        logger.error(f"Message handler error: {e}")
                
                return True
            else:
                logger.warning(f"Plugin {plugin_id} queue full")
                return False
        
        except Exception as e:
            logger.error(f"Failed to deliver message to {plugin_id}: {e}")
            return False
    
    async def _response_handler(self):
        """Handle message responses"""
        while self._running:
            try:
                await asyncio.sleep(0.1)
                
                # Check for timed out responses
                timed_out = []
                for message_id, future in self._response_handlers.items():
                    if future.done():
                        timed_out.append(message_id)
                
                # Clean up completed or timed out futures
                for message_id in timed_out:
                    self._response_handlers.pop(message_id, None)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Response handler error: {e}")
    
    def _match_pattern(self, pattern: str, message_type: str) -> bool:
        """Match message pattern"""
        if pattern == "*":
            return True
        elif pattern.startswith("*") and pattern.endswith("*"):
            return pattern[1:-1] in message_type
        elif pattern.startswith("*"):
            return message_type.endswith(pattern[1:])
        elif pattern.endswith("*"):
            return message_type.startswith(pattern[:-1])
        else:
            return pattern == message_type
    
    def _update_stats(self, action: str, envelope: MessageEnvelope):
        """Update message statistics"""
        with self._stats_lock:
            self._stats.total_messages += 1
            self._stats.messages_by_type[envelope.message.message_type] += 1
            self._stats.messages_by_status[envelope.status.value] += 1
            self._stats.messages_by_priority[envelope.priority.value] += 1
            self._stats.last_updated = datetime.now(timezone.utc)
            
            if action == "failed":
                self._stats.failed_deliveries += 1
            
            # Update average delivery time
            if envelope.delivered_at:
                delivery_time = (envelope.delivered_at - envelope.created_at).total_seconds()
                if self._stats.average_delivery_time == 0:
                    self._stats.average_delivery_time = delivery_time
                else:
                    alpha = 0.1
                    self._stats.average_delivery_time = (
                        alpha * delivery_time + 
                        (1 - alpha) * self._stats.average_delivery_time
                    )
