# 🧪 Ollama MCP Bridge - Setup Verification & Testing Guide

## Pre-Flight Checklist

Before testing, verify all components are properly installed:

### 1. Verify Python Environment

```bash
cd /Users/family_crawfords/projects/claude-mcp/mcp-server

# Check Python version
python --version
# Should show: Python 3.11.9 or higher

# Check virtual environment
ls -la .venv/
# Should exist with bin/, lib/, etc.

# Verify uv is installed
uv --version
```

### 2. Verify Dependencies

```bash
# Activate environment
source .venv/bin/activate

# Check critical packages
python -c "import ollama; print('✓ Ollama:', ollama.__version__)"
python -c "import gradio; print('✓ Gradio:', gradio.__version__)"
python -c "import mcp; print('✓ MCP: Installed')"
python -c "from dotenv import load_dotenv; print('✓ python-dotenv: Installed')"
```

Expected output:
```
✓ Ollama: 0.4.8 (or higher)
✓ Gradio: 5.9.1 (or higher)
✓ MCP: Installed
✓ python-dotenv: Installed
```

### 3. Verify Ollama Service

```bash
# Check if Ollama is running
curl http://localhost:11434/api/version

# Should return JSON like:
# {"version":"0.x.x"}

# If not running, start it in a separate terminal:
ollama serve

# Verify models are available
ollama list

# Pull llama3.1 if needed
ollama pull llama3.1:8b
```

### 4. Verify MCP Servers

#### 4.1 Filesystem MCP
```bash
# Check if npx is available
which npx
# Should show: /usr/local/bin/npx or similar

# Test filesystem server manually (optional)
npx -y @modelcontextprotocol/server-filesystem /Users/family_crawfords/projects/claude-mcp/mcp-server
# Should start without errors
```

#### 4.2 Durandal Memory
```bash
# Check if durandal-memory is installed
which durandal-memory
# Should show the path to durandal-memory

# Or check with:
durandal-memory --version
```

#### 4.3 Docs Server
```bash
# Make sure you have SERPER_API_KEY in .env
cat .env | grep SERPER_API_KEY
# Should show: SERPER_API_KEY=your_key_here

# Test the docs server (optional, in separate terminal)
source .venv/bin/activate
mcp dev main.py
# Should start without errors
```

## 🚀 Testing the Bridge

### Test 1: Basic Launch

```bash
# Make script executable if not already
chmod +x start_ollama_bridge.sh

# Launch the bridge
./start_ollama_bridge.sh
```

**Expected Output:**
```
🦙 Ollama MCP Bridge
=====================

✓ Activating virtual environment...
✓ Starting Ollama MCP Bridge...

INFO - 🦙 Starting Ollama MCP Bridge...
INFO - Model: llama3.1:8b
INFO - UI will be available at http://127.0.0.1:7860
INFO - Running on local URL:  http://127.0.0.1:7860
```

**What to Check:**
- ✅ No error messages
- ✅ URL is displayed
- ✅ Browser opens automatically (or can be opened manually)

### Test 2: UI Accessibility

1. Open browser to `http://localhost:7860`
2. Verify you see:
   - Title: "🦙 Ollama MCP Chat"
   - Subtitle explaining MCP capabilities
   - Model dropdown showing available models
   - Chat input box
   - Tool sidebar (may be collapsed initially)

**Screenshot Checklist:**
- [ ] UI loads without errors
- [ ] Model selector visible
- [ ] Chat interface functional
- [ ] No console errors in browser developer tools

### Test 3: Simple Chat (No Tools)

**Query:** "Hello! Can you introduce yourself?"

**Expected Behavior:**
- Response appears within 5-10 seconds
- Model introduces itself
- No tool calls made

**What to Check:**
- ✅ Response is coherent
- ✅ No error messages
- ✅ Chat history accumulates

### Test 4: Filesystem Access

#### Test 4.1: List Files
**Query:** "List all files in the current directory"

**Expected Behavior:**
- Tool call indicator appears
- Model uses `list_directory` tool
- Response includes file names from the directory
- Should see files like: `README.md`, `pyproject.toml`, `main.py`, etc.

