"""
Agent Communicator for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Agent Communicator
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.2: สร้าง Multi-Agent Coordination
"""

import asyncio
import time
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class MessagePriority(str, Enum):
    """Message priority levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class MessageStatus(str, Enum):
    """Message status"""
    PENDING = "PENDING"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"


@dataclass
class Message:
    """Communication message"""
    message_id: str
    sender_id: str
    receiver_id: str
    content: Dict[str, Any]
    priority: MessagePriority = MessagePriority.MEDIUM
    status: MessageStatus = MessageStatus.PENDING
    timestamp: float = field(default_factory=time.time)
    protocol: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Protocol:
    """Communication protocol"""
    protocol_name: str
    version: str
    supported_message_types: List[str]
    requires_acknowledgment: bool = True
    max_retries: int = 3
    timeout_seconds: int = 30


class AgentCommunicator:
    """
    Agent Communicator
    
    Implements:
    - Message passing system
    - Protocol negotiation
    - Message routing
    - Communication monitoring
    """
    
    def __init__(self, communicator_id: str):
        self._communicator_id = communicator_id
        
        # Message queues
        self._outgoing_queue: List[Message] = []
        self._incoming_queue: List[Message] = []
        self._delivered_messages: Dict[str, Message] = {}
        
        # Protocol registry
        self._protocols: Dict[str, Protocol] = {}
        self._default_protocol: Optional[str] = None
        
        # Message routing table
        self._routing_table: Dict[str, str] = {}
        
        # Communication monitoring
        self._message_counter = 0
        self._communication_stats = {
            'messages_sent': 0,
            'messages_delivered': 0,
            'messages_failed': 0,
            'average_delivery_time': 0.0
        }
        
        # Message handlers
        self._message_handlers: Dict[str, List[Callable]] = {}
        
        logger.info(f"AgentCommunicator '{communicator_id}' initialized")
    
    def get_communicator_id(self) -> str:
        """Get communicator ID"""
        return self._communicator_id
    
    def register_protocol(self, protocol: Protocol) -> None:
        """
        Register a communication protocol
        
        Args:
            protocol: Protocol to register
        """
        self._protocols[protocol.protocol_name] = protocol
        
        if not self._default_protocol:
            self._default_protocol = protocol.protocol_name
        
        logger.debug(f"Registered protocol '{protocol.protocol_name}'")
    
    def set_default_protocol(self, protocol_name: str) -> bool:
        """
        Set default protocol
        
        Args:
            protocol_name: Protocol name
        
        Returns:
            True if protocol was set
        """
        if protocol_name in self._protocols:
            self._default_protocol = protocol_name
            logger.debug(f"Set default protocol to '{protocol_name}'")
            return True
        return False
    
    def add_route(self, agent_id: str, route: str) -> None:
        """
        Add route to routing table
        
        Args:
            agent_id: Agent identifier
            route: Route string
        """
        self._routing_table[agent_id] = route
        logger.debug(f"Added route for agent '{agent_id}': {route}")
    
    def register_message_handler(self, message_type: str, handler: Callable) -> None:
        """
        Register message handler
        
        Args:
            message_type: Message type to handle
            handler: Handler function
        """
        if message_type not in self._message_handlers:
            self._message_handlers[message_type] = []
        self._message_handlers[message_type].append(handler)
        logger.debug(f"Registered handler for message type '{message_type}'")
    
    async def send_message(
        self,
        receiver_id: str,
        content: Dict[str, Any],
        priority: MessagePriority = MessagePriority.MEDIUM,
        protocol: Optional[str] = None
    ) -> str:
        """
        Send message to another agent
        
        Args:
            receiver_id: Receiver agent ID
            content: Message content
            priority: Message priority
            protocol: Optional protocol to use
        
        Returns:
            Message ID
        """
        message_id = f"msg_{self._message_counter}_{int(time.time())}"
        self._message_counter += 1
        
        # Use default protocol if not specified
        if not protocol:
            protocol = self._default_protocol
        
        # Create message
        message = Message(
            message_id=message_id,
            sender_id=self._communicator_id,
            receiver_id=receiver_id,
            content=content,
            priority=priority,
            protocol=protocol
        )
        
        # Add to outgoing queue
        self._outgoing_queue.append(message)
        
        logger.debug(f"Queued message '{message_id}' to '{receiver_id}'")
        
        return message_id
    
    async def process_outgoing_queue(self) -> List[Dict[str, Any]]:
        """
        Process outgoing message queue
        
        Returns:
            List of send results
        """
        results = []
        
        # Sort by priority
        priority_order = {
            MessagePriority.CRITICAL: 0,
            MessagePriority.HIGH: 1,
            MessagePriority.MEDIUM: 2,
            MessagePriority.LOW: 3
        }
        
        self._outgoing_queue.sort(key=lambda m: priority_order.get(m.priority, 99))
        
        for message in self._outgoing_queue:
            result = await self._deliver_message(message)
            results.append(result)
            
            if result['success']:
                self._outgoing_queue.remove(message)
        
        return results
    
    async def _deliver_message(self, message: Message) -> Dict[str, Any]:
        """
        Deliver a message
        
        Args:
            message: Message to deliver
        
        Returns:
            Delivery result
        """
        start_time = time.time()
        
        try:
            # Get protocol
            protocol = self._protocols.get(message.protocol)
            if not protocol:
                return {
                    'success': False,
                    'error': 'Protocol not found',
                    'message_id': message.message_id
                }
            
            # Check if message type is supported
            message_type = message.content.get('type', 'default')
            if message_type not in protocol.supported_message_types:
                return {
                    'success': False,
                    'error': 'Message type not supported by protocol',
                    'message_id': message.message_id
                }
            
            # Simulate message delivery (in real implementation, would use actual network)
            await asyncio.sleep(0.01)
            
            # Update message status
            message.status = MessageStatus.DELIVERED
            self._delivered_messages[message.message_id] = message
            
            # Update stats
            delivery_time = time.time() - start_time
            self._communication_stats['messages_sent'] += 1
            self._communication_stats['messages_delivered'] += 1
            
            # Update average delivery time
            total_delivered = self._communication_stats['messages_delivered']
            current_avg = self._communication_stats['average_delivery_time']
            new_avg = ((current_avg * (total_delivered - 1)) + delivery_time) / total_delivered
            self._communication_stats['average_delivery_time'] = new_avg
            
            logger.debug(f"Delivered message '{message.message_id}' to '{message.receiver_id}'")
            
            return {
                'success': True,
                'message_id': message.message_id,
                'delivery_time': delivery_time
            }
        
        except Exception as e:
            logger.error(f"Error delivering message '{message.message_id}': {e}")
            message.status = MessageStatus.FAILED
            self._communication_stats['messages_failed'] += 1
            
            return {
                'success': False,
                'error': str(e),
                'message_id': message.message_id
            }
    
    async def receive_message(self, message: Message) -> Dict[str, Any]:
        """
        Receive a message from another agent
        
        Args:
            message: Received message
        
        Returns:
        Receive result
        """
        # Add to incoming queue
        self._incoming_queue.append(message)
        
        # Process message with handlers
        message_type = message.content.get('type', 'default')
        handlers = self._message_handlers.get(message_type, [])
        
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(f"Error in message handler: {e}")
        
        logger.debug(f"Received message '{message.message_id}' from '{message.sender_id}'")
        
        return {
            'success': True,
            'message_id': message.message_id
        }
    
    async def process_incoming_queue(self) -> List[Dict[str, Any]]:
        """
        Process incoming message queue
        
        Returns:
            List of processing results
        """
        results = []
        
        for message in self._incoming_queue:
            result = await self.receive_message(message)
            results.append(result)
        
        self._incoming_queue.clear()
        
        return results
    
    async def negotiate_protocol(self, other_agent_id: str) -> Optional[str]:
        """
        Negotiate protocol with another agent
        
        Args:
            other_agent_id: Other agent identifier
        
        Returns:
            Agreed protocol name or None
        """
        # Simple negotiation - use default protocol
        # In real implementation, would exchange capabilities and negotiate
        
        if self._default_protocol:
            logger.debug(f"Negotiated protocol '{self._default_protocol}' with agent '{other_agent_id}'")
            return self._default_protocol
        
        return None
    
    def route_message(self, message: Message) -> Optional[str]:
        """
        Get route for message
        
        Args:
            message: Message to route
        
        Returns:
            Route string or None if no route
        """
        receiver_id = message.receiver_id
        return self._routing_table.get(receiver_id)
    
    def get_communication_stats(self) -> Dict[str, Any]:
        """Get communication statistics"""
        return self._communication_stats.copy()
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get queue status"""
        return {
            'outgoing_queue_size': len(self._outgoing_queue),
            'incoming_queue_size': len(self._incoming_queue),
            'delivered_messages_count': len(self._delivered_messages)
        }
    
    def get_message(self, message_id: str) -> Optional[Message]:
        """
        Get message by ID
        
        Args:
            message_id: Message identifier
        
        Returns:
            Message or None if not found
        """
        return self._delivered_messages.get(message_id)
