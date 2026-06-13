"""
LLM Provider Base Interface for SRO App V2

Defines the interface for LLM providers (OpenAI, Ollama, Custom)
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class LLMProvider(ABC):
    """Base class for LLM providers"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LLM provider with configuration
        
        Args:
            config: Provider configuration (model, api_key, base_url, etc.)
        """
        self.config = config
        self.model = config.get("model", "llama3.2:3b")
        self.api_key = config.get("api_key")
        self.base_url = config.get("base_url")
    
    @abstractmethod
    async def extract_sros(self, text: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Extract SROs from text using the LLM
        
        Args:
            text: Input text to extract SROs from
            prompt: Prompt template for extraction
        
        Returns:
            List of SRO dictionaries with keys: subject, relationship_type, object, context, confidence, etc.
        """
        pass
    
    @abstractmethod
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Chat with the LLM
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
        
        Returns:
            LLM response text
        """
        pass
    
    def get_model(self) -> str:
        """Get the model name"""
        return self.model
    
    def get_config(self) -> Dict[str, Any]:
        """Get the provider configuration"""
        return self.config
