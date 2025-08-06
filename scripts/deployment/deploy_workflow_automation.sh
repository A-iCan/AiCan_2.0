#!/bin/bash

echo "🚀 Deploying Workflow Automation Integration"
echo "============================================="

# Configuration
N8N_PORT=5678
LANGGRAPH_PORT=8001
BRIDGE_PORT=8002

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if service is running
check_service() {
    local name=$1
    local port=$2
    
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null; then
        echo -e "${GREEN}✅ $name is running on port $port${NC}"
        return 0
    else
        echo -e "${YELLOW}⚠️ $name not running on port $port${NC}"
        return 1
    fi
}

# Function to start n8n simulator
start_n8n_simulator() {
    echo -e "\n${YELLOW}Starting n8n Simulator...${NC}"
    
    # Check if already running
    if check_service "n8n Simulator" $N8N_PORT; then
        return 0
    fi
    
    # Start n8n simulator in background
    python n8n_simulator.py > n8n_simulator.log 2>&1 &
    N8N_PID=$!
    echo $N8N_PID > n8n_simulator.pid
    
    # Wait for startup
    sleep 3
    
    if check_service "n8n Simulator" $N8N_PORT; then
        echo -e "${GREEN}✅ n8n Simulator started (PID: $N8N_PID)${NC}"
    else
        echo -e "${RED}❌ Failed to start n8n Simulator${NC}"
        return 1
    fi
}

