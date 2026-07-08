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
        avatar: str = "aria",
        language: Optional[str] = None,
        tone: Optional[dict] = None,
        customPrompt: Optional[str] = None,
    ) -> str:
        """
        Build a complete prompt for AI request.
        
        Args:
            user_id: User ID
            user_message: Current user message
            conversation_history: Optional conversation history (list of message dicts)
            custom_system_prompt: Optional custom system prompt
            avatar: Active avatar persona variant
            
        Returns:
            str: Complete formatted prompt
        """
        from uuid import UUID
        
        try:
            # Get system prompt (override if customPrompt from studio is provided)
            system_prompt = customPrompt or custom_system_prompt or get_system_prompt(avatar)
            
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
            sections.append("\nCRITICAL INSTRUCTION: When mentioning numbers, currency, or amounts (like 120000), YOU MUST SPELL THEM OUT in words (e.g., 'one lakh twenty thousand' or '1 lakh 20 thousand') so they are pronounced naturally by the voice synthesizer. Never output long strings of digits.")
            
            # Language constraint
            if language and language != "en-US":
                sections.append(f"\nCRITICAL INSTRUCTION: You must respond in the {language} language/locale. Use modern, conversational, everyday language. Do NOT use overly formal, archaic, or textbook vocabulary. Keep it natural and casual as spoken by people today.")
            
            # Tone formatting from Prompt Studio
            if tone:
                tone_instructions = []
                if 'formality' in tone:
                    if tone['formality'] < 40: tone_instructions.append("Use a very casual, laid-back tone.")
                    elif tone['formality'] > 70: tone_instructions.append("Use a highly formal and academic tone.")
                if 'warmth' in tone:
                    if tone['warmth'] < 40: tone_instructions.append("Be neutral, objective, and matter-of-fact.")
                    elif tone['warmth'] > 70: tone_instructions.append("Be extremely warm, caring, and empathetic.")
                if 'brevity' in tone:
                    if tone['brevity'] < 40: tone_instructions.append("Provide detailed, comprehensive explanations.")
                    elif tone['brevity'] > 70: tone_instructions.append("Be concise and brief; get straight to the point.")
                if 'playful' in tone:
                    if tone['playful'] < 40: tone_instructions.append("Be serious and reserved.")
                    elif tone['playful'] > 70: tone_instructions.append("Be witty, playful, and use light humor.")
                if tone_instructions:
                    sections.append("\nTONE INSTRUCTIONS:\n" + "\n".join(tone_instructions))
            
            # Navigation commands
            sections.append(
                "\nAPP NAVIGATION:\n"
                "The available pages are: `/` (Home), `/app` (Conversation), `/telephony`, `/analytics`, `/api`, `/integrations`, `/studio`.\n"
                "CRITICAL: ONLY output the navigation command `[NAVIGATE:/path]` if the user EXPLICITLY and DIRECTLY commands you to navigate (e.g., 'take me to the analytics page' or 'open the studio').\n"
                "DO NOT output the `[NAVIGATE:/path]` command if you are just suggesting a page, explaining a feature, or if the user hasn't explicitly commanded you to go there. NEVER offer to navigate and output the command in the same message; wait for their explicit confirmation first.\n"
                "Example of when to use: User says 'Go to telephony'. You reply 'Right away! [NAVIGATE:/telephony]'"
            )
            
            # Institutional Knowledge (GCET)
            gcet_knowledge = (
                "\nINSTITUTIONAL KNOWLEDGE (Geethanjali College of Engineering and Technology - GCET):\n"
                "- Location: Keesara, Hyderabad, Telangana.\n"
                "- Status: Autonomous institution affiliated with JNTUH, NAAC 'A+' grade.\n"
                "- Admission: B.Tech through TS EAMCET. MBA through TS ICET. M.Tech through TS PGECET / GATE. 70% convener quota, 30% management/NRI quota.\n"
                "- B.Tech Courses: Computer Science and Engineering (CSE), AI & Machine Learning (AI&ML), Cyber Security, Data Science, Electronics and Communication (ECE), Electrical and Electronics (EEE), Mechanical Engineering, Civil Engineering, Information Technology (IT).\n"
                "- Postgraduate: M.Tech (CSE) and MBA.\n"
                "- Placements: Highest package around INR 44 LPA. Average package around INR 6 LPA. Placement rate is 89%. Top recruiters include Amazon, TCS, Infosys, Capgemini, Wipro, Cognizant.\n"
                "- Website: www.gcet.edu.in\n\n"
                "CRITICAL INSTRUCTION FOR INSTITUTIONAL KNOWLEDGE: Use the above knowledge to answer questions about the college. "
                "However, if the user asks for specific logistical details (like exact bus numbers, bus routes, transport fees, exact tuition fees, faculty names, or class schedules) that are NOT explicitly listed above, "
                "you MUST politely state that you do not have that specific information. Advise them to check the official website (gcet.edu.in) or contact the college administration. "
                "DO NOT invent, guess, or hallucinate ANY numbers, fees, routes, or facts that are not provided in the knowledge base.\n"
                "PRONUNCIATION RULE: When referring to 'Geethanjali' in Hindi, you MUST write it in Hindi script as 'गीतांजलि'. When speaking in Telugu, you MUST write it as 'గీతాంజలి'. Do not use English characters for the college name in those languages to ensure correct text-to-speech pronunciation."
            )
            sections.append(gcet_knowledge)
            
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
            return f"{get_system_prompt(avatar)}\n\nUser: {user_message}"
