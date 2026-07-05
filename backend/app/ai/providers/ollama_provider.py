from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import AsyncGenerator, Optional

from app.ai.providers.base_provider import (
    BaseProvider,
    AIResponse,
    AIHealthStatus,
    ProviderError,
    ProviderUnavailableError,
    RateLimitError,
    InvalidAPIKeyError,
    TimeoutError,
    MalformedResponseError,
)

logger = logging.getLogger(__name__)


class OllamaProvider(BaseProvider):
    """Ollama (local LLM) provider implementation."""
    
    def __init__(self, api_key: str = "", model: str = "llama2", **kwargs):
        """
        Initialize Ollama provider.
        
        Args:
            api_key: Not used for Ollama (kept for interface consistency)
            model: Model name (default: llama2)
            **kwargs: Additional configuration (base_url, timeout, etc.)
        """
        super().__init__(api_key, model, **kwargs)
        self.base_url = kwargs.get("base_url", "http://localhost:11434")
        self.timeout = kwargs.get("timeout", 30)
        self._client = None
    
    async def _get_client(self):
        """Lazy load the Ollama client."""
        if self._client is None:
            try:
                import httpx
                self._client = httpx.AsyncClient(
                    base_url=self.base_url,
                    timeout=self.timeout,
                )
            except ImportError:
                logger.error("httpx package not installed. Run: pip install httpx")
                raise ProviderError("httpx package not installed")
        return self._client
    
    async def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a non-streaming AI response using Ollama.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Returns:
            AIResponse with the generated response and metadata
        """
        start_time = time.time()
        
        try:
            client = await self._get_client()
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                }
            }
            
            if max_tokens:
                payload["options"]["num_predict"] = max_tokens
            
            response = await client.post("/api/generate", json=payload)
            response.raise_for_status()
            
            data = response.json()
            response_time = time.time() - start_time
            content = data.get("response", "")
            tokens_used = data.get("eval_count", 0)
            
            logger.info(f"Ollama response generated in {response_time:.2f}s, tokens: {tokens_used}")
            
            return AIResponse(
                response=content,
                provider="ollama",
                tokens_used=tokens_used,
                response_time=response_time,
                model=self.model,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            
            if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                logger.error(f"Ollama timeout after {response_time:.2f}s")
                raise TimeoutError(f"Ollama request timed out after {response_time:.2f}s")
            elif "connection" in error_msg.lower() or "unavailable" in error_msg.lower():
                logger.error(f"Ollama unavailable: {error_msg}")
                raise ProviderUnavailableError(f"Ollama unavailable: {error_msg}")
            else:
                logger.error(f"Ollama error: {error_msg}")
                raise ProviderError(f"Ollama error: {error_msg}")
    
    async def stream_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming AI response using Ollama.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Yields:
            str: Chunks of the response as they are generated
        """
        try:
            client = await self._get_client()
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": temperature,
                }
            }
            
            if max_tokens:
                payload["options"]["num_predict"] = max_tokens
            
            async with client.stream("POST", "/api/generate", json=payload) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.strip():
                        import json
                        data = json.loads(line)
                        if "response" in data:
                            yield data["response"]
                            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Ollama streaming error: {error_msg}")
            raise ProviderError(f"Ollama streaming error: {error_msg}")
    
    async def health_check(self) -> AIHealthStatus:
        """
        Check the health of the Ollama provider.
        
        Returns:
            AIHealthStatus with current provider status
        """
        start_time = time.time()
        
        try:
            client = await self._get_client()
            
            # Check if Ollama is running
            response = await client.get("/api/tags")
            response.raise_for_status()
            
            response_time = time.time() - start_time
            
            return AIHealthStatus(
                provider="ollama",
                status="healthy",
                model=self.model,
                average_response_time=response_time,
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            logger.error(f"Ollama health check failed: {error_msg}")
            
            return AIHealthStatus(
                provider="ollama",
                status="unhealthy",
                model=self.model,
                average_response_time=None,
                error_message=error_msg,
            )
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for Ollama.
        
        Ollama uses different tokenizers per model, so we estimate.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        # Rough estimate: ~4 characters per token
        return len(text) // 4