**Debug Output to Check (in terminal):**
```
DEBUG - Tool call: list_directory
DEBUG - Arguments: {"path": "/Users/family_crawfords/projects/claude-mcp/mcp-server"}
DEBUG - Result: [FILE] README.md, [FILE] pyproject.toml, ...
```

#### Test 4.2: Read File
**Query:** "Read the contents of README.md"

**Expected Behavior:**
- Model uses `read_text_file` tool
- Response includes file content or summary
- No permission errors

#### Test 4.3: Create File
**Query:** "Create a new file called test_ollama.txt with the text 'Hello from Ollama!'"

**Expected Behavior:**
- Model uses `write_file` tool
- Confirms file creation
- File appears in directory (verify with `ls test_ollama.txt`)

**Verification:**
```bash
cat test_ollama.txt
# Should contain: Hello from Ollama!

# Cleanup
rm test_ollama.txt
```

### Test 5: Memory (Durandal) Access

#### Test 5.1: Store Memory
**Query:** "Remember that my favorite programming language is Python"

**Expected Behavior:**
- Model uses `store_memory` tool
- Confirmation message
- No errors

**Debug Output:**
```
DEBUG - Tool call: store_memory
DEBUG - Content: "User's favorite programming language is Python"
DEBUG - Memory stored successfully
```

#### Test 5.2: Retrieve Memory
**Query:** "What is my favorite programming language?"

**Expected Behavior:**
- Model uses `search_memories` tool
- Correctly retrieves "Python"
- Provides accurate answer

#### Test 5.3: Complex Memory
**Query:** "Store the following in memory: I am working on an Ollama MCP bridge project that connects local AI models with MCP servers for filesystem, memory, and docs access."

Then in a **new query:**

**Query:** "What project am I working on?"

**Expected Behavior:**
- Accurate recall of project details
- May use `search_memories` or have it in context

### Test 6: Documentation Search

#### Test 6.1: FastAPI Docs
**Query:** "Look up FastAPI routing documentation"

**Expected Behavior:**
- Model uses `get_docs` tool with library="fastapi"
- Returns relevant documentation snippets
- Includes source URLs

**Note:** Requires SERPER_API_KEY to be set in `.env`

#### Test 6.2: LangChain Docs
**Query:** "Find information about LangChain agents"

**Expected Behavior:**
- Searches LangChain documentation
- Returns relevant information about agents

### Test 7: Multi-Tool Workflow

**Query:** "Search for FastAPI middleware documentation, then create a file called middleware_example.py with a simple example"

**Expected Behavior:**
- First calls `get_docs` for FastAPI middleware
- Then calls `write_file` to create the example
- Creates file with actual code example

**Verification:**
```bash
ls middleware_example.py
cat middleware_example.py
# Should contain FastAPI middleware code

# Cleanup
rm middleware_example.py
```

### Test 8: Error Handling

#### Test 8.1: Invalid File Path
**Query:** "Read the file at /nonexistent/path/file.txt"

**Expected Behavior:**
- Error message displayed gracefully
- Model acknowledges file doesn't exist
- Doesn't crash

#### Test 8.2: Unsupported Library
**Query:** "Search documentation for Django"

**Expected Behavior:**
- Error or explanation that Django isn't supported
- Lists supported libraries

### Test 9: Model Switching

1. Change model in dropdown (e.g., from `llama3.1:8b` to `qwen2.5:7b`)
2. Ask: "What model are you?"
3. Verify response indicates new model

### Test 10: Long Conversation

Have a 5+ turn conversation mixing different tools:

1. "List Python files"
2. "Read main.py"
3. "Store in memory: main.py is the docs server entry point"
4. "Create a summary file"
5. "What did I ask you to remember?"

**Expected Behavior:**
- Context maintained across turns
- Tools work correctly throughout
- No degradation in performance

## 🧰 Advanced Testing

### Test with Debug Mode

```bash
python -m ollama_bridge.run --debug
```

**Watch for:**
- Detailed MCP connection logs
- Tool call traces
- Error stack traces if issues occur

