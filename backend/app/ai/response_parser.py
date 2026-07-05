from __future__ import annotations

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


class ResponseParser:
    """
    Parses and validates AI responses.
    
    Ensures responses are properly formatted and extracts metadata.
    """
    
    @staticmethod
    def parse_response(response: Any) -> str:
        """
        Parse AI response to string.
        
        Args:
            response: Raw response from provider
            
        Returns:
            str: Parsed response text
        """
        if isinstance(response, str):
            return response.strip()
        elif hasattr(response, 'text'):
            return response.text.strip()
        elif hasattr(response, 'content'):
            return str(response.content).strip()
        else:
            return str(response).strip()
    
    @staticmethod
    def extract_metadata(response: Any) -> Dict[str, Any]:
        """
        Extract metadata from AI response.
        
        Args:
            response: Raw response from provider
            
        Returns:
            Dict with metadata (tokens, model, etc.)
        """
        metadata = {}
        
        if hasattr(response, 'usage'):
            metadata['tokens_used'] = response.usage.total_tokens
        elif isinstance(response, dict):
            metadata.update(response.get('metadata', {}))
        
        return metadata
    
    @staticmethod
    def validate_response(response: str) -> bool:
        """
        Validate that response is not empty or malformed.
        
        Args:
            response: Response text to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        if not response or not response.strip():
            logger.warning("Empty response received")
            return False
        
        if len(response) > 100000:  # Sanity check
            logger.warning(f"Response too long: {len(response)} characters")
            return False
        
        return True
