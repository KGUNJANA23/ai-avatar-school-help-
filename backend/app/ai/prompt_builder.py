from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from app.ai.system_prompt import get_system_prompt
from app.services.memory_service import build_user_context

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Builds structured prompts for AI requests.
    
    Combines system prompt, user context, conversation history, and current message.
    """
    
    def __init__(self, session):
        """
        Initialize prompt builder.
        
        Args:
            session: Database session for fetching user context
        """
        self.session = session
    
    async def build_prompt(
        self,
        user_id: str,
        user_message: str,
        conversation_history: Optional[list[dict]] = None,
        custom_system_prompt: Optional[str] = None,
        language: Optional[str] = None,
    ) -> str:
        """
        Build a complete prompt for AI request.
        
        Args:
            user_id: User ID
            user_message: Current user message
            conversation_history: Optional conversation history (list of message dicts)
            custom_system_prompt: Optional custom system prompt
            language: Optional language preference (e.g. en-US)
            
        Returns:
            str: Complete formatted prompt
        """
        from uuid import UUID
        
        try:
            # Get system prompt
            system_prompt = custom_system_prompt or get_system_prompt()
            
            # If language is explicitly set, inject a critical directive to enforce it
            if language:
                locale_map = {
                    "en-us": "English",
                    "hi-in": "Hindi",
                    "bn-in": "Bengali",
                    "es-es": "Spanish",
                    "fr-fr": "French",
                    "zh-cn": "Chinese",
                    "ja-jp": "Japanese",
                    "ar-sa": "Arabic"
                }
                lang_name = locale_map.get(str(language).lower())
                if lang_name:
                    system_prompt = system_prompt + f"\n\nCRITICAL DIRECTIVE: You MUST respond strictly in the following language: {lang_name}. Do not use any other language or mixed languages like Hinglish."

            # Get user context (memories + recent conversations)
            user_context = await build_user_context(self.session, UUID(user_id))
            
            # Build prompt sections
            sections = []
            
            # System prompt
            sections.append(f"SYSTEM:\n{system_prompt}")
            
            # User context
            if user_context.context and user_context.context != "No previous context available.":
                sections.append(f"\nUSER CONTEXT:\n{user_context.context}")
            
            # Conversation history (if provided)
            if conversation_history:
                sections.append("\nRECENT CONVERSATION HISTORY:")
                for msg in conversation_history[-5:]:  # Last 5 messages
                    role = msg.get("role", "user").upper()
                    content = msg.get("content", "")
                    sections.append(f"{role}: {content}")
            
            # Current date/time
            current_time = datetime.now(timezone.utc).isoformat()
            sections.append(f"\nCURRENT TIME: {current_time}")
            
            # Current user message
            sections.append(f"\nUSER MESSAGE:\n{user_message}")
            
            # Combine all sections
            full_prompt = "\n".join(sections)
            
            logger.info(f"Built prompt for user {user_id}, length: {len(full_prompt)}")
            
            return full_prompt
            
        except Exception as e:
            logger.error(f"Failed to build prompt: {str(e)}")
            # Fallback to simple prompt
            return f"{get_system_prompt()}\n\nUser: {user_message}"
