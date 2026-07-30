"""
Plugin Registry for SRO App V2

Reference: docs/DATABASE_DOCUMENTATION.md#migration-guidelines
Reference: docs/DATABASE_DOCUMENTATION.md#schema-documentation
"""

import json
import logging
from typing import Dict, Optional, Any
from datetime import datetime
from pathlib import Path
import asyncio

from fastapi.concurrency import run_in_threadpool
from .base import PluginMetadata, PluginStatus, PluginType, PluginResult

logger = logging.getLogger(__name__)


class PluginRegistry:
    """Plugin registry for managing plugin metadata and configurations"""
    
    def __init__(self, registry_file: Optional[str] = None):
        self.registry_file = registry_file or "data/plugin_registry.json"
        self.registry_data: Dict[str, Any] = {
            "plugins": {},
            "configurations": {},
            "dependencies": {},
            "last_updated": None
        }
        self._lock = asyncio.Lock()
        
    async def load_registry(self) -> PluginResult:
        """Load plugin registry from file"""
        async with self._lock:
            try:
                registry_path = Path(self.registry_file)
                
                if registry_path.exists():
                    def _load():
                        with open(registry_path, 'r', encoding='utf-8') as f:
                            return json.load(f)
                    self.registry_data = await run_in_threadpool(_load)
                    
                    logger.info(f"Plugin registry loaded from {self.registry_file}")
                    return PluginResult(
                        success=True,
                        data={"message": "Registry loaded successfully"}
                    )
                else:
                    # Create empty registry
                    await self._save_registry()
                    logger.info(f"Created new plugin registry at {self.registry_file}")
                    return PluginResult(
                        success=True,
                        data={"message": "New registry created"}
                    )
                    
            except Exception as e:
                error_msg = f"Failed to load plugin registry: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def save_registry(self) -> PluginResult:
        """Save plugin registry to file"""
        async with self._lock:
            return await self._save_registry()
    
    async def _save_registry(self) -> PluginResult:
        """Internal method to save registry"""
        try:
            # Ensure directory exists
            registry_path = Path(self.registry_file)
            registry_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Update timestamp
            self.registry_data["last_updated"] = datetime.now().isoformat()
            
            # Save to file (offload sync I/O to thread pool)
            def _save():
                with open(registry_path, 'w', encoding='utf-8') as f:
                    json.dump(self.registry_data, f, indent=2, ensure_ascii=False)
            await run_in_threadpool(_save)
            
            logger.debug(f"Plugin registry saved to {self.registry_file}")
            return PluginResult(success=True)
            
        except Exception as e:
            error_msg = f"Failed to save plugin registry: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def register_plugin(self, metadata: PluginMetadata) -> PluginResult:
        """Register a plugin in the registry"""
        async with self._lock:
            try:
                plugin_id = metadata.plugin_id
                
                # Check if plugin already exists
                if plugin_id in self.registry_data["plugins"]:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {metadata.name} already registered"
                    )
                
                # Add plugin to registry
                self.registry_data["plugins"][plugin_id] = metadata.to_dict()
                self.registry_data["configurations"][plugin_id] = {}
                self.registry_data["dependencies"][plugin_id] = metadata.dependencies
                
                # Save registry
                save_result = await self._save_registry()
                if not save_result.success:
                    return save_result
                
                logger.info(f"Plugin {metadata.name} registered in registry")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin_id, "name": metadata.name}
                )
                
            except Exception as e:
                error_msg = f"Failed to register plugin in registry: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def unregister_plugin(self, plugin_id: str) -> PluginResult:
        """Unregister a plugin from the registry"""
        async with self._lock:
            try:
                if plugin_id not in self.registry_data["plugins"]:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found in registry"
                    )
                
                plugin_name = self.registry_data["plugins"][plugin_id]["name"]
                
                # Remove plugin from registry
                del self.registry_data["plugins"][plugin_id]
                del self.registry_data["configurations"][plugin_id]
                del self.registry_data["dependencies"][plugin_id]
                
                # Save registry
                save_result = await self._save_registry()
                if not save_result.success:
                    return save_result
                
                logger.info(f"Plugin {plugin_name} unregistered from registry")
                return PluginResult(
                    success=True,
                    data={"plugin_id": plugin_id, "name": plugin_name}
                )
                
            except Exception as e:
                error_msg = f"Failed to unregister plugin from registry: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def get_plugin_metadata(self, plugin_id: str) -> PluginResult:
        """Get plugin metadata from registry"""
        try:
            if plugin_id not in self.registry_data["plugins"]:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found in registry"
                )
            
            metadata = self.registry_data["plugins"][plugin_id]
            return PluginResult(
                success=True,
                data=metadata
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin metadata: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def update_plugin_status(self, plugin_id: str, status: PluginStatus) -> PluginResult:
        """Update plugin status in registry"""
        async with self._lock:
            try:
                if plugin_id not in self.registry_data["plugins"]:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found in registry"
                    )
                
                # Update status
                if "status_history" not in self.registry_data["plugins"][plugin_id]:
                    self.registry_data["plugins"][plugin_id]["status_history"] = []
                
                self.registry_data["plugins"][plugin_id]["status_history"].append({
                    "status": status.value,
                    "timestamp": datetime.now().isoformat()
                })
                
                self.registry_data["plugins"][plugin_id]["current_status"] = status.value
                
                # Save registry
                save_result = await self._save_registry()
                if not save_result.success:
                    return save_result
                
                logger.debug(f"Plugin {plugin_id} status updated to {status.value}")
                return PluginResult(success=True)
                
            except Exception as e:
                error_msg = f"Failed to update plugin status: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def update_plugin_config(self, plugin_id: str, config: Dict[str, Any]) -> PluginResult:
        """Update plugin configuration in registry"""
        async with self._lock:
            try:
                if plugin_id not in self.registry_data["plugins"]:
                    return PluginResult(
                        success=False,
                        error=f"Plugin {plugin_id} not found in registry"
                    )
                
                # Update configuration
                self.registry_data["configurations"][plugin_id] = config
                
                # Save registry
                save_result = await self._save_registry()
                if not save_result.success:
                    return save_result
                
                logger.debug(f"Plugin {plugin_id} configuration updated")
                return PluginResult(success=True)
                
            except Exception as e:
                error_msg = f"Failed to update plugin config: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
    
    async def get_plugin_config(self, plugin_id: str) -> PluginResult:
        """Get plugin configuration from registry"""
        try:
            if plugin_id not in self.registry_data["plugins"]:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found in registry"
                )
            
            config = self.registry_data["configurations"].get(plugin_id, {})
            return PluginResult(
                success=True,
                data=config
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin config: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def list_plugins(
        self, 
        plugin_type: Optional[PluginType] = None,
        status: Optional[PluginStatus] = None
    ) -> PluginResult:
        """List all plugins in registry"""
        try:
            plugins = []
            
            for plugin_id, plugin_data in self.registry_data["plugins"].items():
                # Filter by type
                if plugin_type and plugin_data.get("plugin_type") != plugin_type.value:
                    continue
                
                # Filter by status
                if status and plugin_data.get("current_status") != status.value:
                    continue
                
                plugins.append({
                    "plugin_id": plugin_id,
                    **plugin_data
                })
            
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
    
    async def get_plugin_dependencies(self, plugin_id: str) -> PluginResult:
        """Get plugin dependencies from registry"""
        try:
            if plugin_id not in self.registry_data["plugins"]:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found in registry"
                )
            
            dependencies = self.registry_data["dependencies"].get(plugin_id, [])
            return PluginResult(
                success=True,
                data={"dependencies": dependencies}
            )
            
        except Exception as e:
            error_msg = f"Failed to get plugin dependencies: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_dependent_plugins(self, plugin_id: str) -> PluginResult:
        """Get plugins that depend on this plugin"""
        try:
            dependents = []
            
            for pid, deps in self.registry_data["dependencies"].items():
                if plugin_id in deps:
                    plugin_data = self.registry_data["plugins"].get(pid, {})
                    dependents.append({
                        "plugin_id": pid,
                        "name": plugin_data.get("name", "Unknown")
                    })
            
            return PluginResult(
                success=True,
                data={"dependents": dependents}
            )
            
        except Exception as e:
            error_msg = f"Failed to get dependent plugins: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def validate_dependencies(self, plugin_id: str) -> PluginResult:
        """Validate that all dependencies exist and are satisfied"""
        try:
            if plugin_id not in self.registry_data["plugins"]:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not found in registry"
                )
            
            dependencies = self.registry_data["dependencies"].get(plugin_id, [])
            missing_deps = []
            
            for dep_id in dependencies:
                if dep_id not in self.registry_data["plugins"]:
                    missing_deps.append(dep_id)
            
            if missing_deps:
                return PluginResult(
                    success=False,
                    error=f"Missing dependencies: {', '.join(missing_deps)}"
                )
            
            return PluginResult(
                success=True,
                data={"dependencies": dependencies}
            )
            
        except Exception as e:
            error_msg = f"Failed to validate dependencies: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_registry_stats(self) -> PluginResult:
        """Get registry statistics"""
        try:
            plugins = self.registry_data["plugins"]
            
            # Count by type
            type_counts = {}
            for plugin_data in plugins.values():
                plugin_type = plugin_data.get("plugin_type", "unknown")
                type_counts[plugin_type] = type_counts.get(plugin_type, 0) + 1
            
            # Count by status
            status_counts = {}
            for plugin_data in plugins.values():
                status = plugin_data.get("current_status", "unknown")
                status_counts[status] = status_counts.get(status, 0) + 1
            
            stats = {
                "total_plugins": len(plugins),
                "type_distribution": type_counts,
                "status_distribution": status_counts,
                "last_updated": self.registry_data.get("last_updated"),
                "registry_file": self.registry_file
            }
            
            return PluginResult(
                success=True,
                data=stats
            )
            
        except Exception as e:
            error_msg = f"Failed to get registry stats: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def export_registry(self, export_path: str) -> PluginResult:
        """Export registry to file"""
        try:
            export_data = {
                "exported_at": datetime.now().isoformat(),
                "version": "2.0.0",
                "registry": self.registry_data
            }
            
            export_file = Path(export_path)
            export_file.parent.mkdir(parents=True, exist_ok=True)
            
            def _export():
                with open(export_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
            await run_in_threadpool(_export)
            
            logger.info(f"Registry exported to {export_path}")
            return PluginResult(
                success=True,
                data={"export_path": export_path}
            )
            
        except Exception as e:
            error_msg = f"Failed to export registry: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def import_registry(self, import_path: str, merge: bool = False) -> PluginResult:
        """Import registry from file"""
        async with self._lock:
            try:
                import_file = Path(import_path)
                if not import_file.exists():
                    return PluginResult(
                        success=False,
                        error=f"Import file {import_path} not found"
                    )
                
                def _import():
                    with open(import_file, 'r', encoding='utf-8') as f:
                        return json.load(f)
                import_data = await run_in_threadpool(_import)
                
                if "registry" not in import_data:
                    return PluginResult(
                        success=False,
                        error="Invalid import file format"
                    )
                
                imported_registry = import_data["registry"]
                
                if not merge:
                    # Replace entire registry
                    self.registry_data = imported_registry
                else:
                    # Merge registries
                    self.registry_data["plugins"].update(imported_registry.get("plugins", {}))
                    self.registry_data["configurations"].update(imported_registry.get("configurations", {}))
                    self.registry_data["dependencies"].update(imported_registry.get("dependencies", {}))
                
                # Save merged registry
                save_result = await self._save_registry()
                if not save_result.success:
                    return save_result
                
                logger.info(f"Registry imported from {import_path}")
                return PluginResult(
                    success=True,
                    data={"import_path": import_path, "merge": merge}
                )
                
            except Exception as e:
                error_msg = f"Failed to import registry: {str(e)}"
                logger.error(error_msg)
                return PluginResult(success=False, error=error_msg)
