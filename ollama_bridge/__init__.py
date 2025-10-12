"""
Ollama MCP Bridge - Connect Ollama models with MCP servers
"""

from .bridge import OllamaMCPBridge
from .config import BridgeConfig

__all__ = ["OllamaMCPBridge", "BridgeConfig"]
__version__ = "0.1.0"
