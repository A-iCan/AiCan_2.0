#!/bin/bash

# VS Code Restart Script with Environment Variables
# Ensures VS Code loads the OpenAI API key and other environment variables

echo "🔄 Restarting VS Code with environment variables..."

# Load environment variables from .env file
if [ -f ".env" ]; then
    echo "📁 Loading environment variables from .env..."
    export $(cat .env | grep -v '^#' | xargs)
else
    echo "⚠️  .env file not found!"
    exit 1
fi

# Check if OPENAI_API_KEY is set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "❌ OPENAI_API_KEY not found in .env file"
    exit 1
else
    echo "✅ OPENAI_API_KEY loaded"
fi

# Kill existing VS Code processes
echo "🛑 Stopping existing VS Code processes..."
pkill -f "Code Helper" 2>/dev/null
pkill -f "Visual Studio Code" 2>/dev/null
sleep 2

# Start VS Code with the current directory
echo "🚀 Starting VS Code with environment variables..."
code . &

# Wait for VS Code to start
sleep 3

# Open the OpenAI integration documentation
echo "📖 Opening documentation..."
code VSCODE_OPENAI_SETUP.md

echo "✅ VS Code restarted with environment variables!"
echo ""
echo "🎯 Quick Test Commands:"
echo "  1. Test API: python test_openai_integration.py"
echo "  2. Monitor: python monitor_vscode_extensions.py"
echo "  3. Demo: python openai_aican_workflow_integration.py demo"
echo ""
echo "⌨️  Keyboard Shortcuts:"
echo "  Ctrl+Shift+G - Generate code"
echo "  Ctrl+Shift+R - Refactor selected code"
echo "  Ctrl+Shift+T - Generate tests"
echo "  Ctrl+Shift+D - Generate documentation"
echo "  Ctrl+Shift+Q - Ask question"
