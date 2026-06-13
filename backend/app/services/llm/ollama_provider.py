"""
Ollama LLM Provider for SRO App V2

Implements LLMProvider interface for Ollama API
"""

from typing import List, Dict, Any
import httpx
import json
import logging
from app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class OllamaProvider(LLMProvider):
    """Ollama API provider"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get("base_url", "http://host.docker.internal:11434")
    
    async def extract_sros(self, text: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Extract SROs from text using Ollama API
        
        Args:
            text: Input text to extract SROs from
            prompt: Prompt template for extraction
        
        Returns:
            List of SRO dictionaries
        """
        try:
            # Format the prompt with the text
            formatted_prompt = prompt.format(text=text)
            
            # Call Ollama API
            async with httpx.AsyncClient(timeout=180.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    headers={
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are an expert at extracting structured knowledge from text. Always respond with valid JSON."
                            },
                            {
                                "role": "user",
                                "content": formatted_prompt
                            }
                        ],
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 4000,
                        }
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            # Parse the response
            content = data["message"]["content"]
            
            # Try to parse as JSON
            try:
                sros = json.loads(content)
                if isinstance(sros, list):
                    return sros
                elif isinstance(sros, dict) and "sros" in sros:
                    return sros["sros"]
                else:
                    logger.warning(f"Unexpected response format: {content}")
                    return []
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Ollama response as JSON: {content}")
                return []
                
        except httpx.HTTPError as e:
            logger.error(f"Ollama API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in Ollama extraction: {e}")
            raise
    
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Chat with Ollama API
        
        Args:
            messages: List of message dictionaries
        
        Returns:
            LLM response text
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    headers={
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 2000,
                        }
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            return data["message"]["content"]
                
        except httpx.HTTPError as e:
            logger.error(f"Ollama API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in Ollama chat: {e}")
            raise

