#!/bin/bash

# MCP Server Startup Script
# Navigate to the MCP project directory and start the server

echo "Starting MCP Server..."

# Navigate to the claude-mcp directory
cd ~/projects/claude-mcp || {
    echo "Error: Could not find ~/projects/claude-mcp directory"
    exit 1
}

# Navigate to the mcp-server subdirectory
cd mcp-server || {
    echo "Error: Could not find mcp-server subdirectory"
    exit 1
}

# Activate the virtual environment
source .venv/bin/activate || {
    echo "Error: Could not activate virtual environment"
    echo "Make sure the virtual environment exists at .venv/"
    exit 1
}

echo "Virtual environment activated: $(which python)"

# Run the MCP development server
echo "Starting MCP inspector..."
mcp dev main.py

# Deactivate virtual environment when script ends
deactivate