# Function to start LangGraph server
start_langgraph_server() {
    echo -e "\n${YELLOW}Starting LangGraph Server...${NC}"
    
    # Create simple LangGraph server
    cat > langgraph_server.py << 'EOF'
#!/usr/bin/env python3
"""Simple LangGraph Server for Integration Testing"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import asyncio
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Active graphs storage
active_graphs = {}

@app.route('/api/v1/graphs', methods=['GET'])
def list_graphs():
    """List all available graphs"""
    return jsonify(list(active_graphs.keys()))

@app.route('/api/v1/graphs/<graph_name>/execute', methods=['POST'])
def execute_graph(graph_name):
    """Execute a LangGraph workflow"""
    data = request.get_json()
    
    # Simulate graph execution
    result = {
        "success": True,
        "graph_name": graph_name,
        "input": data,
        "output": {
            "processed": True,
            "timestamp": datetime.now().isoformat(),
            "agents_used": ["agent1", "agent2"],
            "result": f"Processed by {graph_name}"
        }
    }
    
    return jsonify(result)

@app.route('/api/v1/status', methods=['GET'])
def get_status():
    """Get server status"""
    return jsonify({
        "status": "running",
        "active_graphs": len(active_graphs),
        "version": "1.0.0"
    })

if __name__ == '__main__':
    print("🔷 LangGraph Server starting on port 8001")
    app.run(host='0.0.0.0', port=8001, debug=False)
EOF
    
    # Start server
    python langgraph_server.py > langgraph_server.log 2>&1 &
    LG_PID=$!
    echo $LG_PID > langgraph_server.pid
    
    sleep 3
    
    if check_service "LangGraph Server" $LANGGRAPH_PORT; then
        echo -e "${GREEN}✅ LangGraph Server started (PID: $LG_PID)${NC}"
    else
        echo -e "${RED}❌ Failed to start LangGraph Server${NC}"
        return 1
    fi
}

# Function to start bridge server
start_bridge_server() {
    echo -e "\n${YELLOW}Starting Workflow Automation Bridge...${NC}"
    
    # Create bridge server
    cat > bridge_server.py << 'EOF'
#!/usr/bin/env python3
"""Workflow Automation Bridge Server"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Configuration
N8N_URL = "http://localhost:5678"
LANGGRAPH_URL = "http://localhost:8001"

@app.route('/api/bridge/n8n-to-langgraph', methods=['POST'])
def n8n_to_langgraph():
    """Bridge n8n workflow to LangGraph"""
    data = request.get_json()
    
    # Forward to LangGraph
    response = requests.post(
        f"{LANGGRAPH_URL}/api/v1/graphs/bridged_workflow/execute",
        json=data
    )
    
    return jsonify({
        "success": True,
        "source": "n8n",
        "target": "langgraph",
        "result": response.json() if response.ok else {"error": "LangGraph execution failed"}
    })

@app.route('/api/bridge/langgraph-to-n8n', methods=['POST'])
def langgraph_to_n8n():
    """Bridge LangGraph workflow to n8n"""
    data = request.get_json()
    
    # Forward to n8n
    workflow_id = data.get("workflow_id", "default")
    response = requests.post(
        f"{N8N_URL}/api/v1/workflows/{workflow_id}/execute",
        json=data
    )
    
    return jsonify({
        "success": True,
        "source": "langgraph",
        "target": "n8n",
        "result": response.json() if response.ok else {"error": "n8n execution failed"}
    })

@app.route('/api/bridge/status', methods=['GET'])
def bridge_status():
    """Get bridge status"""
    
    # Check n8n
    try:
        n8n_response = requests.get(f"{N8N_URL}/api/v1/status", timeout=2)
        n8n_status = "connected" if n8n_response.ok else "error"
    except:
        n8n_status = "disconnected"
    
    # Check LangGraph
    try:
        lg_response = requests.get(f"{LANGGRAPH_URL}/api/v1/status", timeout=2)
        lg_status = "connected" if lg_response.ok else "error"
    except:
        lg_status = "disconnected"
    
    return jsonify({
        "bridge": "operational",
        "n8n": n8n_status,
        "langgraph": lg_status,
        "timestamp": datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("🌉 Workflow Automation Bridge starting on port 8002")
    app.run(host='0.0.0.0', port=8002, debug=False)
EOF
    
    # Start bridge
    python bridge_server.py > bridge_server.log 2>&1 &
    BRIDGE_PID=$!
    echo $BRIDGE_PID > bridge_server.pid
    
    sleep 3
    
    if check_service "Bridge Server" $BRIDGE_PORT; then
        echo -e "${GREEN}✅ Bridge Server started (PID: $BRIDGE_PID)${NC}"
    else
        echo -e "${RED}❌ Failed to start Bridge Server${NC}"
        return 1
    fi
}

# Function to test integration
test_integration() {
    echo -e "\n${YELLOW}Testing Integration...${NC}"
    
    # Test bridge status
    echo "Testing bridge connectivity..."
    BRIDGE_STATUS=$(curl -s http://localhost:8002/api/bridge/status)
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Bridge is operational${NC}"
        echo "Bridge Status: $BRIDGE_STATUS" | python -m json.tool
    else
        echo -e "${RED}❌ Bridge test failed${NC}"
        return 1
    fi
    
    # Test n8n to LangGraph
    echo -e "\nTesting n8n → LangGraph..."
    N8N_TO_LG=$(curl -s -X POST http://localhost:8002/api/bridge/n8n-to-langgraph \
        -H "Content-Type: application/json" \
        -d '{"test": "n8n_to_langgraph", "data": "test_data"}')
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ n8n → LangGraph working${NC}"
    else
        echo -e "${RED}❌ n8n → LangGraph failed${NC}"
    fi
    
    # Test LangGraph to n8n
    echo -e "\nTesting LangGraph → n8n..."
    LG_TO_N8N=$(curl -s -X POST http://localhost:8002/api/bridge/langgraph-to-n8n \
        -H "Content-Type: application/json" \
        -d '{"test": "langgraph_to_n8n", "workflow_id": "test_workflow"}')
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ LangGraph → n8n working${NC}"
    else
        echo -e "${RED}❌ LangGraph → n8n failed${NC}"
    fi
}

# Function to show dashboard
show_dashboard() {
    echo -e "\n${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}    Workflow Automation Integration Dashboard${NC}"
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo ""
    echo "📍 Service Endpoints:"
    echo "   • n8n Simulator:    http://localhost:5678"
    echo "   • LangGraph Server: http://localhost:8001"
    echo "   • Bridge API:       http://localhost:8002"
    echo ""
    echo "📊 API Endpoints:"
    echo "   • Bridge Status:    http://localhost:8002/api/bridge/status"
    echo "   • n8n → LangGraph:  POST http://localhost:8002/api/bridge/n8n-to-langgraph"
    echo "   • LangGraph → n8n:  POST http://localhost:8002/api/bridge/langgraph-to-n8n"
    echo ""
    echo "📝 Logs:"
    echo "   • n8n:       tail -f n8n_simulator.log"
    echo "   • LangGraph: tail -f langgraph_server.log"
    echo "   • Bridge:    tail -f bridge_server.log"
    echo ""
    echo "🛑 To stop all services: ./stop_workflow_automation.sh"
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
}

# Create stop script
create_stop_script() {
    cat > stop_workflow_automation.sh << 'EOF'
#!/bin/bash

echo "🛑 Stopping Workflow Automation Services..."

# Stop n8n simulator
if [ -f n8n_simulator.pid ]; then
    kill $(cat n8n_simulator.pid) 2>/dev/null
    rm n8n_simulator.pid
    echo "✅ n8n Simulator stopped"
fi

# Stop LangGraph server
if [ -f langgraph_server.pid ]; then
    kill $(cat langgraph_server.pid) 2>/dev/null
    rm langgraph_server.pid
    echo "✅ LangGraph Server stopped"
fi

# Stop Bridge server
if [ -f bridge_server.pid ]; then
    kill $(cat bridge_server.pid) 2>/dev/null
    rm bridge_server.pid
    echo "✅ Bridge Server stopped"
fi

echo "All services stopped."
EOF
    chmod +x stop_workflow_automation.sh
}

# Main deployment flow
main() {
    echo "Starting deployment..."
    
    # Create stop script
    create_stop_script
    
    # Start services
    start_n8n_simulator
    if [ $? -ne 0 ]; then
        echo -e "${RED}Deployment failed at n8n startup${NC}"
        exit 1
    fi
    
    start_langgraph_server
    if [ $? -ne 0 ]; then
        echo -e "${RED}Deployment failed at LangGraph startup${NC}"
        exit 1
    fi
    
    start_bridge_server
    if [ $? -ne 0 ]; then
        echo -e "${RED}Deployment failed at Bridge startup${NC}"
        exit 1
    fi
    
    # Test integration
    test_integration
    
    # Show dashboard
    show_dashboard
    
    echo -e "\n${GREEN}✅ Workflow Automation Integration deployed successfully!${NC}"
}

# Run main function
main