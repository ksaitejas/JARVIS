"""
Test Tavily API integration
Run: python tests/test_tavily.py
"""
import os
import sys
import requests
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()


def test_tavily_search():
    """Test Tavily web search"""
    print("\n" + "="*60)
    print("Testing Tavily Search API")
    print("="*60 + "\n")
    
    api_key = os.getenv("TAVILY_API_KEY")
    
    if not api_key:
        print("❌ TAVILY_API_KEY not found in environment")
        print("💡 Make sure you've created .env from .env.example")
        return False
    
    try:
        # Test search
        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": "latest AI news 2024",
                "max_results": 3,
                "include_answer": True
            },
            timeout=10
        )
        
        response.raise_for_status()
        data = response.json()
        
        print("✅ Tavily API is working!")
        
        # Show answer if available
        if data.get('answer'):
            print(f"\n💡 Answer: {data['answer']}\n")
        
        # Show results
        results = data.get('results', [])
        print(f"📰 Found {len(results)} results:\n")
        
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['title']}")
            print(f"   🔗 {result['url']}")
            print(f"   📝 {result.get('content', '')[:100]}...")
            print()
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_tavily_weather():
    """Test Tavily for weather queries (no dedicated weather API needed)"""
    print("\n" + "="*60)
    print("Testing Tavily for Weather Queries")
    print("="*60 + "\n")
    
    try:
        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": os.getenv("TAVILY_API_KEY"),
                "query": "weather in Mumbai today",
                "max_results": 2,
                "include_answer": True
            },
            timeout=10
        )
        
        response.raise_for_status()
        data = response.json()
        
        print("✅ Weather search working!")
        
        if data.get('answer'):
            print(f"\n🌤️  Weather: {data['answer']}\n")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    success1 = test_tavily_search()
    success2 = test_tavily_weather()
    
    print("\n" + "="*60)
    if success1 and success2:
        print("✅ All Tavily tests passed!")
    else:
        print("❌ Some tests failed")
    print("="*60 + "\n")
