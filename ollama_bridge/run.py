#!/usr/bin/env python3
"""
Run the Ollama MCP Bridge with Gradio UI

This script launches the Ollama MCP Bridge chat interface.
"""
import logging
import sys
import argparse
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path so we can import ollama_bridge
sys.path.insert(0, str(Path(__file__).parent.parent))

from ollama_bridge.ui import launch_ui
from ollama_bridge.config import BridgeConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Main entry point"""
    # Read defaults from environment
    default_host = os.getenv("UI_HOST", "127.0.0.1")
    default_port = int(os.getenv("UI_PORT", "7860"))
    default_model = os.getenv("OLLAMA_MODEL", "gpt-oss")
    
    parser = argparse.ArgumentParser(
        description="Ollama MCP Bridge - Connect Ollama models with MCP servers"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=default_model,
        help=f"Ollama model to use (default: {default_model} from .env)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=default_port,
        help=f"Port to run the UI on (default: {default_port} from .env)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default=default_host,
        help=f"Host address (default: {default_host} from .env, SECURITY: use 127.0.0.1 for localhost only)"
    )
    parser.add_argument(
        "--share",
        action="store_true",
        help="Create a public share link"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    args = parser.parse_args()
    
    # Security warning if binding to all interfaces
    if args.host == "0.0.0.0":
        logger.warning("⚠️  WARNING: Binding to 0.0.0.0 exposes the UI to your network!")
        logger.warning("⚠️  This allows anyone on your network to access the UI.")
        logger.warning("⚠️  Use 127.0.0.1 for localhost-only access (recommended).")
    
    # Set debug logging if requested
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    logger.info("🦙 Starting Ollama MCP Bridge...")
    logger.info(f"Model: {args.model}")
    logger.info(f"UI will be available at http://{args.host}:{args.port}")
    
    try:
        # Launch the UI
        launch_ui(
            bridge=None,  # Will be created automatically
            share=args.share,
            server_name=args.host,
            server_port=args.port
        )
    except KeyboardInterrupt:
        logger.info("\n👋 Shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
