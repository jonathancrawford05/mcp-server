#!/usr/bin/env python3
"""
Quick test script for Ollama MCP Bridge
Tests the bridge without the UI to identify issues
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ollama_bridge.bridge import create_bridge
from ollama_bridge.config import BridgeConfig

# Setup detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def test_bridge():
    """Test the bridge with a simple query"""
    print("=" * 60)
    print("Testing Ollama MCP Bridge")
    print("=" * 60)
    
    try:
        # Create and initialize bridge
        print("\n1. Creating bridge...")
        config = BridgeConfig.default()
        print(f"   Model: {config.ollama_model}")
        print(f"   MCP Servers: {len(config.mcp_servers)}")
        
        bridge = await create_bridge(config)
        print("   ✓ Bridge created and initialized")
        
        # List available tools
        print("\n2. Available tools:")
        tools = bridge.list_available_tools()
        for tool in tools:
            desc = bridge.get_tool_description(tool)
            print(f"   • {tool}: {desc[:60]}...")
        print(f"   Total: {len(tools)} tools")
        
        # Test a simple query
        print("\n3. Testing simple query (no tools)...")
        response = await bridge.chat("Hello! Introduce yourself briefly.")
        print(f"   Response: {response[:200]}...")
        print("   ✓ Simple query works")
        
        # Test a query that uses tools
        print("\n4. Testing tool-using query...")
        response = await bridge.chat("List the files in the current directory")
        print(f"   Response length: {len(response)} characters")
        print(f"   Response preview: {response[:300]}...")
        print("   ✓ Tool query works")
        
        # Cleanup
        print("\n5. Cleaning up...")
        await bridge.cleanup()
        print("   ✓ Cleanup complete")
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        logger.error("Test failed", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(test_bridge())
