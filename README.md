# JARVIS - AI Operating System 🤖

**A production-ready hybrid multi-agent AI system** that intelligently routes tasks to specialized agents or dynamically creates agent teams (swarms) for complex queries. Built with FastAPI, featuring conversation memory, semantic search, and isolated code execution.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🎯 What Makes This Special?

### 1. **Intelligent Task Routing**
Instead of throwing every query at a single LLM, JARVIS analyzes each request and routes it to the most appropriate specialist:
- **DirectChatAgent** - General knowledge questions
- **WebSearchAgent** - Real-time information (news, prices, specs)
- **CodeExecutorAgent** - Calculations, data analysis, algorithm implementation
- **FileOperationsAgent** - Document reading/writing
- **Dynamic Swarm** - Complex multi-step tasks requiring coordination

### 2. **Self-Assembling Agent Teams**
For complex tasks like *"Compare iPhone 16 Pro vs Samsung S24 Ultra and determine which is better for photography"*, JARVIS:
1. **Analyzes** the task complexity
2. **Designs** a team of specialized agents (ResearchAgent → ComparisonAgent → AnalysisAgent)
3. **Executes** them in dependency order
4. **Synthesizes** results into a coherent answer

### 3. **Memory That Actually Works**
- **Short-term (Redis)**: Remembers last 10 conversation turns per session
- **Long-term (Pinecone)**: Extracts and stores important facts semantically
- **Smart Caching**: LLM decides what's worth caching (not time-sensitive data)

### 4. **Production-Ready Architecture**
- Async FastAPI with background task processing
- Proper error handling and retry logic with timeout detection
- Structured logging with component-level visibility
- Docker-isolated code execution (supports Python, TypeScript, Java, Go, Rust, C++, Ruby, PHP, Shell)
- Fail-fast design (no silent fallbacks)

---

## 🏗️ System Architecture

```
                           ┌──────────────────┐
                           │   User Query     │
                           └────────┬─────────┘
                                    │
                           ┌────────▼─────────┐
                           │  Query Classifier │ (Determines complexity & route)
                           └────────┬─────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
          ┌─────────▼──────────┐       ┌──────────▼───────────┐
          │   Static Agents    │       │   Dynamic Swarm      │
          │  (Single task)     │       │  (Multi-agent team)  │
          └─────────┬──────────┘       └──────────┬───────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    │
                           ┌────────▼─────────┐
                           │  Memory Manager  │
                           ├──────────────────┤
                           │ Redis: Sessions  │
                           │ Pinecone: Facts  │
                           └──────────────────┘
```

### Request Flow Example

**Query**: *"What's the weather in Tokyo and calculate how many days until New Year?"*

1. **Classifier** analyzes: Requires web search + calculation → Routes to **Static Agent**
2. **WebSearchAgent** fetches current Tokyo weather
3. **CodeExecutorAgent** calculates days remaining
4. **Orchestrator** combines results
5. **Memory Manager** (background): Saves conversation, extracts facts, decides caching
6. **Response** returned to user (< 5 seconds)

---

## 🧩 Core Components Explained

### 📊 Orchestrator (`orchestrator/main_orchestrator.py`)
The brain of the system. Responsibilities:
- Retrieves conversation history and relevant facts
- Routes queries based on classification
- Handles agent execution
- Manages background memory operations
- Implements query caching logic

### 🧠 Query Classifier (`orchestrator/query_classifier.py`)
Decides routing strategy:
- **Deterministic rules** for simple patterns (e.g., "what is X*Y" → direct_chat)
- **LLM classification** for complex queries
- Routes to: `static_agent` vs `dynamic_swarm`

### 🤖 Static Agents (`agents/`)
Pre-built specialists:

**DirectChatAgent**: No tools, pure LLM reasoning
```python
# Example: "Explain quantum computing"
# Uses: LLM knowledge base
# No external calls
```

**WebSearchAgent**: Tavily-powered web search
```python
# Example: "Latest Tesla stock price"
# Uses: Tavily API → Returns sources + answer
```

**CodeExecutorAgent**: Docker-based code execution
```python
# Example: "Sort [3,1,4,1,5] in Python"
# Uses: Docker containers (isolated, 30s timeout)
# Supports: 10+ languages
```

**FileOperationsAgent**: Read/write documents
```python
# Example: "Read data from report.csv"
# Uses: Local file system (configurable base path)
```

### 🌀 Dynamic Swarm (`orchestrator/swarm_builder_wrapper.py`)
For tasks requiring multiple steps:

1. **Planning Phase**: LLM creates agent team specification
   ```json
   [
     {"name": "ResearchAgent", "capabilities": ["web_search"]},
     {"name": "SynthesisAgent", "capabilities": ["direct_reasoning"], "dependencies": ["ResearchAgent"]}
   ]
   ```

2. **Execution Phase**: Agents run in dependency order

3. **Aggregation Phase**: Results combined into final answer

