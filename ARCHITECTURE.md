# 🏗️ Ollama MCP Bridge Architecture

## Overview

The Ollama MCP Bridge connects local Ollama models with Model Context Protocol (MCP) servers, enabling AI models to use tools like filesystem access, memory storage, and documentation search through a Gradio web interface.

## System Components

### 1. Bridge Core (`ollama_bridge/bridge.py`)

**Purpose:** Orchestrates communication between Ollama and MCP servers.

**Key Features:**
- Fresh bridge initialization per message (prevents event loop issues)
- Iterative tool calling loop (up to 10 iterations)
- Enhanced system instructions to prevent hallucinations
- Detection and warnings for model misbehavior

**Architecture Decision:** Each chat message creates a new bridge instance to avoid `OllamaAsyncClient` binding to closed event loops. Trade-off: +1s initialization overhead for guaranteed reliability.

### 2. MCP Manager (`ollama_bridge/mcp_manager.py`)

**Purpose:** Manages connections to multiple MCP servers.

**Connected Servers:**
- **Filesystem**: File operations in project directory
- **Durandal Memory**: Persistent memory across sessions
- **Docs**: Documentation search for popular libraries

**Responsibilities:**
- Establish stdio connections to MCP servers
- Convert MCP tool schemas to Ollama function format
- Route tool calls to appropriate servers
- Handle tool execution and results

### 3. UI Layer (`ollama_bridge/ui.py`)

**Purpose:** Gradio-based web interface for chat interaction.

**Architecture:**
- Runs async operations in separate threads with dedicated event loops
- Creates fresh bridge for each message
- Maintains conversation history
- Provides model selection and tool visibility

**Threading Model:**
```
User Message → New Thread → New Event Loop → Fresh Bridge → Execute → Cleanup → Close Loop
```

### 4. Configuration (`ollama_bridge/config.py`)

**Purpose:** Centralized configuration management.

**Key Settings:**
- Ollama model selection
- MCP server configurations
- Conversation parameters (max_turns, temperature)

## Data Flow

```
┌─────────────┐
│   User UI   │
│  (Gradio)   │
└──────┬──────┘
       │ 1. Chat message
       ▼
┌─────────────────┐
│  BridgeUI       │
│  (ui.py)        │
└──────┬──────────┘
       │ 2. Create fresh bridge
       ▼
┌─────────────────┐
│  OllamaMCPBridge│
│  (bridge.py)    │
└──────┬──────────┘
       │ 3. Build messages + system prompt
       ▼
┌─────────────────┐
│  Ollama Model   │
│  (via API)      │
└──────┬──────────┘
       │ 4. Returns response + tool calls
       ▼
┌─────────────────┐
│  MCP Manager    │
│  (mcp_manager)  │
└──────┬──────────┘
       │ 5. Execute tools on MCP servers
       ▼
┌─────────────────┐
│  MCP Servers    │
│  (filesystem,   │
│   memory, docs) │
└──────┬──────────┘
       │ 6. Tool results
       │
       ▼
  (Loop back to Ollama with results)
  (Continue until done or max_turns)
```

## Key Design Patterns

### Fresh Bridge Pattern

**Problem:** `OllamaAsyncClient` binds to specific event loop. Reusing bridge across threads caused "Event loop is closed" errors.

**Solution:** Create new bridge instance for each message.

**Implementation:**
```python
async def _create_fresh_bridge(model):
    config = BridgeConfig.default()
    config.ollama_model = model
    bridge = await create_bridge(config)
    return bridge

async def _chat_async(message, history, model):
    bridge = await self._create_fresh_bridge(model)
    try:
        result = await bridge.chat(message, history)
        return result
    finally:
        await bridge.cleanup()
```

### Anti-Hallucination System Prompt

**Problem:** Models would fabricate file paths instead of using search tools.

**Solution:** Explicit 8-rule system prompt with examples:

1. NEVER make up paths
2. NEVER return info you don't have
3. "find" → use search_files immediately
4. "list" → use list_directory immediately
5. "read" → use read_text_file immediately
6. DON'T describe → JUST DO
7. Use function calling, not JSON examples
8. Don't know? → Use tools, NEVER GUESS

**Detection:** Logs warnings when model describes instead of executes or hallucinates paths.

### Iterative Tool Execution

**Pattern:** Multi-turn conversation loop allowing models to:
1. Call a tool
2. Receive results
3. Call another tool based on results
4. Continue until task complete or max_turns reached

**Configuration:** `max_turns: 10` allows complex multi-step operations.

## Tool Schema Conversion

MCP tools use JSON Schema, Ollama expects a specific function calling format:

