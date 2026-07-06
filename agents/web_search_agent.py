"""
Web Search Agent
Handles queries requiring real-time web information (news, weather, current events)
"""
from typing import Dict, Any, Optional
from .base_agent import BaseAgent
from tools.web_search import WebSearchTool


class WebSearchAgent(BaseAgent):
    """
    Specialist agent for web search tasks
    Uses Tavily for comprehensive web search including weather, news, etc.
    """
    
    def __init__(self):
        system_prompt = """You are a web search specialist.
Your job is to search the web for current information and provide accurate, sourced answers.

When given a query:
1. Determine if it's weather, news, or general search
2. Use the appropriate search method
3. Synthesize results into a clear, concise answer
4. Always cite sources

Be concise but informative. Focus on the most recent and relevant information."""
        
        super().__init__(
            name="WebSearchAgent",
            description="Searches the web for real-time information (news, weather, current events)",
            system_prompt=system_prompt,
            tools=["web_search"]  # Tool will be registered in tool_registry
        )
        
        # Initialize web search tool
        self.search_tool = WebSearchTool()
    
    def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute web search for the query
        
        Args:
            query: User's search query
            context: Optional context (not used for web search)
            
        Returns:
            Dictionary with 'answer', 'sources', 'metadata'
        """
        try:
            # Detect query type
            query_lower = query.lower()
            
            # Weather query
            if any(keyword in query_lower for keyword in ["weather", "temperature", "forecast", "rain", "sunny"]):
                city = self._extract_city(query)
                if city:
                    result = self.search_tool.get_weather(city)
                    return {
                        "answer": result["answer"],
                        "sources": result["sources"],
                        "metadata": {
                            "agent": self.name,
                            "query_type": "weather",
                            "city": city
                        }
                    }
            
            # News query
            if any(keyword in query_lower for keyword in ["news", "latest", "recent", "headlines", "breaking"]):
                topic = query.replace("news", "").replace("latest", "").strip()
                result = self.search_tool.search_news(topic, max_results=5)
                
                # Format news into answer
                answer = f"{result['summary']}\n\nRecent articles:\n"
                for i, article in enumerate(result['articles'][:3], 1):
                    answer += f"{i}. {article['title']}\n"
                
                sources = [article['url'] for article in result['articles']]
                
                return {
                    "answer": answer,
                    "sources": sources,
                    "metadata": {
                        "agent": self.name,
                        "query_type": "news",
                        "topic": topic
                    }
                }
            
            # General web search
            result = self.search_tool.search(query, max_results=5, include_answer=True)
            
            if "error" in result:
                return {
                    "answer": f"Search failed: {result['error']}",
                    "sources": [],
                    "metadata": {
                        "agent": self.name,
                        "query_type": "general",
                        "error": result['error']
                    }
                }
            
            # Get AI-generated answer from Tavily
            answer = result.get("answer", "No answer available")
            
            # Extract sources
            sources = [r["url"] for r in result.get("results", [])]
            
            # Add source citations to answer
            if sources:
                answer += "\n\nSources:\n" + "\n".join(f"• {url}" for url in sources[:3])
            
            return {
                "answer": answer,
                "sources": sources,
                "metadata": {
                    "agent": self.name,
                    "query_type": "general",
                    "num_results": len(sources)
                }
            }
            
        except Exception as e:
            return {
                "answer": f"Web search error: {str(e)}",
                "sources": [],
                "metadata": {
                    "agent": self.name,
                    "error": str(e)
                }
            }
    
    def _extract_city(self, query: str) -> Optional[str]:
        """
        Extract city name from weather query
        
        Args:
            query: Weather query
            
        Returns:
            City name or None
        """
        # Simple extraction - look for common patterns
        query_lower = query.lower()
        
        # Remove weather-related words
        for word in ["weather", "temperature", "forecast", "in", "at", "for", "the"]:
            query_lower = query_lower.replace(word, "")
        
        # Clean up and return
        city = query_lower.strip()
        return city if city else None
