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


class GeminiProvider(BaseProvider):
    """Google Gemini provider implementation."""
    
    def __init__(self, api_key: str, model: str = "gemini-pro", **kwargs):
        """
        Initialize Gemini provider.
        
        Args:
            api_key: Google API key
            model: Model name (default: gemini-pro)
            **kwargs: Additional configuration
        """
        super().__init__(api_key, model, **kwargs)
        self.timeout = kwargs.get("timeout", 30)
        self._client = None
    
    async def _get_client(self):
        """Lazy load the Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._client = genai.GenerativeModel(self.model)
            except ImportError:
                logger.error("google-generativeai package not installed. Run: pip install google-generativeai")
                raise ProviderError("google-generativeai package not installed")
        return self._client
    
    async def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a non-streaming AI response using Gemini.
        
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
            
            # Convert temperature to Gemini's format (0.0 to 2.0)
            gemini_temp = min(temperature * 2, 2.0)
            
            generation_config = {
                "temperature": gemini_temp,
            }
            if max_tokens:
                generation_config["max_output_tokens"] = max_tokens
            
            response = await asyncio.to_thread(
                client.generate_content,
                prompt,
                generation_config=generation_config,
            )
            
            response_time = time.time() - start_time
            content = response.text
            tokens_used = self._estimate_tokens(prompt) + self._estimate_tokens(content)
            
            logger.info(f"Gemini response generated in {response_time:.2f}s, tokens: {tokens_used}")
            
            return AIResponse(
                response=content,
                provider="gemini",
                tokens_used=tokens_used,
                response_time=response_time,
                model=self.model,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            
            if "timeout" in error_msg.lower():
                logger.error(f"Gemini timeout after {response_time:.2f}s")
                raise TimeoutError(f"Gemini request timed out after {response_time:.2f}s")
            elif "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
                logger.error(f"Gemini rate limit exceeded: {error_msg}")
                raise RateLimitError(f"Gemini rate limit exceeded: {error_msg}")
            elif "api key" in error_msg.lower() or "authentication" in error_msg.lower():
                logger.error(f"Gemini invalid API key: {error_msg}")
                raise InvalidAPIKeyError(f"Gemini API key invalid: {error_msg}")
            elif "connection" in error_msg.lower() or "unavailable" in error_msg.lower():
                logger.error(f"Gemini unavailable: {error_msg}")
                raise ProviderUnavailableError(f"Gemini unavailable: {error_msg}")
            else:
                logger.error(f"Gemini error: {error_msg}")
                raise ProviderError(f"Gemini error: {error_msg}")
    
    async def stream_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming AI response using Gemini.
        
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
            
            gemini_temp = min(temperature * 2, 2.0)
            
            generation_config = {
                "temperature": gemini_temp,
            }
            if max_tokens:
                generation_config["max_output_tokens"] = max_tokens
            
            def generate():
                return client.generate_content(
                    prompt,
                    generation_config=generation_config,
                    stream=True,
                )
            
            stream = await asyncio.to_thread(generate)
            
            for chunk in stream:
                if chunk.text:
                    yield chunk.text
                    
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Gemini streaming error: {error_msg}")
            raise ProviderError(f"Gemini streaming error: {error_msg}")
    
    async def health_check(self) -> AIHealthStatus:
        """
        Check the health of the Gemini provider.
        
        Returns:
            AIHealthStatus with current provider status
        """
        start_time = time.time()
        
        try:
            client = await self._get_client()
            
            # Simple test request
            response = await asyncio.to_thread(
                client.generate_content,
                "Hello",
                generation_config={"max_output_tokens": 5},
            )
            
            response_time = time.time() - start_time
            
            return AIHealthStatus(
                provider="gemini",
                status="healthy",
                model=self.model,
                average_response_time=response_time,
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            logger.error(f"Gemini health check failed: {error_msg}")
            
            return AIHealthStatus(
                provider="gemini",
                status="unhealthy",
                model=self.model,
                average_response_time=None,
                error_message=error_msg,
            )
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for Gemini.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        return self._estimate_tokens(text)
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate tokens for Gemini (rough estimate).
        
        Gemini uses a different tokenizer, but we can approximate.
        
        Args:
            text: Text to estimate tokens for
            
        Returns:
            int: Estimated number of tokens
        """
        # Rough estimate: ~4 characters per token for English text
        return len(text) // 4
