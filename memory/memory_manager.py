"""
Memory Manager - Unified Interface
Combines Redis (short-term) and Pinecone (long-term) memory
Provides simple interface for storing and retrieving conversational context
"""
import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List, Dict, Any, Optional
from memory.redis_manager import RedisManager
from memory.pinecone_manager import PineconeManager
from services.llm_service import get_llm_service
import json


class MemoryManager:
    """
    Unified memory manager combining short-term and long-term memory
    """
    
    def __init__(self):
        """Initialize memory manager with Redis and Pinecone"""
        print("\n" + "="*60)
        print("🧠 Initializing Memory Manager")
        print("="*60 + "\n")
        
        # Initialize short-term memory (Redis)
        self.redis = RedisManager()
        
        # Initialize long-term memory (Pinecone)
        self.pinecone = PineconeManager()
        
        # LLM for fact extraction
        self.llm = get_llm_service()
        
        print("="*60)
        print("✅ Memory Manager Ready")
        print("="*60 + "\n")
    
    def add_to_conversation(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str
    ):
        """
        Add user-assistant exchange to conversation history
        
        Args:
            session_id: Session identifier
            user_message: User's message
            assistant_message: Assistant's response
        """
        self.redis.add_message(session_id, "user", user_message)
        self.redis.add_message(session_id, "assistant", assistant_message)
    
    def get_conversation_history(
        self,
        session_id: str,
        limit: Optional[int] = 10
    ) -> List[Dict[str, str]]:
        """
        Get recent conversation history
        
        Args:
            session_id: Session identifier
            limit: Number of recent messages to retrieve
            
        Returns:
            List of messages in format [{"role": "user", "content": "..."}, ...]
        """
        return self.redis.get_conversation_history(session_id, limit)
    
    def search_memories(
        self,
        query: str,
        user_id: str,
        top_k: int = 3
    ) -> List[str]:
        """
        Search long-term memory for relevant facts
        
        Args:
            query: Search query
            user_id: User identifier
            top_k: Number of results
            
        Returns:
            List of relevant facts
        """
        results = self.pinecone.search_facts(query, user_id, top_k)
        return [fact["fact"] for fact in results]
    
    def extract_and_store_facts(
        self,
        query: str,
        response: str,
        user_id: str
    ):
        """
        Extract important facts from conversation and store to long-term memory
        
        Args:
            query: User's query
            response: Assistant's response
            user_id: User identifier
        """
        # Use LLM to extract facts
        extraction_prompt = f"""Analyze this conversation and extract any important facts to remember about the user.

User: {query}
Assistant: {response}

Facts to extract:
- User preferences (likes, dislikes)
- Personal information (name, location, profession)
- Current context (what they're working on)
- Important decisions or conclusions

Return JSON array of facts:
[
  {{"fact": "fact text", "category": "preference|personal_info|context|decision"}},
  ...
]

If no important facts, return empty array: []

Return ONLY the JSON array, no explanation."""

        try:
            llm_response = self.llm.chat(
                messages=[{"role": "user", "content": extraction_prompt}],
                model=self.llm.small_model,
                temperature=0.1,
                json_mode=True
            )
            
            facts = json.loads(llm_response)
            
            # Store each fact
            for fact_item in facts:
                fact_text = fact_item.get("fact", "")
                category = fact_item.get("category", "general")
                
                if fact_text:
                    self.pinecone.store_fact(
                        user_id=user_id,
                        fact=fact_text,
                        category=category
                    )
            
            if facts:
                print(f"   💾 Stored {len(facts)} facts to long-term memory")
                
        except Exception as e:
            # Silently fail - fact extraction is not critical
            pass
    
    def get_context_for_query(
        self,
        query: str,
        user_id: str,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Get all relevant context for a query
        Combines conversation history + relevant long-term facts
        
        Args:
            query: User's query
            user_id: User identifier
            session_id: Session identifier
            
        Returns:
            Dictionary with conversation_history and relevant_facts
        """
        # Get recent conversation
        conversation_history = self.get_conversation_history(session_id, limit=10)
        
        # Search long-term memory
        relevant_facts = self.search_memories(query, user_id, top_k=3)
        
        return {
            "conversation_history": conversation_history,
            "relevant_facts": relevant_facts
        }
    
    def clear_session(self, session_id: str):
        """Clear conversation history for session"""
        self.redis.clear_session(session_id)
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user profile from long-term memory"""
        facts = self.pinecone.get_user_facts(user_id, limit=20)
        
        # Organize by category
        profile = {
            "preferences": [],
            "personal_info": [],
            "context": [],
            "decisions": [],
            "other": []
        }
        
        for fact in facts:
            category = fact.get("category", "other")
            if category in profile:
                profile[category].append(fact["fact"])
            else:
                profile["other"].append(fact["fact"])
        
        return profile
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory system statistics"""
        return {
            "short_term_storage": "Redis",
            "long_term_storage": "Pinecone",
            "query_cache_enabled": True
        }
    
    def get_cached_query(self, query: str, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get cached response for query
        
        Args:
            query: User's query
            user_id: User identifier
            
        Returns:
            Cached response or None
        """
        return self.redis.get_cached_response(query, user_id)
    
    def cache_query(self, query: str, response: Dict[str, Any], user_id: str):
        """
        Cache query-response pair
        
        Args:
            query: User's query
            response: Full response dict
            user_id: User identifier
        """
        self.redis.cache_query_response(query, response, user_id)


# Test memory manager
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🧪 Testing Memory Manager")
    print("="*60 + "\n")
    
    manager = MemoryManager()
    
    user_id = "test_user"
    session_id = "test_session"
    
    # Test conversation history
    print("1️⃣ Testing conversation history...")
    manager.add_to_conversation(
        session_id,
        "My name is Alice and I love Python programming",
        "Nice to meet you, Alice! Python is a great language."
    )
    
    manager.add_to_conversation(
        session_id,
        "What's the best web framework for Python?",
        "FastAPI and Django are both excellent choices."
    )
    
    history = manager.get_conversation_history(session_id)
    print(f"   Conversation has {len(history)} messages")
    
    # Test fact extraction and storage
    print("\n2️⃣ Testing fact extraction...")
    manager.extract_and_store_facts(
        "My name is Alice and I love Python programming",
        "Nice to meet you, Alice! Python is a great language.",
        user_id
    )
    
    # Test memory search
    print("\n3️⃣ Testing memory search...")
    relevant = manager.search_memories("What does the user like?", user_id)
    print(f"   Found {len(relevant)} relevant memories:")
    for memory in relevant:
        print(f"   - {memory}")
    
    # Test user profile
    print("\n4️⃣ Testing user profile...")
    profile = manager.get_user_profile(user_id)
    print(f"   Profile categories: {list(profile.keys())}")
    
    # Test stats
    print("\n5️⃣ Memory system stats...")
    stats = manager.get_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print("\n" + "="*60)
    print("✅ Memory Manager test complete")
    print("="*60)
