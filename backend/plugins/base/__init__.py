"""
Plugin Base System for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from .plugin_interface import (
    BasePlugin, PluginStatus, PluginType, PluginCapability,
    PluginMetadata, PluginConfiguration, PluginMessage, PluginHealth,
    PluginValidationError, PluginCommunicationError
)
from .plugin_manager import (
    PluginManager, PluginInfo, DependencyInfo, PluginMetrics
)
from .plugin_registry import (
    PluginRegistry, RegistryEntry, CompatibilityInfo, VersionInfo, MarketplaceEntry
)

__all__ = [
    # Plugin Interface
    "BasePlugin",
    "PluginStatus",
    "PluginType", 
    "PluginCapability",
    "PluginMetadata",
    "PluginConfiguration",
    "PluginMessage",
    "PluginHealth",
    "PluginValidationError",
    "PluginCommunicationError",
    
    # Plugin Manager
    "PluginManager",
    "PluginInfo",
    "DependencyInfo",
    "PluginMetrics",
    
    # Plugin Registry
    "PluginRegistry",
    "RegistryEntry",
    "CompatibilityInfo",
    "VersionInfo",
    "MarketplaceEntry"
]
