"""
Plugin Configuration System for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import asyncio
import logging
import yaml
import json
from typing import Dict, List, Optional, Any, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from enum import Enum
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

logger = logging.getLogger(__name__)


class ConfigFormat(Enum):
    """Configuration file formats"""
    YAML = "yaml"
    JSON = "json"
    TOML = "toml"


class ConfigScope(Enum):
    """Configuration scopes"""
    GLOBAL = "global"
    PLUGIN_TYPE = "plugin_type"
    PLUGIN = "plugin"
    ENVIRONMENT = "environment"
    RUNTIME = "runtime"


@dataclass
class ConfigSource:
    """Configuration source definition"""
    name: str
    path: str
    format: ConfigFormat
    scope: ConfigScope
    priority: int = 0
    is_writable: bool = False
    auto_reload: bool = True
    last_modified: Optional[datetime] = None


@dataclass
class ConfigValidationRule:
    """Configuration validation rule"""
    field_path: str
    rule_type: str  # "required", "type", "range", "pattern", "custom"
    parameters: Dict[str, Any]
    error_message: str


@dataclass
class ConfigChangeEvent:
    """Configuration change event"""
    config_key: str
    old_value: Any
    new_value: Any
    source: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


class ConfigValidationError(Exception):
    """Configuration validation error"""
    pass


class ConfigLoadError(Exception):
    """Configuration loading error"""
    pass


class PluginConfig:
    """Plugin configuration management system"""
    
    def __init__(
        self,
        config_dir: str = "config/plugins",
        environment: str = "development",
        auto_reload: bool = True,
        validation_strict: bool = True
    ):
        self.config_dir = Path(config_dir)
        self.environment = environment
        self.auto_reload = auto_reload
        self.validation_strict = validation_strict
        
        # Configuration storage
        self.config_data: Dict[str, Any] = {}
        self.config_sources: Dict[str, ConfigSource] = {}
        self.validation_rules: List[ConfigValidationRule] = []
        self.change_listeners: List[Callable[[ConfigChangeEvent], None]] = []
        
        # File watching
        self._observer: Optional[Observer] = None
        self._file_handlers: Dict[str, FileSystemEventHandler] = {}
        self._lock = threading.RLock()
        
        # Default configuration
        self._default_config = {
            "global": {
                "max_plugins": 50,
                "plugin_timeout": 30.0,
                "health_check_interval": 30.0,
                "log_level": "INFO",
                "enable_metrics": True
            },
            "plugin_types": {
                "sro_extractor": {
                    "max_chunk_size": 4000,
                    "overlap_ratio": 0.1,
                    "confidence_threshold": 0.7
                },
                "document_processor": {
                    "supported_formats": ["pdf", "txt", "docx"],
                    "max_file_size": 50 * 1024 * 1024,  # 50MB
                    "processing_timeout": 60.0
                },
                "knowledge_reasoner": {
                    "max_entities": 1000,
                    "reasoning_depth": 5,
                    "confidence_threshold": 0.8
                }
            },
            "environments": {
                "development": {
                    "debug": True,
                    "log_level": "DEBUG",
                    "auto_reload": True
                },
                "production": {
                    "debug": False,
                    "log_level": "INFO",
                    "auto_reload": False,
                    "max_plugins": 100
                },
                "testing": {
                    "debug": True,
                    "log_level": "DEBUG",
                    "max_plugins": 10
                }
            }
        }
        
        # Initialize configuration
        self._initialize_config()
        
        logger.info(f"Initialized PluginConfig with environment: {environment}")
    
    async def load_configuration(self, force_reload: bool = False) -> bool:
        """Load configuration from all sources"""
        try:
            with self._lock:
                # Discover configuration files
                await self._discover_config_sources()
                
                # Load configurations in priority order
                await self._load_all_configs(force_reload)
                
                # Apply environment-specific overrides
                await self._apply_environment_overrides()
                
                # Validate configuration
                if self.validation_strict:
                    await self._validate_configuration()
                
                # Start file watching if enabled
                if self.auto_reload and not self._observer:
                    await self._start_file_watching()
                
                logger.info("Configuration loaded successfully")
                return True
        
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return False
    
    async def get_config(
        self,
        key: str,
        default: Any = None,
        scope: Optional[ConfigScope] = None
    ) -> Any:
        """Get configuration value by key"""
        try:
            with self._lock:
                # Navigate through nested keys
                keys = key.split('.')
                current = self.config_data
                
                for k in keys:
                    if isinstance(current, dict) and k in current:
                        current = current[k]
                    else:
                        return default
                
                return current
        
        except Exception as e:
            logger.error(f"Error getting config key '{key}': {e}")
            return default
    
    async def set_config(
        self,
        key: str,
        value: Any,
        scope: ConfigScope = ConfigScope.RUNTIME,
        persist: bool = False
    ) -> bool:
        """Set configuration value"""
        try:
            with self._lock:
                old_value = await self.get_config(key)
                
                # Navigate to the target location
                keys = key.split('.')
                current = self.config_data
                
                for k in keys[:-1]:
                    if k not in current:
                        current[k] = {}
                    current = current[k]
                
                # Set the value
                current[keys[-1]] = value
                
                # Validate if strict mode is enabled
                if self.validation_strict:
                    await self._validate_key_value(key, value)
                
                # Persist if requested
                if persist:
                    await self._persist_config_change(key, value, scope)
                
                # Notify listeners
                change_event = ConfigChangeEvent(
                    config_key=key,
                    old_value=old_value,
                    new_value=value,
                    source=f"runtime_{scope.value}"
                )
                await self._notify_change_listeners(change_event)
                
                logger.debug(f"Set config '{key}' = {value}")
                return True
        
        except Exception as e:
            logger.error(f"Error setting config key '{key}': {e}")
            return False
    
    async def get_plugin_config(
        self,
        plugin_id: str,
        key: Optional[str] = None,
        default: Any = None
    ) -> Any:
        """Get plugin-specific configuration"""
        try:
            if key:
                full_key = f"plugins.{plugin_id}.{key}"
            else:
                full_key = f"plugins.{plugin_id}"
            
            return await self.get_config(full_key, default)
        
        except Exception as e:
            logger.error(f"Error getting plugin config for '{plugin_id}': {e}")
            return default
    
    async def set_plugin_config(
        self,
        plugin_id: str,
        key: str,
        value: Any,
        persist: bool = False
    ) -> bool:
        """Set plugin-specific configuration"""
        try:
            full_key = f"plugins.{plugin_id}.{key}"
            return await self.set_config(full_key, value, ConfigScope.PLUGIN, persist)
        
        except Exception as e:
            logger.error(f"Error setting plugin config for '{plugin_id}': {e}")
            return False
    
    async def get_environment_config(self, key: str, default: Any = None) -> Any:
        """Get environment-specific configuration"""
        try:
            env_key = f"environments.{self.environment}.{key}"
            return await self.get_config(env_key, default)
        
        except Exception as e:
            logger.error(f"Error getting environment config: {e}")
            return default
    
    async def add_validation_rule(self, rule: ConfigValidationRule):
        """Add configuration validation rule"""
        self.validation_rules.append(rule)
        logger.debug(f"Added validation rule for field: {rule.field_path}")
    
    async def remove_validation_rule(self, field_path: str):
        """Remove configuration validation rule"""
        self.validation_rules = [
            rule for rule in self.validation_rules
            if rule.field_path != field_path
        ]
        logger.debug(f"Removed validation rules for field: {field_path}")
    
    async def validate_configuration(self) -> Tuple[bool, List[str]]:
        """Validate entire configuration"""
        try:
            errors = []
            
            for rule in self.validation_rules:
                try:
                    value = await self.get_config(rule.field_path)
                    if not await self._apply_validation_rule(rule, value):
                        errors.append(rule.error_message)
                except Exception as e:
                    errors.append(f"Validation error for {rule.field_path}: {str(e)}")
            
            is_valid = len(errors) == 0
            if not is_valid:
                logger.warning(f"Configuration validation failed: {errors}")
            
            return is_valid, errors
        
        except Exception as e:
            logger.error(f"Error validating configuration: {e}")
            return False, [f"Validation error: {str(e)}"]
    
    async def add_change_listener(self, listener: Callable[[ConfigChangeEvent], None]):
        """Add configuration change listener"""
        self.change_listeners.append(listener)
        logger.debug("Added configuration change listener")
    
    async def remove_change_listener(self, listener: Callable[[ConfigChangeEvent], None]):
        """Remove configuration change listener"""
        if listener in self.change_listeners:
            self.change_listeners.remove(listener)
            logger.debug("Removed configuration change listener")
    
    async def reload_configuration(self) -> bool:
        """Reload configuration from all sources"""
        return await self.load_configuration(force_reload=True)
    
    async def export_configuration(
        self,
        file_path: str,
        format: ConfigFormat = ConfigFormat.YAML,
        scope: Optional[ConfigScope] = None
    ) -> bool:
        """Export configuration to file"""
        try:
            # Filter by scope if specified
            if scope:
                config_to_export = await self._get_config_by_scope(scope)
            else:
                config_to_export = self.config_data
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                if format == ConfigFormat.YAML:
                    yaml.dump(config_to_export, f, default_flow_style=False, indent=2)
                elif format == ConfigFormat.JSON:
                    json.dump(config_to_export, f, indent=2, ensure_ascii=False)
                else:
                    raise ValueError(f"Unsupported format: {format}")
            
            logger.info(f"Configuration exported to {file_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export configuration: {e}")
            return False
    
    async def import_configuration(
        self,
        file_path: str,
        format: Optional[ConfigFormat] = None,
        merge: bool = True
    ) -> bool:
        """Import configuration from file"""
        try:
            # Detect format if not specified
            if not format:
                if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                    format = ConfigFormat.YAML
                elif file_path.endswith('.json'):
                    format = ConfigFormat.JSON
                else:
                    raise ValueError("Cannot detect file format")
            
            # Load configuration from file
            with open(file_path, 'r', encoding='utf-8') as f:
                if format == ConfigFormat.YAML:
                    new_config = yaml.safe_load(f)
                elif format == ConfigFormat.JSON:
                    new_config = json.load(f)
                else:
                    raise ValueError(f"Unsupported format: {format}")
            
            # Merge or replace configuration
            with self._lock:
                if merge:
                    self._deep_merge(self.config_data, new_config)
                else:
                    self.config_data = new_config
                
                # Validate if strict mode is enabled
                if self.validation_strict:
                    await self._validate_configuration()
            
            logger.info(f"Configuration imported from {file_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to import configuration: {e}")
            return False
    
    def _initialize_config(self):
        """Initialize configuration with defaults"""
        self.config_data = self._deep_copy(self._default_config)
        
        # Add basic validation rules
        self.validation_rules = [
            ConfigValidationRule(
                field_path="global.max_plugins",
                rule_type="range",
                parameters={"min": 1, "max": 1000},
                error_message="max_plugins must be between 1 and 1000"
            ),
            ConfigValidationRule(
                field_path="global.plugin_timeout",
                rule_type="range",
                parameters={"min": 1.0, "max": 300.0},
                error_message="plugin_timeout must be between 1 and 300 seconds"
            ),
            ConfigValidationRule(
                field_path="global.log_level",
                rule_type="pattern",
                parameters={"pattern": "^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$"},
                error_message="log_level must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL"
            )
        ]
    
    async def _discover_config_sources(self):
        """Discover configuration files"""
        try:
            if not self.config_dir.exists():
                self.config_dir.mkdir(parents=True, exist_ok=True)
                return
            
            # Look for configuration files
            for file_path in self.config_dir.rglob("*"):
                if file_path.is_file():
                    if file_path.suffix in ['.yaml', '.yml']:
                        format = ConfigFormat.YAML
                    elif file_path.suffix == '.json':
                        format = ConfigFormat.JSON
                    else:
                        continue
                    
                    # Determine scope and priority
                    relative_path = file_path.relative_to(self.config_dir)
                    parts = relative_path.parts
                    
                    if 'defaults' in parts:
                        scope = ConfigScope.GLOBAL
                        priority = 100
                    elif 'environments' in parts:
                        scope = ConfigScope.ENVIRONMENT
                        priority = 200
                    elif len(parts) == 1 and parts[0].endswith(('.yaml', '.yml', '.json')):
                        scope = ConfigScope.PLUGIN_TYPE
                        priority = 300
                    else:
                        scope = ConfigScope.PLUGIN
                        priority = 400
                    
                    source_name = str(relative_path.with_suffix(''))
                    self.config_sources[source_name] = ConfigSource(
                        name=source_name,
                        path=str(file_path),
                        format=format,
                        scope=scope,
                        priority=priority,
                        is_writable=scope in [ConfigScope.PLUGIN, ConfigScope.RUNTIME],
                        auto_reload=self.auto_reload,
                        last_modified=datetime.fromtimestamp(file_path.stat().st_mtime, timezone.utc)
                    )
            
            logger.debug(f"Discovered {len(self.config_sources)} configuration sources")
        
        except Exception as e:
            logger.error(f"Error discovering config sources: {e}")
    
    async def _load_all_configs(self, force_reload: bool = False):
        """Load all configuration files in priority order"""
        try:
            # Sort sources by priority (lower number = higher priority)
            sorted_sources = sorted(
                self.config_sources.values(),
                key=lambda x: x.priority
            )
            
            for source in sorted_sources:
                if force_reload or not self._is_source_loaded(source):
                    await self._load_config_source(source)
            
            logger.debug("All configuration sources loaded")
        
        except Exception as e:
            logger.error(f"Error loading all configs: {e}")
    
    async def _load_config_source(self, source: ConfigSource):
        """Load configuration from a specific source"""
        try:
            file_path = Path(source.path)
            if not file_path.exists():
                logger.warning(f"Configuration file not found: {source.path}")
                return
            
            # Load file content
            with open(file_path, 'r', encoding='utf-8') as f:
                if source.format == ConfigFormat.YAML:
                    config_data = yaml.safe_load(f)
                elif source.format == ConfigFormat.JSON:
                    config_data = json.load(f)
                else:
                    raise ValueError(f"Unsupported format: {source.format}")
            
            # Merge into main configuration
            self._deep_merge(self.config_data, config_data)
            
            # Update last modified time
            source.last_modified = datetime.fromtimestamp(
                file_path.stat().st_mtime, timezone.utc
            )
            
            logger.debug(f"Loaded configuration from {source.name}")
        
        except Exception as e:
            logger.error(f"Error loading config source {source.name}: {e}")
            raise ConfigLoadError(f"Failed to load {source.name}: {str(e)}")
    
    async def _apply_environment_overrides(self):
        """Apply environment-specific configuration overrides"""
        try:
            env_config = await self.get_config(f"environments.{self.environment}", {})
            if env_config:
                self._deep_merge(self.config_data, env_config)
                logger.debug(f"Applied environment overrides for {self.environment}")
        
        except Exception as e:
            logger.error(f"Error applying environment overrides: {e}")
    
    async def _validate_configuration(self):
        """Validate configuration against rules"""
        is_valid, errors = await self.validate_configuration()
        if not is_valid and self.validation_strict:
            raise ConfigValidationError(f"Configuration validation failed: {errors}")
    
    async def _validate_key_value(self, key: str, value: Any):
        """Validate a specific key-value pair"""
        for rule in self.validation_rules:
            if key.startswith(rule.field_path):
                if not await self._apply_validation_rule(rule, value):
                    raise ConfigValidationError(rule.error_message)
    
    async def _apply_validation_rule(self, rule: ConfigValidationRule, value: Any) -> bool:
        """Apply a single validation rule"""
        try:
            if rule.rule_type == "required":
                return value is not None and value != ""
            
            elif rule.rule_type == "type":
                expected_type = rule.parameters.get("type")
                return isinstance(value, expected_type)
            
            elif rule.rule_type == "range":
                min_val = rule.parameters.get("min")
                max_val = rule.parameters.get("max")
                if min_val is not None and value < min_val:
                    return False
                if max_val is not None and value > max_val:
                    return False
                return True
            
            elif rule.rule_type == "pattern":
                import re
                pattern = rule.parameters.get("pattern")
                return bool(re.match(pattern, str(value)))
            
            elif rule.rule_type == "custom":
                validator = rule.parameters.get("validator")
                if callable(validator):
                    return validator(value)
            
            return True
        
        except Exception as e:
            logger.error(f"Error applying validation rule: {e}")
            return False
    
    async def _start_file_watching(self):
        """Start watching configuration files for changes"""
        try:
            if self._observer:
                return
            
            self._observer = Observer()
            
            for source in self.config_sources.values():
                if source.auto_reload:
                    file_path = Path(source.path)
                    event_handler = ConfigFileHandler(self, source)
                    self._file_handlers[source.name] = event_handler
                    
                    # Watch the directory containing the file
                    self._observer.schedule(
                        event_handler,
                        str(file_path.parent),
                        recursive=False
                    )
            
            self._observer.start()
            logger.debug("Started file watching for configuration changes")
        
        except Exception as e:
            logger.error(f"Error starting file watching: {e}")
    
    async def _stop_file_watching(self):
        """Stop watching configuration files"""
        try:
            if self._observer:
                self._observer.stop()
                self._observer.join()
                self._observer = None
                self._file_handlers.clear()
                logger.debug("Stopped file watching")
        
        except Exception as e:
            logger.error(f"Error stopping file watching: {e}")
    
    async def _notify_change_listeners(self, change_event: ConfigChangeEvent):
        """Notify all change listeners"""
        for listener in self.change_listeners:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(change_event)
                else:
                    listener(change_event)
            except Exception as e:
                logger.error(f"Error notifying change listener: {e}")
    
    async def _persist_config_change(self, key: str, value: Any, scope: ConfigScope):
        """Persist configuration change to file"""
        # This would implement persistence logic based on scope
        # For now, just log the change
        logger.info(f"Persisting config change: {key} = {value} (scope: {scope})")
    
    async def _get_config_by_scope(self, scope: ConfigScope) -> Dict[str, Any]:
        """Get configuration filtered by scope"""
        # This would implement scope filtering
        # For now, return full configuration
        return self.config_data
    
    def _is_source_loaded(self, source: ConfigSource) -> bool:
        """Check if a configuration source has been loaded"""
        # Simple check - in a real implementation, this would be more sophisticated
        return source.last_modified is not None
    
    def _deep_merge(self, base: Dict[str, Any], update: Dict[str, Any]):
        """Deep merge two dictionaries"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def _deep_copy(self, obj: Any) -> Any:
        """Create a deep copy of an object"""
        import copy
        return copy.deepcopy(obj)
    
    async def cleanup(self):
        """Cleanup resources"""
        await self._stop_file_watching()
        logger.info("PluginConfig cleaned up")
    
    def __del__(self):
        """Cleanup on deletion"""
        try:
            if self._observer:
                self._observer.stop()
        except Exception:
            pass


class ConfigFileHandler(FileSystemEventHandler):
    """File system event handler for configuration files"""
    
    def __init__(self, config_manager: PluginConfig, source: ConfigSource):
        self.config_manager = config_manager
        self.source = source
        self.logger = logging.getLogger(__name__)
    
    def on_modified(self, event):
        """Handle file modification events"""
        if not event.is_directory and event.src_path == self.source.path:
            self.logger.info(f"Configuration file modified: {self.source.path}")
            # Schedule reload in async context
            asyncio.create_task(self._reload_config())
    
    async def _reload_config(self):
        """Reload configuration from file"""
        try:
            await self.config_manager._load_config_source(self.source)
            self.logger.info(f"Reloaded configuration from {self.source.name}")
        except Exception as e:
            self.logger.error(f"Failed to reload configuration: {e}")
