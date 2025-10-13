# 🔧 Event Loop Fix v2 - Fresh Bridge Approach

## Date: October 13, 2025

## Problem Analysis

After attempting async-first approach, discovered Gradio doesn't handle async functions reliably for our use case. Reverted to threading but with a crucial fix.

### Root Cause Identified

```python
# The Problem:
Thread 1: Creates event loop A → Creates OllamaAsyncClient bound to loop A
Thread 1: Completes → Closes loop A
Thread 2: Tries to reuse OllamaAsyncClient → ERROR: Event loop is closed

# Why it happens:
OllamaAsyncClient (httpx internally) binds to specific event loop
When loop closes, client becomes permanently unusable
Reusing bridge = reusing dead client = runtime error
```

## Solution: Fresh Bridge Per Message

**Trade-off:** Speed for reliability
- Each message creates a fresh bridge (~1 second overhead)
- But **always works** - no event loop errors
- Clean separation between requests

## Changes Made

### 1. ui.py - Don't Persist Bridge

**Before:**
```python
def _initialize_bridge(model):
    if self.bridge exists and same_model and same_thread:
        return self.bridge  # Reuse - BREAKS on thread 2!
```

**After:**
```python
async def _create_fresh_bridge(model):
    """Create a fresh bridge in the current event loop"""
    bridge = await create_bridge(config)
    return bridge  # Always fresh, always works

async def _chat_async(message, messages, model):
    bridge = await self._create_fresh_bridge(model)
    try:
        result = await bridge.chat(message, messages)
        return result
    finally:
        await bridge.cleanup()  # Clean up after each use
```

### 2. bridge.py - Anti-Hallucination System Message

**The Hallucination Problem:**
```
User: "Find mobile_synthesizer folder"
Model: "The folder is at /home/user/Documents/machine_learning/mobile_synthesizer"
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                           COMPLETELY MADE UP - never used search_files!
```

**Solution - Explicit Rules:**
```python
system_message = (
    "🚨 CRITICAL RULES - FOLLOW EXACTLY:\n"
    "1. NEVER make up or guess file paths, directories, or locations\n"
    "2. NEVER return information you don't have - ALWAYS use tools first\n"
    "3. When asked to 'find' or 'locate' something, IMMEDIATELY use search_files\n"
    "4. When asked to 'list' files, IMMEDIATELY use list_directory\n"
    "5. When asked to 'read' a file, IMMEDIATELY use read_text_file\n"
    "6. DO NOT describe what you 'will' do - JUST DO IT by calling functions\n"
    "7. DO NOT show example JSON - USE the actual function calling mechanism\n"
    "8. If you don't know something, use tools to find out - NEVER GUESS\n\n"
    
    "Example: User says 'find mobile_synthesizer folder'\n"
    "❌ WRONG: 'The folder is at /home/user/...' (guessing)\n"
    "✅ RIGHT: Call search_files with pattern='mobile_synthesizer'\n\n"
    
    "REMEMBER: If you make up paths or information instead of using tools, "
    "you are providing INCORRECT information to the user!"
)
```

### 3. bridge.py - Hallucination Detection

**Added detection for two failure modes:**

**A) Describing Instead of Executing:**
```python
suspicious_phrases = [
    "let me call", "i will call", "calling the",
    "i would", "i could", "let me search"
]

if any(phrase in content_lower for phrase in suspicious_phrases):
    logger.warning("⚠️ Model is DESCRIBING tool calls instead of making them!")
```

**B) Making Up Paths:**
```python
hallucination_indicators = [
    "/home/user/", "/Users/user/",
    "Documents/machine_learning", 
    "/local/directories/"
]

if any(indicator in content for indicator in hallucination_indicators):
    logger.error("🚨 Model is HALLUCINATING paths! It made up locations!")
    logger.error("Consider trying a different model (qwen2.5:7b, mistral-nemo)")
```

## How It Works Now

### Message Flow:
```
User Message
  ↓
New Thread + Event Loop Created
  ↓
Fresh Bridge Created (1s overhead)
  ├─ New OllamaAsyncClient
  ├─ Connect to MCP servers
  └─ Load tools
  ↓
Bridge.chat() called with message
  ├─ Iteration 1: Model calls tool
  ├─ Iteration 2: Model calls tool
  └─ Iteration 3: Model provides answer
  ↓
Bridge.cleanup() called
  ├─ Close MCP connections
  └─ Clean up resources
  ↓
Event Loop Closed
  ↓
Response Returned
```