### Test with Different Models

```bash
python -m ollama_bridge.run --model qwen2.5:7b
```

**Compare:**
- Response quality
- Tool-calling accuracy
- Speed differences

### Test Programmatically

```bash
source .venv/bin/activate
python ollama_bridge/example.py
```

**Expected Output:**
```
🦙 Ollama MCP Bridge Example
============================

Example 1: List files in current directory
--------------------------------------------------
Response: [List of files should appear here]

Example 2: Search for FastAPI documentation
--------------------------------------------------
Response: [FastAPI docs content]

Example 3: Store and retrieve memory
--------------------------------------------------
Response: [Memory confirmation and retrieval]
```

## 🔍 Troubleshooting

### Issue: "Connection refused" to Ollama

**Solution:**
```bash
# In separate terminal
ollama serve
```

### Issue: MCP tools not working

**Solution:**
```bash
# Check MCP servers individually
npx -y @modelcontextprotocol/server-filesystem .
durandal-memory --version
mcp dev main.py
```

### Issue: Gradio won't start

**Solution:**
```bash
# Check port availability
lsof -i :7860

# Use different port
python -m ollama_bridge.run --port 8080
```

### Issue: Out of memory

**Solution:**
- Use smaller model: `llama3.1:8b` instead of `70b`
- Close other applications
- Restart Ollama service

### Issue: Slow responses

**Causes:**
- First request initializes MCP connections (slower)
- Large models take longer
- Tool calls add latency

**Solutions:**
- Use smaller, faster model
- Subsequent requests will be faster
- Ensure Ollama has adequate resources

## 📊 Performance Benchmarks

Expected response times (approximate):

| Scenario | Expected Time |
|----------|--------------|
| Simple chat (no tools) | 2-5 seconds |
| Single tool call | 5-10 seconds |
| Multiple tool calls | 10-20 seconds |
| Documentation search | 10-15 seconds |
| First request (initialization) | 10-15 seconds |

## ✅ Success Criteria

Your setup is working correctly if:

- [x] All dependency checks pass
- [x] Ollama service is accessible
- [x] MCP servers initialize without errors
- [x] UI loads and is accessible
- [x] Simple chat works (Test 3)
- [x] At least one tool from each category works:
  - [ ] Filesystem (Test 4)
  - [ ] Memory (Test 5)
  - [ ] Docs (Test 6)
- [x] Multi-tool workflow succeeds (Test 7)
- [x] Errors handled gracefully (Test 8)

## 🎉 Next Steps

Once all tests pass:

1. **Explore**: Try complex queries combining multiple tools
2. **Customize**: Edit `ollama_bridge/config.py` for your needs
3. **Extend**: Add more MCP servers or tools
4. **Build**: Create workflows for your specific use cases
5. **Share**: Document your findings and use cases

## 📝 Test Results Template

Use this to track your testing:

```markdown
## Test Results - [Date]

### Environment
- OS: macOS / Linux / Windows
- Python: 3.11.x
- Ollama version: x.x.x
- Model: llama3.1:8b

### Test Results
- [ ] Test 1: Basic Launch - PASS / FAIL
- [ ] Test 2: UI Accessibility - PASS / FAIL
- [ ] Test 3: Simple Chat - PASS / FAIL
- [ ] Test 4.1: List Files - PASS / FAIL
- [ ] Test 4.2: Read File - PASS / FAIL
- [ ] Test 4.3: Create File - PASS / FAIL
- [ ] Test 5.1: Store Memory - PASS / FAIL
- [ ] Test 5.2: Retrieve Memory - PASS / FAIL
- [ ] Test 6.1: FastAPI Docs - PASS / FAIL
- [ ] Test 7: Multi-Tool - PASS / FAIL
- [ ] Test 8: Error Handling - PASS / FAIL

### Notes
[Any observations, issues, or interesting findings]

### Performance
- Average response time: X seconds
- Memory usage: X MB
- Any bottlenecks: [Description]
```

---

**Ready to test? Start with the Pre-Flight Checklist and work your way through each test!** 🚀
