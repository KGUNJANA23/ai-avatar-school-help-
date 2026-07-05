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


class OpenAIProvider(BaseProvider):
    """OpenAI provider implementation."""
    
    def __init__(self, api_key: str, model: str = "gpt-4", **kwargs):
        """
        Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key
            model: Model name (default: gpt-4)
            **kwargs: Additional configuration (base_url, timeout, etc.)
        """
        super().__init__(api_key, model, **kwargs)
        self.base_url = kwargs.get("base_url", "https://api.openai.com/v1")
        self.timeout = kwargs.get("timeout", 30)
        self._client = None
    
    async def _get_client(self):
        """Lazy load the OpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url,
                    timeout=self.timeout,
                )
            except ImportError:
                logger.error("OpenAI package not installed. Run: pip install openai")
                raise ProviderError("OpenAI package not installed")
        return self._client
    
    async def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a non-streaming AI response using OpenAI.
        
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
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            response_time = time.time() - start_time
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            logger.info(f"OpenAI response generated in {response_time:.2f}s, tokens: {tokens_used}")
            
            return AIResponse(
                response=content,
                provider="openai",
                tokens_used=tokens_used,
                response_time=response_time,
                model=self.model,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            
            if "timeout" in error_msg.lower():
                logger.error(f"OpenAI timeout after {response_time:.2f}s")
                raise TimeoutError(f"OpenAI request timed out after {response_time:.2f}s")
            elif "rate limit" in error_msg.lower():
                logger.error(f"OpenAI rate limit exceeded: {error_msg}")
                raise RateLimitError(f"OpenAI rate limit exceeded: {error_msg}")
            elif "api key" in error_msg.lower() or "authentication" in error_msg.lower():
                logger.error(f"OpenAI invalid API key: {error_msg}")
                raise InvalidAPIKeyError(f"OpenAI API key invalid: {error_msg}")
            elif "connection" in error_msg.lower() or "unavailable" in error_msg.lower():
                logger.error(f"OpenAI unavailable: {error_msg}")
                raise ProviderUnavailableError(f"OpenAI unavailable: {error_msg}")
            else:
                logger.error(f"OpenAI error: {error_msg}")
                raise ProviderError(f"OpenAI error: {error_msg}")
    
    async def stream_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming AI response using OpenAI.
        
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
            
            stream = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            error_msg = str(e)
            logger.error(f"OpenAI streaming error: {error_msg}")
            raise ProviderError(f"OpenAI streaming error: {error_msg}")
    
    async def health_check(self) -> AIHealthStatus:
        """
        Check the health of the OpenAI provider.
        
        Returns:
            AIHealthStatus with current provider status
        """
        start_time = time.time()
        
        try:
            client = await self._get_client()
            
            # Simple test request
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5,
            )
            
            response_time = time.time() - start_time
            
            return AIHealthStatus(
                provider="openai",
                status="healthy",
                model=self.model,
                average_response_time=response_time,
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            logger.error(f"OpenAI health check failed: {error_msg}")
            
            return AIHealthStatus(
                provider="openai",
                status="unhealthy",
                model=self.model,
                average_response_time=None,
                error_message=error_msg,
            )
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for OpenAI.
        
        Uses tiktoken for accurate token counting.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        try:
            import tiktoken
            
            # Get encoding for the model
            try:
                encoding = tiktoken.encoding_for_model(self.model)
            except KeyError:
                # Fallback to cl100k_base for unknown models
                encoding = tiktoken.get_encoding("cl100k_base")
            
            return len(encoding.encode(text))
            
        except ImportError:
            logger.warning("tiktoken not installed, using rough estimate")
            # Rough estimate: ~4 characters per token
            return len(text) // 4
