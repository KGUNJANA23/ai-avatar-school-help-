from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class AIResponse:
    """Standardized AI response across all providers."""
    response: str
    provider: str
    tokens_used: int
    response_time: float
    model: str
    timestamp: str


@dataclass
class AIHealthStatus:
    """Health status for AI provider."""
    provider: str
    status: str  # "healthy", "unhealthy", "degraded"
    model: str
    average_response_time: Optional[float]
    error_message: Optional[str] = None


class BaseProvider(ABC):
    """
    Abstract base class for all AI providers.
    
    All providers must implement these methods to ensure consistent interface.
    """
    
    def __init__(self, api_key: str, model: str, **kwargs):
        """
        Initialize provider with configuration.
        
        Args:
            api_key: API key for the provider
            model: Model name to use
            **kwargs: Additional provider-specific configuration
        """
        self.api_key = api_key
        self.model = model
        self.config = kwargs
    
    @abstractmethod
    async def generate_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AIResponse:
        """
        Generate a non-streaming AI response.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Returns:
            AIResponse with the generated response and metadata
            
        Raises:
            ProviderError: If the request fails
        """
        pass
    
    @abstractmethod
    async def stream_response(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming AI response.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Yields:
            str: Chunks of the response as they are generated
            
        Raises:
            ProviderError: If the request fails
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> AIHealthStatus:
        """
        Check the health of the provider.
        
        Returns:
            AIHealthStatus with current provider status
        """
        pass
    
    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for this provider.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        pass


class ProviderError(Exception):
    """Base exception for provider errors."""
    pass


class ProviderUnavailableError(ProviderError):
    """Raised when provider is unavailable."""
    pass


class RateLimitError(ProviderError):
    """Raised when rate limit is exceeded."""
    pass


class InvalidAPIKeyError(ProviderError):
    """Raised when API key is invalid."""
    pass


class TimeoutError(ProviderError):
    """Raised when request times out."""
    pass


class MalformedResponseError(ProviderError):
    """Raised when response is malformed."""
    pass
