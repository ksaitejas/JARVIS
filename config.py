"""
Configuration Management for JARVIS
Centralizes all configuration and settings
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """
    
    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # API Keys
    groq_api_key: Optional[str] = os.getenv("GROQ_API_KEY")
    tavily_api_key: Optional[str] = os.getenv("TAVILY_API_KEY")
    pinecone_api_key: Optional[str] = os.getenv("PINECONE_API_KEY")
    pinecone_environment: str = os.getenv("PINECONE_ENVIRONMENT", "us-east-1-aws")
    
    # Embedding Model
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    
    # Model cache directory (models downloaded once, reused forever)
    model_cache_dir: str = os.path.join(os.path.dirname(__file__), ".model_cache")
    
    # Pinecone Index Names
    pinecone_index_name: str = "jarvis"
    
    # Namespaces for different data types
    namespace_skills: str = "skills"
    namespace_mcp_tools: str = "mcp_tools"
    namespace_rag_knowledge: str = "rag_knowledge"
    namespace_memory_facts: str = "memory_facts"
    
    # Search Settings
    similarity_threshold_skills: float = 0.75
    similarity_threshold_mcp: float = 0.75
    similarity_threshold_rag: float = 0.72
    similarity_threshold_memory: float = 0.70
    
    # LLM Settings
    default_llm_model: str = "llama-3.3-70b-versatile"
    small_llm_model: str = "llama-3.1-8b-instant"  # Fast model for classification
    max_tokens_default: int = 1024
    temperature_default: float = 0.7
    
    # Web Search Settings
    tavily_max_results: int = 5
    tavily_search_depth: str = "basic"  # or "advanced"
    
    # API Server Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = environment == "development"
    
    # Timeout Settings
    agent_timeout_seconds: int = 30
    skill_timeout_seconds: int = 15
    mcp_timeout_seconds: int = 10
    
    # Memory Settings
    max_session_history: int = 20
    fact_retention_days: int = 60
    
    # Paths
    skills_directory: str = "skills"
    mcp_directory: str = "mcp"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def validate_api_keys(self) -> dict:
        """
        Validate that required API keys are present
        
        Returns:
            Dictionary with validation status for each key
        """
        return {
            "groq": bool(self.groq_api_key),
            "tavily": bool(self.tavily_api_key),
            "pinecone": bool(self.pinecone_api_key)
        }
    
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment.lower() == "production"
    
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment.lower() == "development"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings"""
    return settings


# Convenience functions
def get_groq_key() -> str:
    """Get Groq API key"""
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY not configured")
    return settings.groq_api_key


def get_tavily_key() -> str:
    """Get Tavily API key"""
    if not settings.tavily_api_key:
        raise ValueError("TAVILY_API_KEY not configured")
    return settings.tavily_api_key


def get_pinecone_key() -> str:
    """Get Pinecone API key"""
    if not settings.pinecone_api_key:
        raise ValueError("PINECONE_API_KEY not configured")
    return settings.pinecone_api_key


# Print configuration on import (only in development)
if settings.is_development():
    print("\n" + "="*60)
    print("⚙️  JARVIS Configuration Loaded")
    print("="*60)
    print(f"Environment: {settings.environment}")
    print(f"Log Level: {settings.log_level}")
    print(f"Embedding Model: {settings.embedding_model}")
    print(f"Default LLM: {settings.default_llm_model}")
    print(f"Pinecone Index: {settings.pinecone_index_name}")
    
    validation = settings.validate_api_keys()
    print("\nAPI Keys:")
    for key, status in validation.items():
        icon = "✅" if status else "❌"
        print(f"  {icon} {key.upper()}")
    print("="*60 + "\n")
