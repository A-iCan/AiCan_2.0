#!/bin/bash

# OpenAI Integration Quick Start Script
# One command to start everything and begin developing with AI

set -e

echo "🚀 OpenAI Integration Quick Start"
echo "=================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check if VS Code is installed
if ! command -v code &> /dev/null; then
    echo -e "${RED}❌ VS Code not found. Please install VS Code first.${NC}"
    echo "   Visit: https://code.visualstudio.com/"
    exit 1
fi

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.${NC}"
    exit 1
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}⚠️ .env file not found. Creating template...${NC}"
    echo "OPENAI_API_KEY=your-api-key-here" > .env
    echo "Please add your OpenAI API key to .env file"
    exit 1
fi

# Check if API key is configured
if grep -q "your-api-key-here" .env; then
    echo -e "${RED}❌ OpenAI API key not configured in .env${NC}"
    echo "Please add your actual API key to .env file"
    exit 1
fi

echo -e "${GREEN}✅ Prerequisites checked${NC}"
echo ""

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Start VS Code if not running
if ! pgrep -f "Visual Studio Code" > /dev/null; then
    echo "🖥️ Starting VS Code..."
    code . &
    sleep 3
fi

# Start monitoring if not running
if ! pgrep -f "auto_capture_extension_output.py" > /dev/null; then
    echo "👀 Starting extension monitoring..."
    python auto_capture_extension_output.py > /dev/null 2>&1 &
    echo -e "${GREEN}✅ Monitoring started${NC}"
else
    echo -e "${GREEN}✅ Monitoring already running${NC}"
fi

# Start workflow integration if not running
if ! pgrep -f "openai_aican_workflow_integration.py" > /dev/null; then
    echo "🔄 Starting workflow integration..."
    python openai_aican_workflow_integration.py > /dev/null 2>&1 &
    echo -e "${GREEN}✅ Workflow integration started${NC}"
else
    echo -e "${GREEN}✅ Workflow integration already running${NC}"
fi

# Run health check
echo ""
echo "🏥 Running health check..."
python openai_integration_health_check.py --autofix > /dev/null 2>&1

# Check health status
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ System health: GOOD${NC}"
else
    echo -e "${YELLOW}⚠️ Some health issues detected (auto-fix attempted)${NC}"
fi

# Create quick generation script
cat > quick_generate.py << 'EOF'
#!/usr/bin/env python3
"""Quick code generation using OpenAI"""

import os
import sys
import asyncio
from pathlib import Path

# Set up environment
os.environ["OPENAI_API_KEY"] = open(".env").read().split("OPENAI_API_KEY=")[1].split("\n")[0]

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent

async def quick_generate(prompt: str):
    agent = OpenAIIntegrationAgent()
    await agent.initialize()
    
    print("\n🤖 Generating code...\n")
    code = await agent.generate_code(prompt, "python")
    
    # Save to file
    output_file = Path("generated_code.py")
    with open(output_file, "w") as f:
        f.write(code)
    
    print(f"✅ Code saved to: {output_file}")
    print("\n" + "="*50)
    print(code[:500] + "..." if len(code) > 500 else code)
    print("="*50)
    
    return output_file

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python quick_generate.py 'your prompt here'")
        sys.exit(1)
    
    prompt = " ".join(sys.argv[1:])
    asyncio.run(quick_generate(prompt))
EOF

chmod +x quick_generate.py

# Display quick start guide
echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║           🎉 OpenAI Integration Ready to Use! 🎉            ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
echo "📝 Quick Commands:"
echo ""
echo "  1. Generate code quickly:"
echo -e "     ${YELLOW}python quick_generate.py 'create a fibonacci function'${NC}"
echo ""
echo "  2. In VS Code, use keyboard shortcuts:"
echo -e "     ${YELLOW}Ctrl+Shift+G${NC} - Generate code"
echo -e "     ${YELLOW}Ctrl+Shift+R${NC} - Refactor selected code"
echo -e "     ${YELLOW}Ctrl+Shift+T${NC} - Generate tests"
echo -e "     ${YELLOW}Ctrl+Shift+D${NC} - Generate documentation"
echo ""
echo "  3. Generate production API:"
echo -e "     ${YELLOW}python generate_production_api.py${NC}"
echo ""
echo "  4. Check system health:"
echo -e "     ${YELLOW}python openai_integration_health_check.py${NC}"
echo ""
echo "  5. View dashboard:"
echo -e "     ${YELLOW}open openai_integration_dashboard.html${NC}"
echo ""
echo "  6. Run 88-point test:"
echo -e "     ${YELLOW}python critical_integration_test_88.py${NC}"
echo ""
echo "📊 Current Status:"
echo -e "  • VS Code: ${GREEN}Running${NC}"
echo -e "  • Monitoring: ${GREEN}Active${NC}"
echo -e "  • Workflows: ${GREEN}Active${NC}"
echo -e "  • API Key: ${GREEN}Configured${NC}"
echo ""
echo "💡 Try this now:"
echo -e "  ${YELLOW}python quick_generate.py 'create a REST API for todo items with FastAPI'${NC}"
echo ""
echo "📚 Documentation: ${YELLOW}VSCODE_OPENAI_SETUP.md${NC}"
echo "❓ Help: ${YELLOW}python launch_openai_integration.py${NC}"
echo ""

# Open dashboard in browser
echo "Opening dashboard in browser..."
open openai_integration_dashboard.html 2>/dev/null || echo "Dashboard: openai_integration_dashboard.html"

echo ""
echo -e "${GREEN}✨ Happy coding with AI! ✨${NC}"