### No More Event Loop Errors:
```
Message 1:
  create_thread → create_loop → create_bridge → execute → cleanup → close_loop ✅

Message 2:
  create_thread → create_loop → create_bridge → execute → cleanup → close_loop ✅

Message 3:
  create_thread → create_loop → create_bridge → execute → cleanup → close_loop ✅
```

## Expected Behavior

### Successful Tool Usage:
```bash
User: "Search for mobile_synthesizer folder"

Log Output:
INFO - Creating fresh bridge for model: llama3.1:latest
INFO - Fresh bridge created for model: llama3.1:latest
INFO - Iteration 1/10
INFO - ✓ Tool calls detected: 1
INFO -   Tool 1: search_files
INFO - Tool result length: 245
INFO - Iteration 2/10
INFO - Final response: "I found mobile_synthesizer at /Users/family_crawfords/projects/..."
```

### Hallucination Detection:
```bash
User: "Find mobile_synthesizer"
Model: "The folder is at /home/user/Documents/..."

Log Output:
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
ERROR - The model should have used tools to find actual paths.
ERROR - Consider trying a different model (qwen2.5:7b, mistral-nemo)
```

## Testing

### Test 1: Multiple Messages (No Event Loop Errors)
```bash
./start_ollama_bridge.sh

Message 1: "List files in current directory"
→ Should work ✅
→ Log: "Creating fresh bridge"

Message 2: "Search for mobile_synthesizer"
→ Should work immediately (no error!) ✅
→ Log: "Creating fresh bridge"

Message 3: "Read that file"
→ Should work immediately ✅
→ Log: "Creating fresh bridge"
```

### Test 2: Tool Usage Detection
```bash
User: "Find the mobile_synthesizer folder"

Good Response (uses tools):
✓ Tool calls detected: 1
✓ Tool 1: search_files
Result: "Found at /Users/family_crawfords/projects/..."

Bad Response (hallucinates):
🚨 Model is HALLUCINATING paths!
Result: "The folder is at /home/user/..." (made up!)
```

### Test 3: Force Tool Usage
```bash
If model hallucinates, be more explicit:

User: "Use the search_files tool to find mobile_synthesizer"
→ More likely to trigger actual tool call

Or try different model:
Select: qwen2.5:7b (better function calling)
```

## Files Modified

1. **ollama_bridge/ui.py**
   - Removed bridge persistence logic
   - Added `_create_fresh_bridge()` method
   - Each message gets fresh bridge + cleanup

2. **ollama_bridge/bridge.py**
   - Enhanced system message with 8 critical rules
   - Added examples of right vs wrong behavior
   - Detection for description vs execution
   - Detection for path hallucination

## Trade-offs

### Pros:
✅ No more event loop errors
✅ Clean separation between requests
✅ Reliable tool execution
✅ Better error messages
✅ Detects model misbehavior

### Cons:
❌ ~1 second overhead per message (bridge initialization)
❌ More resource usage (create/destroy each time)

**Decision:** Reliability > Speed for this use case

## Model-Specific Notes

### Good Function Calling:
- **qwen2.5:7b** ⭐ Best choice
- **mistral-nemo** ⭐ Good
- **command-r** ⭐ Good

### Struggles with Function Calling:
- **llama3.1** ⚠️ Sometimes hallucinates
- **llama3.2** ⚠️ Limited function calling

### Workarounds for Struggling Models:
1. Be more explicit: "Use the search_files tool..."
2. Tell it to verify: "Use your tools to check..."
3. Switch to a better model

## When Model Still Hallucinates

### Detection in Logs:
```
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
```

### User Response Options:

**Option 1 - Be More Explicit:**
```
User: "Use the search_files tool with pattern='mobile_synthesizer' 
       to actually search for this folder. Don't guess."
```

**Option 2 - Request Verification:**
```
User: "Your previous response seems incorrect. 
       Use your tools to verify the actual location."
```

**Option 3 - Switch Models:**
```
Select: qwen2.5:7b from dropdown
Try again with same question
```

## Summary

**Previous Approach:**
- Tried to persist bridge across threads
- OllamaAsyncClient bound to closed event loop
- Event loop errors on message 2+

**Current Approach:**
- Fresh bridge for every message
- Clean event loop lifecycle
- 1 second overhead but always works

**Anti-Hallucination:**
- 8 critical rules in system message
- Examples of right vs wrong
- Detection and warnings in logs
- Model-specific recommendations

**Result:** Reliable, debuggable system with clear error messages! 🎉

---

*Generated: October 13, 2025*
*Fix Type: Fresh Bridge + Anti-Hallucination*
