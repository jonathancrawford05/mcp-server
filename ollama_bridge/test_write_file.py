#!/usr/bin/env python3
"""
Test tool calling specifically
"""
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ollama_bridge.bridge import create_bridge

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)

async def test_write_file():
    """Test write_file tool specifically"""
    print("\n🧪 Testing write_file tool...")
    
    bridge = await create_bridge()
    
    # First check if tool is available
    tools = bridge.list_available_tools()
    if 'write_file' in tools:
        print(f"✓ write_file tool is available")
        desc = bridge.get_tool_description('write_file')
        print(f"  Description: {desc[:100]}...")
    else:
        print("❌ write_file tool NOT found!")
        return
    
    # Test the query
    print("\n📝 Testing query: Create a file called test.txt with 'Hello World'")
    response = await bridge.chat("Use the write_file tool to create a new file called test.txt with the content 'Hello World'")
    
    print(f"\n✓ Response: {response[:500]}")
    
    # Check if file was created
    import os
    if os.path.exists("test.txt"):
        with open("test.txt") as f:
            content = f.read()
        print(f"✓ File created! Content: {content}")
        os.remove("test.txt")
    else:
        print("❌ File was NOT created")
    
    await bridge.cleanup()

if __name__ == "__main__":
    asyncio.run(test_write_file())
