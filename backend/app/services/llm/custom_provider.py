"""
Custom LLM Provider for SRO App V2

Implements LLMProvider interface for custom OpenAI-compatible APIs
"""

from typing import List, Dict, Any
import httpx
from app.services.llm.base import LLMProvider


class CustomProvider(LLMProvider):
    """Custom OpenAI-compatible API provider"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get("base_url")
        if not self.base_url:
            raise ValueError("Base URL is required for custom provider")
        self.api_key = config.get("api_key")
        self.timeout = httpx.Timeout(config.get("timeout", 120.0))
    
    async def extract_sros(self, text: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Extract SROs from text using custom API
        
        Args:
            text: Input text to extract SROs from
            prompt: Prompt template for extraction
        
        Returns:
            List of SRO dictionaries
        """
        # TODO: Implement actual custom API call
        # This is a stub implementation for Step 3
        # Full implementation will be in Step 5
        
        import json
        
        # Return mock data for now
        return [
            {
                "subject": "Example Subject",
                "relationship_type": "affects",
                "object": "Example Object",
                "context": "Example context from extraction",
                "confidence": 0.8,
                "subject_type": "concept",
                "object_type": "concept",
            }
        ]
    
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Chat with custom API
        
        Args:
            messages: List of message dictionaries
        
        Returns:
            LLM response text
        """
        # TODO: Implement actual custom API call
        # This is a stub implementation for Step 3
        return "This is a stub response from custom provider"
