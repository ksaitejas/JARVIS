"""
Download and cache all required models
Run this ONCE before starting the server
"""
import os
from sentence_transformers import SentenceTransformer

# Set cache directory
CACHE_DIR = os.path.join(os.path.dirname(__file__), ".model_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

# Set environment variables to use our cache
os.environ['SENTENCE_TRANSFORMERS_HOME'] = CACHE_DIR
os.environ['TRANSFORMERS_CACHE'] = CACHE_DIR
os.environ['HF_HOME'] = CACHE_DIR

print("\n" + "="*60)
print("📥 Downloading Models (One-time setup)")
print("="*60 + "\n")

print("Downloading embedding model: sentence-transformers/all-MiniLM-L6-v2")
print("Size: ~80 MB")
print("This will be cached and reused on every restart.\n")

# Download and cache the model
model = SentenceTransformer(
    'sentence-transformers/all-MiniLM-L6-v2',
    cache_folder=CACHE_DIR
)

print(f"\n✅ Model downloaded and cached at: {CACHE_DIR}")
print("\n" + "="*60)
print("🎉 Setup complete! Models will NOT download on restart.")
print("="*60 + "\n")

# Test the model
print("Testing model...")
test_embedding = model.encode("Hello world")
print(f"✅ Model works! Embedding dimension: {len(test_embedding)}")
print("\nYou can now start the server without re-downloading.\n")
