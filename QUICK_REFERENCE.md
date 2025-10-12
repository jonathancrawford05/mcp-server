# 🦙 Ollama MCP Bridge - Quick Reference

## 🚀 Starting the Bridge

```bash
# Easiest way - use the launcher
./start_ollama_bridge.sh

# With custom options
./start_ollama_bridge.sh --model qwen2.5:7b --port 8080

# Direct Python execution
python -m ollama_bridge.run

# With debug logging
python -m ollama_bridge.run --debug

# Create public share link
python -m ollama_bridge.run --share
```

## ✅ Verification Commands

```bash
# Run full setup verification
./verify_setup.sh

# Check Ollama status
curl http://localhost:11434/api/version

# Check available models
ollama list

# Pull a new model
ollama pull llama3.1:8b

# Check Python packages
source .venv/bin/activate
python -c "import ollama, gradio, mcp; print('All packages OK')"
```

## 🧪 Quick Tests

### Test 1: Simple Chat
```
Query: "Hello! What can you help me with?"
Expected: Friendly introduction mentioning tools
```

### Test 2: List Files
```
Query: "List all Python files in the current directory"
Expected: Uses list_directory tool, shows .py files
```

### Test 3: Memory
```
Query: "Remember that I prefer Python over JavaScript"
Then: "What language do I prefer?"
Expected: Correctly recalls Python
```

### Test 4: Documentation
```
Query: "Look up FastAPI routing documentation"
Expected: Uses get_docs, returns FastAPI routing info
```

### Test 5: Complex Workflow
```
Query: "Search for FastAPI examples, then create a file called api_example.py with a simple example"
Expected: 1) Searches docs, 2) Creates file with code
```

## 📝 Common Tool Usage

### Filesystem Tools

| Tool | Query Example |
|------|---------------|
| List directory | "What files are in this folder?" |
| Read file | "Show me the contents of README.md" |
| Write file | "Create a file called test.py with print('hello')" |
| Search files | "Find all Python files containing 'import mcp'" |
| Get file info | "What's the size of main.py?" |

### Memory Tools (Durandal)

| Tool | Query Example |
|------|---------------|
| Store | "Remember that my project name is MCP Bridge" |
| Search | "What is my project name?" |
| Get context | "Show me my recent memories" |

### Documentation Tools

| Tool | Query Example |
|------|---------------|
| Search FastAPI | "Look up FastAPI middleware" |
| Search LangChain | "Find LangChain agent examples" |
| Search OpenAI | "Get OpenAI streaming documentation" |

## 🛠️ Configuration

### Change Default Model

Edit `ollama_bridge/config.py`:
```python
DEFAULT_MODEL = "qwen2.5:7b"  # Change here
```

Or pass via command line:
```bash
python -m ollama_bridge.run --model qwen2.5:7b
```

### Change Filesystem Path

Edit `ollama_bridge/config.py`:
```python
"filesystem": {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem", "/your/path/here"],
}
```

### Add Custom MCP Server

Edit `ollama_bridge/config.py`:
```python
MCP_SERVERS = {
    # ... existing servers ...
    "your_server": {
        "command": "your-mcp-command",
        "args": ["arg1", "arg2"],
    }
}
```

## 🐛 Troubleshooting Quick Fixes

### Ollama not running
```bash
# Start Ollama service
ollama serve
```

### Port already in use
```bash
# Use different port
python -m ollama_bridge.run --port 8080
```

### Missing dependencies
```bash
# Reinstall all packages
rm -rf .venv
uv sync
```

### MCP server errors
```bash
# Test each server individually
npx -y @modelcontextprotocol/server-filesystem .
durandal-memory --version
mcp dev main.py
```

### Model not found
```bash
# Pull the model
ollama pull llama3.1:8b

# Or change to available model
python -m ollama_bridge.run --model $(ollama list | grep -v NAME | head -1 | awk '{print $1}')
```

## 📊 Performance Tips

### Speed Optimization
- Use smaller models: `llama3.1:8b` instead of `70b`
- First request is slower (MCP initialization)
- Subsequent requests are faster
- Close unnecessary applications

### Resource Management
```bash
# Check memory usage
ollama ps

# Stop unused models
ollama stop llama3.1:8b

# Clear cache
ollama prune
```

## 🔗 Important Files

| File | Purpose |
|------|---------|
| `TESTING_GUIDE.md` | Comprehensive testing instructions |
| `OLLAMA_BRIDGE_GUIDE.md` | Full installation & usage guide |
| `README.md` | Project overview |
| `verify_setup.sh` | Setup verification script |
| `start_ollama_bridge.sh` | Launch script |
| `ollama_bridge/config.py` | Configuration settings |

## 🎯 Recommended Models

| Model | Size | Speed | Quality | Best For |
|-------|------|-------|---------|----------|
| `llama3.1:8b` | 4.7GB | Fast | Good | General use ⭐ |
| `qwen2.5:7b` | 4.4GB | Fast | Good | Chinese + English |
| `mistral-nemo` | 7.1GB | Medium | Excellent | Complex tasks |
| `llama3.1:70b` | 40GB | Slow | Excellent | Production quality |

## 📞 Getting Help

1. **Check logs**: Run with `--debug` flag
2. **Verify setup**: Run `./verify_setup.sh`
3. **Review guides**: See `TESTING_GUIDE.md` and `OLLAMA_BRIDGE_GUIDE.md`
4. **Test components**: Test MCP servers individually
5. **Check resources**: Ensure adequate RAM/CPU

## ⚡ Pro Tips

1. **Start simple**: Test with basic queries first
2. **Watch logs**: Use debug mode to understand tool calls
3. **Be specific**: Clear instructions = better tool usage
4. **Iterate**: Complex tasks may need multiple steps
5. **Experiment**: Try different models and parameters

---

**Quick Start:**
```bash
./verify_setup.sh && ./start_ollama_bridge.sh
```

**Full Documentation:** See `TESTING_GUIDE.md` and `OLLAMA_BRIDGE_GUIDE.md`
