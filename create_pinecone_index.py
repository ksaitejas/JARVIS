"""
Create Pinecone Index for JARVIS
Run this once to create the required index
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pinecone import Pinecone, ServerlessSpec
from config import get_pinecone_key, settings

def create_index():
    """Create Pinecone index if it doesn't exist"""
    print("\n" + "="*60)
    print("📊 Creating Pinecone Index")
    print("="*60 + "\n")
    
    # Initialize Pinecone
    pc = Pinecone(api_key=get_pinecone_key())
    
    index_name = settings.pinecone_index_name
    dimension = settings.embedding_dimension
    
    # Check if index exists
    existing_indexes = [idx.name for idx in pc.list_indexes()]
    
    if index_name in existing_indexes:
        print(f"✅ Index '{index_name}' already exists!")
        
        # Show index info
        index = pc.Index(index_name)
        stats = index.describe_index_stats()
        print(f"\n📊 Index Stats:")
        print(f"   Dimensions: {dimension}")
        print(f"   Total vectors: {stats.get('total_vector_count', 0)}")
        print(f"   Namespaces: {list(stats.get('namespaces', {}).keys())}")
    else:
        print(f"🔨 Creating index '{index_name}'...")
        print(f"   Dimensions: {dimension}")
        print(f"   Metric: cosine")
        print(f"   Cloud: AWS (us-east-1)")
        
        # Create index with serverless spec
        pc.create_index(
            name=index_name,
            dimension=dimension,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )
        
        print(f"\n✅ Index '{index_name}' created successfully!")
        print(f"\n💡 Index is ready to use with {dimension}-dimensional embeddings")
    
    print("\n" + "="*60)
    print("🎉 Pinecone setup complete!")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        create_index()
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        sys.exit(1)
