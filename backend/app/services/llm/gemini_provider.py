"""
Gemini LLM Provider for SRO App V2

Implements LLMProvider interface for Google Gemini API (including Gemini 2.5 Flash Lite)
"""

from typing import List, Dict, Any
import httpx
import json
import logging
from app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):
    """Google Gemini API provider (supports Gemini 2.5 Flash Lite)"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Gemini API key is required")
        self.model = config.get("model", "gemini-2.5-flash-lite")
        self.base_url = config.get("base_url", "https://generativelanguage.googleapis.com/v1beta")
    
    def _convert_messages_to_gemini_format(self, messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Convert OpenAI-style messages to Gemini contents format
        
        Args:
            messages: List of message dicts with 'role' and 'content'
        
        Returns:
            List of Gemini content dicts
        """
        contents = []
        system_instruction = None
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                # Gemini uses system_instruction separately
                system_instruction = content
            elif role == "user":
                contents.append({
                    "role": "user",
                    "parts": [{"text": content}]
                })
            elif role == "assistant":
                contents.append({
                    "role": "model",
                    "parts": [{"text": content}]
                })
        
        return contents, system_instruction
    
    async def extract_sros(self, text: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Extract SROs from text using Gemini API
        
        Args:
            text: Input text to extract SROs from
            prompt: Prompt template for extraction
        
        Returns:
            List of SRO dictionaries
        """
        try:
            # Format the prompt with the text
            formatted_prompt = prompt.format(text=text)
            
            # Build messages
            messages = [
                {"role": "system", "content": "You are an expert at extracting structured knowledge from text. Always respond with valid JSON."},
                {"role": "user", "content": formatted_prompt}
            ]
            
            # Call Gemini API
            response_text = await self.chat(messages)
            
            # Try to parse as JSON
            try:
                sros = json.loads(response_text)
                if isinstance(sros, list):
                    return sros
                elif isinstance(sros, dict) and "sros" in sros:
                    return sros["sros"]
                else:
                    logger.warning(f"Unexpected response format: {response_text}")
                    return []
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Gemini response as JSON: {response_text}")
                return []
                
        except httpx.HTTPError as e:
            logger.error(f"Gemini API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in Gemini extraction: {e}")
            raise
    
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Chat with Gemini API
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
        
        Returns:
            LLM response text
        """
        try:
            # Convert messages to Gemini format
            contents, system_instruction = self._convert_messages_to_gemini_format(messages)
            
            # Build request body
            request_body = {
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 2000,
                    "responseMimeType": "application/json"
                }
            }
            
            # Add system instruction if present
            if system_instruction:
                request_body["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }
            
            # Build URL with API key
            url = f"{self.base_url}/models/{self.model}:generateContent?key={self.api_key}"
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json=request_body
                )
                response.raise_for_status()
                data = response.json()
            
            # Extract response text
            if "candidates" in data and len(data["candidates"]) > 0:
                candidate = data["candidates"][0]
                if "content" in candidate and "parts" in candidate["content"]:
                    parts = candidate["content"]["parts"]
                    if len(parts) > 0 and "text" in parts[0]:
                        return parts[0]["text"]
            
            logger.error(f"Unexpected Gemini response structure: {data}")
            return ""
                
        except httpx.HTTPError as e:
            logger.error(f"Gemini API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in Gemini chat: {e}")
            raise
