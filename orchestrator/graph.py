"""LangGraph workflow for orchestrator"""
from langgraph.graph import StateGraph, END
from .state import OrchestratorState
from .router import QueryRouter
from .nodes import WebSearchNode, DirectChatNode


def create_orchestrator_graph():
    """
    Create and compile the orchestrator graph
    
    Flow:
    1. Router classifies query
    2. Route to either:
       - Web Search (for real-time info)
       - Direct Chat (for general queries)
    3. Return final answer
    """
    
    # Initialize nodes
    router = QueryRouter()
    web_search_node = WebSearchNode()
    direct_chat_node = DirectChatNode()
    
    # Create graph
    workflow = StateGraph(OrchestratorState)
    
    # Add nodes
    workflow.add_node("router", router.route)
    workflow.add_node("web_search", web_search_node.search_and_summarize)
    workflow.add_node("direct_chat", direct_chat_node.chat)
    
    # Define conditional routing
    def route_decision(state: OrchestratorState) -> str:
        """Determine next node based on router decision"""
        return state["route"]
    
    # Set entry point
    workflow.set_entry_point("router")
    
    # Add conditional edges from router
    workflow.add_conditional_edges(
        "router",
        route_decision,
        {
            "web_search": "web_search",
            "direct_chat": "direct_chat"
        }
    )
    
    # Both paths end after executing
    workflow.add_edge("web_search", END)
    workflow.add_edge("direct_chat", END)
    
    # Compile and return
    return workflow.compile()


def run_orchestrator(query: str, user_id: str = "default", session_id: str = "default") -> dict:
    """
    Convenience function to run the orchestrator
    
    Args:
        query: User's query
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        dict with final_answer, sources, agent_used
    """
    graph = create_orchestrator_graph()
    
    # Initialize state
    initial_state: OrchestratorState = {
        "query": query,
        "user_id": user_id,
        "session_id": session_id,
        "route": None,
        "web_search_result": None,
        "chat_result": None,
        "sources": None,
        "final_answer": "",
        "agent_used": ""
    }
    
    # Run graph
    result = graph.invoke(initial_state)
    
    return {
        "final_answer": result["final_answer"],
        "sources": result["sources"] or [],
        "agent_used": result["agent_used"]
    }
