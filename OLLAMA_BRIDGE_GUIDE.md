# 🦙 Ollama MCP Bridge - Installation & Usage Guide

## What You Now Have

You now have a fully functional bridge that connects your local Ollama models with MCP (Model Context Protocol) servers, giving your AI models access to:

1. **📁 Filesystem**: Read, write, and manipulate files in your project directory
2. **🧠 Memory (Durandal)**: Store and retrieve information across conversations
3. **📚 Documentation**: Search documentation for libraries like FastAPI, LangChain, etc.

## Project Structure

```
mcp-server/
├── ollama_bridge/              # New Ollama MCP Bridge
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── mcp_manager.py         # MCP server connections
│   ├── bridge.py              # Main bridge logic
│   ├── ui.py                  # Gradio interface
│   ├── run.py                 # Entry point
│   ├── example.py             # Usage examples
│   └── README.md              # Detailed documentation
├── main.py                     # Original docs MCP server
├── start_ollama_bridge.sh     # Quick launcher
├── pyproject.toml             # Updated with ollama + gradio
└── README.md                  # Main documentation
```

## Installation Steps

### 1. Install Dependencies

```bash
cd /Users/family_crawfords/projects/claude-mcp/mcp-server

# Install all dependencies including ollama and gradio
uv sync
```

### 2. Verify Ollama is Running

```bash
# Check if Ollama is running
curl http://localhost:11434/api/version

# If not running, start it
ollama serve

# In another terminal, pull a model if needed
ollama pull llama3.1:8b
```

### 3. Make Scripts Executable

```bash
chmod +x start_ollama_bridge.sh
```

## Quick Start

### Option 1: Using the Launcher Script (Recommended)

```bash
./start_ollama_bridge.sh
```

This automatically:
- Checks if Ollama is running
- Activates the virtual environment
- Starts the Gradio UI on port 7860

### Option 2: Direct Python Execution

```bash
# Activate environment
source .venv/bin/activate

# Run with default settings
python -m ollama_bridge.run

# With custom options
python -m ollama_bridge.run --model llama3.1:8b --port 7860 --debug
```

### Option 3: Use Programmatically

See `ollama_bridge/example.py` for a complete example:

```bash
source .venv/bin/activate
python ollama_bridge/example.py
```

## Using the UI

Once launched, open your browser to `http://localhost:7860`

### Features:
- **Model Selection**: Choose from available Ollama models
- **Tool Sidebar**: See which MCP tools are available
- **Natural Conversations**: Ask questions naturally
- **Automatic Tool Use**: Tools are called automatically when needed

### Example Queries:

1. **File Operations**:
   - "List all Python files in the current directory"
   - "Create a new file called hello.py with a simple print statement"
   - "Read the contents of README.md"

2. **Memory Operations**:
   - "Store in memory: My favorite framework is FastAPI"
   - "What is my favorite framework?"
   - "Remember that I prefer async Python code"

3. **Documentation Search**:
   - "Look up FastAPI middleware documentation"
   - "Find information about LangChain agents"
   - "Search MCP docs for tool creation"

4. **Combined Operations**:
   - "Search FastAPI docs for routing and create an example route file"
   - "List my Python files and summarize what each does"

## Configuration

### Default Configuration

The bridge comes pre-configured with:
- **Model**: `llama3.1:8b`
- **MCP Servers**:
  - Filesystem (your mcp-server directory)
  - Durandal memory
  - Docs server

### Customizing

Edit `ollama_bridge/config.py` to change:
- Default model
- MCP server configurations
- Filesystem paths
- Temperature and other parameters

Or pass options via command line:

```bash
python -m ollama_bridge.run --model qwen2.5:7b --port 8000
```

## Command Line Options

```bash
python -m ollama_bridge.run --help
```

Available options:
- `--model MODEL`: Ollama model to use (default: llama3.1:8b)
- `--port PORT`: UI port (default: 7860)
- `--host HOST`: Host address (default: 127.0.0.1)
- `--share`: Create a public Gradio share link
- `--debug`: Enable debug logging

## Troubleshooting

### "Connection refused" for Ollama

```bash
# Start Ollama
ollama serve

# In another terminal
ollama list  # Verify it's running
```

### "MCP server not found"

Make sure required MCP servers are installed:

```bash
# Check filesystem MCP
which npx

# Check durandal
which durandal-memory

# Check docs server
cd /Users/family_crawfords/projects/claude-mcp/mcp-server
uv run mcp dev main.py
```

### Import errors

```bash
# Reinstall dependencies
rm -rf .venv
uv sync
```

### UI not accessible

```bash
# Check if port is already in use
lsof -i :7860

# Use a different port
python -m ollama_bridge.run --port 8080
```

## Testing the Bridge

### Quick Test

1. Start the bridge:
   ```bash
   ./start_ollama_bridge.sh
   ```

2. In the UI, try:
   - "List files in current directory"
   - "Store in memory: test data"
   - "What did I just store?"

3. Watch the console for debug output showing:
   - MCP connections
   - Tool calls
   - Results

### Programmatic Test

```bash
source .venv/bin/activate
python ollama_bridge/example.py
```

This runs through several test queries and shows the output.

## Next Steps

1. **Explore Tool Combinations**: Try queries that use multiple tools
2. **Customize Configuration**: Modify `config.py` for your needs
3. **Add More MCP Servers**: Extend with additional MCP servers
4. **Build Workflows**: Create scripts that automate tasks with the bridge

## Important Notes

### Model Compatibility

Function-calling works best with these models:
- ✅ `llama3.1:8b` (Recommended)
- ✅ `llama3.1:70b`
- ✅ `qwen2.5:7b`
- ✅ `mistral-nemo`

### Performance

- First response may be slower (MCP initialization)
- Subsequent responses are faster
- Larger models = slower but more capable

### Limitations

- Max 10 conversation turns by default (configurable)
- Tools execute sequentially (not parallel)
- Some complex multi-step workflows may need iteration

## Support

For issues or questions:
1. Check `ollama_bridge/README.md` for detailed docs
2. Review logs with `--debug` flag
3. Verify MCP servers are running
4. Check Ollama model compatibility

## Summary

You now have:
✅ Ollama models with MCP tool access
✅ Beautiful Gradio chat interface
✅ File, memory, and docs capabilities
✅ Easy-to-use launcher scripts
✅ Example code for custom usage

**Enjoy your enhanced local AI! 🦙✨**
