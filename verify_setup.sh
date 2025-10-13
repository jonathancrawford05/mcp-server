#!/bin/bash

# Quick Setup Verification Script
# Checks if all components are properly installed and configured

set -e

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Ollama MCP Bridge Setup Verification ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}\n"

ERRORS=0

# Function to print status
print_status() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
    else
        echo -e "${RED}✗${NC} $2"
        ERRORS=$((ERRORS + 1))
    fi
}

# Function to run command silently and return status
check_command() {
    if eval "$1" > /dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

echo -e "${BLUE}📋 Checking prerequisites...${NC}\n"

# Check Python version
echo -n "Checking Python version... "
if python --version | grep -q "Python 3.1[1-9]"; then
    print_status 0 "Python 3.11+ found"
else
    print_status 1 "Python 3.11+ required"
fi

# Check virtual environment
echo -n "Checking virtual environment... "
if [ -d ".venv" ]; then
    print_status 0 "Virtual environment exists"
else
    print_status 1 "Virtual environment missing (run: uv sync)"
fi

# Check if in correct directory
echo -n "Checking project directory... "
if [ -f "pyproject.toml" ] && [ -d "ollama_bridge" ]; then
    print_status 0 "In correct directory"
else
    print_status 1 "Not in mcp-server directory"
fi

echo ""
echo -e "${BLUE}📦 Checking Python packages...${NC}\n"

# Activate environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
    
    # Check packages
    echo -n "Checking ollama... "
    check_command "python -c 'import ollama'"
    print_status $? "ollama package"
    
    echo -n "Checking gradio... "
    check_command "python -c 'import gradio'"
    print_status $? "gradio package"
    
    echo -n "Checking mcp... "
    check_command "python -c 'import mcp'"
    print_status $? "mcp package"
    
    echo -n "Checking python-dotenv... "
    check_command "python -c 'from dotenv import load_dotenv'"
    print_status $? "python-dotenv package"
fi

echo ""
echo -e "${BLUE}🤖 Checking Ollama service...${NC}\n"

# Check Ollama
echo -n "Checking if Ollama is running... "
if curl -s http://localhost:11434/api/version > /dev/null 2>&1; then
    print_status 0 "Ollama service running"
    
    echo -n "Checking available models... "
    MODEL_COUNT=$(ollama list 2>/dev/null | grep -v "NAME" | wc -l | xargs)
    if [ "$MODEL_COUNT" -gt 0 ]; then
        print_status 0 "$MODEL_COUNT models available"
        echo -e "   ${GREEN}Available models:${NC}"
        ollama list 2>/dev/null | grep -v "NAME" | head -5 | sed 's/^/   /'
    else
        print_status 1 "No models found (run: ollama pull llama3.1:8b)"
    fi
else
    print_status 1 "Ollama not running (run: ollama serve)"
fi

echo ""
echo -e "${BLUE}🔌 Checking MCP servers...${NC}\n"

# Check npx
echo -n "Checking npx (for filesystem MCP)... "
if command -v npx &> /dev/null; then
    print_status 0 "npx available"
else
    print_status 1 "npx not found (install Node.js)"
fi

# Check durandal
echo -n "Checking durandal-memory script... "
DURANDAL_SCRIPT="$HOME/projects/claude-mcp/durandal-memory-bridge/durandal-mcp-server-v3.js"
if [ -f "$DURANDAL_SCRIPT" ]; then
    print_status 0 "durandal-memory script found"
else
    print_status 1 "durandal-memory script not found at $DURANDAL_SCRIPT"
fi

# Check .env
echo -n "Checking .env configuration... "
if [ -f ".env" ]; then
    if grep -q "SERPER_API_KEY" .env; then
        print_status 0 ".env file configured"
    else
        print_status 1 "SERPER_API_KEY not found in .env"
    fi
else
    print_status 1 ".env file missing (copy from example_env)"
fi

echo ""
echo -e "${BLUE}📁 Checking project structure...${NC}\n"

# Check key files
files=("ollama_bridge/__init__.py" "ollama_bridge/config.py" "ollama_bridge/bridge.py" "ollama_bridge/ui.py" "ollama_bridge/run.py" "start_ollama_bridge.sh")

for file in "${files[@]}"; do
    echo -n "Checking $file... "
    if [ -f "$file" ]; then
        print_status 0 "exists"
    else
        print_status 1 "missing"
    fi
done

# Check if start script is executable
echo -n "Checking script permissions... "
if [ -x "start_ollama_bridge.sh" ]; then
    print_status 0 "start_ollama_bridge.sh is executable"
else
    print_status 1 "start_ollama_bridge.sh not executable (run: chmod +x start_ollama_bridge.sh)"
fi

# Summary
echo ""
echo -e "${BLUE}═══════════════════════════════════════${NC}"
if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed!${NC}"
    echo -e "\n${GREEN}You're ready to start the bridge:${NC}"
    echo -e "  ${BLUE}./start_ollama_bridge.sh${NC}\n"
    echo -e "Or run tests:"
    echo -e "  ${BLUE}See TESTING_GUIDE.md for comprehensive testing${NC}\n"
else
    echo -e "${RED}✗ Found $ERRORS issues${NC}"
    echo -e "\n${YELLOW}Please fix the issues above before running the bridge.${NC}"
    echo -e "See OLLAMA_BRIDGE_GUIDE.md for installation instructions.\n"
    exit 1
fi

echo -e "${BLUE}═══════════════════════════════════════${NC}"
