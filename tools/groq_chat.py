"""Groq Chat Service"""

import os
from groq import Groq
from config import get_groq_key, settings


class GroqChatService:
    def __init__(self):
        self.client = Groq(api_key=get_groq_key())
        self.model = settings.default_llm_model

    def chat(self, user_message: str, conversation_history: list = None) -> str:
        """
        Send a message to Groq and get a response.
        
        Args:
            user_message: The user's message
            conversation_history: Optional list of previous messages in format:
                                [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
        
        Returns:
            The assistant's response as a string
        """
        messages = [{"role": "system", "content": "You are JARVIS, a helpful AI assistant."}]
        
        if conversation_history:
            messages.extend(conversation_history)
        
        messages.append({"role": "user", "content": user_message})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=settings.temperature_default,
                max_tokens=settings.max_tokens_default
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error communicating with Groq: {str(e)}"
