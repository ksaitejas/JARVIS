"""
Pinecone Manager - Long-term Memory
Stores important facts and user preferences across all conversations
Uses semantic search with embeddings
"""
import sys
import os
import warnings

# Suppress HuggingFace warnings at module level
warnings.filterwarnings('ignore', message='.*HF.*')
warnings.filterwarnings('ignore', message='.*huggingface.*', category=UserWarning)
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List, Dict, Any, Optional
import time
import hashlib

# Module-level cache for the embedding model (singleton across all instances)
_EMBEDDER_CACHE = None


def get_embedder():
    """
    Get or create the embedding model (singleton pattern)
    This ensures the model is loaded ONLY ONCE across the entire application
    """
    global _EMBEDDER_CACHE
    
    if _EMBEDDER_CACHE is None:
        from sentence_transformers import SentenceTransformer
        from config import settings
        
        print("🔄 Loading embedding model (first time only)...")
        _EMBEDDER_CACHE = SentenceTransformer(
            settings.embedding_model,
            cache_folder=settings.model_cache_dir
        )
        print(f"✓ Embedding model loaded and cached ({settings.embedding_model})")
    
    return _EMBEDDER_CACHE


class PineconeManager:
    """
    Manages long-term semantic memory using Pinecone
    Stores facts, preferences, and important information
    """
    
    def __init__(self):
        """Initialize Pinecone manager"""
        import os
        from pinecone import Pinecone
        from config import get_pinecone_key, settings
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=get_pinecone_key())
        
        # Get or create index
        index_name = settings.pinecone_index_name
        
        # Check if index exists
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]
        
        if index_name not in existing_indexes:
            raise RuntimeError(
                f"Pinecone index '{index_name}' not found. "
                f"Please create it at https://app.pinecone.io/ with dimensions={settings.embedding_dimension}"
            )
        
        self.index = self.pc.Index(index_name)
        print(f"✓ Pinecone connected (index: {index_name})")
        
        # Use module-level singleton for embedder
        self.embedding_dimension = settings.embedding_dimension
        
        # Memory namespace
        self.namespace = settings.namespace_memory_facts
    
    def store_fact(
        self,
        user_id: str,
        fact: str,
        category: str = "general",
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Store a fact to long-term memory
        
        Args:
            user_id: User identifier
            fact: The fact to store
            category: Category (e.g., "preference", "personal_info", "learned")
            metadata: Optional additional metadata
        """
        # Generate unique ID
        fact_id = self._generate_id(user_id, fact)
        
        # Create embedding using module-level singleton
        embedding = get_embedder().encode(fact).tolist()
        
        # Prepare metadata
        full_metadata = {
            "user_id": user_id,
            "fact": fact,
            "category": category,
            "timestamp": time.time(),
            **(metadata or {})
        }
        
        # Store in Pinecone
        self.index.upsert(
            vectors=[(fact_id, embedding, full_metadata)],
            namespace=self.namespace
        )
    
    def search_facts(
        self,
        query: str,
        user_id: str,
        top_k: int = 5,
        min_score: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant facts using semantic similarity
        
        Args:
            query: Search query
            user_id: User identifier
            top_k: Number of results to return
            min_score: Minimum similarity score (0-1)
            
        Returns:
            List of relevant facts with scores
        """
        # Create query embedding using module-level singleton
        query_embedding = get_embedder().encode(query).tolist()
        
        # Search Pinecone
        results = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            filter={"user_id": user_id},
            namespace=self.namespace,
            include_metadata=True
        )
        
        # Filter by minimum score and format
        facts = []
        for match in results.matches:
            if match.score >= min_score:
                facts.append({
                    "fact": match.metadata.get("fact", ""),
                    "category": match.metadata.get("category", "general"),
                    "score": match.score,
                    "timestamp": match.metadata.get("timestamp", 0)
                })
        
        return facts
    
    def get_user_facts(
        self,
        user_id: str,
        category: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get all facts for a user (optionally filtered by category)
        
        Args:
            user_id: User identifier
            category: Optional category filter
            limit: Maximum number of facts
            
        Returns:
            List of facts
        """
        # Query with filter
        filter_dict = {"user_id": user_id}
        if category:
            filter_dict["category"] = category
        
        # Use a generic query (all zeros will return based on filter)
        zero_vector = [0.0] * self.embedding_dimension
        
        results = self.index.query(
            vector=zero_vector,
            top_k=limit,
            filter=filter_dict,
            namespace=self.namespace,
            include_metadata=True
        )
        
        facts = []
        for match in results.matches:
            facts.append({
                "fact": match.metadata.get("fact", ""),
                "category": match.metadata.get("category", "general"),
                "timestamp": match.metadata.get("timestamp", 0)
            })
        
        return facts
    
    def delete_user_facts(self, user_id: str):
        """Delete all facts for a user"""
        # Note: Pinecone doesn't support delete by filter directly
        # Would need to fetch IDs first, then delete
        print(f"⚠️  Bulk delete not implemented for Pinecone - fetch IDs and delete individually")
    
    def _generate_id(self, user_id: str, fact: str) -> str:
        """Generate unique ID for fact"""
        content = f"{user_id}:{fact}:{time.time()}"
        return hashlib.md5(content.encode()).hexdigest()


# Test Pinecone manager
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🧠 Testing Pinecone Manager")
    print("="*60 + "\n")
    
    manager = PineconeManager()
    
    user_id = "test_user_123"
    
    # Test storing facts
    print("1️⃣ Storing facts...")
    manager.store_fact(user_id, "User prefers Python over JavaScript", category="preference")
    manager.store_fact(user_id, "User is working on a web development project", category="context")
    manager.store_fact(user_id, "User's name is John", category="personal_info")
    print("   ✓ Facts stored")
    
    # Test searching
    print("\n2️⃣ Searching for relevant facts...")
    query = "What programming language does the user like?"
    results = manager.search_facts(query, user_id, top_k=3)
    
    if results:
        for i, fact in enumerate(results, 1):
            print(f"   {i}. [{fact['category']}] {fact['fact']} (score: {fact['score']:.3f})")
    else:
        print("   No results found")
    
    # Test getting all facts
    print("\n3️⃣ Getting all user facts...")
    all_facts = manager.get_user_facts(user_id)
    print(f"   Total facts: {len(all_facts)}")
    for fact in all_facts:
        print(f"   - [{fact['category']}] {fact['fact']}")
    
    print("\n" + "="*60)
    print("✅ Pinecone Manager test complete")
    print("="*60)
