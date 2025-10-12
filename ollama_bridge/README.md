# 🦙 Ollama MCP Bridge

Connect your local Ollama models with Model Context Protocol (MCP) servers to give them superpowers! This bridge enables Ollama models to access filesystems, memory, documentation, and more through MCP tools.

## 🌟 Features

- **🔌 MCP Integration**: Seamlessly connect Ollama to multiple MCP servers
- **🎨 Beautiful UI**: Gradio-based chat interface for easy interaction
- **🛠️ Tool Calling**: Automatic tool detection and execution
- **📝 Conversation Memory**: Maintains context across messages
- **🔧 Configurable**: Easy configuration of models and MCP servers
- **📦 Modular**: Use programmatically or through the UI

## 🚀 Quick Start

### Prerequisites

1. **Ollama installed and running**: 
   ```bash
   # Install Ollama from https://ollama.ai
   ollama pull llama3.1:8b
   ```

2. **Python 3.11.9+** and **uv** package manager

3. **MCP servers configured** (filesystem, durandal-memory, docs)

### Installation

From the `mcp-server` directory:

```bash
# Install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate
```

### Launch the UI

```bash
# Simple launch
python -m ollama_bridge.run

# With custom options
python -m ollama_bridge.run --model llama3.1:8b --port 7860 --host 0.0.0.0

# Enable debug logging
python -m ollama_bridge.run --debug

# Create public share link
python -m ollama_bridge.run --share
```

Then open your browser to `http://localhost:7860`

## 📖 Usage

### Using the UI

1. **Launch the interface**: Run the command above
2. **Select your model**: Choose from available Ollama models
3. **Start chatting**: Ask questions naturally, tools are called automatically
4. **View tools**: See available MCP tools in the sidebar

Example queries:
- "List files in my directory"
- "Store in memory: I prefer async code"
- "Search FastAPI docs for middleware"
- "Create a file called notes.txt"

### Programmatic Usage

```python
import asyncio
from ollama_bridge import OllamaMCPBridge, BridgeConfig

async def main():
    # Create configuration
    config = BridgeConfig.default()
    config.ollama_model = "llama3.1:8b"
    
    # Use as context manager
    async with OllamaMCPBridge(config) as bridge:
        # Chat
        response = await bridge.chat("List my files")
        print(response)
        
        # List available tools
        tools = bridge.list_available_tools()
        print(f"Tools: {tools}")

asyncio.run(main())
```

## 🔧 Configuration

### Default Configuration

The bridge comes with sensible defaults:

```python
from ollama_bridge import BridgeConfig

config = BridgeConfig.default()
# Uses:
# - Model: llama3.1:8b
# - Ollama URL: http://localhost:11434
# - MCP Servers: filesystem, durandal-memory, docs
```

### Custom Configuration

```python
from ollama_bridge import BridgeConfig, MCPServerConfig

config = BridgeConfig(
    ollama_model="qwen2.5:7b",
    ollama_base_url="http://localhost:11434",
    temperature=0.7,
    max_turns=10,
    mcp_servers=[
        MCPServerConfig(
            name="filesystem",
            command="npx",
            args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/dir"]
        ),
        # Add more servers...
    ]
)
```

## 🛠️ Architecture

```
┌─────────────┐
│   Gradio UI │
└──────┬──────┘
       │
┌──────▼──────────────┐
│ OllamaMCPBridge     │
│  - Chat handling    │
│  - Tool routing     │
└──────┬──────────────┘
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
    ┌─────────▼──┐ ┌────▼────┐ ┌─▼──────┐
    │ Filesystem │ │ Durandal│ │  Docs  │
    │    MCP     │ │   MCP   │ │  MCP   │
    └────────────┘ └─────────┘ └────────┘
```

## 📁 Project Structure

```
ollama_bridge/
├── __init__.py         # Package initialization
├── config.py           # Configuration classes
├── mcp_manager.py      # MCP server management
├── bridge.py           # Main bridge implementation
├── ui.py               # Gradio interface
├── run.py              # CLI entry point
├── example.py          # Usage examples
└── README.md           # This file
```

## 🔍 How It Works

1. **Initialization**: 
   - Connect to configured MCP servers
   - Load available tools from each server
   - Convert tool schemas to Ollama format

2. **Chat Flow**:
   - User sends message
   - Ollama processes with tool awareness
   - If tool needed, bridge routes to MCP server
   - Tool result returned to Ollama
   - Ollama generates final response

3. **Tool Execution**:
   - Bridge identifies which MCP server has the tool
   - Executes tool with provided arguments
   - Returns structured result to Ollama

## 🎯 Supported Models

Function-calling capable models work best:
- ✅ `llama3.1:8b` (Recommended)
- ✅ `llama3.1:70b`
- ✅ `llama3.2:3b`
- ✅ `qwen2.5:7b`
- ✅ `mistral-nemo`
- ✅ `command-r`

## 🚧 Troubleshooting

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
# For filesystem:
which npx

# For durandal:
which durandal-memory

# For docs:
cd /path/to/mcp-server && uv run mcp dev main.py
```

### "Tool not found"
- Ensure MCP servers are properly configured in config.py
- Check logs for connection errors
- Verify MCP server paths in configuration

### UI not loading
```bash
# Check port availability
lsof -i :7860

# Try different port
python -m ollama_bridge.run --port 8000
```

## 🔮 Future Enhancements

- [ ] Streaming responses
- [ ] Multi-turn tool calling optimization
- [ ] Tool usage history/analytics
- [ ] Custom tool descriptions
- [ ] Model-specific optimizations
- [ ] Web-based configuration UI
- [ ] Plugin system for custom MCP servers

## 📝 Examples

### Example 1: File Operations

```python
async with OllamaMCPBridge() as bridge:
    response = await bridge.chat(
        "Create a Python file that prints 'Hello World'"
    )
```

### Example 2: Memory + Files

```python
async with OllamaMCPBridge() as bridge:
    # Store preference
    await bridge.chat("Remember: I prefer FastAPI over Flask")
    
    # Later, use that preference
    response = await bridge.chat(
        "Create a simple web API using my preferred framework"
    )
```

### Example 3: Documentation Search

```python
async with OllamaMCPBridge() as bridge:
    response = await bridge.chat(
        "Look up how to use middleware in FastAPI and create an example"
    )
```

## 🤝 Contributing

Contributions welcome! Areas of interest:
- Additional MCP server integrations
- UI improvements
- Performance optimizations
- Documentation enhancements

## 📄 License

MIT License - see parent project

## 🙏 Acknowledgments

- **Ollama** - Local LLM runtime
- **MCP** - Model Context Protocol
- **Gradio** - UI framework
- **FastMCP** - MCP server framework

---

**Happy chatting! 🦙💬**
