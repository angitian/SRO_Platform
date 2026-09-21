"""
Plugin System for SRO App V2 — PLUGIN MANAGEMENT LAYER (SSOT).

This package is the user-facing plugin *management* service: lifecycle
(load/enable/disable), registry, and execution plumbing consumed by
``app.services.plugin_service``. It is NOT the interface that domain plugins
implement (the legacy ``plugins/base/`` interface framework was removed as
dead code — production plugin extraction lives in ``app/services/plugins``).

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
