"""
Plugin Event System for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from collections import defaultdict, deque
import threading
import time

logger = logging.getLogger(__name__)


class EventType(Enum):
    """Event types for plugin system"""
    # Document processing events
    DOCUMENT_UPLOADED = "document_uploaded"
    DOCUMENT_PROCESSED = "document_processed"
    DOCUMENT_CHUNKED = "document_chunked"
    DOCUMENT_EXTRACTED = "document_extracted"
    
    # SRO extraction events
    SRO_EXTRACTED = "sro_extracted"
    SRO_VALIDATED = "sro_validated"
    SRO_STORED = "sro_stored"
    SRO_UPDATED = "sro_updated"
    
    # Knowledge graph events
    ENTITY_RESOLVED = "entity_resolved"
    RELATIONSHIP_CREATED = "relationship_created"
    KNOWLEDGE_GRAPH_UPDATED = "knowledge_graph_updated"
    INFERENCE_COMPLETED = "inference_completed"
    
    # Plugin lifecycle events
    PLUGIN_LOADED = "plugin_loaded"
    PLUGIN_UNLOADED = "plugin_unloaded"
    PLUGIN_ACTIVATED = "plugin_activated"
    PLUGIN_DEACTIVATED = "plugin_deactivated"
    PLUGIN_ERROR = "plugin_error"
    
    # System events
    SYSTEM_STARTED = "system_started"
    SYSTEM_STOPPED = "system_stopped"
    SYSTEM_ERROR = "system_error"
    HEALTH_CHECK = "health_check"
    
    # Configuration events
    CONFIG_CHANGED = "config_changed"
    CONFIG_VALIDATED = "config_validated"
    CONFIG_RELOADED = "config_reloaded"
    
    # Performance events
    PERFORMANCE_METRIC = "performance_metric"
    RESOURCE_WARNING = "resource_warning"
    TIMEOUT_OCCURRED = "timeout_occurred"


class EventPriority(Enum):
    """Event priority levels"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


