"""
Tests for Plugin Management Components

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from plugins.base.plugin_interface import BasePlugin
from plugins.base.plugin_manager import PluginManager
from plugins.base.plugin_registry import PluginRegistry


class TestPluginRegistry:
    """Test PluginRegistry functionality"""
    
    @pytest.fixture
    def registry(self):
        return PluginRegistry()
    
    def test_register_plugin(self, registry):
        """Test plugin registration"""
        plugin_info = {
            "name": "test_plugin",
            "version": "1.0.0",
            "type": "extractor"
        }
        
        success = registry.register_plugin("test_plugin", plugin_info)
        
        assert success is True
    
    def test_get_plugin(self, registry):
        """Test plugin retrieval"""
        plugin_info = {
            "name": "test_plugin",
            "version": "1.0.0"
        }
        
        registry.register_plugin("test_plugin", plugin_info)
        result = registry.get_plugin("test_plugin")
        
        assert result is not None
        assert result["name"] == "test_plugin"
    
    def test_unregister_plugin(self, registry):
        """Test plugin unregistration"""
        plugin_info = {"name": "test_plugin", "version": "1.0.0"}
        
        registry.register_plugin("test_plugin", plugin_info)
        success = registry.unregister_plugin("test_plugin")
        
        assert success is True


class TestPluginManager:
    """Test PluginManager functionality"""
    
    @pytest.fixture
    def manager(self):
        return PluginManager()
    
    def test_initialize(self, manager):
        """Test plugin manager initialization"""
        result = manager.initialize()
        
        assert result is not None
    
    def test_load_plugin(self, manager):
        """Test plugin loading"""
        result = manager.load_plugin("test_plugin")
        
        assert result is not None
    
    def test_unload_plugin(self, manager):
        """Test plugin unloading"""
        result = manager.unload_plugin("test_plugin")
        
        assert isinstance(result, bool)


class TestBasePlugin:
    """Test BasePlugin abstract class"""
    
    def test_base_plugin_initialization(self):
        """Test base plugin initialization"""
        with pytest.raises(TypeError):
            BasePlugin()  # Cannot instantiate abstract class
