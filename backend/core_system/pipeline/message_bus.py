"""
Message Bus for SRO App V2
Inter-component messaging system for pipeline communication

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timezone
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import uuid
import weakref

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """Message types"""
    EVENT = "event"
    COMMAND = "command"
    QUERY = "query"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    URGENT = 5


class DeliveryStatus(Enum):
    """Message delivery status"""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


@dataclass
class Message:
    """Message object"""
    message_id: str
    message_type: MessageType
    topic: str
    payload: Dict[str, Any]
    priority: MessagePriority = MessagePriority.NORMAL
    sender_id: Optional[str] = None
    recipient_id: Optional[str] = None
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    timeout: int = 30  # seconds
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    delivery_status: DeliveryStatus = DeliveryStatus.PENDING
    delivery_attempts: int = 0
    max_delivery_attempts: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MessageSubscription:
    """Message subscription"""
    subscription_id: str
    topic: str
    handler: Callable
    filter_criteria: Optional[Dict[str, Any]] = None
    message_types: Optional[Set[MessageType]] = None
    priority_filter: Optional[MessagePriority] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    active: bool = True
    message_count: int = 0
    last_message_at: Optional[datetime] = None


@dataclass
class MessageQueue:
    """Message queue for topic"""
    topic: str
    messages: deque = field(default_factory=deque)
    max_size: int = 1000
    subscribers: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_activity: Optional[datetime] = None


class MessageBus:
    """Inter-component messaging system"""
    
    def __init__(self):
        # Message storage
        self.queues: Dict[str, MessageQueue] = {}
        self.subscriptions: Dict[str, MessageSubscription] = {}
        self.pending_messages: Dict[str, Message] = {}
        self.message_history: List[Message] = []
        
        # Configuration
        self.max_history_size = 10000
        self.default_timeout = 30
        self.cleanup_interval = 300  # seconds
        self.max_queue_size = 1000
        
        # Performance metrics
        self.metrics = {
            "messages_sent": 0,
            "messages_delivered": 0,
            "messages_failed": 0,
            "active_subscriptions": 0,
            "active_queues": 0,
            "average_delivery_time": 0.0
        }
        
        # Event handlers
        self.event_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # State
        self.running = False
        self._cleanup_task: Optional[asyncio.Task] = None
        self._delivery_task: Optional[asyncio.Task] = None
        
        logger.info("MessageBus initialized")
    
    async def start(self) -> None:
        """Start the message bus"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Start background tasks
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            self._delivery_task = asyncio.create_task(self._delivery_loop())
            
            logger.info("MessageBus started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start MessageBus: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the message bus"""
        try:
            if not self.running:
                return
            
            self.running = False
            
            # Cancel background tasks
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            if self._delivery_task:
                self._delivery_task.cancel()
                try:
                    await self._delivery_task
                except asyncio.CancelledError:
                    pass
            
            # Clear pending messages
            self.pending_messages.clear()
            
            logger.info("MessageBus stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop MessageBus: {e}")
            raise
    
    async def publish(
        self,
        topic: str,
        payload: Dict[str, Any],
        message_type: MessageType = MessageType.EVENT,
        priority: MessagePriority = MessagePriority.NORMAL,
        sender_id: Optional[str] = None,
        recipient_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        reply_to: Optional[str] = None,
        timeout: Optional[int] = None,
        expires_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Publish a message to a topic"""
        try:
            message_id = str(uuid.uuid4())
            
            message = Message(
                message_id=message_id,
                message_type=message_type,
                topic=topic,
                payload=payload,
                priority=priority,
                sender_id=sender_id,
                recipient_id=recipient_id,
                correlation_id=correlation_id,
                reply_to=reply_to,
                timeout=timeout or self.default_timeout,
                expires_at=expires_at,
                metadata=metadata or {}
            )
            
            # Add to queue
            await self._enqueue_message(message)
            
            # Update metrics
            self.metrics["messages_sent"] += 1
            
            # Publish event
            await self._emit_event("message.published", {
                "message_id": message_id,
                "topic": topic,
                "message_type": message_type.value
            })
            
            logger.debug(f"Message published: {message_id} to {topic}")
            return message_id
        
        except Exception as e:
            logger.error(f"Failed to publish message to {topic}: {e}")
            raise
    
    async def subscribe(
        self,
        topic: str,
        handler: Callable,
        filter_criteria: Optional[Dict[str, Any]] = None,
        message_types: Optional[Set[MessageType]] = None,
        priority_filter: Optional[MessagePriority] = None
    ) -> str:
        """Subscribe to a topic"""
        try:
            subscription_id = str(uuid.uuid4())
            
            subscription = MessageSubscription(
                subscription_id=subscription_id,
                topic=topic,
                handler=handler,
                filter_criteria=filter_criteria,
                message_types=message_types,
                priority_filter=priority_filter
            )
            
            self.subscriptions[subscription_id] = subscription
            
            # Create queue if it doesn't exist
            if topic not in self.queues:
                self.queues[topic] = MessageQueue(topic=topic)
            
            # Add subscriber to queue
            self.queues[topic].subscribers.add(subscription_id)
            
            # Update metrics
            self.metrics["active_subscriptions"] = len(self.subscriptions)
            
            logger.debug(f"Subscription created: {subscription_id} for {topic}")
            return subscription_id
        
        except Exception as e:
            logger.error(f"Failed to subscribe to {topic}: {e}")
            raise
    
    async def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe from a topic"""
        try:
            subscription = self.subscriptions.pop(subscription_id, None)
            if not subscription:
                return False
            
            # Remove from queue subscribers
            if subscription.topic in self.queues:
                self.queues[subscription.topic].subscribers.discard(subscription_id)
            
            # Update metrics
            self.metrics["active_subscriptions"] = len(self.subscriptions)
            
            logger.debug(f"Subscription removed: {subscription_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to unsubscribe {subscription_id}: {e}")
            return False
    
    async def send_command(
        self,
        recipient_id: str,
        command: str,
        payload: Dict[str, Any],
        timeout: Optional[int] = None,
        correlation_id: Optional[str] = None
    ) -> str:
        """Send a command to a specific recipient"""
        try:
            return await self.publish(
                topic=f"command.{recipient_id}",
                payload={
                    "command": command,
                    "data": payload
                },
                message_type=MessageType.COMMAND,
                priority=MessagePriority.HIGH,
                recipient_id=recipient_id,
                correlation_id=correlation_id,
                timeout=timeout
            )
        
        except Exception as e:
            logger.error(f"Failed to send command to {recipient_id}: {e}")
            raise
    
    async def send_query(
        self,
        recipient_id: str,
        query: str,
        payload: Dict[str, Any],
        timeout: Optional[int] = None,
        correlation_id: Optional[str] = None
    ) -> str:
        """Send a query to a specific recipient"""
        try:
            return await self.publish(
                topic=f"query.{recipient_id}",
                payload={
                    "query": query,
                    "data": payload
                },
                message_type=MessageType.QUERY,
                priority=MessagePriority.NORMAL,
                recipient_id=recipient_id,
                correlation_id=correlation_id,
                timeout=timeout
            )
        
        except Exception as e:
            logger.error(f"Failed to send query to {recipient_id}: {e}")
            raise
    
    async def send_response(
        self,
        original_message_id: str,
        payload: Dict[str, Any],
        success: bool = True,
        error: Optional[str] = None
    ) -> str:
        """Send a response to a message"""
        try:
            original_message = self.pending_messages.get(original_message_id)
            if not original_message:
                raise ValueError(f"Original message not found: {original_message_id}")
            
            response_payload = {
                "success": success,
                "data": payload,
                "error": error
            }
            
            return await self.publish(
                topic=f"response.{original_message.sender_id}",
                payload=response_payload,
                message_type=MessageType.RESPONSE,
                recipient_id=original_message.sender_id,
                correlation_id=original_message.correlation_id,
                reply_to=original_message_id
            )
        
        except Exception as e:
            logger.error(f"Failed to send response to {original_message_id}: {e}")
            raise
    
    async def get_message_status(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get message status"""
        try:
            # Check pending messages
            if message_id in self.pending_messages:
                message = self.pending_messages[message_id]
                return {
                    "message_id": message_id,
                    "status": message.delivery_status.value,
                    "delivery_attempts": message.delivery_attempts,
                    "created_at": message.created_at.isoformat(),
                    "expires_at": message.expires_at.isoformat() if message.expires_at else None
                }
            
            # Check history
            for message in self.message_history:
                if message.message_id == message_id:
                    return {
                        "message_id": message_id,
                        "status": message.delivery_status.value,
                        "delivery_attempts": message.delivery_attempts,
                        "created_at": message.created_at.isoformat(),
                        "delivered_at": message.created_at.isoformat()  # Simplified
                    }
            
            return None
        
        except Exception as e:
            logger.error(f"Failed to get message status for {message_id}: {e}")
            return None
    
    async def get_queue_info(self, topic: str) -> Optional[Dict[str, Any]]:
        """Get queue information"""
        try:
            queue = self.queues.get(topic)
            if not queue:
                return None
            
            return {
                "topic": topic,
                "message_count": len(queue.messages),
                "max_size": queue.max_size,
                "subscriber_count": len(queue.subscribers),
                "created_at": queue.created_at.isoformat(),
                "last_activity": queue.last_activity.isoformat() if queue.last_activity else None
            }
        
        except Exception as e:
            logger.error(f"Failed to get queue info for {topic}: {e}")
            return None
    
    async def get_subscription_info(self, subscription_id: str) -> Optional[Dict[str, Any]]:
        """Get subscription information"""
        try:
            subscription = self.subscriptions.get(subscription_id)
            if not subscription:
                return None
            
            return {
                "subscription_id": subscription_id,
                "topic": subscription.topic,
                "active": subscription.active,
                "message_count": subscription.message_count,
                "created_at": subscription.created_at.isoformat(),
                "last_message_at": subscription.last_message_at.isoformat() if subscription.last_message_at else None,
                "filter_criteria": subscription.filter_criteria,
                "message_types": [mt.value for mt in subscription.message_types] if subscription.message_types else None
            }
        
        except Exception as e:
            logger.error(f"Failed to get subscription info for {subscription_id}: {e}")
            return None
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get message bus metrics"""
        return {
            **self.metrics,
            "queue_count": len(self.queues),
            "subscription_count": len(self.subscriptions),
            "pending_messages": len(self.pending_messages),
            "history_size": len(self.message_history)
        }
    
    async def _enqueue_message(self, message: Message) -> None:
        """Enqueue message for delivery"""
        try:
            # Get or create queue
            if message.topic not in self.queues:
                self.queues[message.topic] = MessageQueue(topic=message.topic)
            
            queue = self.queues[message.topic]
            
            # Check queue size
            if len(queue.messages) >= queue.max_size:
                # Remove oldest message
                old_message = queue.messages.popleft()
                logger.warning(f"Queue full for {message.topic}, removed oldest message: {old_message.message_id}")
            
            # Add message to queue
            queue.messages.append(message)
            queue.last_activity = datetime.now(timezone.utc)
            
            # Add to pending messages
            self.pending_messages[message.message_id] = message
            
            # Update metrics
            self.metrics["active_queues"] = len(self.queues)
        
        except Exception as e:
            logger.error(f"Failed to enqueue message: {e}")
            raise
    
    async def _delivery_loop(self) -> None:
        """Message delivery loop"""
        while self.running:
            try:
                await asyncio.sleep(0.1)  # Check every 100ms
                
                # Process messages in all queues
                for queue in list(self.queues.values()):
                    await self._process_queue(queue)
            
            except Exception as e:
                logger.error(f"Error in delivery loop: {e}")
                await asyncio.sleep(1)
    
    async def _process_queue(self, queue: MessageQueue) -> None:
        """Process messages in a queue"""
        try:
            if not queue.messages:
                return
            
            # Get subscribers for this queue
            subscribers = []
            for subscription_id in queue.subscribers:
                subscription = self.subscriptions.get(subscription_id)
                if subscription and subscription.active:
                    subscribers.append(subscription)
            
            if not subscribers:
                return
            
            # Process messages
            messages_to_remove = []
            
            for i, message in enumerate(queue.messages):
                if message.delivery_status != DeliveryStatus.PENDING:
                    continue
                
                # Check if message expired
                if message.expires_at and message.expires_at < datetime.now(timezone.utc):
                    message.delivery_status = DeliveryStatus.EXPIRED
                    messages_to_remove.append(i)
                    self.metrics["messages_failed"] += 1
                    continue
                
                # Deliver to matching subscribers
                delivered = False
                for subscription in subscribers:
                    if await self._should_deliver_message(message, subscription):
                        try:
                            await self._deliver_message(message, subscription)
                            delivered = True
                            subscription.message_count += 1
                            subscription.last_message_at = datetime.now(timezone.utc)
                        except Exception as e:
                            logger.error(f"Failed to deliver message {message.message_id} to {subscription.subscription_id}: {e}")
                
                if delivered:
                    message.delivery_status = DeliveryStatus.DELIVERED
                    messages_to_remove.append(i)
                    self.metrics["messages_delivered"] += 1
                    self.pending_messages.pop(message.message_id, None)
                    
                    # Add to history
                    self.message_history.append(message)
                    if len(self.message_history) > self.max_history_size:
                        self.message_history.pop(0)
                else:
                    # No matching subscribers, increment delivery attempts
                    message.delivery_attempts += 1
                    if message.delivery_attempts >= message.max_delivery_attempts:
                        message.delivery_status = DeliveryStatus.FAILED
                        messages_to_remove.append(i)
                        self.metrics["messages_failed"] += 1
                        self.pending_messages.pop(message.message_id, None)
            
            # Remove processed messages
            for i in reversed(messages_to_remove):
                if i < len(queue.messages):
                    queue.messages.remove(queue.messages[i])
        
        except Exception as e:
            logger.error(f"Error processing queue {queue.topic}: {e}")
    
    async def _should_deliver_message(self, message: Message, subscription: MessageSubscription) -> bool:
        """Check if message should be delivered to subscription"""
        try:
            # Check message type filter
            if subscription.message_types and message.message_type not in subscription.message_types:
                return False
            
            # Check priority filter
            if subscription.priority_filter and message.priority < subscription.priority_filter:
                return False
            
            # Check recipient filter
            if subscription.filter_criteria:
                if "recipient_id" in subscription.filter_criteria:
                    if message.recipient_id != subscription.filter_criteria["recipient_id"]:
                        return False
                
                if "sender_id" in subscription.filter_criteria:
                    if message.sender_id != subscription.filter_criteria["sender_id"]:
                        return False
            
            return True
        
        except Exception as e:
            logger.error(f"Error checking message delivery: {e}")
            return False
    
    async def _deliver_message(self, message: Message, subscription: MessageSubscription) -> None:
        """Deliver message to subscription handler"""
        try:
            # Create weak reference to avoid circular dependencies
            handler_ref = weakref.WeakMethod(subscription.handler) if hasattr(subscription.handler, '__self__') else weakref.ref(subscription.handler)
            
            # Call handler
            handler = handler_ref()
            if handler:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
        
        except Exception as e:
            logger.error(f"Error delivering message {message.message_id}: {e}")
            raise
    
    async def _cleanup_loop(self) -> None:
        """Cleanup loop for expired messages and inactive subscriptions"""
        while self.running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                now = datetime.now(timezone.utc)
                
                # Clean up expired messages
                expired_messages = []
                for message_id, message in self.pending_messages.items():
                    if message.expires_at and message.expires_at < now:
                        expired_messages.append(message_id)
                
                for message_id in expired_messages:
                    message = self.pending_messages.pop(message_id)
                    message.delivery_status = DeliveryStatus.EXPIRED
                    self.metrics["messages_failed"] += 1
                
                # Clean up inactive subscriptions
                inactive_subscriptions = []
                for subscription_id, subscription in self.subscriptions.items():
                    if not subscription.active:
                        inactive_subscriptions.append(subscription_id)
                    elif subscription.last_message_at:
                        # Remove subscriptions inactive for more than 24 hours
                        if (now - subscription.last_message_at).total_seconds() > 86400:
                            inactive_subscriptions.append(subscription_id)
                
                for subscription_id in inactive_subscriptions:
                    await self.unsubscribe(subscription_id)
                
                # Clean up empty queues
                empty_queues = []
                for topic, queue in self.queues.items():
                    if not queue.messages and not queue.subscribers:
                        empty_queues.append(topic)
                
                for topic in empty_queues:
                    del self.queues[topic]
                
                if expired_messages or inactive_subscriptions or empty_queues:
                    logger.info(f"Cleanup completed: {len(expired_messages)} expired messages, "
                               f"{len(inactive_subscriptions)} inactive subscriptions, "
                               f"{len(empty_queues)} empty queues")
            
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
    async def _emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Emit event to registered handlers"""
        try:
            handlers = self.event_handlers.get(event_type, [])
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(data)
                    else:
                        handler(data)
                except Exception as e:
                    logger.error(f"Error in event handler for {event_type}: {e}")
        
        except Exception as e:
            logger.error(f"Error emitting event {event_type}: {e}")
    
    def add_event_handler(self, event_type: str, handler: Callable) -> None:
        """Add event handler"""
        self.event_handlers[event_type].append(handler)
        logger.debug(f"Event handler added for {event_type}")
    
    def remove_event_handler(self, event_type: str, handler: Callable) -> bool:
        """Remove event handler"""
        try:
            handlers = self.event_handlers.get(event_type, [])
            if handler in handlers:
                handlers.remove(handler)
                logger.debug(f"Event handler removed for {event_type}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error removing event handler: {e}")
            return False
    
    async def clear_queue(self, topic: str) -> int:
        """Clear all messages from a queue"""
        try:
            queue = self.queues.get(topic)
            if not queue:
                return 0
            
            message_count = len(queue.messages)
            queue.messages.clear()
            
            # Remove messages from pending
            for message in list(self.pending_messages.values()):
                if message.topic == topic:
                    self.pending_messages.pop(message.message_id, None)
            
            logger.info(f"Cleared {message_count} messages from queue {topic}")
            return message_count
        
        except Exception as e:
            logger.error(f"Failed to clear queue {topic}: {e}")
            return 0
    
    async def pause_subscription(self, subscription_id: str) -> bool:
        """Pause a subscription"""
        try:
            subscription = self.subscriptions.get(subscription_id)
            if subscription:
                subscription.active = False
                logger.debug(f"Subscription paused: {subscription_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to pause subscription {subscription_id}: {e}")
            return False
    
    async def resume_subscription(self, subscription_id: str) -> bool:
        """Resume a paused subscription"""
        try:
            subscription = self.subscriptions.get(subscription_id)
            if subscription:
                subscription.active = True
                logger.debug(f"Subscription resumed: {subscription_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to resume subscription {subscription_id}: {e}")
            return False