### 💾 Memory System (`memory/`)

**RedisManager** (Short-term):
- Stores: Last 20 messages per session
- TTL: 1 hour
- Format: `[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]`

**PineconeManager** (Long-term):
- Stores: Extracted facts with embeddings
- Model: `sentence-transformers/all-MiniLM-L6-v2` (384 dims)
- Search: Semantic similarity (cosine distance)

**MemoryManager** (Unified Interface):
```python
# Background tasks after every response:
1. Save conversation to Redis
2. Extract facts via LLM → Store to Pinecone
3. Decide if response should be cached
```

### 🛠️ Services (`services/`)

**LLMService** (Singleton):
- Provider: Groq (llama-3.3-70b-versatile)
- Shared across all agents
- Supports JSON mode, classification, conversation history

**ToolRegistry**:
- Centralized tool management
- Tools: web_search, code_execution, file_operations

---

## 📁 Project Structure

```
d:\Jarvis\
├── api/
│   └── main.py                    # FastAPI server, startup/shutdown logic
├── agents/
│   ├── base_agent.py              # Abstract base class for all agents
│   ├── direct_chat_agent.py       # General Q&A (no tools)
│   ├── web_search_agent.py        # Tavily web search
│   ├── code_executor_agent.py     # Docker code execution
│   └── file_operations_agent.py   # File read/write
├── orchestrator/
│   ├── main_orchestrator.py       # Core routing & execution logic
│   ├── query_classifier.py        # Query analysis & routing decision
│   └── swarm_builder_wrapper.py   # Dynamic agent team creation
├── memory/
│   ├── redis_manager.py           # Conversation history (short-term)
│   ├── pinecone_manager.py        # Semantic facts (long-term)
│   └── memory_manager.py          # Unified memory interface
├── services/
│   ├── llm_service.py             # Singleton Groq client
│   ├── tool_registry.py           # Tool management
│   └── initialize_tools.py        # Tool initialization
├── tools/
│   ├── web_search.py              # Tavily search implementation
│   ├── docker_code_executor.py    # Multi-language code execution
│   └── embeddings.py              # Sentence transformer wrapper
├── utils/
│   └── logger.py                  # Colored structured logging
├── config.py                      # Centralized configuration (Pydantic)
├── requirements.txt               # Python dependencies
└── .env.example                   # Environment variables template
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Docker Desktop** (for code execution)
- **Redis** (local or cloud)
- **API Keys**: Groq, Tavily, Pinecone

### Installation

1. **Clone and setup**
```bash
git clone https://github.com/ksaitejas/AI_OS.git
cd AI_OS
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

2. **Configure API keys** (`.env`)
```env
GROQ_API_KEY=your_groq_key_here
TAVILY_API_KEY=your_tavily_key_here
PINECONE_API_KEY=your_pinecone_key_here
```

3. **Create Pinecone index**
```bash
python create_pinecone_index.py
```

4. **Start Redis**
```bash
# Windows (WSL): sudo service redis-server start
# Mac: brew services start redis
# Docker: docker run -d -p 6379:6379 redis
```

5. **Run the server**
```bash
.\venv\Scripts\uvicorn.exe api.main:app --reload
```

**Server ready**: http://localhost:8000/docs

---

## 💡 Usage Examples

### Example 1: Simple Question (DirectChatAgent)
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Explain machine learning in simple terms",
    "session_id": "demo_1"
  }'
```
**Route**: `static_agent` → `direct_chat`  
**Time**: ~1s

### Example 2: Real-time Search (WebSearchAgent)
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the latest features of iPhone 16?",
    "session_id": "demo_2"
  }'
```
**Route**: `static_agent` → `web_search`  
**Time**: ~3s (includes web search)

### Example 3: Code Execution (CodeExecutorAgent)
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Calculate fibonacci(20) in Python",
    "session_id": "demo_3"
  }'
```
**Route**: `static_agent` → `code_executor`  
**Time**: ~5s (includes Docker execution)

### Example 4: Complex Task (Dynamic Swarm)
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Compare iPhone 16 Pro vs Samsung S24 Ultra: camera, battery, price. Which is better for photography?",
    "session_id": "demo_4"
  }'
```
**Route**: `dynamic_swarm` → Creates:
1. ResearchAgent (web_search)
2. ComparisonAgent (direct_reasoning)
3. AnalysisAgent (direct_reasoning)

**Time**: ~8s (parallel agent execution)

### Example 5: Conversation Memory
```bash
# First message
curl -X POST http://localhost:8000/chat \
  -d '{"query": "My name is Alice", "session_id": "memory_test"}'

# Second message (remembers Alice)
curl -X POST http://localhost:8000/chat \
  -d '{"query": "What is my name?", "session_id": "memory_test"}'
```
**Result**: Returns "Your name is Alice" (retrieved from Redis)

---

## 🧪 Key Design Decisions

