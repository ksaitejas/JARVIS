"""
Test Groq API integration
Run: python tests/test_groq.py
"""
import os
import sys
from dotenv import load_dotenv
from groq import Groq

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()


def test_groq_connection():
    """Test basic Groq API connection"""
    print("\n" + "="*60)
    print("Testing Groq API Connection")
    print("="*60 + "\n")
    
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key:
        print("❌ GROQ_API_KEY not found in environment")
        print("💡 Make sure you've created .env from .env.example")
        return False
    
    try:
        client = Groq(api_key=api_key)
        
        # Test simple completion
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "user", "content": "Say 'Hello, JARVIS is online!' in one sentence."}
            ],
            max_tokens=50
        )
        
        result = response.choices[0].message.content
        
        print("✅ Groq API is working!")
        print(f"📝 Response: {result}\n")
        print(f"📊 Model: {response.model}")
        print(f"⚡ Tokens used: {response.usage.total_tokens}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error connecting to Groq: {e}")
        return False


def test_groq_streaming():
    """Test Groq streaming response"""
    print("\n" + "="*60)
    print("Testing Groq Streaming")
    print("="*60 + "\n")
    
    try:
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        
        print("📡 Streaming response...")
        stream = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "user", "content": "Count from 1 to 5"}
            ],
            stream=True
        )
        
        print("Response: ", end="", flush=True)
        for chunk in stream:
            if chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)
        
        print("\n\n✅ Streaming works!")
        return True
        
    except Exception as e:
        print(f"❌ Streaming error: {e}")
        return False


if __name__ == "__main__":
    success1 = test_groq_connection()
    success2 = test_groq_streaming()
    
    print("\n" + "="*60)
    if success1 and success2:
        print("✅ All Groq tests passed!")
    else:
        print("❌ Some tests failed")
    print("="*60 + "\n")
