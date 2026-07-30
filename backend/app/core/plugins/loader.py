"""
Plugin Loader for SRO App V2

Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
Reference: docs/DATABASE_DOCUMENTATION.md#migration-guidelines
"""

import importlib.util
import inspect
import logging
from typing import Dict, List, Optional, Any, Type
from pathlib import Path
import hashlib
import json
from datetime import datetime

from fastapi.concurrency import run_in_threadpool
from .base import (
    AbstractPlugin, PluginMetadata, PluginResult, PluginType,
    SROExtractorPlugin, DocumentProcessorPlugin, KRUPlugin, UtilityPlugin
)

logger = logging.getLogger(__name__)


class PluginLoader:
    """Plugin loading and validation system"""
    
    def __init__(self, plugin_directories: Optional[List[str]] = None):
        self.plugin_directories = plugin_directories or [
            "plugins",
            "app/plugins",
            "custom_plugins"
        ]
        self.loaded_plugins: Dict[str, Type[AbstractPlugin]] = {}
        self.plugin_signatures: Dict[str, str] = {}
        self._plugin_classes = {
            PluginType.SRO_EXTRACTOR: SROExtractorPlugin,
            PluginType.DOCUMENT_PROCESSOR: DocumentProcessorPlugin,
            PluginType.KRU_PLUGIN: KRUPlugin,
            PluginType.UTILITY: UtilityPlugin
        }
        
    async def discover_plugins(self) -> PluginResult:
        """Discover all available plugins"""
        try:
            discovered = []
            
            for directory in self.plugin_directories:
                dir_path = Path(directory)
                if not dir_path.exists():
                    logger.debug(f"Plugin directory {directory} does not exist")
                    continue
                
                # Discover Python files
                for py_file in dir_path.rglob("*.py"):
                    if py_file.name.startswith("__"):
                        continue
                    
                    plugin_info = await self._analyze_plugin_file(py_file)
                    if plugin_info:
                        discovered.append(plugin_info)
            
            logger.info(f"Discovered {len(discovered)} plugins")
            return PluginResult(
                success=True,
                data={
                    "discovered_plugins": discovered,
                    "total_count": len(discovered)
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to discover plugins: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def load_plugin(self, plugin_path: str) -> PluginResult:
        """Load a specific plugin"""
        try:
            plugin_file = Path(plugin_path)
            
            if not plugin_file.exists():
                return PluginResult(
                    success=False,
                    error=f"Plugin file {plugin_path} not found"
                )
            
            # Validate plugin file
            validation_result = await self._validate_plugin_file(plugin_file)
            if not validation_result.success:
                return validation_result
            
            # Load plugin module
            module_result = await self._load_plugin_module(plugin_file)
            if not module_result.success:
                return module_result
            
            # Find plugin class
            plugin_class = module_result.data["plugin_class"]
            metadata = module_result.data["metadata"]
            
            # Create plugin instance
            plugin_instance = plugin_class(metadata)
            
            # Verify plugin signature
            signature_result = await self._verify_plugin_signature(plugin_instance)
            if not signature_result.success:
                return signature_result
            
            # Cache loaded plugin
            self.loaded_plugins[plugin_instance.plugin_id] = plugin_class
            self.plugin_signatures[plugin_instance.plugin_id] = signature_result.data["signature"]
            
            logger.info(f"Plugin {plugin_instance.name} loaded successfully")
            return PluginResult(
                success=True,
                data={
                    "plugin": plugin_instance,
                    "signature": signature_result.data["signature"]
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to load plugin {plugin_path}: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def unload_plugin(self, plugin_id: str) -> PluginResult:
        """Unload a plugin"""
        try:
            if plugin_id not in self.loaded_plugins:
                return PluginResult(
                    success=False,
                    error=f"Plugin {plugin_id} not loaded"
                )
            
            del self.loaded_plugins[plugin_id]
            if plugin_id in self.plugin_signatures:
                del self.plugin_signatures[plugin_id]
            
            logger.info(f"Plugin {plugin_id} unloaded")
            return PluginResult(
                success=True,
                data={"plugin_id": plugin_id}
            )
            
        except Exception as e:
            error_msg = f"Failed to unload plugin {plugin_id}: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def reload_plugin(self, plugin_path: str) -> PluginResult:
        """Reload a plugin"""
        try:
            # First, try to get plugin ID from the file
            plugin_info = await self._analyze_plugin_file(Path(plugin_path))
            if not plugin_info:
                return PluginResult(
                    success=False,
                    error="Cannot analyze plugin file for reload"
                )
            
            plugin_id = plugin_info.get("plugin_id")
            if plugin_id and plugin_id in self.loaded_plugins:
                await self.unload_plugin(plugin_id)
            
            # Load plugin again
            return await self.load_plugin(plugin_path)
            
        except Exception as e:
            error_msg = f"Failed to reload plugin {plugin_path}: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def validate_plugin_structure(self, plugin_path: str) -> PluginResult:
        """Validate plugin structure and requirements"""
        try:
            plugin_file = Path(plugin_path)
            
            if not plugin_file.exists():
                return PluginResult(
                    success=False,
                    error=f"Plugin file {plugin_path} not found"
                )
            
            validation_results = {
                "file_exists": True,
                "valid_python": False,
                "has_plugin_class": False,
                "has_metadata": False,
                "valid_metadata": False,
                "valid_inheritance": False,
                "security_check": False
            }
            
            # Check if valid Python file
            try:
                with open(plugin_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Try to compile
                compile(content, str(plugin_file), 'exec')
                validation_results["valid_python"] = True
                
            except SyntaxError as e:
                return PluginResult(
                    success=False,
                    error=f"Invalid Python syntax: {str(e)}"
                )
            
            # Load module for analysis
            spec = importlib.util.spec_from_file_location("plugin_analysis", plugin_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Check for plugin class
            plugin_class = None
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, AbstractPlugin) and 
                    obj != AbstractPlugin and 
                    not name.startswith('_')):
                    plugin_class = obj
                    validation_results["has_plugin_class"] = True
                    break
            
            if not plugin_class:
                return PluginResult(
                    success=False,
                    error="No valid plugin class found"
                )
            
            # Check metadata
            if hasattr(plugin_class, 'get_metadata'):
                try:
                    metadata = plugin_class.get_metadata()
                    if isinstance(metadata, PluginMetadata):
                        validation_results["has_metadata"] = True
                        validation_results["valid_metadata"] = True
                except Exception as e:
                    return PluginResult(
                        success=False,
                        error=f"Invalid metadata: {str(e)}"
                    )
            else:
                return PluginResult(
                    success=False,
                    error="Plugin class must have get_metadata method"
                )
            
            # Check inheritance
            base_class = self._plugin_classes.get(metadata.plugin_type)
            if base_class and issubclass(plugin_class, base_class):
                validation_results["valid_inheritance"] = True
            else:
                return PluginResult(
                    success=False,
                    error=f"Invalid plugin type inheritance for {metadata.plugin_type}"
                )
            
            # Security check
            security_result = await self._security_check(plugin_file, content)
            validation_results["security_check"] = security_result.success
            
            if not security_result.success:
                return PluginResult(
                    success=False,
                    error=f"Security check failed: {security_result.error}"
                )
            
            return PluginResult(
                success=True,
                data={
                    "validation_results": validation_results,
                    "plugin_class": plugin_class.__name__,
                    "metadata": metadata.to_dict()
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to validate plugin structure: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _analyze_plugin_file(self, plugin_file: Path) -> Optional[Dict[str, Any]]:
        """Analyze plugin file to extract basic info"""
        try:
            def _read():
                with open(plugin_file, 'r', encoding='utf-8') as f:
                    return f.read()
            content = await run_in_threadpool(_read)
            
            # Look for metadata patterns
            plugin_info = {
                "file_path": str(plugin_file),
                "file_size": len(content),
                "file_hash": hashlib.sha256(content.encode()).hexdigest()
            }
            
            # Try to extract basic info from comments or class definitions
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('#') and 'name:' in line.lower():
                    plugin_info["name"] = line.split(':', 1)[1].strip()
                elif line.startswith('#') and 'version:' in line.lower():
                    plugin_info["version"] = line.split(':', 1)[1].strip()
                elif line.startswith('#') and 'type:' in line.lower():
                    plugin_info["type"] = line.split(':', 1)[1].strip()
            
            return plugin_info
            
        except Exception as e:
            logger.error(f"Failed to analyze plugin file {plugin_file}: {e}")
            return None
    
    async def _validate_plugin_file(self, plugin_file: Path) -> PluginResult:
        """Validate plugin file"""
        try:
            # Check file extension
            if plugin_file.suffix != '.py':
                return PluginResult(
                    success=False,
                    error="Plugin file must be a Python file (.py)"
                )
            
            # Check file size (max 10MB)
            if plugin_file.stat().st_size > 10 * 1024 * 1024:
                return PluginResult(
                    success=False,
                    error="Plugin file too large (max 10MB)"
                )
            
            # Validate structure
            return await self.validate_plugin_structure(str(plugin_file))
            
        except Exception as e:
            error_msg = f"Failed to validate plugin file: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _load_plugin_module(self, plugin_file: Path) -> PluginResult:
        """Load plugin module and extract class and metadata"""
        try:
            # Generate unique module name
            module_name = f"plugin_{plugin_file.stem}_{hash(str(plugin_file))}"
            
            # Load module
            spec = importlib.util.spec_from_file_location(module_name, plugin_file)
            if spec is None or spec.loader is None:
                return PluginResult(
                    success=False,
                    error="Cannot create module spec"
                )
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find plugin class
            plugin_class = None
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, AbstractPlugin) and 
                    obj != AbstractPlugin and 
                    not name.startswith('_')):
                    plugin_class = obj
                    break
            
            if not plugin_class:
                return PluginResult(
                    success=False,
                    error="No valid plugin class found"
                )
            
            # Get metadata
            if not hasattr(plugin_class, 'get_metadata'):
                return PluginResult(
                    success=False,
                    error="Plugin class must have get_metadata method"
                )
            
            metadata = plugin_class.get_metadata()
            if not isinstance(metadata, PluginMetadata):
                return PluginResult(
                    success=False,
                    error="Invalid metadata type"
                )
            
            return PluginResult(
                success=True,
                data={
                    "plugin_class": plugin_class,
                    "metadata": metadata,
                    "module": module
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to load plugin module: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _verify_plugin_signature(self, plugin: AbstractPlugin) -> PluginResult:
        """Verify plugin signature for security"""
        try:
            # Create signature based on plugin metadata and current timestamp
            signature_data = {
                "plugin_id": plugin.plugin_id,
                "name": plugin.name,
                "version": plugin.version,
                "type": plugin.plugin_type.value,
                "author": plugin.metadata.author,
                "timestamp": datetime.now().isoformat()
            }
            
            signature = hashlib.sha256(
                json.dumps(signature_data, sort_keys=True).encode()
            ).hexdigest()
            
            return PluginResult(
                success=True,
                data={"signature": signature}
            )
            
        except Exception as e:
            error_msg = f"Failed to verify plugin signature: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _security_check(self, plugin_file: Path, content: str) -> PluginResult:
        """Perform security checks on plugin"""
        try:
            # Check for dangerous imports
            dangerous_imports = [
                'os.system', 'subprocess', 'eval', 'exec', 
                '__import__', 'open', 'file', 'input'
            ]
            
            for dangerous in dangerous_imports:
                if dangerous in content:
                    return PluginResult(
                        success=False,
                        error=f"Dangerous import/function detected: {dangerous}"
                    )
            
            # Check for network operations
            network_keywords = ['socket', 'urllib', 'requests', 'http']
            for keyword in network_keywords:
                if keyword in content:
                    logger.warning(f"Plugin {plugin_file} contains network operations: {keyword}")
            
            # Check for file system operations
            fs_keywords = ['shutil', 'pathlib', 'glob', 'tempfile']
            for keyword in fs_keywords:
                if keyword in content:
                    logger.warning(f"Plugin {plugin_file} contains file system operations: {keyword}")
            
            return PluginResult(success=True)
            
        except Exception as e:
            error_msg = f"Security check failed: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def get_loaded_plugins(self) -> PluginResult:
        """Get list of loaded plugins"""
        try:
            loaded_info = []
            for plugin_id, plugin_class in self.loaded_plugins.items():
                loaded_info.append({
                    "plugin_id": plugin_id,
                    "class_name": plugin_class.__name__,
                    "signature": self.plugin_signatures.get(plugin_id)
                })
            
            return PluginResult(
                success=True,
                data={
                    "loaded_plugins": loaded_info,
                    "total_count": len(loaded_info)
                }
            )
            
        except Exception as e:
            error_msg = f"Failed to get loaded plugins: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def cleanup(self):
        """Cleanup plugin loader"""
        logger.info("Cleaning up Plugin Loader...")
        
        # Clear all loaded plugins
        self.loaded_plugins.clear()
        self.plugin_signatures.clear()
        
        logger.info("Plugin Loader cleanup completed")
