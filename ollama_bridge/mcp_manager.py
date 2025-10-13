"""
MCP Manager - Handles connections to MCP servers
"""
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

from .config import MCPServerConfig

logger = logging.getLogger(__name__)


@dataclass
class MCPToolInfo:
    """Information about an MCP tool"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    server_name: str


class MCPManager:
    """Manages connections to multiple MCP servers"""
    
    def __init__(self):
        self.sessions: Dict[str, ClientSession] = {}
        self.stdio_contexts: Dict[str, Any] = {}  # Store context managers
        self.tools: List[MCPToolInfo] = []
        self._tool_to_server: Dict[str, str] = {}
    
    async def connect_server(
        self, 
        config: MCPServerConfig
    ) -> ClientSession:
        """Connect to an MCP server"""
        try:
            logger.info(f"Connecting to MCP server: {config.name}")
            
            # Create server parameters
            server_params = StdioServerParameters(
                command=config.command,
                args=config.args,
                env=config.env or {}
            )
            
            # Use stdio_client context manager to create streams
            stdio_ctx = stdio_client(server_params)
            read_stream, write_stream = await stdio_ctx.__aenter__()
            
            # Store the context manager so we can clean it up later
            self.stdio_contexts[config.name] = stdio_ctx
            
            # Create ClientSession with the streams
            session = ClientSession(read_stream, write_stream)
            await session.__aenter__()
            
            # Initialize the session
            await session.initialize()
            
            # Store the session
            self.sessions[config.name] = session
            
            logger.info(f"Successfully connected to {config.name}")
            return session
            
        except Exception as e:
            logger.error(f"Failed to connect to {config.name}: {e}")
            raise
    
    async def connect_all(self, configs: List[MCPServerConfig]):
        """Connect to all configured MCP servers"""
        for config in configs:
            try:
                await self.connect_server(config)
            except Exception as e:
                logger.warning(f"Skipping {config.name} due to error: {e}")
        
        # Load all tools after connecting
        await self.load_all_tools()
    
    async def load_all_tools(self):
        """Load tools from all connected servers"""
        self.tools = []
        self._tool_to_server = {}
        
        for server_name, session in self.sessions.items():
            try:
                logger.info(f"Loading tools from {server_name}")
                result = await session.list_tools()
                
                for tool in result.tools:
                    tool_info = MCPToolInfo(
                        name=tool.name,
                        description=tool.description or "",
                        input_schema=tool.inputSchema,
                        server_name=server_name
                    )
                    self.tools.append(tool_info)
                    self._tool_to_server[tool.name] = server_name
                    
                logger.info(f"Loaded {len(result.tools)} tools from {server_name}")
                
            except Exception as e:
                logger.error(f"Failed to load tools from {server_name}: {e}")
    
    def get_ollama_tools(self) -> List[Dict[str, Any]]:
        """Convert MCP tools to Ollama function format"""
        ollama_tools = []
        
        for tool in self.tools:
            ollama_tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema
                }
            })
        
        return ollama_tools
    
    async def call_tool(
        self, 
        tool_name: str, 
        arguments: Dict[str, Any]
    ) -> str:
        """Execute an MCP tool and return the result"""
        # Find which server has this tool
        server_name = self._tool_to_server.get(tool_name)
        
        if not server_name:
            return f"Error: Tool '{tool_name}' not found"
        
        session = self.sessions.get(server_name)
        if not session:
            return f"Error: Server '{server_name}' not connected"
        
        try:
            logger.info(f"Calling tool {tool_name} on {server_name} with args: {arguments}")
            
            result = await session.call_tool(tool_name, arguments=arguments)
            
            # Extract content from result
            if hasattr(result, 'content') and result.content:
                # Handle different content types
                content_parts = []
                for item in result.content:
                    if isinstance(item, TextContent):
                        content_parts.append(item.text)
                    elif isinstance(item, ImageContent):
                        content_parts.append(f"[Image: {item.mimeType}]")
                    elif isinstance(item, EmbeddedResource):
                        content_parts.append(f"[Resource: {item.uri}]")
                
                return "\n".join(content_parts)
            
            return str(result)
            
        except Exception as e:
            error_msg = f"Error calling {tool_name}: {str(e)}"
            logger.error(error_msg)
            return error_msg
    
    async def cleanup(self):
        """Clean up all MCP connections"""
        # Clean up sessions first (less strict)
        for name, session in list(self.sessions.items()):
            try:
                await session.__aexit__(None, None, None)
                logger.info(f"Closed session for {name}")
            except Exception as e:
                logger.debug(f"Session cleanup error for {name}: {e}")
        
        # Clean up stdio contexts (may already be closed)
        for name, stdio_ctx in list(self.stdio_contexts.items()):
            try:
                # Only attempt cleanup if not already closed
                await stdio_ctx.__aexit__(None, None, None)
                logger.info(f"Closed stdio context for {name}")
            except (asyncio.CancelledError, RuntimeError) as e:
                # These are expected during shutdown, just log at debug level
                logger.debug(f"Stdio context already closed for {name}: {e}")
            except Exception as e:
                logger.error(f"Error closing stdio context {name}: {e}")
        
        self.sessions.clear()
        self.stdio_contexts.clear()
        self.tools.clear()
        self._tool_to_server.clear()
    
    def list_tools(self) -> List[str]:
        """Get a list of available tool names"""
        return [tool.name for tool in self.tools]
    
    def get_tool_info(self, tool_name: str) -> Optional[MCPToolInfo]:
        """Get information about a specific tool"""
        for tool in self.tools:
            if tool.name == tool_name:
                return tool
        return None
