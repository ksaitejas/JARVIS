"""State definition for orchestrator graph"""
from typing import TypedDict, Literal, Optional, List


class OrchestratorState(TypedDict):
    """
    Shared state that flows through the orchestrator graph
    """
    # User input
    query: str
    user_id: str
    session_id: str
    
    # Routing decision
    route: Optional[Literal["web_search", "direct_chat"]]
    
    # Tool outputs
    web_search_result: Optional[str]
    chat_result: Optional[str]
    sources: Optional[List[str]]
    
    # Final response
    final_answer: str
    agent_used: str
