"""
JARVIS FastAPI Server
Main entry point for the API
"""
import os
import sys
import warnings

# CRITICAL: Set model cache environment variables BEFORE any imports
# This prevents sentence_transformers from re-downloading models on restart
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODEL_CACHE_DIR = os.path.join(_PROJECT_ROOT, ".model_cache")
os.environ['SENTENCE_TRANSFORMERS_HOME'] = _MODEL_CACHE_DIR
os.environ['TRANSFORMERS_CACHE'] = _MODEL_CACHE_DIR
os.environ['HF_HOME'] = _MODEL_CACHE_DIR
# Suppress HuggingFace token warning (we're using cached models, don't need authentication)
os.environ['HF_HUB_DISABLE_SYMLINKS_WARNING'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

# Suppress specific warnings
warnings.filterwarnings('ignore', message='.*HF Hub.*')
warnings.filterwarnings('ignore', message='.*allowed_objects.*')
warnings.filterwarnings('ignore', category=DeprecationWarning)
warnings.filterwarnings('ignore', category=PendingDeprecationWarning)

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
import uvicorn
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(_PROJECT_ROOT)

load_dotenv()

# Import logger
from utils.logger import api_logger


# Background task for memory saving
def save_to_memory_background(query: str, answer: str, user_id: str, session_id: str):
    """Save conversation to memory in background (non-blocking)"""
    try:
        api_logger.info(f"💾 [BG TASK] Starting memory save | session={session_id}")
        
        memory_manager = app.state.orchestrator.memory_manager
        if memory_manager:
            # Save conversation history
            api_logger.info(f"💾 [BG TASK] Saving to Redis | session={session_id}")
            memory_manager.add_to_conversation(session_id, query, answer)
            
            # Extract and store facts
            api_logger.info(f"🧠 [BG TASK] Extracting facts | user={user_id}")
            memory_manager.extract_and_store_facts(query, answer, user_id)
            
            api_logger.info(f"✅ [BG TASK] Memory save COMPLETE | session={session_id}")
        else:
            api_logger.error("❌ [BG TASK] Memory manager NOT AVAILABLE!")
    except Exception as e:
        api_logger.error(f"❌ [BG TASK] Memory save FAILED | error={str(e)}", error=e)
        import traceback
        api_logger.error(f"❌ [BG TASK] Traceback: {traceback.format_exc()}")


# Background task for intelligent caching
def cache_response_background(query: str, result: Dict[str, Any], user_id: str):
    """Decide and cache response in background (non-blocking)"""
    try:
        api_logger.info(f"🤔 [BG TASK] Starting cache decision | user={user_id}")
        
        orchestrator = app.state.orchestrator
        should_cache = orchestrator.should_cache_response(query, result)
        
        if should_cache:
            orchestrator.memory_manager.cache_query(query, result, user_id)
            api_logger.info(f"✅ [BG TASK] Response CACHED")
        else:
            api_logger.info(f"⊗ [BG TASK] NOT cached - LLM decision")
            
    except Exception as e:
        api_logger.error(f"❌ [BG TASK] Cache decision FAILED | error={str(e)}", error=e)
        import traceback
        api_logger.error(f"❌ [BG TASK] Traceback: {traceback.format_exc()}")


# Initialize FastAPI app
app = FastAPI(
    title="JARVIS API",
    description="Personal AI Assistant with capability-based agents",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class QueryRequest(BaseModel):
    """Request model for chat queries"""
    query: str = Field(..., description="User's question or command")
    user_id: str = Field(default="default", description="User identifier")
    session_id: str = Field(default="default", description="Session identifier")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Optional context (e.g., file_path, data)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What's the weather in Mumbai?",
                "user_id": "user_123",
                "session_id": "session_456",
                "context": {"file_path": "d:/data/report.pdf"}
            }
        }


class QueryResponse(BaseModel):
    """Response model for chat queries"""
    query: str = Field(..., description="Original query")
    answer: str = Field(..., description="JARVIS response")
    sources: list = Field(default=[], description="Sources used")
    agent_used: str = Field(default="none", description="Which agent handled the query")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What's the weather in Mumbai?",
                "answer": "The weather in Mumbai is currently 28°C with partly cloudy skies.",
                "sources": ["weather.com"],
                "agent_used": "WebActorAgent"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    environment: str
    api_keys_configured: dict


