"""Router node - decides which tool to use"""
from groq import Groq
from config import get_groq_key, settings
from .state import OrchestratorState


class QueryRouter:
    """
    Uses Groq LLM to classify queries and decide routing
    """
    
    def __init__(self):
        self.client = Groq(api_key=get_groq_key())
        self.model = settings.default_llm_model
    
    def classify_query(self, query: str) -> str:
        """
        Ask Groq to classify if query needs real-time web data
        
        Returns:
            "web_search" or "direct_chat"
        """
        classification_prompt = f"""You are a query classifier. Analyze the user's query and determine if it requires real-time or current information from the web.

Query: "{query}"

Does this query need real-time/current information (like weather, news, stock prices, current events, sports scores, today's date-specific info)?

Answer ONLY with one word: "YES" or "NO"

Examples:
- "What's the weather in Mumbai?" → YES
- "What is Python?" → NO
- "Latest news about AI" → YES
- "How do I use async/await?" → NO
- "Current Bitcoin price" → YES
- "Explain quantum computing" → NO

Answer:"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a precise query classifier. Answer only YES or NO."},
                    {"role": "user", "content": classification_prompt}
                ],
                temperature=0.1,  # Low temperature for consistent classification
                max_tokens=10
            )
            
            classification = response.choices[0].message.content.strip().upper()
            
            # Map YES/NO to routing decision
            if "YES" in classification:
                return "web_search"
            else:
                return "direct_chat"
                
        except Exception as e:
            print(f"⚠️ Router classification error: {e}")
            # Default to direct chat on error
            return "direct_chat"
    
    def route(self, state: OrchestratorState) -> OrchestratorState:
        """
        Node function for LangGraph - classifies query and updates state
        """
        query = state["query"]
        route_decision = self.classify_query(query)
        
        print(f"🧭 Router Decision: {route_decision.upper()} for query: '{query}'")
        
        state["route"] = route_decision
        return state
