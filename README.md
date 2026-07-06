# JARVIS - AI Operating System

A hybrid multi-agent AI system with orchestrated static agents, dynamic swarms, and intelligent memory management.

## Features

- **Multi-Agent Orchestration** - Routes queries to specialized agents (web search, code execution, file operations, direct chat)
- **Dynamic Swarms** - Automatically creates agent teams for complex tasks
- **Hybrid Memory System**
  - Short-term: Redis (conversation history)
  - Long-term: Pinecone (semantic facts)
- **Intelligent Query Caching** - LLM-based decision on what to cache
- **Multi-Language Code Execution** - Docker-isolated execution for 10+ languages
- **Background Processing** - Non-blocking memory saves and caching

## Architecture

```
Query → Classifier → Orchestrator → [Static Agent | Dynamic Swarm] → Response
                          ↓
                    Memory Manager
                    ├── Redis (conversations)
                    └── Pinecone (facts)
```

## Setup

### Prerequisites

- Python 3.11+
- Docker Desktop (for code execution)
- Redis server
- Pinecone account

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/ksaitejas/AI_OS.git
cd AI_OS
```

2. **Create virtual environment**
```bash
python -m venv venv
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**

Copy `.env.example` to `.env` and fill in your API keys:

```env
# LLM Provider
GROQ_API_KEY=your_groq_api_key

# Web Search
TAVILY_API_KEY=your_tavily_api_key

# Vector Database
PINECONE_API_KEY=your_pinecone_api_key
```

5. **Create Pinecone index**
```bash
python create_pinecone_index.py
```

6. **Download embedding model (optional - auto-downloads on first use)**
```bash
python download_models.py
```

## Usage

### Start the Server

```bash
.\venv\Scripts\uvicorn.exe api.main:app --host 0.0.0.0 --port 8000 --reload
```

Or use the startup script:
```bash
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Example Requests

**Simple Chat**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is machine learning?",
    "session_id": "test_1"
  }'
```

**Web Search**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the latest iPhone features?",
    "session_id": "test_2"
  }'
```

**Code Execution**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Calculate factorial of 10 in Python",
    "session_id": "test_3"
  }'
```

**Complex Task (Dynamic Swarm)**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Compare iPhone 16 Pro vs Samsung S24 Ultra: camera, battery, price. Which is better for photography?",
    "session_id": "swarm_1"
  }'
```

## Project Structure

```
d:\Jarvis\
├── api/                    # FastAPI server
│   └── main.py            # Main API entry point
├── agents/                # Static specialist agents
│   ├── direct_chat_agent.py
│   ├── web_search_agent.py
│   ├── code_executor_agent.py
│   └── file_operations_agent.py
├── orchestrator/          # Task routing and orchestration
│   ├── main_orchestrator.py
│   ├── query_classifier.py
│   └── swarm_builder_wrapper.py
├── memory/                # Memory management
│   ├── redis_manager.py
│   ├── pinecone_manager.py
│   └── memory_manager.py
├── services/              # Shared services
│   ├── llm_service.py
│   └── tool_registry.py
├── tools/                 # Tool implementations
│   ├── web_search.py
│   ├── docker_code_executor.py
│   └── embeddings.py
├── utils/                 # Utilities
│   └── logger.py
├── config.py              # Configuration management
└── requirements.txt       # Python dependencies
```

## Configuration

### Environment Variables

- `GROQ_API_KEY` - Groq API key for LLM
- `TAVILY_API_KEY` - Tavily API key for web search
- `PINECONE_API_KEY` - Pinecone API key for vector storage
- `ENVIRONMENT` - `development` or `production`
- `LOG_LEVEL` - Logging level (default: INFO)

### Redis Configuration

Default: `localhost:6379`

To use a different Redis instance, modify `memory/redis_manager.py`

### Pinecone Configuration

Default index: `jarvis`
Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)

## Memory Management

### Conversation History (Redis)

- Stores last 20 messages per session
- TTL: 1 hour
- Format: `[{"role": "user", "content": "..."}, ...]`

### Long-term Facts (Pinecone)

- Semantic search with embeddings
- Auto-extracts important facts from conversations
- Categories: preference, personal_info, context, decision

### Query Caching

- LLM decides what to cache
- Never caches: web_search results, errors
- TTL: 1 hour

## Clearing Data

**Clear Redis cache**
```bash
python clear_redis.py --all
```

**Clear specific cache type**
```bash
python clear_redis.py --cache          # Query cache only
python clear_redis.py --conversations  # Conversation history only
```

**Clear via API**
```bash
curl -X DELETE http://localhost:8000/memory/cache
```

## Testing

```bash
# Test Groq API
python tests/test_groq.py

# Test Tavily search
python tests/test_tavily.py
```

## Docker Code Execution

Supports: Python, JavaScript/TypeScript, Java, Go, Rust, C++, C, Ruby, PHP, Shell

**Prerequisites**: Docker Desktop must be running

**Security**: Code executes in isolated containers with 30-second timeout

## Troubleshooting

### Embedding model loads every time

**Cause**: Model cache not persisted

**Fix**: The model is cached in `.model_cache/`. Ensure this folder persists across restarts.

### Docker timeout errors

**Cause**: Docker Desktop not running or slow

**Fix**: Restart Docker Desktop or increase timeout in `tools/docker_code_executor.py`

### Redis connection failed

**Cause**: Redis server not running

**Fix**: 
```bash
# Windows (WSL)
sudo service redis-server start

# Linux
sudo systemctl start redis

# Mac
brew services start redis
```

### Pinecone index not found

**Cause**: Index not created or wrong name

**Fix**: Run `python create_pinecone_index.py` and check index name in `.env`

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- **Groq** - Fast LLM inference
- **Tavily** - Web search API
- **Pinecone** - Vector database
- **Sentence Transformers** - Embedding models
- **Docker** - Code execution isolation
