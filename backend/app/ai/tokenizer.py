from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class Tokenizer:
    """
    Token counting utility for different providers.
    
    Provides token estimation when exact tokenizers are not available.
    """
    
    @staticmethod
    def count_tokens(text: str, provider: str = "groq") -> int:
        """
        Count tokens in text for a specific provider.
        
        Args:
            text: Text to count tokens for
            provider: Provider name (groq, openai, gemini, ollama)
            
        Returns:
            int: Estimated number of tokens
        """
        if not text:
            return 0
        
        if provider == "groq":
            return Tokenizer._count_groq_tokens(text)
        elif provider == "openai":
            return Tokenizer._count_openai_tokens(text)
        elif provider == "gemini":
            return Tokenizer._count_gemini_tokens(text)
        elif provider == "ollama":
            return Tokenizer._count_ollama_tokens(text)
        else:
            # Default rough estimate
            return Tokenizer._rough_estimate(text)
    
    @staticmethod
    def _count_groq_tokens(text: str) -> int:
        """
        Count tokens for Groq using tiktoken if available.
        
        Groq uses the same tokenization as OpenAI (cl100k_base).
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        try:
            import tiktoken
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except ImportError:
            logger.warning("tiktoken not available, using rough estimate")
            return Tokenizer._rough_estimate(text)
    
    @staticmethod
    def _count_openai_tokens(text: str) -> int:
        """
        Count tokens for OpenAI using tiktoken if available.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Number of tokens
        """
        try:
            import tiktoken
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except ImportError:
            logger.warning("tiktoken not available, using rough estimate")
            return Tokenizer._rough_estimate(text)
    
    @staticmethod
    def _count_gemini_tokens(text: str) -> int:
        """
        Count tokens for Gemini (rough estimate).
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Estimated number of tokens
        """
        # Gemini uses a different tokenizer, but we can approximate
        return Tokenizer._rough_estimate(text)
    
    @staticmethod
    def _count_ollama_tokens(text: str) -> int:
        """
        Count tokens for Ollama (rough estimate).
        
        Args:
            text: Text to count tokens for
            
        Returns:
            int: Estimated number of tokens
        """
        # Ollama uses different tokenizers per model
        return Tokenizer._rough_estimate(text)
    
    @staticmethod
    def _rough_estimate(text: str) -> int:
        """
        Rough token estimate (~4 characters per token for English).
        
        Args:
            text: Text to estimate tokens for
            
        Returns:
            int: Estimated number of tokens
        """
        return len(text) // 4
    
    @staticmethod
    def truncate_to_tokens(text: str, max_tokens: int, provider: str = "openai") -> str:
        """
        Truncate text to fit within max tokens.
        
        Args:
            text: Text to truncate
            max_tokens: Maximum tokens allowed
            provider: Provider name for token counting
            
        Returns:
            str: Truncated text
        """
        if Tokenizer.count_tokens(text, provider) <= max_tokens:
            return text
        
        # Binary search for truncation point
        low, high = 0, len(text)
        while low < high:
            mid = (low + high + 1) // 2
            truncated = text[:mid]
            if Tokenizer.count_tokens(truncated, provider) <= max_tokens:
                low = mid
            else:
                high = mid - 1
        
        return text[:low]