# Routes
@app.get("/", tags=["General"])
async def root():
    """Root endpoint"""
    return {
        "message": "🤖 JARVIS API is running",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health():
    """
    Health check endpoint
    Returns status and configuration info
    """
    return HealthResponse(
        status="healthy",
        environment=os.getenv("ENVIRONMENT", "development"),
        api_keys_configured={
            "groq": bool(os.getenv("GROQ_API_KEY")),
            "tavily": bool(os.getenv("TAVILY_API_KEY")),
            "pinecone": bool(os.getenv("PINECONE_API_KEY"))
        }
    )


@app.post("/chat", response_model=QueryResponse, tags=["Chat"])
async def chat(request: QueryRequest, background_tasks: BackgroundTasks):
    """
    Main chat endpoint - New Hybrid Orchestrator
    
    Routes queries intelligently to:
    - Static agents for simple queries (fast)
    - Dynamic swarms for complex queries (flexible)
    
    Features:
    - Conversation memory (Redis + Pinecone)
    - Multi-language code execution (Docker)
    - Responds first, saves to memory in background
    """
    api_logger.info(f"📥 Incoming query", user=request.user_id, session=request.session_id)
    api_logger.debug(f"Query: {request.query}")
    
    try:
        # Use orchestrator WITHOUT caching (caching done in background)
        api_logger.info("🎯 Routing to orchestrator...")
        result = app.state.orchestrator.run(
            query=request.query,
            user_id=request.user_id,
            session_id=request.session_id,
            context=request.context,  # Pass optional context
            use_cache=True  # Check cache, but don't save yet
        )
        
        api_logger.info(
            f"✅ Response ready",
            agent=result.get("metadata", {}).get("agent_name", "unknown"),
            time=f"{result.get('metadata', {}).get('orchestrator', {}).get('execution_time', 0)}s"
        )
        
        # Schedule memory save in background (non-blocking)
        background_tasks.add_task(
            save_to_memory_background,
            request.query,
            result.get("answer", ""),
            request.user_id,
            request.session_id
        )
        
        # Schedule cache decision in background (parallel, non-blocking)
        background_tasks.add_task(
            cache_response_background,
            request.query,
            result,
            request.user_id
        )
        
        # Return response immediately
        return QueryResponse(
            query=request.query,
            answer=result["answer"],
            sources=result.get("sources", []),
            agent_used=result.get("metadata", {}).get("agent_name", "unknown") + 
                      (" [CACHED]" if result.get("metadata", {}).get("from_cache") else "")
        )
    except Exception as e:
        api_logger.error(f"Chat processing failed", error=e)
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@app.get("/skills", tags=["Tools"])
async def list_skills():
    """List all available skills"""
    # TODO: Implement skill listing
    return {
        "message": "Skills endpoint - coming soon",
        "skills": []
    }


@app.get("/mcp/tools", tags=["Tools"])
async def list_mcp_tools():
    """List all available MCP tools"""
    # TODO: Implement MCP tool listing
    return {
        "message": "MCP tools endpoint - coming soon",
        "tools": []
    }


@app.get("/orchestrator/status", tags=["System"])
async def orchestrator_status():
    """Get orchestrator status and configuration"""
    try:
        status = app.state.orchestrator.get_status()
        return {
            "status": "operational",
            **status
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/memory/stats", tags=["Memory"])
async def memory_stats():
    """Get memory system statistics including cache stats"""
    try:
        memory_manager = app.state.orchestrator.memory_manager
        if memory_manager:
            stats = memory_manager.get_stats()
            
            # Add cache stats
            cache_keys_count = len(list(memory_manager.redis.client.scan_iter(match="query_cache:*")))
            stats["query_cache"] = {
                "enabled": True,
                "cached_queries": cache_keys_count,
                "ttl_seconds": memory_manager.redis.cache_ttl
            }
            
            return {
                "enabled": True,
                **stats
            }
        else:
            return {
                "enabled": False,
                "message": "Memory system not initialized"
            }
    except Exception as e:
        api_logger.error("Memory stats retrieval failed", error=e)
        return {
            "enabled": False,
            "error": str(e)
        }


@app.delete("/memory/session/{session_id}", tags=["Memory"])
async def clear_session(session_id: str):
    """Clear conversation history for a session"""
    try:
        memory_manager = app.state.orchestrator.memory_manager
        if memory_manager:
            memory_manager.clear_session(session_id)
            api_logger.info(f"Session cleared", session=session_id)
            return {
                "success": True,
                "message": f"Session {session_id} cleared"
            }
        else:
            raise HTTPException(status_code=503, detail="Memory system not available")
    except Exception as e:
        api_logger.error("Session clear failed", error=e)
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/memory/cache", tags=["Memory"])
async def clear_cache(user_id: str = None):
    """Clear query cache (optionally for specific user)"""
    try:
        memory_manager = app.state.orchestrator.memory_manager
        if memory_manager:
            memory_manager.redis.clear_query_cache(user_id)
            api_logger.info(f"Query cache cleared", user=user_id or "all")
            return {
                "success": True,
                "message": f"Cache cleared for {user_id or 'all users'}"
            }
        else:
            raise HTTPException(status_code=503, detail="Memory system not available")
    except Exception as e:
        api_logger.error("Cache clear failed", error=e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/memory/profile/{user_id}", tags=["Memory"])
async def get_user_profile(user_id: str):
    """Get user profile from long-term memory"""
    try:
        memory_manager = app.state.orchestrator.memory_manager
        if memory_manager:
            profile = memory_manager.get_user_profile(user_id)
            return {
                "user_id": user_id,
                "profile": profile
            }
        else:
            raise HTTPException(status_code=503, detail="Memory system not available")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Custom 404 handler"""
    return JSONResponse(
        status_code=404,
        content={"message": "Endpoint not found", "path": str(request.url)}
    )


@app.exception_handler(500)
async def server_error_handler(request, exc):
    """Custom 500 handler"""
    return JSONResponse(
        status_code=500,
        content={"message": "Internal server error", "detail": str(exc)}
    )


# Startup/Shutdown events
@app.on_event("startup")
async def startup_event():
    """Run on server startup - FAIL FAST if any dependency missing"""
    api_logger.info("="*60)
    api_logger.info("🚀 JARVIS API Starting...")
    api_logger.info("="*60)
    api_logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    
    # Validate all required environment variables
    required_vars = ["GROQ_API_KEY", "TAVILY_API_KEY", "PINECONE_API_KEY"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        error_msg = f"Missing required environment variables: {', '.join(missing_vars)}"
        api_logger.critical(error_msg)
        raise RuntimeError(error_msg)
    
    api_logger.info("✅ All API keys configured")
    
    try:
        # Initialize tools
        api_logger.info("🔧 Initializing tools...")
        from services.initialize_tools import initialize_all_tools
        initialize_all_tools()
        
        # Initialize orchestrator
        api_logger.info("🎯 Initializing orchestrator...")
        from orchestrator import MainOrchestrator
        from orchestrator.swarm_builder_wrapper import SwarmBuilderWrapper
        from memory import MemoryManager
        
        # Create orchestrator
        orchestrator = MainOrchestrator()
        
        # Connect Swarms (Phase 4)
        api_logger.info("🌀 Connecting Swarms...")
        swarm_builder = SwarmBuilderWrapper()
        orchestrator.set_swarm_builder(swarm_builder)
        
        # Connect Memory (Phase 5)
        api_logger.info("🧠 Connecting Memory...")
        memory_manager = MemoryManager()
        orchestrator.set_memory_manager(memory_manager)
        
        # Store in app state
        app.state.orchestrator = orchestrator
        
        api_logger.info("="*60)
        api_logger.info("✅ JARVIS API Ready")
        api_logger.info("="*60)
        api_logger.info("📊 System Status:")
        status = orchestrator.get_status()
        for key, value in status.items():
            api_logger.info(f"   {key}: {value}")
        api_logger.info("="*60)
        
    except Exception as e:
        error_msg = f"Startup failed: {e}"
        api_logger.critical(error_msg)
        raise RuntimeError(error_msg)


@app.on_event("shutdown")
async def shutdown_event():
    """Run on server shutdown"""
    api_logger.warning("🛑 JARVIS API Shutting down...")


if __name__ == "__main__":
    print("\n🤖 Starting JARVIS API Server...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("📊 Health Check: http://localhost:8000/health\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
