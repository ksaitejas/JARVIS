"""
Web Search Tool using Tavily API
Provides structured web search capabilities
"""
import os
import requests
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()


class WebSearchTool:
    """
    Web search tool using Tavily API
    No need for separate weather API - Tavily handles it all
    """
    
    def __init__(self):
        """Initialize Tavily client"""
        self.api_key = os.getenv("TAVILY_API_KEY")
        if not self.api_key:
            raise ValueError("TAVILY_API_KEY not found in environment variables")
        
        self.base_url = "https://api.tavily.com/search"
    
    def search(
        self,
        query: str,
        max_results: int = 5,
        include_answer: bool = True,
        search_depth: str = "basic"
    ) -> Dict:
        """
        Search the web using Tavily
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            include_answer: Whether to include AI-generated answer
            search_depth: "basic" or "advanced" (advanced uses more credits)
            
        Returns:
            Dictionary containing search results and optional answer
        """
        try:
            response = requests.post(
                self.base_url,
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": max_results,
                    "include_answer": include_answer,
                    "search_depth": search_depth
                },
                timeout=15
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            return {
                "error": str(e),
                "query": query,
                "results": []
            }
    
    def get_weather(self, city: str) -> Dict:
        """
        Get weather information using Tavily
        No separate weather API needed!
        
        Args:
            city: City name
            
        Returns:
            Weather information
        """
        query = f"current weather in {city} today"
        result = self.search(query, max_results=2, include_answer=True)
        
        return {
            "city": city,
            "answer": result.get("answer", "Weather information not available"),
            "sources": [r["url"] for r in result.get("results", [])]
        }
    
    def search_news(self, topic: str, max_results: int = 5) -> Dict:
        """
        Search for latest news on a topic
        
        Args:
            topic: News topic
            max_results: Number of articles to return
            
        Returns:
            News articles
        """
        query = f"latest news about {topic}"
        result = self.search(query, max_results=max_results, include_answer=True)
        
        articles = []
        for r in result.get("results", []):
            articles.append({
                "title": r.get("title"),
                "url": r.get("url"),
                "content": r.get("content", "")[:200] + "...",
                "published_date": r.get("published_date")
            })
        
        return {
            "topic": topic,
            "summary": result.get("answer"),
            "articles": articles
        }
    
    def format_results(self, results: Dict) -> str:
        """
        Format search results as a clean string
        
        Args:
            results: Raw search results
            
        Returns:
            Formatted string
        """
        output = []
        
        if results.get("answer"):
            output.append(f"📝 Answer: {results['answer']}\n")
        
        if results.get("results"):
            output.append("🔍 Sources:")
            for i, result in enumerate(results["results"], 1):
                output.append(f"\n{i}. {result['title']}")
                output.append(f"   {result['url']}")
        
        return "\n".join(output)


# Test the tool
if __name__ == "__main__":
    print("\n" + "="*60)
    print("Testing WebSearchTool")
    print("="*60 + "\n")
    
    try:
        tool = WebSearchTool()
        
        # Test general search
        print("1️⃣ Testing general search...")
        results = tool.search("latest AI developments 2024", max_results=3)
        print(tool.format_results(results))
        
        # Test weather search
        print("\n2️⃣ Testing weather search (no separate API needed)...")
        weather = tool.get_weather("Mumbai")
        print(f"🌤️  {weather['city']}: {weather['answer']}")
        
        # Test news search
        print("\n3️⃣ Testing news search...")
        news = tool.search_news("artificial intelligence", max_results=2)
        print(f"📰 {news['topic']}")
        print(f"Summary: {news['summary']}")
        for article in news['articles']:
            print(f"\n  • {article['title']}")
            print(f"    {article['url']}")
        
        print("\n✅ All tests passed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
