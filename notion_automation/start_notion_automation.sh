#!/bin/bash

# [A]iCan Notion Automation System Startup Script

echo "============================================================"
echo "🚀 Starting [A]iCan Notion Automation System"
echo "============================================================"
echo ""

# Change to the script directory
cd "$(dirname "$0")" || exit

# Check if config exists
if [ ! -f "config.json" ]; then
    echo "❌ Error: config.json not found!"
    echo "Creating default configuration..."
    cp config.example.json config.json
    echo "✅ Created config.json - Please update with your API keys"
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Error: Python $required_version or higher is required (found $python_version)"
    exit 1
fi

echo "✅ Python version: $python_version"

# Install dependencies if needed
echo "📦 Checking dependencies..."
pip3 install -q aiohttp psutil 2>/dev/null || true

# Start the system
echo ""
echo "🔧 Starting Notion Automation System..."
echo "   Environment: $(grep '"environment"' config.json | cut -d'"' -f4)"
echo "   Dashboard: http://localhost:8080/dashboard"
echo "   Health: http://localhost:8080/health"
echo ""
echo "Press Ctrl+C to stop"
echo "============================================================"
echo ""

# Run the deployment
python3 deploy_notion_automation.py config.json
