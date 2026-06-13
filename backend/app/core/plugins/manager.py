"""
Plugin Manager for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

from .base import (
    AbstractPlugin, PluginResult, PluginStatus, PluginType
)
from .registry import PluginRegistry
from .loader import PluginLoader

logger = logging.getLogger(__name__)


class PluginManager:
    """Central plugin management system"""
    
    def __init__(self, registry: PluginRegistry, loader: PluginLoader):
        self.registry = registry
        self.loader = loader
        self.plugins: Dict[str, AbstractPlugin] = {}
        self.plugin_dependencies: Dict[str, List[str]] = {}
        self.execution_history: List[Dict[str, Any]] = []
        self._lock = asyncio.Lock()
        
    async def initialize(self):
        """Initialize plugin manager"""
        logger.info("Initializing Plugin Manager...")
        await self.registry.load_registry()
        await self.loader.discover_plugins()
        logger.info("Plugin Manager initialized successfully")
    
    async def register_plugin(self, plugin: AbstractPlugin) -> PluginResult:
        """Register a new plugin"""
        async with self._lock:
            try:
                if plugin.plugin_id in self.plugins:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin.name} already registered"
                    )
                
                # Check dependencies
                dep_check = await self._check_dependencies(plugin)
                if not dep_check.success:
                    return dep_check
                
                # Register plugin
                self.plugins[plugin.plugin_id] = plugin
                self.plugin_dependencies[plugin.plugin_id] = plugin.metadata.dependencies
                
                # Update registry
                await self.registry.register_plugin(plugin.metadata)
                
                logger.info(f"Plugin {plugin.name} registered successfully")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin.plugin_id, "name": plugin.name}
                )
                
            except Exception as e:
                error_msg = f"Failed to register plugin: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def unregister_plugin(self, plugin_id: str) -> PluginResult:
        """Unregister a plugin"""
        async with self._lock:
            try:
                if plugin_id not in self.plugins:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found"
                    )
                
                plugin = self.plugins[plugin_id]
                
                # Check if other plugins depend on this one
                dependents = await self._get_dependent_plugins(plugin_id)
                if dependents:
                    return PluginResult(
                        success=False,
                        error=f"Cannot unregister plugin {plugin.name}: required by {', '.join(dependents)}"
                    )
                
                # Cleanup plugin
                await plugin.cleanup()
                
                # Remove from manager
                del self.plugins[plugin_id]
                del self.plugin_dependencies[plugin_id]
                
                # Update registry
                await self.registry.unregister_plugin(plugin_id)
                
                logger.info(f"Plugin {plugin.name} unregistered successfully")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin_id, "name": plugin.name}
                )
                
            except Exception as e:
                error_msg = f"Failed to unregister plugin: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def load_plugin(self, plugin_path: str, config: Optional[Dict[str, Any]] = None) -> PluginResult:
        """Load and register a plugin from file"""
        try:
            # Load plugin
            load_result = await self.loader.load_plugin(plugin_path)
            if not load_result.success:
                return load_result
            
            plugin = load_result.data["plugin"]
            
            # Initialize plugin
            init_result = await plugin.initialize(config or {})
            if not init_result.success:
                return init_result
            
            # Register plugin
            return await self.register_plugin(plugin)
            
        except Exception as e:
            error_msg = f"Failed to load plugin from {plugin_path}: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def enable_plugin(self, plugin_id: str) -> PluginResult:
        """Enable a plugin"""
        async with self._lock:
            try:
                if plugin_id not in self.plugins:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found"
                    )
                
                plugin = self.plugins[plugin_id]
                
                if plugin.status == PluginStatus.ACTIVE:
                    return PluginResult(
                        success=True,
                        data={"message": f"Plugin {plugin.name} is already active"}
                    )
                
                # Check dependencies
                dep_check = await self._ensure_dependencies_active(plugin_id)
                if not dep_check.success:
                    return dep_check
                
                plugin.status = PluginStatus.ACTIVE
                await self.registry.update_plugin_status(plugin_id, PluginStatus.ACTIVE)
                
                logger.info(f"Plugin {plugin.name} enabled successfully")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin_id, "name": plugin.name, "status": "active"}
                )
                
            except Exception as e:
                error_msg = f"Failed to enable plugin: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def disable_plugin(self, plugin_id: str) -> PluginResult:
        """Disable a plugin"""
        async with self._lock:
            try:
                if plugin_id not in self.plugins:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found"
                    )
                
                plugin = self.plugins[plugin_id]
                
                if plugin.status == PluginStatus.INACTIVE:
                    return PluginResult(
                        success=True,
                        data={"message": f"Plugin {plugin.name} is already inactive"}
                    )
                
                # Check if other plugins depend on this one
                dependents = await self._get_active_dependent_plugins(plugin_id)
                if dependents:
                    return PluginResult(
                        success=False,
                        error=f"Cannot disable plugin {plugin.name}: required by active plugins {', '.join(dependents)}"
                    )
                
                plugin.status = PluginStatus.INACTIVE
                await self.registry.update_plugin_status(plugin_id, PluginStatus.INACTIVE)
                
                logger.info(f"Plugin {plugin.name} disabled successfully")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin_id, "name": plugin.name, "status": "inactive"}
                )
                
            except Exception as e:
                error_msg = f"Failed to disable plugin: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def execute_plugin(
        self, 
        plugin_id: str, 
        data: Dict[str, Any],
        timeout: Optional[float] = None
    ) -> PluginResult:
        """Execute a plugin"""
        try:
            if plugin_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            plugin = self.plugins[plugin_id]
            
            if plugin.status != PluginStatus.ACTIVE:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin.name} is not active (status: {plugin.status.value})"
                )
            
            # Validate input
            validation_result = await plugin.validate_input(data)
            if not validation_result.success:
                return validation_result
            
            # Execute plugin
            start_time = datetime.now()
            
            if timeout:
                result = await asyncio.wait_for(plugin.execute(data), timeout=timeout)
            else:
                result = await plugin.execute(data)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            result.execution_time = execution_time
            
            # Log execution
            plugin._log_execution(execution_time)
            await self._log_execution(plugin_id, data, result, execution_time)
            
            return result
            
        except asyncio.TimeoutError:
            error_msg = f"Plugin {plugin_id} execution timed out"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
        except Exception as e:
            error_msg = f"Plugin execution failed: {str(e)}"
            logger.error(error_msg)
            if plugin_id in self.plugins:
                self.plugins[plugin_id]._log_error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_plugin_status(self, plugin_id: str) -> PluginResult:
        """Get plugin status"""
        try:
            if plugin_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            plugin = self.plugins[plugin_id]
            status = await plugin.get_status()
            
            return PluginResult(
                success=True,
                data=status
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin status: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def list_plugins(
        self, 
        plugin_type: Optional[PluginType] = None,
        status: Optional[PluginStatus] = None
    ) -> PluginResult:
        """List all plugins"""
        try:
            plugins = []
            
            for plugin in self.plugins.values():
                # Filter by type
                if plugin_type and plugin.plugin_type != plugin_type:
                    continue
                
                # Filter by status
                if status and plugin.status != status:
                    continue
                
                plugins.append(await plugin.get_status())
            
            return PluginResult(
                success=True,
                data={
                    "plugins": plugins,
                    "total_count": len(plugins)
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to list plugins: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_plugin_info(self, plugin_id: str) -> PluginResult:
        """Get detailed plugin information"""
        try:
            if plugin_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            plugin = self.plugins[plugin_id]
            
            info = {
                "metadata": plugin.metadata.to_dict(),
                "status": await plugin.get_status(),
                "config": plugin.config,
                "dependencies": self.plugin_dependencies.get(plugin_id, []),
                "dependents": await self._get_dependent_plugins(plugin_id)
            }
            
            return PluginResult(
                success=True,
                data=info
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin info: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def update_plugin_config(
        self, 
        plugin_id: str, 
        config: Dict[str, Any]
    ) -> PluginResult:
        """Update plugin configuration"""
        try:
            if plugin_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found"
                )
            
            plugin = self.plugins[plugin_id]
            result = await plugin.update_config(config)
            
            if result.success:
                await self.registry.update_plugin_config(plugin_id, config)
            
            return result
            
        except Exception as e:
            error_msg = f"Failed to update plugin config: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_execution_history(
        self, 
        plugin_id: Optional[str] = None,
        limit: int = 100
    ) -> PluginResult:
        """Get plugin execution history"""
        try:
            history = self.execution_history
            
            if plugin_id:
                history = [h for h in history if h["plugin_id"] == plugin_id]
            
            # Sort by timestamp descending and limit
            history.sort(key=lambda x: x["timestamp"], reverse=True)
            history = history[:limit]
            
            return PluginResult(
                success=True,
                data={
                    "history": history,
                    "total_count": len(history)
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to get execution history: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _check_dependencies(self, plugin: AbstractPlugin) -> PluginResult:
        """Check if plugin dependencies are satisfied"""
        for dep_id in plugin.metadata.dependencies:
            if dep_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Dependency {dep_id} not found for plugin {plugin.name}"
                )
        
        return PluginResult(success=True)
    
    async def _ensure_dependencies_active(self, plugin_id: str) -> PluginResult:
        """Ensure all dependencies are active"""
        for dep_id in self.plugin_dependencies.get(plugin_id, []):
            if dep_id not in self.plugins:
                return PluginResult(
                    success=False,
                    error=f"Dependency {dep_id} not found"
                )
            
            if self.plugins[dep_id].status != PluginStatus.ACTIVE:
                return PluginResult(
                    success=False,
                    error=f"Dependency {dep_id} is not active"
                )
        
        return PluginResult(success=True)
    
    async def _get_dependent_plugins(self, plugin_id: str) -> List[str]:
        """Get plugins that depend on this plugin"""
        dependents = []
        for pid, deps in self.plugin_dependencies.items():
            if plugin_id in deps and pid != plugin_id:
                plugin = self.plugins.get(pid)
                if plugin:
                    dependents.append(plugin.name)
        return dependents
    
    async def _get_active_dependent_plugins(self, plugin_id: str) -> List[str]:
        """Get active plugins that depend on this plugin"""
        dependents = []
        for pid, deps in self.plugin_dependencies.items():
            if plugin_id in deps and pid != plugin_id:
                plugin = self.plugins.get(pid)
                if plugin and plugin.status == PluginStatus.ACTIVE:
                    dependents.append(plugin.name)
        return dependents
    
    async def _log_execution(
        self, 
        plugin_id: str, 
        input_data: Dict[str, Any], 
        result: PluginResult, 
        execution_time: float
    ):
        """Log plugin execution"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "plugin_id": plugin_id,
            "plugin_name": self.plugins[plugin_id].name,
            "input_data_hash": hash(json.dumps(input_data, sort_keys=True)),
            "success": result.success,
            "execution_time": execution_time,
            "error": result.error
        }
        
        self.execution_history.append(log_entry)
        
        # Keep only last 1000 entries
        if len(self.execution_history) > 1000:
            self.execution_history = self.execution_history[-1000:]
    
    async def cleanup(self):
        """Cleanup plugin manager"""
        logger.info("Cleaning up Plugin Manager...")
        
        # Cleanup all plugins
        for plugin in self.plugins.values():
            try:
                await plugin.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up plugin {plugin.name}: {e}")
        
        # Clear data
        self.plugins.clear()
        self.plugin_dependencies.clear()
        self.execution_history.clear()
        
        logger.info("Plugin Manager cleanup completed")
