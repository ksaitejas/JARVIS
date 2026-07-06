"""Agent nodes for orchestrator graph"""
from groq import Groq
from config import get_groq_key, settings
from tools.web_search import WebSearchTool
from .state import OrchestratorState


class WebSearchNode:
    """
    Node that performs web search using Tavily
    """
    
    def __init__(self):
        self.search_tool = WebSearchTool()
        self.groq_client = Groq(api_key=get_groq_key())
        self.model = settings.default_llm_model
    
    def search_and_summarize(self, state: OrchestratorState) -> OrchestratorState:
        """
        Perform web search and summarize results
        """
        query = state["query"]
        
        print(f"🔍 Web Search: Searching for '{query}'")
        
        try:
            # Get search results from Tavily
            search_results = self.search_tool.search(query, max_results=5)
            
            if not search_results or "results" not in search_results:
                state["web_search_result"] = "No search results found."
                state["sources"] = []
                state["agent_used"] = "web_search"
                return state
            
            # Extract sources
            sources = [result.get("url", "") for result in search_results["results"]]
            
            # Create context from search results
            context = "\n\n".join([
                f"Source {i+1}: {result.get('title', 'N/A')}\n{result.get('content', 'N/A')}"
                for i, result in enumerate(search_results["results"][:5])
            ])
            
            # Use Groq to synthesize answer from search results
            synthesis_prompt = f"""Based on the following web search results, answer the user's query in a natural, conversational way.

User Query: {query}

Search Results:
{context}

Provide a clear, accurate answer based on the search results. Be conversational but factual."""

            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are JARVIS, a helpful AI assistant. Synthesize web search results into clear, accurate answers."},
                    {"role": "user", "content": synthesis_prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            answer = response.choices[0].message.content
            
            state["web_search_result"] = answer
            state["sources"] = sources
            state["final_answer"] = answer
            state["agent_used"] = "web_search"
            
            print(f"✅ Web Search: Answer generated from {len(sources)} sources")
            
        except Exception as e:
            print(f"❌ Web Search Error: {e}")
            state["web_search_result"] = f"Sorry, I encountered an error while searching: {str(e)}"
            state["sources"] = []
            state["final_answer"] = state["web_search_result"]
            state["agent_used"] = "web_search"
        
        return state


class DirectChatNode:
    """
    Node that handles direct chat without web search
    """
    
    def __init__(self):
        self.groq_client = Groq(api_key=get_groq_key())
        self.model = settings.default_llm_model
    
    def chat(self, state: OrchestratorState) -> OrchestratorState:
        """
        Generate response using Groq LLM directly
        """
        query = state["query"]
        
        print(f"💬 Direct Chat: Responding to '{query}'")
        
        try:
            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are JARVIS, a helpful AI assistant. Provide clear, accurate, and conversational responses."},
                    {"role": "user", "content": query}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content
            
            state["chat_result"] = answer
            state["final_answer"] = answer
            state["sources"] = []
            state["agent_used"] = "direct_chat"
            
            print(f"✅ Direct Chat: Response generated")
            
        except Exception as e:
            print(f"❌ Direct Chat Error: {e}")
            state["chat_result"] = f"Sorry, I encountered an error: {str(e)}"
            state["final_answer"] = state["chat_result"]
            state["sources"] = []
            state["agent_used"] = "direct_chat"
        
        return state
