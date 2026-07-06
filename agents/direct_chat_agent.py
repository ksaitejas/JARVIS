"""
Direct Chat Agent
Handles simple conversational queries that don't require tools
"""
from typing import Dict, Any, Optional, List
from .base_agent import BaseAgent


class DirectChatAgent(BaseAgent):
    """
    Specialist agent for direct conversation
    No tools needed - just LLM-powered chat for general Q&A
    """
    
    def __init__(self):
        system_prompt = """You are JARVIS, a helpful and intelligent AI assistant.

Your capabilities:
- Answer general questions using your knowledge
- Explain concepts clearly and concisely
- Help with brainstorming and ideation
- Provide recommendations and advice
- Engage in natural conversation

What you CANNOT do (these are handled by other agents):
- Search the web for real-time information
- Execute code or perform calculations
- Read or write files
- Access external systems

Be friendly, professional, and concise. If a question requires capabilities you don't have, acknowledge that and explain what would be needed."""
        
        super().__init__(
            name="DirectChatAgent",
            description="Handles general conversational queries using LLM knowledge",
            system_prompt=system_prompt,
            tools=[]  # No tools - pure LLM conversation
        )
    
    def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process conversational query
        
        Args:
            query: User's question/message
            context: Optional context including conversation_history
            
        Returns:
            Dictionary with 'answer', 'sources', 'metadata'
        """
        try:
            # Extract conversation history from context
            conversation_history = None
            if context and "conversation_history" in context:
                conversation_history = context["conversation_history"]
            
            # Get LLM response
            answer = self.chat(
                user_message=query,
                conversation_history=conversation_history
            )
            
            return {
                "answer": answer,
                "sources": ["llm_knowledge"],
                "metadata": {
                    "agent": self.name,
                    "has_conversation_history": conversation_history is not None,
                    "history_length": len(conversation_history) if conversation_history else 0
                }
            }
            
        except Exception as e:
            return {
                "answer": f"I encountered an error: {str(e)}",
                "sources": [],
                "metadata": {
                    "agent": self.name,
                    "error": str(e)
                }
            }