### 1. Why Groq for LLM?
- **Speed**: 10x faster than OpenAI for classification tasks
- **Cost**: Lower inference cost for high-volume queries
- **Performance**: llama-3.3-70b is excellent for JSON outputs

### 2. Why Two Memory Systems?
- **Redis**: Fast conversation retrieval (<5ms), ephemeral sessions
- **Pinecone**: Semantic search across all user facts, persistent

### 3. Why Docker for Code Execution?
- **Security**: Isolated from host system
- **Consistency**: Same execution environment across machines
- **Multi-language**: Single interface for 10+ languages

### 4. Why Background Tasks?
- **User Experience**: Response in <3s, memory saves async
- **Reliability**: Memory failures don't block responses
- **Scalability**: Non-blocking I/O for high throughput

### 5. Why No Critic Agent?
- **Latency**: Added 2-3s per request
- **False Positives**: Sometimes rejected good responses
- **Context Loss**: Retries lost conversation history
- **Result**: Removed in favor of faster, more reliable responses

---

## 🔧 Configuration

### Key Settings (`config.py`)

```python
# LLM Models
default_llm_model = "llama-3.3-70b-versatile"  # Main tasks
small_llm_model = "llama-3.1-8b-instant"       # Classification

# Embedding Model
embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
embedding_dimension = 384

# Memory Settings
max_session_history = 20  # Messages per session
cache_ttl = 3600          # Query cache lifetime (seconds)

# Timeouts
agent_timeout_seconds = 30
code_execution_timeout = 30
```

---

## 📊 Performance Metrics

| Query Type | Agent/Swarm | Avg Time | Components Used |
|-----------|-------------|----------|-----------------|
| Simple Q&A | DirectChat | 0.8s | LLM only |
| Web Search | WebSearch | 2.5s | LLM + Tavily |
| Code Exec | CodeExecutor | 4.0s | LLM + Docker |
| File Ops | FileOperations | 1.2s | LLM + FS |
| Complex Task | Dynamic Swarm | 6-10s | Multiple agents |

**Tested on**: 16GB RAM, Docker Desktop, local Redis

---

## 🛠️ Development

### Running Tests
```bash
# Test individual components
python tests/test_groq.py
python tests/test_tavily.py

# Test memory
python -m memory.redis_manager
python -m memory.pinecone_manager
```

### Clearing Data
```bash
# Clear all Redis data
python clear_redis.py --all

# Clear only cache
python clear_redis.py --cache

# Via API
curl -X DELETE http://localhost:8000/memory/cache
```

### Logging
The system uses component-specific loggers:
- `JARVIS.API` - HTTP requests, startup
- `JARVIS.ORCHESTRATOR` - Routing decisions
- `JARVIS.AGENT` - Agent executions
- `JARVIS.MEMORY` - Cache hits/misses, fact extraction
- `JARVIS.LLM` - LLM calls (optional debug)

---

## 🐛 Troubleshooting

### "Embedding model loads every time"
**Cause**: Model cache not persisted  
**Fix**: Ensure `.model_cache/` folder exists and is writable

### "Docker timeout errors"
**Cause**: Docker Desktop not running or slow  
**Fix**: Restart Docker Desktop, increase timeout in `docker_code_executor.py`

### "Redis connection failed"
**Cause**: Redis server not running  
**Fix**: Start Redis (`redis-server` or Docker)

### "Conversation history not working"
**Cause**: Different session IDs or background save failed  
**Fix**: Check logs for `[BG TASK] Memory save COMPLETE`

---

## 🤝 Contributing

We welcome contributions! Areas that need help:

### High Priority
- [ ] Support for more LLM providers (OpenAI, Anthropic, local models)
- [ ] Streaming responses (SSE)
- [ ] Agent performance analytics dashboard
- [ ] Rate limiting and user quotas
- [ ] Webhook support for long-running tasks

### Medium Priority
- [ ] More static agents (email, calendar, database)
- [ ] Swarm execution visualization
- [ ] Conversation export/import
- [ ] Multi-user session management
- [ ] Agent-to-agent communication logs

### Documentation
- [ ] Video tutorials for setup
- [ ] Architecture deep-dive blog post
- [ ] Performance optimization guide
- [ ] Custom agent development guide

**How to contribute**:
1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make changes with clear commit messages
4. Add tests if applicable
5. Submit a PR with description of changes

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Groq** - Lightning-fast LLM inference
- **Tavily** - Reliable web search API
- **Pinecone** - Serverless vector database
- **Sentence Transformers** - Lightweight embedding models
- **Docker** - Secure code execution isolation

---

## 📧 Contact

**Author**: Sai Tejas K  
**GitHub**: [@ksaitejas](https://github.com/ksaitejas)  
**Project**: [AI_OS](https://github.com/ksaitejas/AI_OS)

For questions or suggestions, open an issue on GitHub.

---

**Built with ❤️ for the AI community**
