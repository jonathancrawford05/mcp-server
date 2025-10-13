#!/bin/bash

# Ollama MCP Bridge Launcher
# Starts the Gradio UI for chatting with Ollama models enhanced with MCP tools

set -e

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🦙 Ollama MCP Bridge${NC}"
echo -e "${BLUE}=====================${NC}\n"

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    echo -e "${RED}❌ Error: Please run this script from the mcp-server directory${NC}"
    exit 1
fi

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/version > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Warning: Ollama doesn't seem to be running${NC}"
    echo -e "${YELLOW}   Please start Ollama first: ollama serve${NC}\n"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Activate virtual environment
if [ ! -d ".venv" ]; then
    echo -e "${RED}❌ Error: Virtual environment not found${NC}"
    echo -e "${YELLOW}   Run 'uv sync' first to set up the environment${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Activating virtual environment...${NC}"
source .venv/bin/activate

# Check if required packages are installed
if ! python -c "import ollama" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  Installing missing packages...${NC}"
    uv sync
fi

echo -e "${GREEN}✓ Starting Ollama MCP Bridge...${NC}\n"

# Parse command line arguments
ARGS=""
while [[ $# -gt 0 ]]; do
    ARGS="$ARGS $1"
    shift
done

# Run the bridge
python -m ollama_bridge.run $ARGS

# Cleanup on exit
trap 'echo -e "\n${BLUE}👋 Shutting down...${NC}"' EXIT