class EventStatus(Enum):
    """Event processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class PluginEvent:
    """Plugin event data structure"""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType = EventType.DOCUMENT_PROCESSED
    source_plugin: str = ""
    target_plugins: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    priority: EventPriority = EventPriority.NORMAL
    correlation_id: Optional[str] = None
    parent_event_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    expires_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class EventSubscription:
    """Event subscription information"""
    subscription_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    plugin_id: str = ""
    event_types: List[EventType] = field(default_factory=list)
    filters: List[Callable[[PluginEvent], bool]] = field(default_factory=list)
    handler: Optional[Callable[[PluginEvent], Any]] = None
    priority: EventPriority = EventPriority.NORMAL
    enabled: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EventFilter:
    """Event filter definition"""
    filter_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    filter_func: Callable[[PluginEvent], bool] = lambda e: True
    description: str = ""
    enabled: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class EventAnalytics:
    """Event analytics data"""
    total_events: int = 0
    events_by_type: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    events_by_source: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    events_by_status: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    average_processing_time: float = 0.0
    failed_events: int = 0
    active_subscriptions: int = 0
    event_rate_per_minute: float = 0.0
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    processing_times: deque = field(default_factory=lambda: deque(maxlen=1000))


class EventQueue:
    """Priority event queue with expiration"""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._queues = {
            EventPriority.CRITICAL: deque(maxlen=max_size // 4),
            EventPriority.HIGH: deque(maxlen=max_size // 4),
            EventPriority.NORMAL: deque(maxlen=max_size // 2),
            EventPriority.LOW: deque(maxlen=max_size // 4)
        }
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
    
    def put(self, event: PluginEvent) -> bool:
        """Add event to queue"""
        with self._lock:
            # Check if queue is full
            total_size = sum(len(q) for q in self._queues.values())
            if total_size >= self.max_size:
                # Remove oldest low priority event
                if self._queues[EventPriority.LOW]:
                    self._queues[EventPriority.LOW].popleft()
                else:
                    return False
            
            self._queues[event.priority].append(event)
            self._not_empty.notify()
            return True
    
    def get(self, timeout: Optional[float] = None) -> Optional[PluginEvent]:
        """Get event from queue"""
        with self._not_empty:
            # Wait for event if queue is empty
            while not any(self._queues.values()):
                if not self._not_empty.wait(timeout):
                    return None
            
            # Get highest priority event
            for priority in [EventPriority.CRITICAL, EventPriority.HIGH, 
                           EventPriority.NORMAL, EventPriority.LOW]:
                if self._queues[priority]:
                    event = self._queues[priority].popleft()
                    return event
            
            return None
    
    def size(self) -> int:
        """Get total queue size"""
        with self._lock:
            return sum(len(q) for q in self._queues.values())
    
    def size_by_priority(self) -> Dict[EventPriority, int]:
        """Get queue size by priority"""
        with self._lock:
            return {priority: len(queue) for priority, queue in self._queues.items()}
    
    def clear(self):
        """Clear all queues"""
        with self._lock:
            for queue in self._queues.values():
                queue.clear()


class PluginEventSystem:
    """Central event system for plugin communication"""
    
    def __init__(
        self,
        max_queue_size: int = 10000,
        enable_persistence: bool = False,
        enable_analytics: bool = True,
        default_event_ttl: float = 3600.0
    ):
        self.max_queue_size = max_queue_size
        self.enable_persistence = enable_persistence
        self.enable_analytics = enable_analytics
        self.default_event_ttl = default_event_ttl
        
        # Event queues
        self._event_queue = EventQueue(max_queue_size)
        self._dead_letter_queue = deque(maxlen=1000)
        
        # Subscriptions
        self._subscriptions: Dict[str, EventSubscription] = {}
        self._subscriptions_by_type: Dict[EventType, List[str]] = defaultdict(list)
        self._subscriptions_by_plugin: Dict[str, List[str]] = defaultdict(list)
        
        # Filters
        self._filters: Dict[str, EventFilter] = {}
        self._global_filters: List[EventFilter] = []
        
        # Event history
        self._event_history: deque = deque(maxlen=10000)
        self._event_correlations: Dict[str, List[str]] = defaultdict(list)
        
        # Analytics
        self._analytics = EventAnalytics()
        
        # Processing
        self._running = False
        self._workers: List[asyncio.Task] = []
        self._event_handlers: Dict[str, Callable] = {}
        
        # Locks
        self._subscriptions_lock = threading.Lock()
        self._analytics_lock = threading.Lock()
        
        # Cleanup task
        self._cleanup_task: Optional[asyncio.Task] = None
        
        logger.info("Initialized PluginEventSystem")
    
    async def start(self, num_workers: int = 4) -> bool:
        """Start event system"""
        try:
            self._running = True
            
            # Start worker tasks
            for i in range(num_workers):
                worker = asyncio.create_task(self._event_worker(f"worker-{i}"))
                self._workers.append(worker)
            
            # Start cleanup task
            self._cleanup_task = asyncio.create_task(self._cleanup_worker())
            
            # Emit system started event
            await self.emit_event(
                EventType.SYSTEM_STARTED,
                source_plugin="event_system",
                data={"workers": num_workers}
            )
            
            logger.info(f"PluginEventSystem started with {num_workers} workers")
            return True
        
        except Exception as e:
            logger.error(f"Failed to start PluginEventSystem: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop event system"""
        try:
            self._running = False
            
            # Cancel all workers
            for worker in self._workers:
                worker.cancel()
            
            # Cancel cleanup task
            if self._cleanup_task:
                self._cleanup_task.cancel()
            
            # Wait for workers to finish
            await asyncio.gather(*self._workers, return_exceptions=True)
            
            # Emit system stopped event
            await self.emit_event(
                EventType.SYSTEM_STOPPED,
                source_plugin="event_system",
                data={"final_stats": self.get_analytics()}
            )
            
            logger.info("PluginEventSystem stopped")
            return True
        
        except Exception as e:
            logger.error(f"Failed to stop PluginEventSystem: {e}")
            return False
    
    async def emit_event(
        self,
        event_type: EventType,
        source_plugin: str,
        data: Optional[Dict[str, Any]] = None,
        target_plugins: Optional[List[str]] = None,
        priority: EventPriority = EventPriority.NORMAL,
        correlation_id: Optional[str] = None,
        parent_event_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        ttl: Optional[float] = None
    ) -> str:
        """Emit an event"""
        try:
            # Create event
            event = PluginEvent(
                event_type=event_type,
                source_plugin=source_plugin,
                target_plugins=target_plugins or [],
                data=data or {},
                priority=priority,
                correlation_id=correlation_id,
                parent_event_id=parent_event_id,
                tags=tags or [],
                expires_at=datetime.now(timezone.utc).timestamp() + (ttl or self.default_event_ttl) if ttl else None
            )
            
            # Add to queue
            if self._event_queue.put(event):
                # Update analytics
                self._update_analytics("emitted", event)
                
                # Add to history
                self._event_history.append(event)
                
                # Track correlation
                if event.correlation_id:
                    self._event_correlations[event.correlation_id].append(event.event_id)
                
                logger.debug(f"Emitted event: {event.event_type.value} from {source_plugin}")
                return event.event_id
            else:
                logger.warning(f"Failed to queue event: {event.event_type.value}")
                return ""
        
        except Exception as e:
            logger.error(f"Failed to emit event: {e}")
            return ""
    
    async def subscribe_to_events(
        self,
        plugin_id: str,
        event_types: List[EventType],
        handler: Callable[[PluginEvent], Any],
        filters: Optional[List[Callable[[PluginEvent], bool]]] = None,
        priority: EventPriority = EventPriority.NORMAL
    ) -> str:
        """Subscribe to specific event types"""
        try:
            subscription = EventSubscription(
                plugin_id=plugin_id,
                event_types=event_types,
                filters=filters or [],
                handler=handler,
                priority=priority
            )
            
            with self._subscriptions_lock:
                self._subscriptions[subscription.subscription_id] = subscription
                
                # Update indexes
                for event_type in event_types:
                    self._subscriptions_by_type[event_type].append(subscription.subscription_id)
                
                self._subscriptions_by_plugin[plugin_id].append(subscription.subscription_id)
            
            logger.debug(f"Plugin {plugin_id} subscribed to {len(event_types)} event types")
            return subscription.subscription_id
        
        except Exception as e:
            logger.error(f"Failed to subscribe to events: {e}")
            return ""
    
    async def unsubscribe_from_events(self, subscription_id: str) -> bool:
        """Unsubscribe from events"""
        try:
            with self._subscriptions_lock:
                if subscription_id not in self._subscriptions:
                    return False
                
                subscription = self._subscriptions[subscription_id]
                
                # Remove from indexes
                for event_type in subscription.event_types:
                    if subscription_id in self._subscriptions_by_type[event_type]:
                        self._subscriptions_by_type[event_type].remove(subscription_id)
                
                if subscription_id in self._subscriptions_by_plugin[subscription.plugin_id]:
                    self._subscriptions_by_plugin[subscription.plugin_id].remove(subscription_id)
                
                # Remove subscription
                del self._subscriptions[subscription_id]
            
            logger.debug(f"Unsubscribed from events: {subscription_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to unsubscribe from events: {e}")
            return False
    
    async def add_event_filter(
        self,
        name: str,
        filter_func: Callable[[PluginEvent], bool],
        description: str = "",
        global_filter: bool = False
    ) -> str:
        """Add event filter"""
        try:
            event_filter = EventFilter(
                name=name,
                filter_func=filter_func,
                description=description
            )
            
            if global_filter:
                self._global_filters.append(event_filter)
            else:
                self._filters[event_filter.filter_id] = event_filter
            
            logger.debug(f"Added event filter: {name}")
            return event_filter.filter_id
        
        except Exception as e:
            logger.error(f"Failed to add event filter: {e}")
            return ""
    
    async def remove_event_filter(self, filter_id: str) -> bool:
        """Remove event filter"""
        try:
            if filter_id in self._filters:
                del self._filters[filter_id]
                logger.debug(f"Removed event filter: {filter_id}")
                return True
            return False
        
        except Exception as e:
            logger.error(f"Failed to remove event filter: {e}")
            return False
    
    async def get_events(
        self,
        event_type: Optional[EventType] = None,
        source_plugin: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[PluginEvent]:
        """Get events from history"""
        try:
            events = []
            
            # Iterate through history in reverse (newest first)
            for event in reversed(self._event_history):
                if len(events) >= limit:
                    break
                
                # Apply filters
                if event_type and event.event_type != event_type:
                    continue
                
                if source_plugin and event.source_plugin != source_plugin:
                    continue
                
                if since and event.timestamp < since:
                    continue
                
                events.append(event)
            
            return events
        
        except Exception as e:
            logger.error(f"Failed to get events: {e}")
            return []
    
    async def get_correlated_events(self, correlation_id: str) -> List[PluginEvent]:
        """Get events with same correlation ID"""
        try:
            event_ids = self._event_correlations.get(correlation_id, [])
            events = []
            
            for event in self._event_history:
                if event.event_id in event_ids:
                    events.append(event)
            
            return sorted(events, key=lambda e: e.timestamp)
        
        except Exception as e:
            logger.error(f"Failed to get correlated events: {e}")
            return []
    
    def get_analytics(self) -> EventAnalytics:
        """Get event analytics"""
        with self._analytics_lock:
            # Update active subscriptions count
            self._analytics.active_subscriptions = len(self._subscriptions)
            
            # Calculate event rate
            if len(self._analytics.processing_times) > 0:
                recent_events = [e for e in self._event_history 
                               if (datetime.now(timezone.utc) - e.timestamp).total_seconds() < 60]
                self._analytics.event_rate_per_minute = len(recent_events)
            
            return self._analytics
    
    def get_queue_sizes(self) -> Dict[str, int]:
        """Get queue sizes"""
        return {
            "main_queue": self._event_queue.size(),
            "dead_letter_queue": len(self._dead_letter_queue),
            **{f"priority_{p.name.lower()}": size 
               for p, size in self._event_queue.size_by_priority().items()}
        }
    
    def get_subscriptions(self) -> Dict[str, EventSubscription]:
        """Get all subscriptions"""
        with self._subscriptions_lock:
            return self._subscriptions.copy()
    
    async def clear_history(self) -> bool:
        """Clear event history"""
        try:
            self._event_history.clear()
            self._event_correlations.clear()
            logger.info("Cleared event history")
            return True
        
        except Exception as e:
            logger.error(f"Failed to clear history: {e}")
            return False
    
    async def _event_worker(self, worker_id: str):
        """Event processing worker"""
        logger.debug(f"Started event worker: {worker_id}")
        
        while self._running:
            try:
                # Get event from queue
                event = self._event_queue.get(timeout=1.0)
                if event is None:
                    continue
                
                # Process event
                await self._process_event(event, worker_id)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(0.1)
        
        logger.debug(f"Stopped event worker: {worker_id}")
    
    async def _process_event(self, event: PluginEvent, worker_id: str):
        """Process individual event"""
        start_time = time.time()
        
        try:
            # Check if event has expired
            if event.expires_at and datetime.now(timezone.utc) > event.expires_at:
                logger.debug(f"Event expired: {event.event_id}")
                return
            
            # Apply global filters
            for event_filter in self._global_filters:
                if not event_filter.enabled or not event_filter.filter_func(event):
                    logger.debug(f"Event filtered by global filter: {event.event_id}")
                    return
            
            # Get relevant subscriptions
            subscriptions = self._get_relevant_subscriptions(event)
            
            # Process each subscription
            for subscription_id in subscriptions:
                subscription = self._subscriptions.get(subscription_id)
                if not subscription or not subscription.enabled:
                    continue
                
                try:
                    # Apply subscription filters
                    if not self._apply_subscription_filters(event, subscription):
                        continue
                    
                    # Call handler
                    if subscription.handler:
                        if asyncio.iscoroutinefunction(subscription.handler):
                            await subscription.handler(event)
                        else:
                            subscription.handler(event)
                        
                        # Update subscription stats
                        subscription.last_triggered = datetime.now(timezone.utc)
                        subscription.trigger_count += 1
                
                except Exception as e:
                    logger.error(f"Subscription handler error: {e}")
                    event.retry_count += 1
                    
                    if event.retry_count < event.max_retries:
                        # Retry event
                        self._event_queue.put(event)
                    else:
                        # Add to dead letter queue
                        self._dead_letter_queue.append(event)
            
            # Update analytics
            processing_time = time.time() - start_time
            self._update_analytics("processed", event, processing_time)
            
            logger.debug(f"Worker {worker_id} processed event in {processing_time:.3f}s")
        
        except Exception as e:
            logger.error(f"Failed to process event: {e}")
            self._dead_letter_queue.append(event)
    
    def _get_relevant_subscriptions(self, event: PluginEvent) -> List[str]:
        """Get subscriptions relevant to event"""
        with self._subscriptions_lock:
            # Get subscriptions for this event type
            relevant_subs = self._subscriptions_by_type.get(event.event_type, [])
            
            # Add subscriptions that listen to all events
            all_events_subs = self._subscriptions_by_type.get(EventType.SYSTEM_STARTED, [])
            for sub_id in all_events_subs:
                if sub_id not in relevant_subs:
                    subscription = self._subscriptions.get(sub_id)
                    if subscription and EventType.SYSTEM_STARTED in subscription.event_types:
                        relevant_subs.append(sub_id)
            
            return relevant_subs
    
    def _apply_subscription_filters(self, event: PluginEvent, subscription: EventSubscription) -> bool:
        """Apply subscription filters to event"""
        try:
            # Check target plugins
            if subscription.plugin_id and event.target_plugins:
                if subscription.plugin_id not in event.target_plugins:
                    return False
            
            # Apply custom filters
            for filter_func in subscription.filters:
                if not filter_func(event):
                    return False
            
            return True
        
        except Exception as e:
            logger.error(f"Filter application error: {e}")
            return False
    
    def _update_analytics(self, action: str, event: PluginEvent, processing_time: float = 0.0):
        """Update event analytics"""
        if not self.enable_analytics:
            return
        
        with self._analytics_lock:
            self._analytics.total_events += 1
            self._analytics.events_by_type[event.event_type.value] += 1
            self._analytics.events_by_source[event.source_plugin] += 1
            self._analytics.last_updated = datetime.now(timezone.utc)
            
            if processing_time > 0:
                self._analytics.processing_times.append(processing_time)
                
                # Update average processing time
                if len(self._analytics.processing_times) > 0:
                    self._analytics.average_processing_time = sum(self._analytics.processing_times) / len(self._analytics.processing_times)
    
    async def _cleanup_worker(self):
        """Cleanup expired events and old data"""
        while self._running:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                current_time = datetime.now(timezone.utc)
                
                # Clean up expired events from queue
                # This is a simplified cleanup - in production, you'd want more sophisticated cleanup
                
                # Clean up old correlations
                expired_correlations = []
                for correlation_id, event_ids in self._event_correlations.items():
                    # Remove correlations older than 24 hours
                    if event_ids:
                        latest_event = None
                        for event in self._event_history:
                            if event.event_id in event_ids:
                                latest_event = event
                                break
                        
                        if latest_event and (current_time - latest_event.timestamp).total_seconds() > 86400:
                            expired_correlations.append(correlation_id)
                
                for correlation_id in expired_correlations:
                    del self._event_correlations[correlation_id]
                
                logger.debug("Event cleanup completed")
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup worker error: {e}")
                await asyncio.sleep(60)
