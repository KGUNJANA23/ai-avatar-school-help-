from __future__ import annotations

import asyncio
import logging
import time
from typing import AsyncGenerator, Optional

from app.ai.providers.base_provider import (
    BaseProvider,
    AIResponse,
    AIHealthStatus,
    ProviderError,
    TimeoutError,
)
from app.ai.providers.groq_provider import GroqProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.ollama_provider import OllamaProvider
from app.ai.prompt_builder import PromptBuilder
from app.ai.conversation_manager import ConversationManager
from app.ai.response_parser import ResponseParser
from app.ai.tokenizer import Tokenizer

logger = logging.getLogger(__name__)


class AIEngine:
    """
    Main AI Engine that manages provider selection and request handling.
    
    Handles retry logic, timeout, streaming, and metadata storage.
    """
    
    def __init__(self, session):
        """
        Initialize AI Engine.
        
        Args:
            session: Database session
        """
        self.session = session
        self.provider = self._load_provider()
        self.prompt_builder = PromptBuilder(session)
        self.conversation_manager = ConversationManager(session)
        self.response_parser = ResponseParser()
        self.tokenizer = Tokenizer()
        self.max_retries = 3
        self.timeout = 30
    
    def _load_provider(self) -> BaseProvider:
        """
        Load the AI provider based on environment variable.
        
        Returns:
            BaseProvider: Configured provider instance
            
        Raises:
            ProviderError: If provider cannot be loaded
        """
        import os
        
        provider_name = os.getenv("LLM_PROVIDER", "groq").lower()
        
        logger.info(f"Loading AI provider: {provider_name}")
        
        if provider_name == "groq":
            api_key = os.getenv("GROQ_API_KEY", "")
            if not api_key or api_key == "gsk_your-groq-api-key-here":
                logger.warning("GROQ_API_KEY not set or using placeholder, AI features will be limited")
                # Return provider with placeholder key for health check
            model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
            return GroqProvider(api_key=api_key or "placeholder", model=model)
        
        elif provider_name == "openai":
            api_key = os.getenv("OPENAI_API_KEY", "")
            if not api_key:
                logger.warning("OPENAI_API_KEY not set, AI features will be limited")
            model = os.getenv("OPENAI_MODEL", "gpt-4")
            return OpenAIProvider(api_key=api_key or "placeholder", model=model)
        
        elif provider_name == "gemini":
            api_key = os.getenv("GEMINI_API_KEY", "")
            if not api_key:
                logger.warning("GEMINI_API_KEY not set, AI features will be limited")
            model = os.getenv("GEMINI_MODEL", "gemini-pro")
            return GeminiProvider(api_key=api_key or "placeholder", model=model)
        
        elif provider_name == "ollama":
            model = os.getenv("OLLAMA_MODEL", "llama2")
            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            return OllamaProvider(api_key="", model=model, base_url=base_url)
        
        else:
            raise ProviderError(f"Unknown provider: {provider_name}. Supported: groq, openai, gemini, ollama")
    
    async def generate_response(
        self,
        user_id: str,
        user_message: str,
        session_id: Optional[UUID] = None,
        language: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        avatar: str = "aria",
    ) -> tuple[AIResponse, str]:
        """
        Generate an AI response with retry logic and context building.
        
        Args:
            user_id: User ID
            user_message: Current user message
            session_id: Optional session ID for fetching conversation history
            language: Optional language locale preference (e.g. en-US)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            avatar: Selected avatar variant
            
        Returns:
            Tuple of (AIResponse, prompt) with the generated response, metadata, and prompt used
        """
        from uuid import UUID
        from app.repositories.chat_message import ChatMessageRepository
        
        logger.info(f"Generating response for user {user_id}")
        
        conversation_history = None
        if session_id:
            try:
                # Fetch last 10 messages for session history context
                messages, _ = await ChatMessageRepository.list_for_session(
                    self.session, session_id, page=1, page_size=10
                )
                conversation_history = [
                    {
                        "role": "user" if m.sender.value == "user" else "assistant",
                        "content": m.message
                    }
                    for m in messages
                ]
            except Exception as e:
                logger.error(f"Failed to fetch conversation history for prompt: {str(e)}")
        
        # Build prompt with context
        prompt = await self.prompt_builder.build_prompt(
            user_id=user_id,
            user_message=user_message,
            avatar=avatar,
        )
        
        # Retry logic with exponential backoff
        for attempt in range(self.max_retries):
            try:
                # Execute with timeout
                response = await asyncio.wait_for(
                    self.provider.generate_response(
                        prompt=prompt,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    ),
                    timeout=self.timeout,
                )
                
                logger.info(f"Response generated successfully on attempt {attempt + 1}")
                return response, prompt
                
            except asyncio.TimeoutError:
                logger.warning(f"Attempt {attempt + 1} timed out")
                if attempt == self.max_retries - 1:
                    raise TimeoutError(f"AI request timed out after {self.timeout}s")
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
    
    async def stream_response(
        self,
        user_id: str,
        user_message: str,
        session_id: Optional[UUID] = None,
        language: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        avatar: str = "aria",
        language: Optional[str] = None,
        tone: Optional[dict] = None,
        customPrompt: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming AI response.
        
        Args:
            user_id: User ID
            user_message: Current user message
            session_id: Optional session ID for fetching conversation history
            language: Optional language locale preference (e.g. en-US)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            avatar: Selected avatar variant
            
        Yields:
            str: Chunks of the response as they are generated
        """
        from uuid import UUID
        from app.repositories.chat_message import ChatMessageRepository
        
        logger.info(f"Streaming response for user {user_id}")
        
        conversation_history = None
        if session_id:
            try:
                # Fetch last 10 messages for session history context
                messages, _ = await ChatMessageRepository.list_for_session(
                    self.session, session_id, page=1, page_size=10
                )
                conversation_history = [
                    {
                        "role": "user" if m.sender.value == "user" else "assistant",
                        "content": m.message
                    }
                    for m in messages
                ]
            except Exception as e:
                logger.error(f"Failed to fetch conversation history for prompt: {str(e)}")
        
        # Build prompt with context
        prompt = await self.prompt_builder.build_prompt(
            user_id=user_id,
            user_message=user_message,
            avatar=avatar,
            language=language,
            tone=tone,
            customPrompt=customPrompt,
            conversation_history=conversation_history,
            language=language,
        )
        
        try:
            async for chunk in self.provider.stream_response(
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                yield chunk
                
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            raise
    
    async def health_check(self) -> AIHealthStatus:
        """
        Check the health of the AI provider.
        
        Returns:
            AIHealthStatus with current provider status
        """
        return await self.provider.health_check()


def get_ai_engine(session) -> AIEngine:
    """
    Factory function to get an AI Engine instance.
    
    Args:
        session: Database session
        
    Returns:
        AIEngine instance
    """
    return AIEngine(session)
