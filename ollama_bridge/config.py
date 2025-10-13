"""
Configuration for Ollama MCP Bridge
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class MCPServerConfig:
    """Configuration for a single MCP server"""
    name: str
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None


@dataclass
class BridgeConfig:
    """Main configuration for the Ollama MCP Bridge"""
    
    # Ollama settings - read from environment variables
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.1")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    
    # Conversation settings - read from environment variables
    max_turns: int = int(os.getenv("BRIDGE_MAX_TURNS", "10"))
    temperature: float = float(os.getenv("BRIDGE_TEMPERATURE", "0.7"))
    
    # MCP servers to connect
    mcp_servers: List[MCPServerConfig] = field(default_factory=list)
    
    @classmethod
    def default(cls) -> "BridgeConfig":
        """Create default configuration with common MCP servers"""
        
        # Get the home directory for durandal config
        home_dir = os.path.expanduser("~")
        
        return cls(
            ollama_model="llama3.1",
            ollama_base_url="http://localhost:11434",
            mcp_servers=[
                MCPServerConfig(
                    name="filesystem",
                    command="npx",
                    args=[
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        os.path.join(home_dir, "projects/claude-mcp")
                    ]
                ),
                MCPServerConfig(
                    name="durandal-memory",
                    command="node",
                    args=[
                        os.path.join(home_dir, "projects/claude-mcp/durandal-memory-bridge/durandal-mcp-server-v3.js")
                    ]
                ),
                MCPServerConfig(
                    name="docs",
                    command="uv",
                    args=[
                        "run",
                        "main.py"
                    ],
                    env={
                        "PYTHONPATH": os.path.join(home_dir, "projects/claude-mcp/mcp-server")
                    }
                )
            ]
        )
    
    @classmethod
    def with_custom_servers(
        cls, 
        model: str = "llama3.1",
        servers: Optional[List[MCPServerConfig]] = None
    ) -> "BridgeConfig":
        """Create configuration with custom MCP servers"""
        config = cls.default()
        config.ollama_model = model
        if servers:
            config.mcp_servers = servers
        return config
