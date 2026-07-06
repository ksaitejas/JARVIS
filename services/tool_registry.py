"""
Tool Registry - Centralized Tool Management
All tools are registered here and can be accessed by both static agents and swarms
"""
from typing import Dict, List, Callable, Optional, Any
from dataclasses import dataclass
import inspect


@dataclass
class ToolDefinition:
    """Definition of a tool that can be used by agents"""
    name: str
    description: str
    function: Callable
    parameters: Dict[str, Any]
    category: str  # e.g., "web_search", "file_ops", "code_execution"
    requires_approval: bool = False  # For dangerous operations


class ToolRegistry:
    """
    Singleton registry for all tools in the system
    Tools are registered once and shared across all agents
    """
    
    _instance: Optional['ToolRegistry'] = None
    
    def __new__(cls):
        """Enforce singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize tool registry"""
        if self._initialized:
            return
        
        self._tools: Dict[str, ToolDefinition] = {}
        self._categories: Dict[str, List[str]] = {}
        self._initialized = True
        
        print("✓ ToolRegistry initialized")
    
    def register_tool(
        self,
        name: str,
        function: Callable,
        description: str,
        category: str,
        parameters: Optional[Dict[str, Any]] = None,
        requires_approval: bool = False
    ) -> None:
        """
        Register a tool in the registry
        
        Args:
            name: Unique tool name
            function: Callable function to execute
            description: Human-readable description of what the tool does
            category: Category for grouping tools
            parameters: Parameter schema (auto-extracted if None)
            requires_approval: Whether tool needs user approval before execution
        """
        if parameters is None:
            # Auto-extract parameters from function signature
            parameters = self._extract_parameters(function)
        
        tool_def = ToolDefinition(
            name=name,
            description=description,
            function=function,
            parameters=parameters,
            category=category,
            requires_approval=requires_approval
        )
        
        self._tools[name] = tool_def
        
        # Add to category index
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(name)
        
        print(f"  ✓ Registered tool: {name} ({category})")
    
    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """Get tool definition by name"""
        return self._tools.get(name)
    
    def get_tool_function(self, name: str) -> Optional[Callable]:
        """Get tool's executable function by name"""
        tool = self._tools.get(name)
        return tool.function if tool else None
    
    def get_tools_by_category(self, category: str) -> List[ToolDefinition]:
        """Get all tools in a category"""
        tool_names = self._categories.get(category, [])
        return [self._tools[name] for name in tool_names]
    
    def get_all_tools(self) -> List[ToolDefinition]:
        """Get all registered tools"""
        return list(self._tools.values())
    
    def list_tool_names(self) -> List[str]:
        """Get list of all tool names"""
        return list(self._tools.keys())
    
    def list_categories(self) -> List[str]:
        """Get list of all categories"""
        return list(self._categories.keys())
    
    def execute_tool(
        self,
        name: str,
        **kwargs
    ) -> Any:
        """
        Execute a tool by name with given parameters
        
        Args:
            name: Tool name to execute
            **kwargs: Parameters to pass to the tool
            
        Returns:
            Tool execution result
        """
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found in registry")
        
        try:
            result = tool.function(**kwargs)
            return result
        except Exception as e:
            error_msg = f"Tool '{name}' execution failed: {str(e)}"
            print(f"❌ {error_msg}")
            raise Exception(error_msg)
    
    def get_tools_for_swarm(
        self,
        category_filter: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Get tools formatted for Swarms framework
        
        Args:
            category_filter: Only include tools from these categories
            
        Returns:
            List of tool definitions in Swarms format
        """
        tools = []
        
        for tool in self._tools.values():
            if category_filter and tool.category not in category_filter:
                continue
            
            # Format for Swarms
            tool_spec = {
                "name": tool.name,
                "description": tool.description,
                "function": tool.function,
                "parameters": tool.parameters
            }
            tools.append(tool_spec)
        
        return tools
    
    def _extract_parameters(self, function: Callable) -> Dict[str, Any]:
        """
        Extract parameter schema from function signature
        
        Args:
            function: Function to inspect
            
        Returns:
            Parameter schema dictionary
        """
        sig = inspect.signature(function)
        parameters = {}
        
        for param_name, param in sig.parameters.items():
            param_info = {
                "type": "string",  # Default type
                "required": param.default == inspect.Parameter.empty
            }
            
            # Try to infer type from annotation
            if param.annotation != inspect.Parameter.empty:
                annotation = param.annotation
                if annotation == int:
                    param_info["type"] = "integer"
                elif annotation == float:
                    param_info["type"] = "number"
                elif annotation == bool:
                    param_info["type"] = "boolean"
                elif annotation == list:
                    param_info["type"] = "array"
                elif annotation == dict:
                    param_info["type"] = "object"
            
            parameters[param_name] = param_info
        
        return parameters


# Global singleton instance
tool_registry = ToolRegistry()


def get_tool_registry() -> ToolRegistry:
    """Get the global tool registry instance"""
    return tool_registry
