# 🦙 Ollama MCP Bridge

Connect your local Ollama models with Model Context Protocol (MCP) servers to give them superpowers! This bridge enables Ollama models to access filesystems, memory, documentation, and more through MCP tools.

## 🌟 Features

- **🔌 MCP Integration**: Seamlessly connect Ollama to multiple MCP servers
- **🎨 Beautiful UI**: Gradio-based chat interface for easy interaction
- **🛠️ Tool Calling**: Automatic tool detection and execution
- **📝 Conversation Memory**: Maintains context across messages
- **🔧 Configurable**: Easy configuration of models and MCP servers
- **⚡ Reliable**: Fresh bridge per message prevents event loop issues

## 🚀 Quick Start

### Prerequisites

1. **Ollama installed and running**: 
   ```bash
   # Install Ollama from https://ollama.ai
   ollama pull llama3.1:latest
   # Or for better tool calling:
   ollama pull gpt-oss:20b
   ```

2. **Python 3.11.9+** and **uv** package manager

3. **MCP servers configured** (filesystem, durandal-memory, docs)

### Installation

From the `mcp-server` directory:

```bash
# Install dependencies
uv sync
```

### Launch the UI

```bash
# Simple launch (recommended)
./start_ollama_bridge.sh

# Or with Python
python -m ollama_bridge.run

# With custom options
python -m ollama_bridge.run --model gpt-oss:20b --port 7860

# Enable debug logging
python -m ollama_bridge.run --debug

# Create public share link
python -m ollama_bridge.run --share
```

Then open your browser to `http://localhost:7860`

## 📖 Usage

### Using the UI (Primary Interface)

1. **Launch the interface**: `./start_ollama_bridge.sh`
2. **Select your model**: Choose from available Ollama models
3. **Start chatting**: Ask questions naturally, tools are called automatically
4. **View tools**: See available MCP tools in the sidebar

Example queries:
- "List files in my directory"
- "Search for files named 'mobile_synthesizer'"
- "Store in memory: I prefer async code"
- "Search FastAPI docs for middleware"
- "Create a file called notes.txt with Hello World"

### Tips for Best Results

**Be Explicit:**
- ✅ "Use the search_files tool to find mobile_synthesizer"
- ❌ "Find mobile_synthesizer" (model might hallucinate path)

**If Model Hallucinates:**
- Try: "Use your tools to verify that information"
- Or: "Don't guess, use search_files to find the actual location"
- Or: Switch to a better model (gpt-oss:20b, qwen2.5:7b)

### Programmatic Usage

For programmatic usage, follow the patterns in `ui.py`. The key principle is **creating a fresh bridge for each message** to avoid event loop issues.

See `../ARCHITECTURE.md` for detailed design patterns and rationale.

## 🔧 Configuration

### Default Configuration

The bridge comes with sensible defaults:

```python
from ollama_bridge import BridgeConfig

config = BridgeConfig.default()
# Uses:
# - Model: llama3.1:latest
# - Ollama URL: http://localhost:11434
# - MCP Servers: filesystem, durandal-memory, docs
# - Max turns: 10 (allows complex multi-step operations)
# - Temperature: 0.7
```

### Custom Configuration

Edit `config.py` or create custom config:

```python
from ollama_bridge import BridgeConfig, MCPServerConfig

config = BridgeConfig(
    ollama_model="gpt-oss:20b",
    ollama_base_url="http://localhost:11434",
    temperature=0.7,
    max_turns=10,
    mcp_servers=[
        MCPServerConfig(
            name="filesystem",
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/dir"]
        ),
        MCPServerConfig(
            name="durandal-memory",
            command="node",
            args=["/path/to/durandal-mcp-server.js"]
        ),
        # Add more servers...
    ]
)
```

## 🏗️ Architecture

### Key Design: Fresh Bridge Per Message

**Problem Solved:** `OllamaAsyncClient` binds to specific event loop. Reusing bridge across threads caused "Event loop is closed" errors.

**Solution:** Create fresh bridge for each message with proper cleanup.

**Trade-off:** ~1 second initialization overhead for guaranteed reliability.

```
User Message
    ↓
New Thread + Event Loop
    ↓
Create Fresh Bridge
    ├─ Connect to MCP servers
    ├─ Load tools
    └─ Initialize Ollama client
    ↓
Execute Chat (up to 10 iterations)
    ├─ Model generates response
    ├─ Calls tools if needed
    ├─ Receives tool results
    └─ Continues until done
    ↓
Cleanup Bridge
    ├─ Close MCP connections
    └─ Release resources
    ↓
Close Event Loop
    ↓
Return Response
```

### System Components

```
┌─────────────┐
│   Gradio UI │
└──────┬──────┘
       │ Creates fresh bridge per message
┌──────▼───────────────┐
│ OllamaMCPBridge      │
│  - Chat handling     │
│  - Tool routing      │
│  - Anti-hallucination│
└──────┬───────────────┘
       │
       ├──────┬─────────┬─────────┐
       │      │         │         │
┌──────▼────┐ │         │         │
│  Ollama   │ │         │         │
│  Client   │ │         │         │
└───────────┘ │         │         │
              │         │         │
       ┌──────▼─────────▼─────────▼─────┐
       │       MCP Manager               │
       │  - Server connections           │
       │  - Tool management              │
       │  - Request routing              │
       └──────┬─────────┬─────────┬──────┘
              │         │         │
    ┌─────────▼──┐ ┌────▼────┐ ┌──▼─────┐
    │ Filesystem │ │ Durandal│ │  Docs  │
    │    MCP     │ │   MCP   │ │  MCP   │
    └────────────┘ └─────────┘ └────────┘
```

