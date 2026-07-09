"""
Gemini LLM Provider for SRO App V2

Implements LLMProvider interface for Google Gemini API (including Gemini 2.5 Flash Lite)
"""

from typing import List, Dict, Any
import httpx
import json
import logging
import asyncio
import random
from app.services.llm.base import LLMProvider

logger = logging.getLogger(__name__)

# Transient HTTP status codes worth retrying (server overload / rate limit)
_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
_MAX_RETRIES = 5
_BASE_DELAY_SECONDS = 2.0


class GeminiProvider(LLMProvider):
    """Google Gemini API provider (supports Gemini 2.5 Flash Lite)"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Gemini API key is required")
        self.model = config.get("model", "gemini-2.5-flash-lite")
        self.base_url = config.get("base_url", "https://generativelanguage.googleapis.com/v1beta")
        self.last_usage_metadata: Dict[str, Any] = {}
    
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
    
    async def _post_with_retry(
        self,
        url: str,
        request_body: Dict[str, Any],
        timeout: float = 60.0,
    ) -> Dict[str, Any]:
        """
        POST to Gemini API with exponential backoff retry on transient errors
        (429 rate limit, 500/502/503/504 server overload) so extraction jobs
        survive temporary Gemini outages instead of failing outright.
        """
        last_exc: Exception = None
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json=request_body
                    )
                    response.raise_for_status()
                    return response.json()
            except httpx.HTTPStatusError as e:
                last_exc = e
                status_code = e.response.status_code if e.response is not None else None
                if status_code in _RETRYABLE_STATUS_CODES and attempt < _MAX_RETRIES:
                    delay = _BASE_DELAY_SECONDS * (2 ** (attempt - 1)) + random.uniform(0, 1)
                    logger.warning(
                        "Gemini API returned %s (attempt %d/%d). Retrying in %.1fs...",
                        status_code, attempt, _MAX_RETRIES, delay
                    )
                    await asyncio.sleep(delay)
                    continue
                raise
            except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as e:
                last_exc = e
                if attempt < _MAX_RETRIES:
                    delay = _BASE_DELAY_SECONDS * (2 ** (attempt - 1)) + random.uniform(0, 1)
                    logger.warning(
                        "Gemini API network error (%s) on attempt %d/%d. Retrying in %.1fs...",
                        e, attempt, _MAX_RETRIES, delay
                    )
                    await asyncio.sleep(delay)
                    continue
                raise
        if last_exc:
            raise last_exc
        raise RuntimeError("Gemini API request failed with no exception captured")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        timeout: float = 60.0,
        max_output_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        """
        Chat with Gemini API
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            timeout: Request timeout in seconds
            max_output_tokens: Maximum output tokens
            temperature: Sampling temperature
        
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
                    "temperature": temperature,
                    "maxOutputTokens": max_output_tokens,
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
            
            data = await self._post_with_retry(url, request_body, timeout=timeout)
            
            # Extract usage metadata
            self.last_usage_metadata = data.get("usageMetadata", {})
            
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
