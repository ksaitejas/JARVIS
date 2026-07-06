"""
LLM Service - Singleton Groq Client
Shared across all agents and swarms to prevent duplicate API connections
"""
from typing import Optional, List, Dict, Any
from groq import Groq
from config import get_groq_key, settings
import json


class LLMService:
    """
    Singleton service for Groq LLM interactions
    All agents and swarms use this single instance
    """
    
    _instance: Optional['LLMService'] = None
    
    def __new__(cls):
        """Enforce singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize Groq client only once"""
        if self._initialized:
            return
        
        self.client = Groq(api_key=get_groq_key())
        self.default_model = settings.default_llm_model
        self.small_model = settings.small_llm_model
        self._initialized = True
        
        if settings.is_development():
            print(f"✓ LLMService initialized (default: {self.default_model})")
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> str:
        """
        Send chat completion request to Groq
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to settings.default_llm_model)
            temperature: Sampling temperature (defaults to settings.temperature_default)
            max_tokens: Max tokens to generate (defaults to settings.max_tokens_default)
            json_mode: Force JSON output format
            
        Returns:
            Assistant's response text
        """
        try:
            params = {
                "model": model or self.default_model,
                "messages": messages,
                "temperature": temperature or settings.temperature_default,
                "max_tokens": max_tokens or settings.max_tokens_default
            }
            
            if json_mode:
                params["response_format"] = {"type": "json_object"}
            
            response = self.client.chat.completions.create(**params)
            return response.choices[0].message.content
            
        except Exception as e:
            error_msg = f"LLM Error: {str(e)}"
            print(f"❌ {error_msg}")
            raise Exception(error_msg)
    
    def chat_with_system(
        self,
        user_message: str,
        system_prompt: str = "You are JARVIS, a helpful AI assistant.",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        **kwargs
    ) -> str:
        """
        Convenience method for chat with system prompt and history
        
        Args:
            user_message: User's input message
            system_prompt: System instruction for the model
            conversation_history: Previous messages in conversation
            **kwargs: Additional parameters passed to chat()
            
        Returns:
            Assistant's response text
        """
        messages = [{"role": "system", "content": system_prompt}]
        
        if conversation_history:
            messages.extend(conversation_history)
        
        messages.append({"role": "user", "content": user_message})
        
        return self.chat(messages, **kwargs)
    
    def classify(
        self,
        text: str,
        categories: List[str],
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Classify text into one of the given categories using small model
        
        Args:
            text: Text to classify
            categories: List of possible categories
            system_prompt: Optional custom system prompt
            
        Returns:
            Selected category name
        """
        default_prompt = f"""You are a classifier. Given text, return ONLY the category name.
Categories: {', '.join(categories)}
Return ONLY the category name, nothing else."""
        
        messages = [
            {"role": "system", "content": system_prompt or default_prompt},
            {"role": "user", "content": text}
        ]
        
        response = self.chat(
            messages,
            model=self.small_model,  # Use smaller model for classification
            temperature=0.1,  # Low temperature for deterministic output
            max_tokens=50
        )
        
        # Extract category from response
        response_clean = response.strip().lower()
        for category in categories:
            if category.lower() in response_clean:
                return category
        
        # Fallback to first category if no match
        return categories[0]
    
    def extract_json(
        self,
        text: str,
        schema_description: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Extract structured JSON from text using LLM
        
        Args:
            text: Text to extract from
            schema_description: Description of expected JSON structure
            **kwargs: Additional parameters passed to chat()
            
        Returns:
            Parsed JSON object
        """
        system_prompt = f"""Extract information as JSON. {schema_description}
Return ONLY valid JSON, no other text."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ]
        
        response = self.chat(messages, json_mode=True, **kwargs)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to find JSON in response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
            raise ValueError(f"Failed to parse JSON from response: {response}")


# Global singleton instance
llm_service = LLMService()


def get_llm_service() -> LLMService:
    """Get the global LLM service instance"""
    return llm_service
