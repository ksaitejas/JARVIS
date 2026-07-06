"""
Redis Manager - Short-term Memory
Stores conversation history within sessions (last 10-20 messages)
Fast in-memory storage with automatic expiration
"""
from typing import List, Dict, Any, Optional
import json
import time


class RedisManager:
    """
    Manages short-term conversation memory using Redis
    Stores recent messages per session with TTL
    """
    
    def __init__(self, host: str = "localhost", port: int = 6379, ttl: int = 3600):
        """
        Initialize Redis manager
        
        Args:
            host: Redis host
            port: Redis port
            ttl: Time-to-live for sessions (seconds, default 1 hour)
        """
        import redis
        self.client = redis.Redis(
            host=host,
            port=port,
            db=0,
            decode_responses=True
        )
        # Test connection - will raise exception if fails
        self.client.ping()
        print(f"✓ Redis connected ({host}:{port})")
        
        self.ttl = ttl
        self.max_history_length = 20  # Keep last 20 messages
        self.cache_ttl = 3600  # Cache queries for 1 hour
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Add message to conversation history
        
        Args:
            session_id: Session identifier
            role: "user" or "assistant"
            content: Message content
            metadata: Optional metadata
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "metadata": metadata or {}
        }
        
        key = f"conversation:{session_id}"
        
        # Get current history
        history_json = self.client.get(key)
        history = json.loads(history_json) if history_json else []
        
        # Add new message
        history.append(message)
        
        # Keep only last N messages
        if len(history) > self.max_history_length:
            history = history[-self.max_history_length:]
        
        # Store back
        self.client.setex(
            key,
            self.ttl,
            json.dumps(history)
        )
    
    def get_conversation_history(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, str]]:
        """
        Get conversation history for session
        
        Args:
            session_id: Session identifier
            limit: Optional limit on number of messages
            
        Returns:
            List of messages in format [{"role": "user", "content": "..."}, ...]
        """
        key = f"conversation:{session_id}"
        
        history_json = self.client.get(key)
        history = json.loads(history_json) if history_json else []
        
        # Apply limit
        if limit:
            history = history[-limit:]
        
        # Return in format expected by LLM
        return [{"role": msg["role"], "content": msg["content"]} for msg in history]
    
    def clear_session(self, session_id: str):
        """Clear conversation history for session"""
        key = f"conversation:{session_id}"
        self.client.delete(key)
    
    def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        """Get statistics about session"""
        key = f"conversation:{session_id}"
        
        history_json = self.client.get(key)
        history = json.loads(history_json) if history_json else []
        ttl = self.client.ttl(key)
        
        return {
            "message_count": len(history),
            "ttl_seconds": ttl,
            "exists": len(history) > 0
        }
    
    def cache_query_response(
        self,
        query: str,
        response: Dict[str, Any],
        user_id: str = "default"
    ):
        """
        Cache query-response pair for fast lookup
        
        Args:
            query: User's query (case-insensitive, trimmed)
            response: Full response dict from orchestrator
            user_id: User identifier (for user-specific caching)
        """
        import hashlib
        
        # Create cache key from normalized query
        normalized_query = query.strip().lower()
        query_hash = hashlib.md5(f"{user_id}:{normalized_query}".encode()).hexdigest()
        cache_key = f"query_cache:{query_hash}"
        
        # Store with TTL
        self.client.setex(
            cache_key,
            self.cache_ttl,
            json.dumps(response)
        )
    
    def get_cached_response(
        self,
        query: str,
        user_id: str = "default"
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached response for query if exists
        
        Args:
            query: User's query (case-insensitive, trimmed)
            user_id: User identifier
            
        Returns:
            Cached response dict or None if not found
        """
        import hashlib
        
        # Create same cache key
        normalized_query = query.strip().lower()
        query_hash = hashlib.md5(f"{user_id}:{normalized_query}".encode()).hexdigest()
        cache_key = f"query_cache:{query_hash}"
        
        # Try to get from cache
        cached_json = self.client.get(cache_key)
        
        if cached_json:
            return json.loads(cached_json)
        
        return None
    
    def clear_query_cache(self, user_id: Optional[str] = None):
        """
        Clear query cache
        
        Args:
            user_id: Optional user_id to clear only their cache
        """
        if user_id:
            # Clear only specific user's cache (requires scanning)
            pattern = f"query_cache:*{user_id}*"
            for key in self.client.scan_iter(match=pattern):
                self.client.delete(key)
        else:
            # Clear all query cache
            for key in self.client.scan_iter(match="query_cache:*"):
                self.client.delete(key)


# Test Redis manager
if __name__ == "__main__":
    print("\n" + "="*60)
    print("💾 Testing Redis Manager")
    print("="*60 + "\n")
    
    manager = RedisManager()
    
    session_id = "test_session_123"
    
    # Test adding messages
    print("1️⃣ Adding messages...")
    manager.add_message(session_id, "user", "Hello, JARVIS!")
    manager.add_message(session_id, "assistant", "Hello! How can I help you?")
    manager.add_message(session_id, "user", "What's the weather?")
    manager.add_message(session_id, "assistant", "Let me check that for you.")
    
    # Get history
    print("\n2️⃣ Retrieving conversation...")
    history = manager.get_conversation_history(session_id)
    for msg in history:
        print(f"   {msg['role']}: {msg['content']}")
    
    # Get stats
    print("\n3️⃣ Session statistics...")
    stats = manager.get_session_stats(session_id)
    print(f"   Messages: {stats['message_count']}")
    print(f"   TTL: {stats['ttl_seconds']}s")
    print(f"   Exists: {stats['exists']}")
    
    # Test limit
    print("\n4️⃣ Getting last 2 messages...")
    recent = manager.get_conversation_history(session_id, limit=2)
    for msg in recent:
        print(f"   {msg['role']}: {msg['content']}")
    
    # Cleanup
    print("\n5️⃣ Clearing session...")
    manager.clear_session(session_id)
    stats = manager.get_session_stats(session_id)
    print(f"   Exists after clear: {stats['exists']}")
    
    print("\n" + "="*60)
    print("✅ Redis Manager test complete")
    print("="*60)
