"""
Plugin Extractor Base Interface for SRO App V2

Defines the interface for plugin-specific extractors (KRU, Paper, etc.)
"""

from abc import ABC, abstractmethod


class PluginExtractor(ABC):
    """Base class for plugin extractors"""
    
    @abstractmethod
    def get_prompt(self) -> str:
        """
        Get the prompt template for SRO extraction
        
        Returns:
            Prompt template string
        """
        pass
    
    @abstractmethod
    def post_process(self, raw_sros: list) -> list:
        """
        Post-process raw SROs from LLM output
        
        Args:
            raw_sros: Raw SROs from LLM
        
        Returns:
            Processed SROs
        """
        pass


def get_plugin_extractor(plugin_type: str) -> PluginExtractor:
    """
    Get plugin extractor instance based on plugin type
    
    Args:
        plugin_type: Plugin type ("kru", "paper", "research", "custom")
    
    Returns:
        PluginExtractor instance
    
    Raises:
        ValueError: If plugin type is not supported
    """
    plugin_type = plugin_type.lower()
    
    if plugin_type == "kru":
        from app.services.plugins.kru_plugin import KRUPluginExtractor
        return KRUPluginExtractor()
    elif plugin_type == "paper":
        from app.services.plugins.paper_plugin import PaperPluginExtractor
        return PaperPluginExtractor()
    elif plugin_type == "research":
        from app.services.plugins.research_plugin import ResearchPluginExtractor
        return ResearchPluginExtractor()
    elif plugin_type == "custom":
        from app.services.plugins.custom_plugin import CustomPluginExtractor
        return CustomPluginExtractor()
    else:
        raise ValueError(f"Unsupported plugin type: {plugin_type}")
