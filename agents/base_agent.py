"""
Base Agent Class
All static specialist agents inherit from this
"""
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
from services.llm_service import get_llm_service
from services.tool_registry import get_tool_registry


class BaseAgent(ABC):
    """
    Abstract base class for all static agents
    Provides common functionality like LLM access, tool execution, etc.
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        system_prompt: str,
        tools: Optional[List[str]] = None
    ):
        """
        Initialize base agent
        
        Args:
            name: Unique agent name
            description: What this agent does
            system_prompt: Instructions for the LLM when acting as this agent
            tools: List of tool names this agent can use
        """
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.tool_names = tools or []
        
        # Get shared services
        self.llm = get_llm_service()
        self.tool_registry = get_tool_registry()
        
        # Validate tools exist
        for tool_name in self.tool_names:
            tool = self.tool_registry.get_tool(tool_name)
            if not tool:
                raise RuntimeError(f"Required tool '{tool_name}' not found in registry")
    
    @abstractmethod
    def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute agent logic for the given query
        
        Args:
            query: User's input query
            context: Optional context (conversation history, user preferences, etc.)
            
        Returns:
            Dictionary with 'answer', 'sources', 'metadata'
        """
        pass
    
    def execute_tool(self, tool_name: str, **kwargs) -> Any:
        """
        Execute a tool from the registry
        
        Args:
            tool_name: Name of tool to execute
            **kwargs: Parameters for the tool
            
        Returns:
            Tool execution result
        """
        if tool_name not in self.tool_names:
            raise ValueError(f"Agent '{self.name}' not authorized to use tool '{tool_name}'")
        
        return self.tool_registry.execute_tool(tool_name, **kwargs)
    
    def chat(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        **kwargs
    ) -> str:
        """
        Send message to LLM with this agent's system prompt
        
        Args:
            user_message: User's input
            conversation_history: Previous messages
            **kwargs: Additional LLM parameters
            
        Returns:
            LLM response
        """
        return self.llm.chat_with_system(
            user_message=user_message,
            system_prompt=self.system_prompt,
            conversation_history=conversation_history,
            **kwargs
        )
    
    def get_info(self) -> Dict[str, Any]:
        """Get agent information"""
        return {
            "name": self.name,
            "description": self.description,
            "tools": self.tool_names,
            "system_prompt": self.system_prompt
        }
