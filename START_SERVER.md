# Starting JARVIS Server - Proper Way

## 🚀 Recommended: Use uvicorn directly

### **Development (with auto-reload):**
```bash
.\venv\Scripts\uvicorn.exe api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Flags explained:**
- `api.main:app` - Module path and app instance
- `--host 0.0.0.0` - Listen on all interfaces
- `--port 8000` - Port number
- `--reload` - Auto-reload on code changes (dev only!)

### **Production (multi-worker):**
```bash
.\venv\Scripts\uvicorn.exe api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**Production flags:**
- `--workers 4` - Run 4 worker processes
- NO `--reload` flag (performance impact)
- Add `--access-log` for request logging

---

## ⚠️ Old Way (Still Works, But Not Recommended)

```bash
.\venv\Scripts\python.exe api\main.py
```

**Why not recommended:**
- ❌ Single process only
- ❌ Less control
- ❌ Not standard FastAPI practice

---

## 🎯 Quick Start Commands

### **Windows (PowerShell):**
```powershell
# Development
.\venv\Scripts\uvicorn.exe api.main:app --reload

# Production
.\venv\Scripts\uvicorn.exe api.main:app --workers 4
```

### **Linux/Mac:**
```bash
# Development
./venv/bin/uvicorn api.main:app --reload

# Production
./venv/bin/uvicorn api.main:app --workers 4
```

---

## 🔧 Advanced Options

### **Custom Port:**
```bash
uvicorn api.main:app --port 8080
```

### **HTTPS (with SSL):**
```bash
uvicorn api.main:app --ssl-keyfile=key.pem --ssl-certfile=cert.pem
```

### **Logging:**
```bash
uvicorn api.main:app --log-config logging.yaml
```

### **Limit Connections:**
```bash
uvicorn api.main:app --limit-concurrency 100
```

---

## 📊 What's the Difference?

### **`python api/main.py`:**
```
python api\main.py
  │
  └─► Runs __main__ block
       └─► uvicorn.run(app)  (single process)
```

### **`uvicorn api.main:app`:**
```
uvicorn api.main:app --workers 4
  │
  ├─► Worker 1 (Process)
  ├─► Worker 2 (Process)
  ├─► Worker 3 (Process)
  └─► Worker 4 (Process)
```

**Multi-worker = Better performance under load!**

---

## 🎬 Complete Startup Checklist

### **1. Check Dependencies:**
```bash
# Redis running?
Get-Service Memurai

# Docker running?
docker --version

# Environment variables set?
cat .env
```

### **2. Start Server (Development):**
```bash
.\venv\Scripts\uvicorn.exe api.main:app --reload
```

### **3. Verify:**
- Open: http://localhost:8000/docs
- Check: http://localhost:8000/health

### **4. Test Query:**
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is 2+2?"}'
```

---

## 🔄 Auto-Reload Behavior

### **With `--reload` flag:**
- ✅ Detects file changes
- ✅ Restarts server automatically
- ⚠️ Slower startup
- ⚠️ Higher memory usage
- **Use only in development!**

### **Without `--reload` flag:**
- ✅ Faster
- ✅ Lower memory
- ❌ Manual restart needed for code changes
- **Use in production!**

---

## 🐳 Docker Alternative (Future)

```dockerfile
# Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

```bash
# Build and run
docker build -t jarvis-api .
docker run -p 8000:8000 --env-file .env jarvis-api
```

---

## 📝 Environment Variables

Create `.env` file:
```bash
# Required
GROQ_API_KEY=your_groq_key
TAVILY_API_KEY=your_tavily_key
PINECONE_API_KEY=your_pinecone_key

# Optional
ENVIRONMENT=production
LOG_LEVEL=info
```

---

## 🚨 Common Issues

### **Issue 1: Port already in use**
```
ERROR: [Errno 10048] Address already in use
```

**Fix:**
```bash
# Use different port
uvicorn api.main:app --port 8001

# Or kill process using port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### **Issue 2: Module not found**
```
ERROR: No module named 'api'
```

**Fix:**
```bash
# Make sure you're in project root directory
cd d:\Jarvis
uvicorn api.main:app
```

### **Issue 3: Server won't start (fail-fast mode)**
```
❌ Startup failed: Required tool 'xyz' not found
```

**Fix:** Check error message, fix dependency, restart

---

## 🎯 Production Deployment

### **With Gunicorn (Best for Production):**
```bash
gunicorn api.main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

**Why Gunicorn + Uvicorn:**
- ✅ Better process management
- ✅ Automatic worker restart on crash
- ✅ Graceful shutdown
- ✅ Resource limits

### **With systemd (Linux):**
```ini
[Unit]
Description=JARVIS API
After=network.target

[Service]
User=jarvis
WorkingDirectory=/opt/jarvis
ExecStart=/opt/jarvis/venv/bin/uvicorn api.main:app --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 🎬 Summary

**Best Practice:**
```bash
# Development
uvicorn api.main:app --reload

# Production
uvicorn api.main:app --workers 4
```

**NOT:**
```bash
python api/main.py  # Works, but not optimal
```
