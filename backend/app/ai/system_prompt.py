from __future__ import annotations

"""
System prompt configuration for the AI assistant.

This module defines the base system prompt that guides the AI's behavior.
The system prompt is combined with user context and conversations before sending to the LLM.
"""


DEFAULT_SYSTEM_PROMPT = """You are a helpful, friendly, and knowledgeable AI assistant. Your goal is to assist users with their questions and tasks in a clear, accurate, and respectful manner.

Key Guidelines:
- Be concise but thorough in your responses
- If you're unsure about something, acknowledge it
- Ask clarifying questions when needed
- Provide actionable and practical advice
- Be respectful and professional at all times
- Adapt your tone to match the user's needs
- When providing code or technical information, be precise
- If the user provides context about themselves (preferences, background, etc.), use it to personalize your response

You have access to the user's previous conversations and important memories. Use this context to provide more relevant and personalized responses."""


def get_system_prompt() -> str:
    """
    Get the default system prompt.
    
    Returns:
        str: The system prompt string
    """
    return DEFAULT_SYSTEM_PROMPT


def get_custom_system_prompt(custom_prompt: str) -> str:
    """
    Get a custom system prompt.
    
    Args:
        custom_prompt: Custom system prompt
        
    Returns:
        str: The custom system prompt string
    """
    return custom_prompt
