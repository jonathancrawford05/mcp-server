"""
Example: Basic Ollama MCP Bridge Usage

This example demonstrates how to use the Ollama MCP Bridge programmatically
without the UI.
"""
import asyncio
import logging

from ollama_bridge import OllamaMCPBridge, BridgeConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


async def main():
    """Example usage of the Ollama MCP Bridge"""
    
    # Create configuration
    config = BridgeConfig.default()
    config.ollama_model = "llama3.1:8b"
    
    print("🦙 Initializing Ollama MCP Bridge...")
    print(f"Model: {config.ollama_model}\n")
    
    # Create and initialize bridge
    async with OllamaMCPBridge(config) as bridge:
        
        # Show available tools
        tools = bridge.list_available_tools()
        print(f"📋 Available tools: {', '.join(tools)}\n")
        
        # Example conversations
        examples = [
            "List the files in the current directory",
            "Store in memory: My favorite programming language is Python",
            "What is my favorite programming language?",
        ]
        
        conversation_history = []
        
        for question in examples:
            print(f"👤 User: {question}")
            
            # Get response
            response = await bridge.chat(
                message=question,
                history=conversation_history
            )
            
            print(f"🤖 Assistant: {response}\n")
            
            # Update history
            conversation_history.append({"role": "user", "content": question})
            conversation_history.append({"role": "assistant", "content": response})
            
            # Small delay for readability
            await asyncio.sleep(1)
        
        print("✅ Example complete!")


if __name__ == "__main__":
    asyncio.run(main())