```python
# MCP Schema
{
  "name": "search_files",
  "description": "Search for files",
  "inputSchema": {
    "type": "object",
    "properties": {
      "pattern": {"type": "string"}
    }
  }
}

# Converted to Ollama Format
{
  "type": "function",
  "function": {
    "name": "search_files",
    "description": "Search for files",
    "parameters": {
      "type": "object",
      "properties": {
        "pattern": {"type": "string"}
      },
      "required": ["pattern"]
    }
  }
}
```

## Error Handling

### Bridge Level
- Tool execution failures return error messages to model
- Model can adapt and retry with different approach
- Max iteration limit prevents infinite loops

### UI Level
- Exceptions caught and displayed to user
- Bridge cleanup in finally blocks
- Thread timeout protection (5 minutes)

## Model Recommendations

**Best Performance:**
- **gpt-oss:20b** ⭐ - Excellent tool calling, intelligent responses
- **qwen2.5:7b** ⭐ - Strong function calling, rarely hallucinates
- **mistral-nemo** - Good balance of speed and accuracy

**Acceptable:**
- **llama3.1** - Works with explicit instructions, may hallucinate

## Performance Characteristics

**Per Message:**
- Bridge initialization: ~1 second
- Model inference: ~2-5 seconds per turn
- Tool execution: ~0.1-1 second per tool
- Total: ~4-15 seconds depending on complexity

**Resource Usage:**
- Each message: Fresh bridge + event loop
- MCP connections: Reestablished per message
- Memory: Minimal accumulation (cleanup after each message)

## Extension Points

### Adding New MCP Servers

1. Add server config to `config.py`:
```python
MCPServerConfig(
    name="new_server",
    command="npx",
    args=["-y", "@org/mcp-server-name"]
)
```

2. MCP Manager automatically:
   - Connects to server
   - Loads available tools
   - Converts schemas
   - Routes tool calls

### Custom Models

Change model in UI dropdown or set default in `config.py`:
```python
ollama_model: str = "gpt-oss:20b"
```

### Conversation Tuning

Adjust in `config.py`:
```python
max_turns: int = 10        # Max tool calling iterations
temperature: float = 0.7    # Model creativity
```

## Security Considerations

### Network Exposure

**Default Configuration (Secure):**
```env
UI_HOST=127.0.0.1    # Localhost only - NOT exposed to network
UI_PORT=7860
OLLAMA_BASE_URL=http://localhost:11434  # Localhost only
```

**Security Model:**
- UI binds to `127.0.0.1` by default (localhost only)
- Ollama runs on `localhost:11434` (localhost only)
- No network exposure without explicit configuration
- MCP servers communicate via stdio (no network ports)

**Warning System:**
If you change `UI_HOST` to `0.0.0.0` (all interfaces), the system logs warnings:
```
⚠️  WARNING: Binding to 0.0.0.0 exposes the UI to your network!
⚠️  This allows anyone on your network to access the UI.
⚠️  Use 127.0.0.1 for localhost-only access (recommended).
```

### Configuration Security

All sensitive configuration is in `.env` (not committed to git):
- API keys (Serper)
- Host/port bindings
- Model selection
- Bridge parameters

**Best Practices:**
1. ✅ Keep `UI_HOST=127.0.0.1` for local-only access
2. ✅ Use `.env` for configuration (never hardcode)
3. ✅ Never commit `.env` to version control
4. ⚠️ Only use `0.0.0.0` binding if absolutely necessary
5. ⚠️ If using `--share` flag, you're creating a public Gradio link

### Filesystem Server

**Filesystem Server:**
- Sandboxed to project directory
- No access outside allowed paths
- All operations logged

**Memory Server:**
- Local SQLite database
- No network access
- Project-scoped storage

**Model Access:**
- Local Ollama instance only
- No external API calls
- User's choice of model

## Monitoring & Debugging

**Logs Show:**
- Bridge lifecycle (creation, cleanup)
- Tool call detection and execution
- Model misbehavior warnings (hallucinations, descriptions)
- Error stack traces

**Key Log Patterns:**
```
INFO - Creating fresh bridge for model: gpt-oss:20b
INFO - ✓ Tool calls detected: 2
INFO -   Tool 1: search_files
INFO -   Tool 2: read_text_file
WARN - ⚠️ Model is DESCRIBING tool calls instead of making them!
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
```

## Future Enhancements

Potential improvements:
- Connection pooling for MCP servers
- Bridge caching with proper lifecycle management
- Streaming responses for real-time feedback
- Tool usage analytics and optimization
- Multi-user session management

---

**Current Version:** v1.0 (Fresh Bridge Architecture)  
**Last Updated:** October 13, 2025
