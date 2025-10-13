# 🔧 Multi-Message Event Loop & Tool Execution Fix

## 🐛 Issues Identified from Screenshots

### Issue 1: Event Loop Error Between Messages ❌
**Symptom:** "Error in iteration 1: Event loop is closed" appears BETWEEN user messages
**Impact:** User must send each message TWICE - once fails, second succeeds
**Root Cause:** Each message creates a new thread + event loop, bridge can't persist

### Issue 2: Model Plans But Doesn't Execute ❌  
**Symptom:** Model says "Let's call these functions" and shows JSON, but never executes
**Impact:** Stops at 2 iterations, tools never actually called
**Root Cause:** Model generating TEXT about tool calls instead of actual function calls

## ✅ Fixes Applied

### Fix 1: Bridge Persistence Across Messages

**Problem:** Every message created a new thread, so bridge couldn't persist.

```python
# BEFORE (broken):
def chat():
    run_async_in_thread()  # NEW thread every time
    # Bridge dies when thread ends

# AFTER (fixed):  
def _initialize_bridge():
    # Check thread ID - reuse bridge if same thread
    if (bridge exists AND same_model AND same_thread_id):
        return existing_bridge  # Reuse!
    else:
        create_new_bridge
```

**Key Changes:**
- Track `_bridge_thread_id` to know which thread owns the bridge
- Reuse bridge when called from same thread
- Only recreate when model changes OR different thread

### Fix 2: Stronger Tool Usage Instructions

**Problem:** Model was explaining what it WOULD do instead of actually doing it.

**Solution:** Enhanced system message:

```python
system_message = (
    "You are a helpful AI assistant with access to 28 powerful tools. "
    "IMPORTANT: When a user asks you to do something, you MUST use the "
    "appropriate tools immediately. Do NOT explain what you would do or "
    "show example JSON - actually call the tools using function calling."
)
```

**Key Points:**
- Explicitly says "MUST use tools immediately"
- Says "Do NOT explain" - tells model not to generate text about tool calls  
- Lists specific tool categories (read/write files, search, memory)

### Fix 3: Enhanced Tool Call Logging

**Problem:** Couldn't see if tool calls were actually detected.

**Solution:** Added detailed logging:

```python
logger.info(f"✓ Tool calls detected: {len(tool_calls)}")
for i, tc in enumerate(tool_calls):
    logger.info(f"  Tool {i+1}: {tc.get('function', {}).get('name')}")
```

**Now you'll see:**
```
✓ Tool calls detected: 2
  Tool 1: search_files  
  Tool 2: read_text_file
```

## 🔍 Understanding the Issues

### Why Event Loop Closed Between Messages

```
Message 1:
  ├─ create_new_thread(A) + event_loop(A)
  ├─ create_bridge in loop(A)
  ├─ execute tools
  ├─ return response
  └─ close loop(A), end thread(A)

Message 2:
  ├─ create_new_thread(B) + event_loop(B)  ← NEW thread!
  ├─ try to use bridge from loop(A) ❌
  └─ ERROR: Event loop is closed
```

**Fix:** Check if same thread, reuse bridge if possible.

### Why Model Stopped at 2 Iterations

The model was generating this in its response:
```json
{"name": "search_files", "parameters": {...}}
```

But this is just TEXT in the response! Not actual function calling.

Actual function calls look like:
```python
response.message.tool_calls = [
    {"function": {"name": "search_files", "arguments": {...}}}
]
```

The model needs to understand the difference between:
- **Describing** what to do (text)
- **Actually doing** it (function calls)

## 📊 Expected Behavior After Fix

### Conversation Flow:
```
User: "Search for mobile_synthesizer"
  ↓
System: "You MUST use tools immediately, don't explain"
  ↓
Iteration 1: Model calls search_files
  ✓ Tool calls detected: 1
  ✓ Tool 1: search_files
  ↓
Iteration 2: Model calls read_text_file
  ✓ Tool calls detected: 1
  ✓ Tool 2: read_text_file  
  ↓
Iteration 3: Model provides summary
  Final response: "Here's what I found..."
```

### Logs You Should See:
```
INFO - UI: Received message: search...
INFO - Reusing existing bridge for model llama3.1:latest ← Bridge persists!
INFO - Iteration 1/10
INFO - ✓ Tool calls detected: 1 ← Actually detected!
INFO -   Tool 1: search_files
INFO - Tool call: search_files
INFO - Tool result length: 1234
INFO - Iteration 2/10
INFO - ✓ Tool calls detected: 1
INFO -   Tool 2: read_text_file
INFO - Tool result length: 5678
INFO - Iteration 3/10
INFO - Final response (no tool calls): Here's the summary...
```

## 🧪 Testing

### Test 1: Multi-Message Conversation

```
Message 1: "List files in current directory"
→ Should work without errors

Message 2: "Now search for mobile_synthesizer"  
→ Should work WITHOUT needing to send twice
→ Should see "Reusing existing bridge" in logs
```

### Test 2: Tool Execution

```
Message: "Find the mobile_synthesizer folder and read its README"

Expected logs:
- ✓ Tool calls detected: 1 (search_files)
- Tool result: /path/to/mobile_synthesizer
- ✓ Tool calls detected: 1 (read_text_file)  
- Tool result: README content
- Final response: Summary of README
```

## ⚠️ Known Limitations

### Model-Specific Issues

Some Ollama models (including llama3.1) sometimes:
- Generate text about tools instead of calling them
- Need very explicit instructions
- May require fine-tuning for better function calling

**If model still doesn't call tools:**
1. Try a different model: `qwen2.5:7b` or `mistral-nemo`
2. Be more explicit: "Use the search_files tool to find..."
3. Check model supports function calling: `ollama show <model>`

### Thread Safety

- Bridge persists per-thread
- If Gradio uses multiple threads, you might see multiple bridges
- This is okay - each thread gets its own bridge

## 🚀 Next Steps

1. **Restart UI**: `./start_ollama_bridge.sh`
2. **Test multi-message**: Send 2-3 messages in a row
3. **Watch logs**: Look for "Reusing existing bridge" and "✓ Tool calls detected"
4. **Verify no errors**: No "Event loop is closed" between messages
5. **Check iterations**: Should see 3+ iterations for complex queries

## 🐛 Debugging

If issues persist:

```bash
# Check what the model actually returns
grep "Full assistant message" logs.txt

# Check if tools are detected
grep "Tool calls detected" logs.txt

# Check thread reuse
grep "Reusing existing bridge" logs.txt

# Check for event loop errors
grep "Event loop is closed" logs.txt
```

---

**These fixes address both the technical (event loop persistence) and behavioral (model tool usage) issues!** 🎉
