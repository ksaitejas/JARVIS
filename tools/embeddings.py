"""
Embedding Service using HuggingFace e5-large-v2 model
Handles text-to-vector conversion and Pinecone operations
"""
import os
import time
from typing import List, Dict, Optional
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv

load_dotenv()


class EmbeddingService:
    """
    Service for generating embeddings and managing Pinecone vector database
    Model: e5-large-v2 (1024 dimensions) - High precision embeddings
    """
    
    def __init__(self):
        """Initialize embedding model and Pinecone client"""
        print("🔄 Loading embedding model (e5-large-v2 - 1024 dims)...")
        print("⏳ First load may take 1-2 minutes (downloading ~1.2GB model)...")
        
        # Load HuggingFace model - e5-large-v2 for best quality
        self.model = SentenceTransformer('intfloat/e5-large-v2')
        self.embedding_dimension = 1024  # e5-large-v2 produces 1024-dim vectors
        
        print("✅ Embedding model loaded!")
        
        # Initialize Pinecone
        api_key = os.getenv("PINECONE_API_KEY")
        if not api_key:
            raise ValueError("PINECONE_API_KEY not found in environment variables")
        
        self.pc = Pinecone(api_key=api_key)
        print("✅ Pinecone client initialized")
    
    def embed(self, text: str) -> List[float]:
        """
        Convert text to vector embedding
        Note: e5 models work best with instruction prefix for queries
        
        Args:
            text: Input text to embed
            
        Returns:
            List of 1024 float values representing the embedding
        """
        # e5 models benefit from instruction prefix
        # For query: prefix with "query: "
        # For documents: prefix with "passage: " (we handle this in add_to_index)
        return self.model.encode(text, normalize_embeddings=True).tolist()
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Convert multiple texts to embeddings (more efficient than one-by-one)
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embeddings (1024 dimensions each)
        """
        return self.model.encode(texts, normalize_embeddings=True).tolist()
    
    def create_index(self, index_name: str) -> any:
        """
        Create a Pinecone index if it doesn't exist
        
        Args:
            index_name: Name of the index
            
        Returns:
            Pinecone Index object
        """
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]
        
        if index_name not in existing_indexes:
            print(f"🔄 Creating index '{index_name}'...")
            
            self.pc.create_index(
                name=index_name,
                dimension=self.embedding_dimension,
                metric="cosine",  # cosine similarity for semantic search
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"  # Free tier region
                )
            )
            
            # Wait for index to be ready
            while not self.pc.describe_index(index_name).status['ready']:
                time.sleep(1)
            
            print(f"✅ Index '{index_name}' created and ready!")
        else:
            print(f"✅ Index '{index_name}' already exists")
        
        return self.pc.Index(index_name)
    
    def add_to_index(
        self,
        index_name: str,
        texts: List[str],
        ids: List[str],
        namespace: str = "",
        metadata: Optional[List[Dict]] = None
    ):
        """
        Add texts to Pinecone index with embeddings
        
        Args:
            index_name: Name of the index
            texts: List of texts to add
            ids: Unique IDs for each text
            namespace: Namespace to organize vectors (e.g., 'skills', 'mcp_tools')
            metadata: Optional metadata for each text
        """
        if len(texts) != len(ids):
            raise ValueError("texts and ids must have the same length")
        
        index = self.create_index(index_name)
        
        # Add "passage: " prefix for e5 models (improves retrieval)
        prefixed_texts = [f"passage: {text}" for text in texts]
        
        # Generate embeddings in batch (more efficient)
        embeddings = self.embed_batch(prefixed_texts)
        
        # Prepare vectors for upsert
        vectors = []
        for i, (id_, embedding, text) in enumerate(zip(ids, embeddings, texts)):
            vector_data = {
                "id": id_,
                "values": embedding,
                "metadata": {
                    "text": text,
                    **(metadata[i] if metadata and i < len(metadata) else {})
                }
            }
            vectors.append(vector_data)
        
        # Upsert to Pinecone
        index.upsert(vectors=vectors, namespace=namespace)
        
        ns_label = f" (namespace: {namespace})" if namespace else ""
        print(f"✅ Added {len(texts)} vectors to '{index_name}'{ns_label}")
    
    def search(
        self,
        index_name: str,
        query: str,
        namespace: str = "",
        top_k: int = 3,
        filter_dict: Optional[Dict] = None
    ) -> Dict:
        """
        Search for similar vectors in Pinecone
        
        Args:
            index_name: Name of the index to search
            query: Search query text
            namespace: Namespace to search in
            top_k: Number of results to return
            filter_dict: Optional metadata filter
            
        Returns:
            Dictionary with 'matches' containing results
        """
        index = self.create_index(index_name)
        
        # Add "query: " prefix for e5 models (improves retrieval)
        query_with_prefix = f"query: {query}"
        
        # Embed the query
        query_embedding = self.embed(query_with_prefix)
        
        # Search Pinecone
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            namespace=namespace,
            include_metadata=True,
            filter=filter_dict
        )
        
        return results
    
    def delete_namespace(self, index_name: str, namespace: str):
        """Delete all vectors in a namespace"""
        index = self.create_index(index_name)
        index.delete(delete_all=True, namespace=namespace)
        print(f"✅ Deleted namespace '{namespace}' from '{index_name}'")
    
    def get_index_stats(self, index_name: str) -> Dict:
        """Get statistics about an index"""
        index = self.create_index(index_name)
        return index.describe_index_stats()


# Test the service
if __name__ == "__main__":
    print("\n" + "="*60)
    print("Testing EmbeddingService with e5-large-v2 (1024 dims)")
    print("="*60 + "\n")
    
    try:
        # Initialize service
        service = EmbeddingService()
        
        # Test data
        test_texts = [
            "Python is a programming language used for web development and data science",
            "JavaScript is primarily used for front-end web development",
            "Machine learning uses neural networks to learn patterns from data",
            "React is a JavaScript library for building user interfaces",
            "FastAPI is a modern Python web framework for building APIs"
        ]
        
        test_ids = [f"test_{i}" for i in range(len(test_texts))]
        
        test_metadata = [
            {"category": "programming", "language": "python"},
            {"category": "programming", "language": "javascript"},
            {"category": "ai", "domain": "machine_learning"},
            {"category": "framework", "language": "javascript"},
            {"category": "framework", "language": "python"}
        ]
        
        # Add to index
        print("\n📝 Adding test documents...")
        service.add_to_index(
            index_name="jarvis-test",
            namespace="test_docs",
            texts=test_texts,
            ids=test_ids,
            metadata=test_metadata
        )
        
        # Search test
        print("\n🔍 Testing search...")
        queries = [
            "programming languages for web",
            "artificial intelligence and neural networks",
            "python web frameworks"
        ]
        
        for query in queries:
            print(f"\nQuery: '{query}'")
            results = service.search(
                index_name="jarvis-test",
                query=query,
                namespace="test_docs",
                top_k=2
            )
            
            for i, match in enumerate(results['matches'], 1):
                text = match['metadata']['text']
                score = match['score']
                category = match['metadata'].get('category', 'N/A')
                print(f"  {i}. [{category}] {text[:60]}... (score: {score:.3f})")
        
        # Stats
        print("\n📊 Index Statistics:")
        stats = service.get_index_stats("jarvis-test")
        print(f"  Total vectors: {stats.get('total_vector_count', 0)}")
        print(f"  Namespaces: {list(stats.get('namespaces', {}).keys())}")
        
        print("\n✅ All tests passed!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise
