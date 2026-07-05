from __future__ import annotations

import logging
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.conversation import Conversation

logger = logging.getLogger(__name__)


class ConversationManager:
    """
    Manages conversation history for AI context building.
    
    Handles fetching, limiting, and summarizing conversation history.
    """
    
    def __init__(self, session: AsyncSession, max_tokens: int = 4000):
        """
        Initialize conversation manager.
        
        Args:
            session: Database session
            max_tokens: Maximum tokens to include in conversation history
        """
        self.session = session
        self.max_tokens = max_tokens
    
    async def get_recent_conversations(
        self,
        user_id: UUID,
        limit: int = 10,
    ) -> List[dict]:
        """
        Fetch recent conversations for a user.
        
        Args:
            user_id: User ID
            limit: Maximum number of conversations to fetch
            
        Returns:
            List of conversation dictionaries with role and content
        """
        try:
            query = (
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .order_by(Conversation.timestamp.desc())
                .limit(limit)
            )
            result = await self.session.execute(query)
            conversations = result.scalars().all()
            
            # Convert to message format (oldest first for context)
            messages = []
            for conv in reversed(conversations):
                messages.append({
                    "role": "user",
                    "content": conv.user_message,
                })
                messages.append({
                    "role": "assistant",
                    "content": conv.ai_response,
                })
            
            logger.info(f"Fetched {len(messages)} messages for user {user_id}")
            return messages
            
        except Exception as e:
            logger.error(f"Failed to fetch conversations: {str(e)}")
            return []
    
    async def limit_conversation_history(
        self,
        messages: List[dict],
        token_counter,
    ) -> List[dict]:
        """
        Limit conversation history to stay within token budget.
        
        Args:
            messages: List of message dictionaries
            token_counter: Function to count tokens
            
        Returns:
            List of messages within token budget
        """
        if not messages:
            return []
        
        # Keep adding messages from newest until we hit the limit
        limited_messages = []
        total_tokens = 0
        
        for msg in reversed(messages):
            msg_tokens = token_counter(msg.get("content", ""))
            
            if total_tokens + msg_tokens > self.max_tokens:
                logger.info(f"Token limit reached, using {len(limited_messages)} messages")
                break
            
            limited_messages.insert(0, msg)
            total_tokens += msg_tokens
        
        return limited_messages
    
    async def summarize_old_conversations(
        self,
        messages: List[dict],
        token_counter,
    ) -> str:
        """
        Summarize older conversations to save tokens.
        
        This is a placeholder for future implementation with actual summarization.
        For now, it returns a simple summary.
        
        Args:
            messages: List of message dictionaries to summarize
            token_counter: Function to count tokens
            
        Returns:
            str: Summary of conversations
        """
        if not messages:
            return ""
        
        # Simple summary: count messages and topics
        user_messages = [m for m in messages if m.get("role") == "user"]
        
        summary = f"[Previous conversation: {len(user_messages)} messages discussed]"
        
        logger.info(f"Summarized {len(messages)} messages")
        return summary