For detailed architecture, see `../ARCHITECTURE.md`.

## 📁 Project Structure

```
ollama_bridge/
├── __init__.py         # Package initialization
├── config.py           # Configuration classes
├── mcp_manager.py      # MCP server management
├── bridge.py           # Main bridge implementation
├── ui.py               # Gradio interface (fresh bridge pattern)
├── run.py              # CLI entry point
└── README.md           # This file
```

## 🔍 How It Works

### Enhanced System Prompt (Anti-Hallucination)

The bridge includes 8 critical rules to prevent model misbehavior:

1. **NEVER make up** or guess file paths, directories, or locations
2. **NEVER return** information you don't have - ALWAYS use tools first
3. When asked to **'find' or 'locate'** → IMMEDIATELY use search_files
4. When asked to **'list'** files → IMMEDIATELY use list_directory
5. When asked to **'read'** a file → IMMEDIATELY use read_text_file
6. **DO NOT describe** what you 'will' do - JUST DO IT by calling functions
7. **DO NOT show** example JSON - USE the actual function calling mechanism
8. **If you don't know** something → use tools to find out, NEVER GUESS

### Detection & Warnings

The system logs warnings when models:
- Describe tool calls instead of executing them
- Hallucinate paths (e.g., `/home/user/Documents/...`)
- Make up information instead of using tools

### Chat Flow

1. **Message Received**: User sends message via UI
2. **Fresh Bridge Created**: New bridge initialized in dedicated thread
3. **System Prompt**: Anti-hallucination rules added to conversation
4. **Ollama Processing**: Model generates response with tool awareness
5. **Tool Execution**: If tools needed, bridge routes to MCP servers
6. **Iteration**: Process repeats up to 10 times for complex tasks
7. **Response**: Final answer returned to user
8. **Cleanup**: Bridge resources released, event loop closed

## 🎯 Supported Models

**Best Performance (Recommended):**
- ⭐ **gpt-oss:20b** - Excellent tool calling, intelligent responses, uses full 10 iterations
- ⭐ **qwen2.5:7b** - Strong function calling, rarely hallucinates
- ⭐ **mistral-nemo** - Good balance of speed and accuracy

**Acceptable:**
- ⚠️ **llama3.1:latest** - Works with explicit instructions, may hallucinate
- ⚠️ **llama3.2** - Limited function calling support

**Avoid:**
- ❌ Models without function calling support

## 🚧 Troubleshooting

### "Event loop is closed" Error

✅ **Fixed in current version!** The fresh bridge pattern prevents this.

If you still see this error:
- Ensure you're running the latest code
- Check logs for "Creating fresh bridge" (not "Reusing existing bridge")

### Model Hallucinates Paths

**Symptoms:** Model makes up paths like `/home/user/Documents/...`

**Solutions:**
1. Be more explicit: "Use the search_files tool to find..."
2. Request verification: "Use your tools to verify that path"
3. Switch to better model: gpt-oss:20b or qwen2.5:7b

**Check logs for:**
```
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
```

### Model Describes Instead of Executes

**Symptoms:** Model says "Let me call the search_files function..." but doesn't execute

**Solutions:**
1. Be direct: "Search for mobile_synthesizer using search_files"
2. Switch models

**Check logs for:**
```
WARN - ⚠️ Model is DESCRIBING tool calls instead of making them!
```

### "Ollama not responding"

```bash
# Check if Ollama is running
ollama list

# Restart Ollama
ollama serve
```

### "MCP server connection failed"

```bash
# Check if MCP servers are accessible
which npx  # For filesystem server
which node # For durandal server

# Test durandal connection
node /path/to/durandal-mcp-server.js
```

### UI not loading

```bash
# Check port availability
lsof -i :7860

# Try different port
python -m ollama_bridge.run --port 8000
```

## 📊 Performance

**Per Message:**
- Bridge initialization: ~1 second
- Model inference: ~2-5 seconds per turn
- Tool execution: ~0.1-1 second per tool
- **Total**: ~4-15 seconds depending on complexity

**Why the overhead?**
Fresh bridge creation ensures reliability. Trade-off is worth it to avoid event loop errors.

## 📚 Documentation

- **This file** - Installation and usage
- **`../ARCHITECTURE.md`** - Detailed system design and patterns
- **`../README.md`** - Project overview

## 🔮 Future Enhancements

Potential improvements:
- [ ] Connection pooling for MCP servers
- [ ] Bridge caching with proper lifecycle management
- [ ] Streaming responses for real-time feedback
- [ ] Tool usage analytics and optimization
- [ ] Multi-user session management
- [ ] Model-specific prompt optimization

## 🤝 Contributing

Contributions welcome! Areas of interest:
- Additional MCP server integrations
- UI improvements
- Performance optimizations
- Documentation enhancements
- Better model-specific handling

## 📄 License

MIT License - see parent project

## 🙏 Acknowledgments

- **Ollama** - Local LLM runtime
- **MCP** - Model Context Protocol
- **Gradio** - UI framework
- **FastMCP** - MCP server framework

---

**Happy chatting! 🦙💬**

For questions or issues, see the main project repository.
