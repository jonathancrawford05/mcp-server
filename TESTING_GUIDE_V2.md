# 🧪 Testing Guide for Fresh Bridge Fix

## Quick Start

```bash
# Restart the server
./start_ollama_bridge.sh

# Open browser to http://127.0.0.1:7860
```

## Test Suite

### ✅ Test 1: No More Event Loop Errors

**Steps:**
1. Send message: "List files in current directory"
2. Wait for response
3. Send message: "Search for mobile_synthesizer"
4. Check: Should work immediately (no error!)

**Expected Logs:**
```
INFO - Creating fresh bridge for model: llama3.1:latest
INFO - ✓ Tool calls detected: 1
INFO -   Tool 1: list_directory
...
INFO - Creating fresh bridge for model: llama3.1:latest  ← NEW BRIDGE
INFO - ✓ Tool calls detected: 1
INFO -   Tool 1: search_files
```

**Success Criteria:**
- ✅ No "Event loop is closed" errors
- ✅ Each message creates fresh bridge
- ✅ Both messages work first try

---

### ✅ Test 2: Tool Execution (Not Description)

**Steps:**
1. Send: "Find the mobile_synthesizer folder"
2. Check logs for tool calls

**Good Response:**
```
INFO - ✓ Tool calls detected: 1
INFO -   Tool 1: search_files
Response: "Found at /Users/family_crawfords/projects/..."
```

**Bad Response:**
```
WARN - ⚠️ Model is DESCRIBING tool calls instead of making them!
Response: "Let me search for that folder..." (no actual search)
```

**If Bad:**
- Try: "Use the search_files tool to find mobile_synthesizer"
- Or switch to: qwen2.5:7b

---

### ✅ Test 3: Hallucination Detection

**Steps:**
1. Send: "Where is the mobile_synthesizer folder?"
2. Check if model makes up a path

**Good Response:**
```
INFO - ✓ Tool calls detected: 1
INFO -   Tool 1: search_files
Response: "Found at [actual path from tool]"
```

**Bad Response (Hallucination):**
```
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
Response: "The folder is at /home/user/Documents/..." (fake path)
```

**If Hallucination Detected:**
```
# Option 1: Be explicit
"Use your search_files tool to find the actual location. Don't guess."

# Option 2: Request verification
"That path seems wrong. Use tools to verify."

# Option 3: Switch model
Select: qwen2.5:7b from dropdown
```

---

### ✅ Test 4: Multiple Tools in Sequence

**Steps:**
1. Send: "Find mobile_synthesizer and read its README"

**Expected Flow:**
```
Iteration 1:
  ✓ Tool calls detected: 1
    Tool 1: search_files
  Result: /path/to/mobile_synthesizer

Iteration 2:
  ✓ Tool calls detected: 1
    Tool 1: read_text_file
  Result: [README content]

Iteration 3:
  Final response: "Here's what I found in the README..."
```

**Success Criteria:**
- ✅ Model calls search_files first
- ✅ Model then calls read_text_file
- ✅ Model summarizes the content
- ✅ No hallucinated paths

---

### ✅ Test 5: Conversation History

**Steps:**
1. Send: "List files in current directory"
2. Wait for response
3. Send: "How many files are there?"

**Expected:**
- Message 2 should reference the list from message 1
- Should NOT need to call list_directory again
- History is preserved across bridge recreations

---

## Common Issues & Solutions

### Issue: Model Won't Call Tools

**Symptoms:**
```
WARN - ⚠️ Model is DESCRIBING tool calls instead of making them!
```

**Solutions:**
1. Be more explicit:
   ```
   "Use the search_files tool with pattern='X'"
   ```

2. Try different model:
   - qwen2.5:7b ⭐
   - mistral-nemo
   - command-r

3. Force verification:
   ```
   "Use your tools to verify this information"
   ```

---

### Issue: Model Hallucinates Paths

**Symptoms:**
```
ERROR - 🚨 Model is HALLUCINATING paths! It made up locations!
```

**Solutions:**
1. Explicit instruction:
   ```
   "Don't make up paths. Use search_files to find the actual location."
   ```

2. Request correction:
   ```
   "That path is incorrect. Search for the real location."
   ```

3. Switch to better model

---

### Issue: Slow Responses

**Expected Behavior:**
- ~1 second for bridge initialization
- ~10-20 seconds for model response
- ~1-2 seconds per tool call

**If Slower:**
- Check Ollama is running: `ollama list`
- Check CPU usage
- Try smaller model: llama3.2:1b

---

### Issue: Tools Not Available

**Symptoms:**
```
ERROR - Error calling tool: Tool not found
```

**Solutions:**
1. Check MCP servers running:
   ```bash
   ps aux | grep "server-filesystem"
   ps aux | grep "durandal"
   ```

2. Check logs for connection errors:
   ```
   grep "Successfully connected" logs.txt
   ```

3. Restart server:
   ```bash
   ./start_ollama_bridge.sh
   ```

---

## Performance Benchmarks

### Expected Timings:
- Bridge initialization: ~1 second
- Simple tool call: ~2-3 seconds total
- Complex query (2-3 tools): ~5-8 seconds total

### Message Timeline:
```
0s: User sends message
1s: Bridge created
1-3s: Model generates response
3-4s: Tool executes
4-6s: Model uses tool result
6s: Response displayed
```

---

## Model Comparison

### Best Performance:
```
qwen2.5:7b
- ✅ Strong function calling
- ✅ Rarely hallucinates
- ✅ Follows instructions well
- Speed: Medium

mistral-nemo
- ✅ Good function calling
- ⚠️ Occasionally verbose
- Speed: Fast

command-r
- ✅ Excellent function calling
- ✅ Very precise
- Speed: Slow (large model)
```

### Acceptable:
```
llama3.1:latest
- ⚠️ Sometimes hallucinates
- ⚠️ Sometimes describes instead of executes
- ✅ Generally works with explicit instructions
- Speed: Fast
```

### Avoid:
```
llama3.2
- ❌ Limited function calling
- ❌ Frequent hallucinations
- Speed: Fast but unreliable
```

---

## Verification Checklist

Before considering the fix successful:

- [ ] Multiple messages work without event loop errors
- [ ] Each message creates fresh bridge (see logs)
- [ ] Model calls tools instead of describing
- [ ] Model doesn't hallucinate paths
- [ ] Tool execution completes (not just planned)
- [ ] Conversation history preserved
- [ ] Cleanup happens after each message
- [ ] No resource leaks (check with `top`)

---

## Debug Commands

### Check Event Loop Issues:
```bash
grep "Event loop is closed" logs.txt
# Should be: No matches
```

### Check Tool Calls:
```bash
grep "Tool calls detected" logs.txt
# Should show tool calls for search/find queries
```

### Check Hallucinations:
```bash
grep "HALLUCINATING" logs.txt
# Check if model is making up paths
```

### Check Bridge Creation:
```bash
grep "Creating fresh bridge" logs.txt
# Should show one per message
```

### Monitor Resource Usage:
```bash
top -pid $(pgrep -f "ollama_bridge")
# Should not continuously grow
```

---

## Success Criteria Summary

✅ **Event Loop Fixed:**
- No "Event loop is closed" errors
- Messages work first try
- Fresh bridge per message

✅ **Tool Calling Fixed:**
- Model actually calls tools
- No "let me call" descriptions
- Tools execute properly

✅ **Hallucination Reduced:**
- Detection warns in logs
- Better system instructions
- Model-specific guidance

✅ **System Reliable:**
- Works across multiple messages
- Clean resource management
- Good error messages

---

**Ready to test? Start with Test 1 and work through the suite!** 🚀
