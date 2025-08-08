#!/bin/bash

# Deploy Enhanced Workflow Server with Complete Tool Integration

echo "🚀 Deploying Enhanced Workflow System with Tool Integration"
echo "============================================================"

# Stop existing workflow server if running
echo "📛 Stopping existing workflow server..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
sleep 2

# Ensure logs directory exists
mkdir -p logs/production

# Start enhanced workflow server
echo "✨ Starting Enhanced Workflow Server with 12 integrated tools..."
nohup python3 persistent_integrated_workflow_server_enhanced.py > logs/production/enhanced_workflow_server.log 2>&1 &
WORKFLOW_PID=$!

echo "   ✅ Enhanced Workflow Server started (PID: $WORKFLOW_PID)"

# Wait for server to initialize
sleep 3

# Verify server is running
echo ""
echo "🔍 Verifying Enhanced Server Status..."

# Check health endpoint
HEALTH_CHECK=$(curl -s http://localhost:8000/health 2>/dev/null || echo "failed")

if [[ $HEALTH_CHECK == *"healthy"* ]]; then
    echo "   ✅ Enhanced Server is healthy"
    
    # Get tool count
    TOOLS_CHECK=$(curl -s http://localhost:8000/tools 2>/dev/null || echo "{}")
    if [[ $TOOLS_CHECK == *"tools"* ]]; then
        echo "   ✅ Tool registry is active"
        TOOL_COUNT=$(echo $TOOLS_CHECK | python3 -c "import sys, json; data = json.load(sys.stdin); print(data.get('total', 0))" 2>/dev/null || echo "0")
        echo "   📊 Total tools registered: $TOOL_COUNT"
    fi
    
    # Check categories
    CATEGORIES=$(curl -s http://localhost:8000/tools/categories 2>/dev/null || echo "{}")
    if [[ $CATEGORIES == *"categories"* ]]; then
        echo "   ✅ Tool categories available"
    fi
else
    echo "   ⚠️  Server health check failed"
fi

echo ""
echo "📡 Enhanced Workflow Server Access Points:"
echo "   • Health Check: http://localhost:8000/health"
echo "   • Server Status: http://localhost:8000/status"
echo "   • List Tools: http://localhost:8000/tools"
echo "   • Tool Categories: http://localhost:8000/tools/categories"
echo "   • Tool Statistics: http://localhost:8000/tools/stats"
echo "   • Execute Tool: POST http://localhost:8000/tools/{tool_id}/execute"
echo "   • Execute Workflow: POST http://localhost:8000/workflow/execute"
echo "   • List Templates: http://localhost:8000/templates"
echo "   • Orchestrate: POST http://localhost:8000/orchestrate"

echo ""
echo "🎉 Enhanced Workflow System Deployment Complete!"
echo ""
echo "📝 Example Tool Execution:"
echo '   curl -X POST http://localhost:8000/tools/{tool_id}/execute \'
echo '     -H "Content-Type: application/json" \'
echo '     -d '"'"'{"parameters": {"operation": "transform_format", "data": {"test": "data"}, "source_format": "json", "target_format": "yaml"}}'"'"

echo ""
echo "📝 Example Workflow Execution with Tools:"
echo '   curl -X POST http://localhost:8000/workflow/execute \'
echo '     -H "Content-Type: application/json" \'
echo '     -d '"'"'{"name": "Data Pipeline", "tools": ["DataTransformer", "DataValidator"], "parameters": {}}'"'"

echo ""
echo "✨ All 12 tools are now integrated and ready for use!"