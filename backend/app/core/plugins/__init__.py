"""
Plugin System for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from .base import (
    AbstractPlugin,
    PluginMetadata,
    PluginResult,
    PluginStatus,
    PluginType,
    SROExtractorPlugin,
    DocumentProcessorPlugin,
    KRUPlugin,
    UtilityPlugin
)

from .manager import PluginManager
from .registry import PluginRegistry
from .loader import PluginLoader

__all__ = [
    # Base classes
    "AbstractPlugin",
    "PluginMetadata",
    "PluginResult",
    "PluginStatus",
    "PluginType",
    
    # Plugin type classes
    "SROExtractorPlugin",
    "DocumentProcessorPlugin",
    "KRUPlugin",
    "UtilityPlugin",
    
    # Management classes
    "PluginManager",
    "PluginRegistry",
    "PluginLoader"
]
