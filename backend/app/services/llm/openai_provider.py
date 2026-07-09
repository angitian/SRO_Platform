"""
OpenAI LLM Provider for SRO App V2

Implements LLMProvider interface for OpenAI API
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


class OpenAIProvider(LLMProvider):
    """OpenAI API provider"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("OpenAI API key is required")
        self.base_url = config.get("base_url", "https://api.openai.com/v1")
    
    async def extract_sros(self, text: str, prompt: str) -> List[Dict[str, Any]]:
        """
        Extract SROs from text using OpenAI API
        
        Args:
            text: Input text to extract SROs from
            prompt: Prompt template for extraction
        
        Returns:
            List of SRO dictionaries
        """
        try:
            # Format the prompt with the text
            formatted_prompt = prompt.format(text=text)
            
            # Call OpenAI API
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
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
                        "temperature": 0.3,
                        "max_tokens": 4000,
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            # Parse the response
            content = data["choices"][0]["message"]["content"]
            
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
                logger.error(f"Failed to parse OpenAI response as JSON: {content}")
                return []
                
        except httpx.HTTPError as e:
            logger.error(f"OpenAI API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in OpenAI extraction: {e}")
            raise
    
    async def _post_with_retry(self, url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        POST to OpenAI-compatible API with exponential backoff retry on transient
        errors (429 rate limit, 500/502/503/504 server overload).
        """
        last_exc: Exception = None
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    return response.json()
            except httpx.HTTPStatusError as e:
                last_exc = e
                status_code = e.response.status_code if e.response is not None else None
                if status_code in _RETRYABLE_STATUS_CODES and attempt < _MAX_RETRIES:
                    delay = _BASE_DELAY_SECONDS * (2 ** (attempt - 1)) + random.uniform(0, 1)
                    logger.warning(
                        "OpenAI API returned %s (attempt %d/%d). Retrying in %.1fs...",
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
                        "OpenAI API network error (%s) on attempt %d/%d. Retrying in %.1fs...",
                        e, attempt, _MAX_RETRIES, delay
                    )
                    await asyncio.sleep(delay)
                    continue
                raise
        if last_exc:
            raise last_exc
        raise RuntimeError("OpenAI API request failed with no exception captured")

    async def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Chat with OpenAI API
        
        Args:
            messages: List of message dictionaries
        
        Returns:
            LLM response text
        """
        try:
            data = await self._post_with_retry(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                payload={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 2000,
                }
            )
            
            return data["choices"][0]["message"]["content"]
                
        except httpx.HTTPError as e:
            logger.error(f"OpenAI API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error in OpenAI chat: {e}")
            raise

