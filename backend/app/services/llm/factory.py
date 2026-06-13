"""
LLM Provider Factory for SRO App V2

Factory function to get the appropriate LLM provider instance
"""

from typing import Dict, Any
from app.services.llm.base import LLMProvider


def get_provider(provider: str, config: Dict[str, Any]) -> LLMProvider:
    """
    Get LLM provider instance based on provider type
    
    Args:
        provider: Provider type ("openai", "ollama", "custom", "gemini")
        config: Provider configuration
    
    Returns:
        LLMProvider instance
    
    Raises:
        ValueError: If provider type is not supported
    """
    provider = provider.lower()
    
    if provider == "openai":
        from app.services.llm.openai_provider import OpenAIProvider
        return OpenAIProvider(config)
    elif provider == "ollama":
        from app.services.llm.ollama_provider import OllamaProvider
        return OllamaProvider(config)
    elif provider == "custom":
        from app.services.llm.custom_provider import CustomProvider
        return CustomProvider(config)
    elif provider == "gemini":
        from app.services.llm.gemini_provider import GeminiProvider
        return GeminiProvider(config)
    else:
        raise ValueError(f"Unsupported provider type: {provider}")
