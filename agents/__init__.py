"""
Static Specialist Agents
Pre-configured agents for common tasks (80% of queries)
"""

from .base_agent import BaseAgent
from .web_search_agent import WebSearchAgent
from .direct_chat_agent import DirectChatAgent
from .code_executor_agent import CodeExecutorAgent
from .file_operations_agent import FileOperationsAgent

__all__ = [
    "BaseAgent",
    "WebSearchAgent",
    "DirectChatAgent",
    "CodeExecutorAgent",
    "FileOperationsAgent"
]
