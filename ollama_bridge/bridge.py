"""
Ollama MCP Bridge - Main bridge implementation connecting Ollama with MCP servers
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
import json

from ollama import AsyncClient as OllamaAsyncClient

from .config import BridgeConfig
from .mcp_manager import MCPManager

logger = logging.getLogger(__name__)


class OllamaMCPBridge:
    """
    Bridge between Ollama models and MCP servers.
    
    This class orchestrates communication between Ollama's function-calling
    capable models and MCP servers, enabling local AI models to use tools
    like filesystem access, memory storage, and documentation search.
    """
    
    def __init__(self, config: Optional[BridgeConfig] = None):
        """
        Initialize the Ollama MCP Bridge
        
        Args:
            config: Bridge configuration. If None, uses default config.
        """
        self.config = config or BridgeConfig.default()
        self.ollama = OllamaAsyncClient(host=self.config.ollama_base_url)
        self.mcp_manager = MCPManager()
        self._initialized = False
    
    async def initialize(self):
        """Initialize MCP connections"""
        if self._initialized:
            logger.warning("Bridge already initialized")
            return
        
        logger.info("Initializing Ollama MCP Bridge...")
        logger.info(f"Ollama model: {self.config.ollama_model}")
        logger.info(f"Ollama URL: {self.config.ollama_base_url}")
        
        # Connect to all MCP servers
        await self.mcp_manager.connect_all(self.config.mcp_servers)
        
        # Log available tools
        tool_names = self.mcp_manager.list_tools()
        logger.info(f"Available tools: {', '.join(tool_names)}")
        
        self._initialized = True
        logger.info("Bridge initialization complete!")
    
    async def chat(
        self, 
        message: str, 
        history: Optional[List[Dict[str, str]]] = None,
        stream: bool = False
    ) -> str:
        """
        Send a message to Ollama and handle any tool calls
        
        Args:
            message: User message
            history: Conversation history (list of dicts with 'role' and 'content')
            stream: Whether to stream the response
            
        Returns:
            Assistant's response text
        """
        if not self._initialized:
            await self.initialize()
        
        try:
            # Build messages list with system message
            messages = []
            
            # Add system message about available tools
            tool_names = self.mcp_manager.list_tools()
            system_message = (
                f"You are a helpful AI assistant with access to {len(tool_names)} powerful tools.\n\n"
                f"🚨 CRITICAL RULES - FOLLOW EXACTLY:\n"
                f"1. NEVER make up or guess file paths, directories, or locations\n"
                f"2. NEVER return information you don't have - ALWAYS use tools first\n"
                f"3. When asked to 'find' or 'locate' something, IMMEDIATELY use search_files\n"
                f"4. When asked to 'list' files, IMMEDIATELY use list_directory\n"
                f"5. When asked to 'read' a file, IMMEDIATELY use read_text_file\n"
                f"6. DO NOT describe what you 'will' do - JUST DO IT by calling functions\n"
                f"7. DO NOT show example JSON - USE the actual function calling mechanism\n"
                f"8. If you don't know something, use tools to find out - NEVER GUESS\n\n"
                f"Available tools:\n"
                f"- search_files: Find files by name pattern\n"
                f"- list_directory: List contents of a directory\n"
                f"- read_text_file: Read file contents\n"
                f"- write_file: Create or overwrite a file\n"
                f"- store_memory: Remember information\n"
                f"- search_memories: Recall stored information\n"
                f"- get_docs: Search documentation\n\n"
                f"Example: User says 'find mobile_synthesizer folder'\n"
                f"❌ WRONG: 'The folder is at /home/user/...' (guessing)\n"
                f"✅ RIGHT: Call search_files with pattern='mobile_synthesizer'\n\n"
                f"REMEMBER: If you make up paths or information instead of using tools, "
                f"you are providing INCORRECT information to the user!"
            )
            messages.append({"role": "system", "content": system_message})
            
            # Add conversation history
            if history:
                messages.extend(history)
            
            # Add current message
            messages.append({"role": "user", "content": message})
            
            # Get tools in Ollama format
            tools = self.mcp_manager.get_ollama_tools()
            logger.info(f"Available tools for this chat: {len(tools)}")
            
            # Main conversation loop
            max_iterations = self.config.max_turns
            iteration = 0
            
            while iteration < max_iterations:
                iteration += 1
                logger.info(f"Iteration {iteration}/{max_iterations}")
                
                try:
                    # Call Ollama
                    logger.debug(f"Calling Ollama with {len(messages)} messages")
                    response = await self.ollama.chat(
                        model=self.config.ollama_model,
                        messages=messages,
                        tools=tools if tools else None,
                        options={
                            "temperature": self.config.temperature
                        }
                    )
                    
                    logger.debug(f"Got response: {type(response)}")
                    
                    # Handle different response formats
                    if hasattr(response, 'message'):
                        assistant_message = response.message
                        if hasattr(assistant_message, 'model_dump'):
                            assistant_message = assistant_message.model_dump()
                        elif not isinstance(assistant_message, dict):
                            assistant_message = {"role": "assistant", "content": str(assistant_message)}
                    elif isinstance(response, dict):
                        assistant_message = response.get("message", {})
                    else:
                        logger.error(f"Unexpected response type: {type(response)}")
                        return "Error: Unexpected response format from Ollama"
                    
                    # Ensure assistant_message is a dict
                    if not isinstance(assistant_message, dict):
                        logger.error(f"assistant_message is not a dict: {type(assistant_message)}")
                        assistant_message = {"role": "assistant", "content": str(assistant_message)}
                    
                    messages.append(assistant_message)
                    logger.debug(f"Assistant message: {assistant_message.get('content', '')[:100]}...")
                    
                    # Check if there are tool calls
                    tool_calls = assistant_message.get("tool_calls")
                    
                    if not tool_calls:
                        # No tool calls, we have the final response
                        content = assistant_message.get("content", "")
                        logger.info(f"Final response (no tool calls): {content[:100]}...")
                        logger.debug(f"Full assistant message: {assistant_message}")
                        
                        # Check if model is describing tool usage instead of calling
                        content_lower = content.lower()
                        suspicious_phrases = [
                            "let me call", "i will call", "i'll call", "calling the",
                            "use the tool", "function call", "tool call",
                            "i would", "i could", "let me search", "i'll search"
                        ]
                        
                        # Check for path hallucination
                        hallucination_indicators = [
                            "/home/user/", "/Users/user/", "c:\\users\\",
                            "Documents/machine_learning", "/local/directories/"
                        ]
                        
                        if any(phrase in content_lower for phrase in suspicious_phrases):
                            logger.warning("⚠️ Model is DESCRIBING tool calls instead of making them!")
                            logger.warning("Try being more explicit: 'Use the search_files tool to find...'")
                        
                        if any(indicator in content for indicator in hallucination_indicators):
                            logger.error("🚨 Model is HALLUCINATING paths! It made up locations!")
                            logger.error("The model should have used tools to find actual paths.")
                            logger.error("Consider trying a different model (qwen2.5:7b, mistral-nemo)")
                        
                        return content
                    
                    # Log tool calls detected
                    logger.info(f"✓ Tool calls detected: {len(tool_calls)}")
                    for i, tc in enumerate(tool_calls):
                        logger.info(f"  Tool {i+1}: {tc.get('function', {}).get('name', 'unknown')}")
                    
                    # Process each tool call
                    logger.info(f"Processing {len(tool_calls)} tool calls")
                    for tool_call in tool_calls:
                        function_name = tool_call["function"]["name"]
                        function_args = tool_call["function"]["arguments"]
                        
                        logger.info(f"Tool call: {function_name}")
                        logger.debug(f"Arguments: {function_args}")
                        
                        # Execute the tool via MCP
                        tool_result = await self.mcp_manager.call_tool(
                            function_name, 
                            function_args
                        )
                        
                        logger.info(f"Tool result length: {len(str(tool_result))}")
                        logger.debug(f"Tool result preview: {str(tool_result)[:200]}...")
                        
                        # Add tool result to messages
                        messages.append({
                            "role": "tool",
                            "content": str(tool_result)
                        })
                    
                except Exception as e:
                    error_msg = f"Error in iteration {iteration}: {str(e)}"
                    logger.error(error_msg, exc_info=True)
                    return f"I encountered an error: {error_msg}"
            
            # Max iterations reached
            logger.warning(f"Max iterations ({max_iterations}) reached")
            last_content = messages[-1].get("content", "I've reached my iteration limit.")
            return last_content
            
        except Exception as e:
            error_msg = f"Error during chat: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return f"I encountered an error: {error_msg}"
    
    async def chat_stream(
        self,
        message: str,
        history: Optional[List[Dict[str, str]]] = None
    ):
        """
        Stream responses from Ollama (for future implementation)
        
        Args:
            message: User message
            history: Conversation history
            
        Yields:
            Response chunks
        """
        # For now, just yield the complete response
        response = await self.chat(message, history)
        yield response
    
    def list_available_tools(self) -> List[str]:
        """Get list of available MCP tools"""
        return self.mcp_manager.list_tools()
    
    def get_tool_description(self, tool_name: str) -> Optional[str]:
        """Get description of a specific tool"""
        tool_info = self.mcp_manager.get_tool_info(tool_name)
        return tool_info.description if tool_info else None
    
    async def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up bridge resources...")
        await self.mcp_manager.cleanup()
        self._initialized = False
        logger.info("Cleanup complete")
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.cleanup()


async def create_bridge(config: Optional[BridgeConfig] = None) -> OllamaMCPBridge:
    """
    Helper function to create and initialize a bridge
    
    Args:
        config: Bridge configuration
        
    Returns:
        Initialized OllamaMCPBridge instance
    """
    bridge = OllamaMCPBridge(config)
    await bridge.initialize()
    return bridge
