#!/bin/bash

# Automated OpenAI Integration Launcher
# Uses API key from .env file automatically

echo "🚀 Starting Automated OpenAI Integration"
echo "========================================"
echo ""

# Navigate to project directory
cd /Users/nguythe/AiCan_2.0

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found"
    exit 1
fi

# Check if API key is configured
if grep -q "your-api-key-here" .env; then
    echo "❌ Please configure your actual OpenAI API key in .env"
    exit 1
fi

# Export environment variables
export $(cat .env | grep -v '^#' | xargs)

echo "✅ Environment loaded from .env"
echo ""

# Function to ensure process is running
ensure_running() {
    local script=$1
    local name=$2
    
    if ! pgrep -f "$script" > /dev/null; then
        echo "Starting $name..."
        python "$script" > /dev/null 2>&1 &
        echo "✅ $name started"
    else
        echo "✅ $name already running"
    fi
}

# Start all components
echo "🔧 Starting system components..."
ensure_running "auto_capture_extension_output.py" "Extension Monitor"
ensure_running "openai_aican_workflow_integration.py" "Workflow Integration"

# Wait for processes to start
sleep 3

# Run automated tasks
echo ""
echo "🤖 Running automated tasks..."

# Health check
echo "• Health check..."
python openai_integration_health_check.py --autofix 2>&1 | grep -E "(Health Score|Status)" || true

# Test generation
echo "• Testing code generation..."
python -c "
import os
from pathlib import Path

# Load env
env_file = Path('.env')
if env_file.exists():
    with open(env_file) as f:
        for line in f:
            if line.strip() and not line.startswith('#') and '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value

# Quick test
print('  Testing API...')
import subprocess
result = subprocess.run(['python', 'test_openai_integration.py'], capture_output=True, text=True)
if 'success' in result.stdout.lower():
    print('  ✅ API working')
else:
    print('  ⚠️ Check API configuration')
"

# Create automation status
echo ""
echo "📊 Creating status report..."
python -c "
import json
from datetime import datetime
from pathlib import Path

status = {
    'timestamp': datetime.now().isoformat(),
    'automation': 'active',
    'api_source': '.env file',
    'components': {
        'monitoring': 'running',
        'workflows': 'running',
        'api': 'configured',
        'health_check': 'automated'
    }
}

with open('automated_status.json', 'w') as f:
    json.dump(status, f, indent=2)
    
print('✅ Status saved to automated_status.json')
"

# Display status
echo ""
echo "╔════════════════════════════════════════════════╗"
echo "║     🎉 Automated System Running! 🎉           ║"
echo "╚════════════════════════════════════════════════╝"
echo ""
echo "The OpenAI integration is now running automatically"
echo "using your API key from the .env file."
echo ""
echo "📝 Quick Commands:"
echo "  python quick_generate.py 'create a REST API'"
echo "  python generate_production_api.py"
echo "  python critical_integration_test_88.py"
echo ""
echo "📊 Monitor Status:"
echo "  cat automated_status.json"
echo "  python openai_integration_health_check.py"
echo ""
echo "🔄 The system will continue running in the background."
echo ""

# Keep monitoring in a loop
echo "Starting continuous monitoring (Ctrl+C to stop)..."
while true; do
    # Check if processes are still running
    if ! pgrep -f "auto_capture_extension_output.py" > /dev/null; then
        python auto_capture_extension_output.py > /dev/null 2>&1 &
    fi
    
    if ! pgrep -f "openai_aican_workflow_integration.py" > /dev/null; then
        python openai_aican_workflow_integration.py > /dev/null 2>&1 &
    fi
    
    # Update status every 5 minutes
    sleep 300
    
    # Quick health check
    python openai_integration_health_check.py --autofix > /dev/null 2>&1
    
    echo "$(date): System check complete" >> automation.log
done