#!/usr/bin/env python3
"""
Quick test for cleanup fix
"""
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ollama_bridge.bridge import create_bridge

# Simpler logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)

async def test_cleanup():
    """Test that cleanup works without errors"""
    print("\n🧪 Testing cleanup fix...")
    
    # Create and use bridge
    bridge = await create_bridge()
    response = await bridge.chat("Hello!")
    print(f"✓ Chat works: {response[:50]}...")
    
    # Clean up - should not throw errors now
    await bridge.cleanup()
    print("✓ Cleanup completed successfully!\n")

if __name__ == "__main__":
    asyncio.run(test_cleanup())
