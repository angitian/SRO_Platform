"""
Plugin Manager for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Set, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import sys
from pathlib import Path
import importlib.util
import inspect
from concurrent.futures import ThreadPoolExecutor

from .plugin_interface import (
    BasePlugin, PluginStatus, PluginType,
    PluginMessage, PluginHealth, PluginValidationError
)

logger = logging.getLogger(__name__)


@dataclass
class PluginInfo:
    """Plugin information for management"""
    plugin_id: str
    plugin_class: type
    plugin_instance: Optional[BasePlugin]
    file_path: str
    metadata: Dict[str, Any]
    load_time: datetime
    last_accessed: datetime
    access_count: int = 0
    is_enabled: bool = True
    auto_start: bool = False


@dataclass
class DependencyInfo:
    """Plugin dependency information"""
    plugin_id: str
    dependencies: Set[str]
    dependents: Set[str]
    circular_dependencies: Set[str]


@dataclass
class PluginMetrics:
    """Plugin performance metrics"""
    total_plugins: int
    active_plugins: int
    failed_plugins: int
    total_executions: int
    successful_executions: int
    failed_executions: int
    average_response_time: float
    memory_usage: Dict[str, float]
    cpu_usage: Dict[str, float]


class PluginManager:
    """Central plugin management system"""
    
    def __init__(
        self,
        plugin_directories: List[str] = None,
        max_concurrent_plugins: int = 50,
        auto_discovery: bool = True,
        health_check_interval: float = 30.0
    ):
        self.plugin_directories = plugin_directories or [
            "plugins",
            "backend/plugins",
            "custom_plugins"
        ]
        self.max_concurrent_plugins = max_concurrent_plugins
        self.auto_discovery = auto_discovery
        self.health_check_interval = health_check_interval
        
        # Plugin storage
        self.plugins: Dict[str, PluginInfo] = {}
        self.plugin_instances: Dict[str, BasePlugin] = {}
        self.loaded_plugins: Dict[str, BasePlugin] = {}
        self.active_plugins: Dict[str, BasePlugin] = {}
        
        # Dependency management
        self.dependencies: Dict[str, DependencyInfo] = {}
        self.loading_order: List[str] = []
        
        # Communication
        self.message_router: Dict[str, BasePlugin] = {}
        self.global_listeners: Dict[str, List[Callable]] = {}
        
        # Monitoring
        self.metrics = PluginMetrics(
            total_plugins=0,
            active_plugins=0,
            failed_plugins=0,
            total_executions=0,
            successful_executions=0,
            failed_executions=0,
            average_response_time=0.0,
            memory_usage={},
            cpu_usage={}
        )
        
        # Execution control
        self._executor = ThreadPoolExecutor(max_workers=10)
        self._health_check_task: Optional[asyncio.Task] = None
        self._running = False
        self._shutdown_event = asyncio.Event()
        
        logger.info("Initialized PluginManager")
    
    async def start(self) -> bool:
        """Start plugin manager"""
        try:
            self._running = True
            
            # Discover plugins if auto-discovery is enabled
            if self.auto_discovery:
                await self.discover_plugins()
            
            # Start health monitoring
            self._health_check_task = asyncio.create_task(self._health_monitor())
            
            logger.info("PluginManager started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start PluginManager: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop plugin manager and all plugins"""
        try:
            self._running = False
            self._shutdown_event.set()
            
            # Stop health monitoring
            if self._health_check_task:
                self._health_check_task.cancel()
                try:
                    await self._health_check_task
                except asyncio.CancelledError:
                    pass
            
            # Deactivate all active plugins
            await self.deactivate_all_plugins()
            
            # Unload all plugins
            await self.unload_all_plugins()
            
            # Shutdown executor
            self._executor.shutdown(wait=True)
            
            logger.info("PluginManager stopped successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop PluginManager: {e}")
            return False
    
    async def discover_plugins(self) -> List[str]:
        """Discover plugins in configured directories"""
        discovered_plugins = []
        
        for directory in self.plugin_directories:
            try:
                plugin_path = Path(directory)
                if not plugin_path.exists():
                    logger.debug(f"Plugin directory does not exist: {directory}")
                    continue
                
                # Find Python files
                for py_file in plugin_path.rglob("*.py"):
                    if py_file.name.startswith("__"):
                        continue
                    
                    try:
                        plugin_id = await self._load_plugin_metadata(py_file)
                        if plugin_id:
                            discovered_plugins.append(plugin_id)
                            logger.debug(f"Discovered plugin: {plugin_id}")
                    
                    except Exception as e:
                        logger.warning(f"Failed to load plugin metadata from {py_file}: {e}")
            
            except Exception as e:
                logger.error(f"Failed to scan plugin directory {directory}: {e}")
        
        # Update metrics
        self.metrics.total_plugins = len(self.plugins)
        
        logger.info(f"Discovered {len(discovered_plugins)} plugins")
        return discovered_plugins
    
    async def load_plugin(self, plugin_id: str) -> bool:
        """Load a specific plugin"""
        try:
            if plugin_id in self.loaded_plugins:
                logger.warning(f"Plugin {plugin_id} is already loaded")
                return True
            
            if plugin_id not in self.plugins:
                logger.error(f"Plugin {plugin_id} not found")
                return False
            
            plugin_info = self.plugins[plugin_id]
            
            # Check dependencies
            if not await self._check_dependencies(plugin_id):
                logger.error(f"Dependencies not satisfied for plugin {plugin_id}")
                return False
            
            # Load plugin module
            plugin_instance = await self._instantiate_plugin(plugin_info)
            
            # Load plugin
            if await plugin_instance.load():
                self.loaded_plugins[plugin_id] = plugin_instance
                plugin_info.plugin_instance = plugin_instance
                plugin_info.last_accessed = datetime.now(timezone.utc)
                plugin_info.access_count += 1
                
                # Register with message router
                self.message_router[plugin_id] = plugin_instance
                
                logger.info(f"Loaded plugin: {plugin_id}")
                return True
            else:
                logger.error(f"Failed to load plugin: {plugin_id}")
                return False
        
        except Exception as e:
            logger.error(f"Error loading plugin {plugin_id}: {e}")
            return False
    
    async def unload_plugin(self, plugin_id: str) -> bool:
        """Unload a specific plugin"""
        try:
            if plugin_id not in self.loaded_plugins:
                logger.warning(f"Plugin {plugin_id} is not loaded")
                return True
            
            plugin_instance = self.loaded_plugins[plugin_id]
            
            # Deactivate if active
            if plugin_id in self.active_plugins:
                await self.deactivate_plugin(plugin_id)
            
            # Unload plugin
            if await plugin_instance.unload():
                # Remove from loaded plugins
                del self.loaded_plugins[plugin_id]
                
                # Remove from message router
                if plugin_id in self.message_router:
                    del self.message_router[plugin_id]
                
                # Update plugin info
                if plugin_id in self.plugins:
                    self.plugins[plugin_id].plugin_instance = None
                
                logger.info(f"Unloaded plugin: {plugin_id}")
                return True
            else:
                logger.error(f"Failed to unload plugin: {plugin_id}")
                return False
        
        except Exception as e:
            logger.error(f"Error unloading plugin {plugin_id}: {e}")
            return False
    
    async def activate_plugin(self, plugin_id: str) -> bool:
        """Activate a specific plugin"""
        try:
            if plugin_id in self.active_plugins:
                logger.warning(f"Plugin {plugin_id} is already active")
                return True
            
            if plugin_id not in self.loaded_plugins:
                if not await self.load_plugin(plugin_id):
                    return False
            
            plugin_instance = self.loaded_plugins[plugin_id]
            
            # Activate plugin
            if await plugin_instance.activate():
                self.active_plugins[plugin_id] = plugin_instance
                
                # Update metrics
                self.metrics.active_plugins = len(self.active_plugins)
                
                logger.info(f"Activated plugin: {plugin_id}")
                return True
            else:
                logger.error(f"Failed to activate plugin: {plugin_id}")
                return False
        
        except Exception as e:
            logger.error(f"Error activating plugin {plugin_id}: {e}")
            return False
    
    async def deactivate_plugin(self, plugin_id: str) -> bool:
        """Deactivate a specific plugin"""
        try:
            if plugin_id not in self.active_plugins:
                logger.warning(f"Plugin {plugin_id} is not active")
                return True
            
            plugin_instance = self.active_plugins[plugin_id]
            
            # Deactivate plugin
            if await plugin_instance.deactivate():
                # Remove from active plugins
                del self.active_plugins[plugin_id]
                
                # Update metrics
                self.metrics.active_plugins = len(self.active_plugins)
                
                logger.info(f"Deactivated plugin: {plugin_id}")
                return True
            else:
                logger.error(f"Failed to deactivate plugin: {plugin_id}")
                return False
        
        except Exception as e:
            logger.error(f"Error deactivating plugin {plugin_id}: {e}")
            return False
    
    async def execute_plugin(
        self,
        plugin_id: str,
        input_data: Dict[str, Any],
        timeout: float = 30.0
    ) -> Optional[Dict[str, Any]]:
        """Execute a plugin with input data"""
        try:
            if plugin_id not in self.active_plugins:
                logger.error(f"Plugin {plugin_id} is not active")
                return None
            
            plugin_instance = self.active_plugins[plugin_id]
            
            # Update metrics
            self.metrics.total_executions += 1
            
            # Execute with timeout
            start_time = datetime.now(timezone.utc)
            
            result = await asyncio.wait_for(
                plugin_instance.execute(input_data),
                timeout=timeout
            )
            
            # Update metrics
            execution_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            self._update_response_time(execution_time)
            self.metrics.successful_executions += 1
            
            # Update plugin access info
            if plugin_id in self.plugins:
                self.plugins[plugin_id].last_accessed = datetime.now(timezone.utc)
                self.plugins[plugin_id].access_count += 1
            
            logger.debug(f"Executed plugin {plugin_id} in {execution_time:.2f}s")
            return result
        
        except asyncio.TimeoutError:
            logger.error(f"Plugin {plugin_id} execution timed out")
            self.metrics.failed_executions += 1
            return None
        
        except Exception as e:
            logger.error(f"Error executing plugin {plugin_id}: {e}")
            self.metrics.failed_executions += 1
            return None
    
    async def send_message(self, message: PluginMessage) -> bool:
        """Send message between plugins"""
        try:
            if not message.receiver:
                logger.error("Message receiver not specified")
                return False
            
            if message.receiver not in self.message_router:
                logger.error(f"Plugin {message.receiver} not found in message router")
                return False
            
            receiver_plugin = self.message_router[message.receiver]
            
            # Send message
            success = await receiver_plugin.send_message(message)
            
            if success:
                logger.debug(f"Message sent from {message.sender} to {message.receiver}")
            
            return success
        
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False
    
    async def broadcast_message(self, message: PluginMessage, plugin_type: Optional[PluginType] = None) -> int:
        """Broadcast message to multiple plugins"""
        sent_count = 0
        
        try:
            for plugin_id, plugin_instance in self.active_plugins.items():
                # Filter by plugin type if specified
                if plugin_type and plugin_instance.metadata.plugin_type != plugin_type:
                    continue
                
                # Skip sender
                if message.sender and plugin_id == message.sender:
                    continue
                
                # Create copy of message for each receiver
                message_copy = PluginMessage(
                    sender=message.sender,
                    receiver=plugin_id,
                    message_type=message.message_type,
                    payload=message.payload.copy(),
                    priority=message.priority,
                    requires_response=message.requires_response
                )
                
                if await self.send_message(message_copy):
                    sent_count += 1
            
            logger.debug(f"Broadcast message sent to {sent_count} plugins")
            return sent_count
        
        except Exception as e:
            logger.error(f"Error broadcasting message: {e}")
            return 0
    
    async def get_plugin_health(self, plugin_id: str) -> Optional[PluginHealth]:
        """Get health status of a specific plugin"""
        try:
            if plugin_id not in self.active_plugins:
                return None
            
            plugin_instance = self.active_plugins[plugin_id]
            return await plugin_instance.get_health()
        
        except Exception as e:
            logger.error(f"Error getting health for plugin {plugin_id}: {e}")
            return None
    
    async def get_all_plugin_health(self) -> Dict[str, PluginHealth]:
        """Get health status of all active plugins"""
        health_status = {}
        
        try:
            for plugin_id in self.active_plugins:
                health = await self.get_plugin_health(plugin_id)
                if health:
                    health_status[plugin_id] = health
            
            return health_status
        
        except Exception as e:
            logger.error(f"Error getting all plugin health: {e}")
            return {}
    
    def get_plugin_list(self, status_filter: Optional[PluginStatus] = None) -> List[Dict[str, Any]]:
        """Get list of plugins with optional status filter"""
        plugins = []
        
        try:
            for plugin_id, plugin_info in self.plugins.items():
                plugin_status = None
                
                # Determine current status
                if plugin_id in self.active_plugins:
                    plugin_status = PluginStatus.ACTIVE
                elif plugin_id in self.loaded_plugins:
                    plugin_status = PluginStatus.LOADED
                else:
                    plugin_status = PluginStatus.UNLOADED
                
                # Apply filter if specified
                if status_filter and plugin_status != status_filter:
                    continue
                
                plugins.append({
                    "plugin_id": plugin_id,
                    "name": plugin_info.metadata.get("name", plugin_id),
                    "version": plugin_info.metadata.get("version", "unknown"),
                    "type": plugin_info.metadata.get("plugin_type", "unknown"),
                    "status": plugin_status.value,
                    "is_enabled": plugin_info.is_enabled,
                    "auto_start": plugin_info.auto_start,
                    "load_time": plugin_info.load_time.isoformat(),
                    "access_count": plugin_info.access_count,
                    "last_accessed": plugin_info.last_accessed.isoformat()
                })
            
            return plugins
        
        except Exception as e:
            logger.error(f"Error getting plugin list: {e}")
            return []
    
    def get_metrics(self) -> PluginMetrics:
        """Get plugin manager metrics"""
        return self.metrics
    
    async def activate_all_plugins(self) -> Dict[str, bool]:
        """Activate all enabled plugins"""
        results = {}
        
        try:
            # Calculate loading order based on dependencies
            await self._calculate_loading_order()
            
            # Activate plugins in order
            for plugin_id in self.loading_order:
                if self.plugins[plugin_id].is_enabled:
                    results[plugin_id] = await self.activate_plugin(plugin_id)
                else:
                    results[plugin_id] = False
            
            logger.info(f"Activated {sum(results.values())} out of {len(results)} plugins")
            return results
        
        except Exception as e:
            logger.error(f"Error activating all plugins: {e}")
            return {}
    
    async def deactivate_all_plugins(self) -> Dict[str, bool]:
        """Deactivate all active plugins"""
        results = {}
        
        try:
            # Deactivate in reverse order
            for plugin_id in reversed(self.loading_order):
                if plugin_id in self.active_plugins:
                    results[plugin_id] = await self.deactivate_plugin(plugin_id)
            
            logger.info(f"Deactivated {sum(results.values())} plugins")
            return results
        
        except Exception as e:
            logger.error(f"Error deactivating all plugins: {e}")
            return {}
    
    async def unload_all_plugins(self) -> Dict[str, bool]:
        """Unload all loaded plugins"""
        results = {}
        
        try:
            # Get list of loaded plugins
            loaded_plugin_ids = list(self.loaded_plugins.keys())
            
            for plugin_id in loaded_plugin_ids:
                results[plugin_id] = await self.unload_plugin(plugin_id)
            
            logger.info(f"Unloaded {sum(results.values())} plugins")
            return results
        
        except Exception as e:
            logger.error(f"Error unloading all plugins: {e}")
            return {}
    
    async def _load_plugin_metadata(self, file_path: Path) -> Optional[str]:
        """Load plugin metadata from file"""
        try:
            # Load module
            spec = importlib.util.spec_from_file_location("plugin_module", file_path)
            if not spec or not spec.loader:
                return None
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find plugin classes
            plugin_classes = []
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, BasePlugin) and 
                    obj != BasePlugin):
                    plugin_classes.append(obj)
            
            if not plugin_classes:
                return None
            
            # Use first plugin class found
            plugin_class = plugin_classes[0]
            
            # Create temporary instance to get metadata
            temp_instance = plugin_class()
            metadata = temp_instance.get_metadata()
            
            plugin_id = f"{metadata.name}_{metadata.version}".replace(".", "_").replace(" ", "_").lower()
            
            # Store plugin info
            self.plugins[plugin_id] = PluginInfo(
                plugin_id=plugin_id,
                plugin_class=plugin_class,
                plugin_instance=None,
                file_path=str(file_path),
                metadata={
                    "name": metadata.name,
                    "version": metadata.version,
                    "description": metadata.description,
                    "author": metadata.author,
                    "license": metadata.license,
                    "plugin_type": metadata.plugin_type,
                    "capabilities": metadata.capabilities,
                    "dependencies": metadata.dependencies
                },
                load_time=datetime.now(timezone.utc),
                last_accessed=datetime.now(timezone.utc)
            )
            
            # Store dependency info
            self.dependencies[plugin_id] = DependencyInfo(
                plugin_id=plugin_id,
                dependencies=set(metadata.dependencies.keys()),
                dependents=set(),
                circular_dependencies=set()
            )
            
            return plugin_id
        
        except Exception as e:
            logger.error(f"Error loading plugin metadata from {file_path}: {e}")
            return None
    
    async def _instantiate_plugin(self, plugin_info: PluginInfo) -> BasePlugin:
        """Instantiate plugin from class"""
        try:
            # Load module again to get fresh instance
            spec = importlib.util.spec_from_file_location("plugin_module", plugin_info.file_path)
            if not spec or not spec.loader:
                raise PluginValidationError(f"Cannot load plugin module: {plugin_info.file_path}")
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find plugin class
            plugin_class = None
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, BasePlugin) and 
                    obj != BasePlugin):
                    plugin_class = obj
                    break
            
            if not plugin_class:
                raise PluginValidationError(f"Plugin class not found in {plugin_info.file_path}")
            
            # Instantiate plugin
            plugin_instance = plugin_class()
            
            return plugin_instance
        
        except Exception as e:
            logger.error(f"Error instantiating plugin {plugin_info.plugin_id}: {e}")
            raise
    
    async def _check_dependencies(self, plugin_id: str) -> bool:
        """Check if plugin dependencies are satisfied"""
        try:
            if plugin_id not in self.dependencies:
                return True
            
            dep_info = self.dependencies[plugin_id]
            
            for dep_id in dep_info.dependencies:
                if dep_id not in self.loaded_plugins:
                    logger.warning(f"Dependency {dep_id} not loaded for plugin {plugin_id}")
                    return False
            
            return True
        
        except Exception as e:
            logger.error(f"Error checking dependencies for {plugin_id}: {e}")
            return False
    
    async def _calculate_loading_order(self):
        """Calculate plugin loading order based on dependencies"""
        try:
            # Build dependency graph
            visited = set()
            temp_visited = set()
            order = []
            
            def visit(plugin_id: str):
                if plugin_id in temp_visited:
                    # Circular dependency detected
                    logger.warning(f"Circular dependency detected involving {plugin_id}")
                    return
                
                if plugin_id in visited:
                    return
                
                temp_visited.add(plugin_id)
                
                # Visit dependencies first
                if plugin_id in self.dependencies:
                    for dep_id in self.dependencies[plugin_id].dependencies:
                        if dep_id in self.plugins:
                            visit(dep_id)
                
                temp_visited.remove(plugin_id)
                visited.add(plugin_id)
                order.append(plugin_id)
            
            # Visit all plugins
            for plugin_id in self.plugins:
                if plugin_id not in visited:
                    visit(plugin_id)
            
            self.loading_order = order
            logger.debug(f"Calculated loading order: {order}")
        
        except Exception as e:
            logger.error(f"Error calculating loading order: {e}")
            self.loading_order = list(self.plugins.keys())
    
    async def _health_monitor(self):
        """Monitor plugin health"""
        while self._running and not self._shutdown_event.is_set():
            try:
                # Check health of all active plugins
                for plugin_id in list(self.active_plugins.keys()):
                    health = await self.get_plugin_health(plugin_id)
                    if health and health.status == "unhealthy":
                        logger.warning(f"Plugin {plugin_id} is unhealthy")
                
                # Wait for next check
                await asyncio.sleep(self.health_check_interval)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health monitor: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def _update_response_time(self, execution_time: float):
        """Update average response time metric"""
        if self.metrics.total_executions == 0:
            self.metrics.average_response_time = execution_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.metrics.average_response_time = (
                alpha * execution_time + 
                (1 - alpha) * self.metrics.average_response_time
            )
    
    def __del__(self):
        """Cleanup on deletion"""
        try:
            self._executor.shutdown(wait=False)
        except Exception:
            pass
