"""
Plugin Interface System for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)


class PluginStatus(Enum):
    """Plugin lifecycle status"""
    UNLOADED = "unloaded"
    LOADING = "loading"
    LOADED = "loaded"
    INITIALIZING = "initializing"
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"
    DISABLED = "disabled"


class PluginType(Enum):
    """Plugin type categories"""
    SRO_EXTRACTOR = "sro_extractor"
    DOCUMENT_PROCESSOR = "document_processor"
    KNOWLEDGE_REASONER = "knowledge_reasoner"
    DATA_SOURCE = "data_source"
    VISUALIZATION = "visualization"
    UTILITY = "utility"
    ANALYTICS = "analytics"
    INTEGRATION = "integration"


class PluginCapability(Enum):
    """Plugin capabilities"""
    ENTITY_EXTRACTION = "entity_extraction"
    RELATIONSHIP_EXTRACTION = "relationship_extraction"
    TEXT_PROCESSING = "text_processing"
    DATA_VALIDATION = "data_validation"
    GRAPH_ANALYSIS = "graph_analysis"
    API_INTEGRATION = "api_integration"
    FILE_PROCESSING = "file_processing"
    REAL_TIME_PROCESSING = "real_time_processing"


@dataclass
class PluginMetadata:
    """Plugin metadata information"""
    name: str
    version: str
    description: str
    author: str
    email: str
    license: str
    homepage: Optional[str] = None
    repository: Optional[str] = None
    documentation: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    plugin_type: PluginType = PluginType.UTILITY
    capabilities: Set[PluginCapability] = field(default_factory=set)
    dependencies: Dict[str, str] = field(default_factory=dict)
    python_requires: str = ">=3.8"
    sro_app_version: str = ">=2.0.0"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class PluginConfiguration:
    """Plugin configuration schema"""
    config_schema: Dict[str, Any]
    default_values: Dict[str, Any] = field(default_factory=dict)
    required_fields: Set[str] = field(default_factory=set)
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    environment_variables: Dict[str, str] = field(default_factory=dict)


@dataclass
class PluginMessage:
    """Plugin communication message"""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender: str = ""
    receiver: str = ""
    message_type: str = "data"
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    priority: int = 0
    requires_response: bool = False
    correlation_id: Optional[str] = None


@dataclass
class PluginHealth:
    """Plugin health status"""
    status: str = "healthy"
    last_check: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    response_time: float = 0.0
    error_count: int = 0
    last_error: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)


class PluginValidationError(Exception):
    """Plugin validation error"""
    pass


class PluginCommunicationError(Exception):
    """Plugin communication error"""
    pass


class BasePlugin(ABC):
    """Abstract base class for all plugins"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.plugin_id = str(uuid.uuid4())
        self.config = config or {}
        self.status = PluginStatus.UNLOADED
        self.metadata = self.get_metadata()
        self.configuration = self.get_configuration()
        self.health = PluginHealth()
        self.message_handlers: Dict[str, Callable] = {}
        self.event_listeners: Dict[str, List[Callable]] = {}
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        
        # Validate plugin
        self._validate_plugin()
        
        logger.info(f"Initialized plugin: {self.metadata.name} v{self.metadata.version}")
    
    @abstractmethod
    def get_metadata(self) -> PluginMetadata:
        """Return plugin metadata"""
        pass
    
    @abstractmethod
    def get_configuration(self) -> PluginConfiguration:
        """Return plugin configuration schema"""
        pass
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize plugin resources and connections"""
        pass
    
    @abstractmethod
    async def start(self) -> bool:
        """Start plugin main functionality"""
        pass
    
    @abstractmethod
    async def stop(self) -> bool:
        """Stop plugin and cleanup resources"""
        pass
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute plugin main functionality"""
        pass
    
    async def load(self) -> bool:
        """Load plugin into memory"""
        try:
            self.status = PluginStatus.LOADING
            
            # Validate configuration
            await self._validate_configuration()
            
            # Register message handlers
            self._register_message_handlers()
            
            # Register event listeners
            self._register_event_listeners()
            
            self.status = PluginStatus.LOADED
            logger.info(f"Plugin {self.metadata.name} loaded successfully")
            return True
            
        except Exception as e:
            self.status = PluginStatus.ERROR
            logger.error(f"Failed to load plugin {self.metadata.name}: {e}")
            return False
    
    async def unload(self) -> bool:
        """Unload plugin from memory"""
        try:
            if self.status == PluginStatus.ACTIVE:
                await self.stop()
            
            # Clear message handlers
            self.message_handlers.clear()
            self.event_listeners.clear()
            
            # Clear message queue
            while not self._message_queue.empty():
                try:
                    self._message_queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
            
            self.status = PluginStatus.UNLOADED
            logger.info(f"Plugin {self.metadata.name} unloaded successfully")
            return True
            
        except Exception as e:
            self.status = PluginStatus.ERROR
            logger.error(f"Failed to unload plugin {self.metadata.name}: {e}")
            return False
    
    async def activate(self) -> bool:
        """Activate plugin (initialize and start)"""
        try:
            if self.status != PluginStatus.LOADED:
                if not await self.load():
                    return False
            
            self.status = PluginStatus.INITIALIZING
            
            # Initialize plugin
            if not await self.initialize():
                self.status = PluginStatus.ERROR
                return False
            
            # Start plugin
            if not await self.start():
                self.status = PluginStatus.ERROR
                return False
            
            self.status = PluginStatus.ACTIVE
            self._running = True
            
            # Start message processing
            asyncio.create_task(self._process_messages())
            
            logger.info(f"Plugin {self.metadata.name} activated successfully")
            return True
            
        except Exception as e:
            self.status = PluginStatus.ERROR
            logger.error(f"Failed to activate plugin {self.metadata.name}: {e}")
            return False
    
    async def deactivate(self) -> bool:
        """Deactivate plugin (stop and cleanup)"""
        try:
            self._running = False
            self.status = PluginStatus.STOPPING
            
            # Stop plugin
            if not await self.stop():
                self.status = PluginStatus.ERROR
                return False
            
            self.status = PluginStatus.STOPPED
            logger.info(f"Plugin {self.metadata.name} deactivated successfully")
            return True
            
        except Exception as e:
            self.status = PluginStatus.ERROR
            logger.error(f"Failed to deactivate plugin {self.metadata.name}: {e}")
            return False
    
    async def pause(self) -> bool:
        """Pause plugin execution"""
        if self.status == PluginStatus.ACTIVE:
            self.status = PluginStatus.PAUSED
            logger.info(f"Plugin {self.metadata.name} paused")
            return True
        return False
    
    async def resume(self) -> bool:
        """Resume plugin execution"""
        if self.status == PluginStatus.PAUSED:
            self.status = PluginStatus.ACTIVE
            logger.info(f"Plugin {self.metadata.name} resumed")
            return True
        return False
    
    async def send_message(self, message: PluginMessage) -> bool:
        """Send message to another plugin"""
        try:
            # Add sender if not specified
            if not message.sender:
                message.sender = self.plugin_id
            
            # Add timestamp if not specified
            if not message.timestamp:
                message.timestamp = datetime.now(timezone.utc)
            
            # Queue message for processing
            await self._message_queue.put(message)
            
            logger.debug(f"Plugin {self.metadata.name} queued message: {message.message_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message from plugin {self.metadata.name}: {e}")
            return False
    
    async def receive_message(self, message: PluginMessage) -> Optional[Dict[str, Any]]:
        """Receive and process message from another plugin"""
        try:
            # Check if message is for this plugin
            if message.receiver and message.receiver != self.plugin_id:
                return None
            
            # Find message handler
            handler = self.message_handlers.get(message.message_type)
            if not handler:
                logger.warning(f"No handler for message type: {message.message_type}")
                return None
            
            # Process message
            response = await handler(message)
            
            logger.debug(f"Plugin {self.metadata.name} processed message: {message.message_id}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to process message in plugin {self.metadata.name}: {e}")
            return None
    
    async def emit_event(self, event_type: str, data: Dict[str, Any]) -> bool:
        """Emit event to registered listeners"""
        try:
            listeners = self.event_listeners.get(event_type, [])
            
            for listener in listeners:
                try:
                    if asyncio.iscoroutinefunction(listener):
                        await listener(event_type, data)
                    else:
                        listener(event_type, data)
                except Exception as e:
                    logger.error(f"Event listener failed: {e}")
            
            logger.debug(f"Plugin {self.metadata.name} emitted event: {event_type}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to emit event from plugin {self.metadata.name}: {e}")
            return False
    
    async def get_health(self) -> PluginHealth:
        """Get plugin health status"""
        try:
            # Update health metrics
            self.health.last_check = datetime.now(timezone.utc)
            
            # Calculate response time (mock implementation)
            start_time = datetime.now(timezone.utc)
            await self._health_check()
            self.health.response_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            # Update status based on health check
            if self.health.error_count > 10:
                self.health.status = "unhealthy"
            elif self.health.error_count > 5:
                self.health.status = "degraded"
            else:
                self.health.status = "healthy"
            
            return self.health
            
        except Exception as e:
            self.health.status = "unhealthy"
            self.health.last_error = str(e)
            logger.error(f"Health check failed for plugin {self.metadata.name}: {e}")
            return self.health
    
    def register_message_handler(self, message_type: str, handler: Callable):
        """Register message handler"""
        self.message_handlers[message_type] = handler
        logger.debug(f"Registered message handler for {message_type} in plugin {self.metadata.name}")
    
    def register_event_listener(self, event_type: str, listener: Callable):
        """Register event listener"""
        if event_type not in self.event_listeners:
            self.event_listeners[event_type] = []
        self.event_listeners[event_type].append(listener)
        logger.debug(f"Registered event listener for {event_type} in plugin {self.metadata.name}")
    
    def unregister_message_handler(self, message_type: str):
        """Unregister message handler"""
        if message_type in self.message_handlers:
            del self.message_handlers[message_type]
            logger.debug(f"Unregistered message handler for {message_type} in plugin {self.metadata.name}")
    
    def unregister_event_listener(self, event_type: str, listener: Callable):
        """Unregister event listener"""
        if event_type in self.event_listeners:
            self.event_listeners[event_type].remove(listener)
            if not self.event_listeners[event_type]:
                del self.event_listeners[event_type]
            logger.debug(f"Unregistered event listener for {event_type} in plugin {self.metadata.name}")
    
    def get_plugin_info(self) -> Dict[str, Any]:
        """Get comprehensive plugin information"""
        return {
            "plugin_id": self.plugin_id,
            "metadata": {
                "name": self.metadata.name,
                "version": self.metadata.version,
                "description": self.metadata.description,
                "author": self.metadata.author,
                "license": self.metadata.license,
                "plugin_type": self.metadata.plugin_type.value,
                "capabilities": [cap.value for cap in self.metadata.capabilities],
                "dependencies": self.metadata.dependencies,
                "tags": self.metadata.tags
            },
            "status": self.status.value,
            "health": {
                "status": self.health.status,
                "last_check": self.health.last_check.isoformat(),
                "response_time": self.health.response_time,
                "error_count": self.health.error_count,
                "last_error": self.health.last_error
            },
            "configuration": {
                "schema": self.configuration.config_schema,
                "current_values": self.config
            },
            "message_handlers": list(self.message_handlers.keys()),
            "event_listeners": list(self.event_listeners.keys())
        }
    
    def _validate_plugin(self):
        """Validate plugin implementation"""
        # Check required metadata fields
        if not self.metadata.name:
            raise PluginValidationError("Plugin name is required")
        
        if not self.metadata.version:
            raise PluginValidationError("Plugin version is required")
        
        if not self.metadata.author:
            raise PluginValidationError("Plugin author is required")
        
        # Check version format
        if not self._is_valid_version(self.metadata.version):
            raise PluginValidationError(f"Invalid version format: {self.metadata.version}")
        
        # Check email format
        if self.metadata.email and not self._is_valid_email(self.metadata.email):
            raise PluginValidationError(f"Invalid email format: {self.metadata.email}")
    
    async def _validate_configuration(self):
        """Validate plugin configuration"""
        try:
            # Check required fields
            for field in self.configuration.required_fields:
                if field not in self.config:
                    raise PluginValidationError(f"Required configuration field missing: {field}")
            
            # Validate against schema
            await self._validate_config_schema()
            
            # Apply default values
            for key, value in self.configuration.default_values.items():
                if key not in self.config:
                    self.config[key] = value
            
        except Exception as e:
            raise PluginValidationError(f"Configuration validation failed: {e}")
    
    async def _validate_config_schema(self):
        """Validate configuration against schema"""
        # Simple schema validation (can be extended with jsonschema)
        schema = self.configuration.config_schema
        
        for field, field_schema in schema.items():
            if field in self.config:
                value = self.config[field]
                expected_type = field_schema.get("type")
                
                if expected_type and not isinstance(value, eval(expected_type)):
                    raise PluginValidationError(f"Configuration field {field} must be of type {expected_type}")
    
    def _register_message_handlers(self):
        """Register default message handlers"""
        # Register common handlers
        self.register_message_handler("ping", self._handle_ping)
        self.register_message_handler("status", self._handle_status)
        self.register_message_handler("config", self._handle_config)
    
    def _register_event_listeners(self):
        """Register default event listeners"""
        # Register common listeners
        self.register_event_listener("plugin_loaded", self._handle_plugin_loaded)
        self.register_event_listener("plugin_unloaded", self._handle_plugin_unloaded)
    
    async def _process_messages(self):
        """Process messages from queue"""
        while self._running:
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(self._message_queue.get(), timeout=1.0)
                await self.receive_message(message)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing message in plugin {self.metadata.name}: {e}")
                self.health.error_count += 1
    
    async def _health_check(self):
        """Perform health check (override in subclasses)"""
        # Default health check - override in subclasses
        pass
    
    async def _handle_ping(self, message: PluginMessage) -> Dict[str, Any]:
        """Handle ping message"""
        return {
            "message_type": "pong",
            "plugin_id": self.plugin_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    async def _handle_status(self, message: PluginMessage) -> Dict[str, Any]:
        """Handle status request"""
        health = await self.get_health()
        return {
            "status": self.status.value,
            "health": health.__dict__
        }
    
    async def _handle_config(self, message: PluginMessage) -> Dict[str, Any]:
        """Handle configuration request"""
        return {
            "config_schema": self.configuration.config_schema,
            "current_config": self.config
        }
    
    def _handle_plugin_loaded(self, event_type: str, data: Dict[str, Any]):
        """Handle plugin loaded event"""
        logger.debug(f"Plugin {self.metadata.name} received event: {event_type}")
    
    def _handle_plugin_unloaded(self, event_type: str, data: Dict[str, Any]):
        """Handle plugin unloaded event"""
        logger.debug(f"Plugin {self.metadata.name} received event: {event_type}")
    
    def _is_valid_version(self, version: str) -> bool:
        """Check if version string is valid (semantic versioning)"""
        import re
        pattern = r'^\d+\.\d+\.\d+(?:-[a-zA-Z0-9]+)?$'
        return bool(re.match(pattern, version))
    
    def _is_valid_email(self, email: str) -> bool:
        """Check if email string is valid"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def __str__(self) -> str:
        return f"{self.metadata.name} v{self.metadata.version} ({self.status.value})"
    
    def __repr__(self) -> str:
        return f"<BasePlugin {self.plugin_id}: {self.metadata.name}>"
