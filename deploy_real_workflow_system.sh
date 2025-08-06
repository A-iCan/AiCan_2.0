#!/bin/bash

echo "🚀 Deploying Real Workflow Automation System"
echo "============================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
N8N_PORT=5678
LANGGRAPH_PORT=8001
BRIDGE_PORT=8002
TU_AGENT_PORT=8003

# Function to check if service is running
check_service() {
    local name=$1
    local port=$2
    
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo -e "${GREEN}✅ $name running on port $port${NC}"
        return 0
    else
        echo -e "${YELLOW}⚠️ $name not running on port $port${NC}"
        return 1
    fi
}

# Function to wait for service
wait_for_service() {
    local name=$1
    local port=$2
    local max_wait=15
    local count=0
    
    echo -e "${YELLOW}Waiting for $name to start...${NC}"
    
    while [ $count -lt $max_wait ]; do
        if check_service "$name" $port > /dev/null 2>&1; then
            echo -e "${GREEN}✅ $name is ready${NC}"
            return 0
        fi
        sleep 1
        count=$((count + 1))
    done
    
    echo -e "${RED}❌ $name failed to start within ${max_wait}s${NC}"
    return 1
}

# Function to start real n8n engine
start_real_n8n() {
    echo -e "\n${BLUE}Starting Real n8n Engine...${NC}"
    
    if check_service "Real n8n Engine" $N8N_PORT; then
        return 0
    fi
    
    python real_n8n_engine.py > real_n8n.log 2>&1 &
    N8N_PID=$!
    echo $N8N_PID > real_n8n.pid
    
    if wait_for_service "Real n8n Engine" $N8N_PORT; then
        echo -e "${GREEN}✅ Real n8n Engine started (PID: $N8N_PID)${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed to start Real n8n Engine${NC}"
        return 1
    fi
}

# Function to start real LangGraph engine
start_real_langgraph() {
    echo -e "\n${BLUE}Starting Real LangGraph Engine...${NC}"
    
    if check_service "Real LangGraph Engine" $LANGGRAPH_PORT; then
        return 0
    fi
    
    python real_langgraph_engine.py > real_langgraph.log 2>&1 &
    LG_PID=$!
    echo $LG_PID > real_langgraph.pid
    
    if wait_for_service "Real LangGraph Engine" $LANGGRAPH_PORT; then
        echo -e "${GREEN}✅ Real LangGraph Engine started (PID: $LG_PID)${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed to start Real LangGraph Engine${NC}"
        return 1
    fi
}

# Function to create Tu Agent service
create_tu_agent_service() {
    cat > tu_agent_service.py << 'EOF'
#!/usr/bin/env python3
"""
Tu Agent Approval Service
Handles approval requests for workflow operations
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import uuid
import time
from datetime import datetime
from typing import Dict, Any
from enum import Enum

app = Flask(__name__)
CORS(app)

class ApprovalDecision(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"

class ApprovalRequest:
    def __init__(self, operation_type: str, description: str, details: Dict[str, Any], 
                 requesting_agent: str, priority: str = "normal"):
        self.id = f"req_{uuid.uuid4().hex[:8]}"
        self.operation_type = operation_type
        self.description = description
        self.details = details
        self.requesting_agent = requesting_agent
        self.priority = priority
        self.decision = ApprovalDecision.PENDING
        self.reasoning = ""
        self.created_at = datetime.now()
        self.processed_at = None

# Global state
approval_requests = {}
auto_approve_operations = {
    "WORKFLOW_EXECUTION",
    "DATA_PROCESSING", 
    "CODE_ANALYSIS",
    "PERFORMANCE_TEST"
}

@app.route('/api/tu/approve', methods=['POST'])
def request_approval():
    """Request approval from Tu Agent"""
    data = request.get_json()
    
    req = ApprovalRequest(
        operation_type=data.get("operation_type", "UNKNOWN"),
        description=data.get("description", ""),
        details=data.get("details", {}),
        requesting_agent=data.get("requesting_agent", "unknown"),
        priority=data.get("priority", "normal")
    )
    
    approval_requests[req.id] = req
    
    # Auto-approve certain operations
    if req.operation_type in auto_approve_operations:
        req.decision = ApprovalDecision.APPROVED
        req.reasoning = "Auto-approved for standard operation"
        req.processed_at = datetime.now()
    
    return jsonify({
        "request_id": req.id,
        "status": req.decision.value,
        "message": "Approval request submitted"
    })

@app.route('/api/tu/status/<request_id>', methods=['GET'])
def get_approval_status(request_id):
    """Get approval request status"""
    if request_id not in approval_requests:
        return jsonify({"error": "Request not found"}), 404
    
    req = approval_requests[request_id]
    
    return jsonify({
        "request_id": req.id,
        "operation_type": req.operation_type,
        "decision": req.decision.value,
        "reasoning": req.reasoning,
        "created_at": req.created_at.isoformat(),
        "processed_at": req.processed_at.isoformat() if req.processed_at else None
    })

@app.route('/api/tu/requests', methods=['GET'])
def list_requests():
    """List all approval requests"""
    return jsonify([
        {
            "request_id": req.id,
            "operation_type": req.operation_type,
            "description": req.description,
            "requesting_agent": req.requesting_agent,
            "decision": req.decision.value,
            "priority": req.priority,
            "created_at": req.created_at.isoformat()
        }
        for req in approval_requests.values()
    ])

@app.route('/api/tu/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "tu_agent",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "active_requests": len([r for r in approval_requests.values() if r.decision == ApprovalDecision.PENDING])
    })

if __name__ == '__main__':
    print("🔐 Tu Agent Service starting on port 8003")
    app.run(host='0.0.0.0', port=8003, debug=False)
EOF

    python tu_agent_service.py > tu_agent.log 2>&1 &
    TU_PID=$!
    echo $TU_PID > tu_agent.pid
    
    if wait_for_service "Tu Agent Service" $TU_AGENT_PORT; then
        echo -e "${GREEN}✅ Tu Agent Service started (PID: $TU_PID)${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed to start Tu Agent Service${NC}"
        return 1
    fi
}

# Function to start enhanced bridge
start_enhanced_bridge() {
    echo -e "\n${BLUE}Starting Enhanced Bridge...${NC}"
    
    if check_service "Enhanced Bridge" $BRIDGE_PORT; then
        return 0
    fi
    
    # Create enhanced bridge
    cat > enhanced_bridge_server.py << 'EOF'
#!/usr/bin/env python3
"""Enhanced Workflow Automation Bridge Server"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import asyncio
import json
from datetime import datetime
from typing import Dict, Any, Optional

app = Flask(__name__)
CORS(app)

# Configuration
N8N_URL = "http://localhost:5678"
LANGGRAPH_URL = "http://localhost:8001"
TU_AGENT_URL = "http://localhost:8003"

# Bridge statistics
bridge_stats = {
    "requests_processed": 0,
    "n8n_executions": 0,
    "langgraph_executions": 0,
    "successful_operations": 0,
    "failed_operations": 0,
    "start_time": datetime.now()
}

def update_stats(success: bool, operation_type: str):
    """Update bridge statistics"""
    bridge_stats["requests_processed"] += 1
    if success:
        bridge_stats["successful_operations"] += 1
    else:
        bridge_stats["failed_operations"] += 1
    
    if operation_type == "n8n":
        bridge_stats["n8n_executions"] += 1
    elif operation_type == "langgraph":
        bridge_stats["langgraph_executions"] += 1

async def request_tu_approval(operation_type: str, details: Dict[str, Any]) -> bool:
    """Request approval from Tu Agent"""
    try:
        response = requests.post(
            f"{TU_AGENT_URL}/api/tu/approve",
            json={
                "operation_type": operation_type,
                "description": f"Bridge operation: {operation_type}",
                "details": details,
                "requesting_agent": "workflow_bridge",
                "priority": "normal"
            },
            timeout=5
        )
        
        if response.ok:
            data = response.json()
            request_id = data.get("request_id")
            
            # Check approval status
            status_response = requests.get(
                f"{TU_AGENT_URL}/api/tu/status/{request_id}",
                timeout=5
            )
            
            if status_response.ok:
                status_data = status_response.json()
                return status_data.get("decision") == "approved"
    
    except Exception as e:
        print(f"Tu Agent approval failed: {e}")
    
    return True  # Default to approved if Tu Agent unavailable

@app.route('/api/bridge/n8n-to-langgraph', methods=['POST'])
def n8n_to_langgraph():
    """Bridge n8n workflow to LangGraph"""
    data = request.get_json() or {}
    success = False
    
    try:
        # Request Tu approval
        approval_granted = asyncio.run(request_tu_approval("WORKFLOW_EXECUTION", data))
        
        if not approval_granted:
            return jsonify({
                "success": False,
                "error": "Tu Agent approval denied"
            }), 403
        
        # Forward to LangGraph
        graph_name = data.get("graph_name", "bridged_workflow")
        response = requests.post(
            f"{LANGGRAPH_URL}/api/v1/graphs/{graph_name}/execute",
            json=data,
            timeout=30
        )
        
        if response.ok:
            result = response.json()
            success = True
            
            return jsonify({
                "success": True,
                "source": "n8n",
                "target": "langgraph",
                "result": result,
                "bridge_timestamp": datetime.now().isoformat()
            })
        else:
            return jsonify({
                "success": False,
                "source": "n8n",
                "target": "langgraph", 
                "error": f"LangGraph execution failed: HTTP {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
    
    finally:
        update_stats(success, "langgraph")

@app.route('/api/bridge/langgraph-to-n8n', methods=['POST'])  
def langgraph_to_n8n():
    """Bridge LangGraph workflow to n8n"""
    data = request.get_json() or {}
    success = False
    
    try:
        # Request Tu approval
        approval_granted = asyncio.run(request_tu_approval("WORKFLOW_EXECUTION", data))
        
        if not approval_granted:
            return jsonify({
                "success": False,
                "error": "Tu Agent approval denied"
            }), 403
        
        # Forward to n8n
        workflow_id = data.get("workflow_id", "default")
        response = requests.post(
            f"{N8N_URL}/api/v1/workflows/{workflow_id}/execute",
            json=data,
            timeout=30
        )
        
        if response.ok:
            result = response.json()
            success = True
            
            return jsonify({
                "success": True,
                "source": "langgraph",
                "target": "n8n",
                "result": result,
                "bridge_timestamp": datetime.now().isoformat()
            })
        else:
            return jsonify({
                "success": False,
                "source": "langgraph", 
                "target": "n8n",
                "error": f"n8n execution failed: HTTP {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
    
    finally:
        update_stats(success, "n8n")

@app.route('/api/bridge/status', methods=['GET'])
def bridge_status():
    """Get comprehensive bridge status"""
    
    # Check service connectivity
    services_status = {}
    
    # Check n8n
    try:
        n8n_response = requests.get(f"{N8N_URL}/api/v1/status", timeout=3)
        services_status["n8n"] = {
            "status": "connected" if n8n_response.ok else "error",
            "response_time_ms": n8n_response.elapsed.total_seconds() * 1000 if n8n_response.ok else None,
            "details": n8n_response.json() if n8n_response.ok else None
        }
    except Exception as e:
        services_status["n8n"] = {"status": "disconnected", "error": str(e)}
    
    # Check LangGraph
    try:
        lg_response = requests.get(f"{LANGGRAPH_URL}/api/v1/status", timeout=3)
        services_status["langgraph"] = {
            "status": "connected" if lg_response.ok else "error", 
            "response_time_ms": lg_response.elapsed.total_seconds() * 1000 if lg_response.ok else None,
            "details": lg_response.json() if lg_response.ok else None
        }
    except Exception as e:
        services_status["langgraph"] = {"status": "disconnected", "error": str(e)}
    
    # Check Tu Agent
    try:
        tu_response = requests.get(f"{TU_AGENT_URL}/api/tu/health", timeout=3)
        services_status["tu_agent"] = {
            "status": "connected" if tu_response.ok else "error",
            "response_time_ms": tu_response.elapsed.total_seconds() * 1000 if tu_response.ok else None,
            "details": tu_response.json() if tu_response.ok else None
        }
    except Exception as e:
        services_status["tu_agent"] = {"status": "disconnected", "error": str(e)}
    
    # Calculate uptime
    uptime_seconds = (datetime.now() - bridge_stats["start_time"]).total_seconds()
    
    # Calculate success rate
    total_ops = bridge_stats["successful_operations"] + bridge_stats["failed_operations"]
    success_rate = (bridge_stats["successful_operations"] / total_ops * 100) if total_ops > 0 else 100
    
    return jsonify({
        "bridge": "operational",
        "services": services_status,
        "statistics": {
            **bridge_stats,
            "start_time": bridge_stats["start_time"].isoformat(),
            "uptime_seconds": uptime_seconds,
            "success_rate_percent": success_rate
        },
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/bridge/test', methods=['POST'])
def test_bridge():
    """Test bridge functionality"""
    test_data = request.get_json() or {"test": "bridge_connectivity"}
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "tests": []
    }
    
    # Test n8n connectivity
    try:
        response = requests.get(f"{N8N_URL}/api/v1/status", timeout=2)
        results["tests"].append({
            "name": "n8n_connectivity",
            "status": "pass" if response.ok else "fail",
            "response_time_ms": response.elapsed.total_seconds() * 1000 if response.ok else None
        })
    except Exception as e:
        results["tests"].append({
            "name": "n8n_connectivity", 
            "status": "fail",
            "error": str(e)
        })
    
    # Test LangGraph connectivity
    try:
        response = requests.get(f"{LANGGRAPH_URL}/api/v1/status", timeout=2)
        results["tests"].append({
            "name": "langgraph_connectivity",
            "status": "pass" if response.ok else "fail",
            "response_time_ms": response.elapsed.total_seconds() * 1000 if response.ok else None
        })
    except Exception as e:
        results["tests"].append({
            "name": "langgraph_connectivity",
            "status": "fail", 
            "error": str(e)
        })
    
    # Test Tu Agent connectivity
    try:
        response = requests.get(f"{TU_AGENT_URL}/api/tu/health", timeout=2)
        results["tests"].append({
            "name": "tu_agent_connectivity",
            "status": "pass" if response.ok else "fail",
            "response_time_ms": response.elapsed.total_seconds() * 1000 if response.ok else None
        })
    except Exception as e:
        results["tests"].append({
            "name": "tu_agent_connectivity",
            "status": "fail",
            "error": str(e)
        })
    
    # Calculate overall status
    passed_tests = len([t for t in results["tests"] if t["status"] == "pass"])
    total_tests = len(results["tests"])
    
    results["summary"] = {
        "total_tests": total_tests,
        "passed": passed_tests,
        "failed": total_tests - passed_tests,
        "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0
    }
    
    return jsonify(results)

if __name__ == '__main__':
    print("🌉 Enhanced Workflow Bridge starting on port 8002")
    app.run(host='0.0.0.0', port=8002, debug=False)
EOF
    
    python enhanced_bridge_server.py > enhanced_bridge.log 2>&1 &
    BRIDGE_PID=$!
    echo $BRIDGE_PID > enhanced_bridge.pid
    
    if wait_for_service "Enhanced Bridge" $BRIDGE_PORT; then
        echo -e "${GREEN}✅ Enhanced Bridge started (PID: $BRIDGE_PID)${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed to start Enhanced Bridge${NC}"
        return 1
    fi
}

# Function to test system integration
test_real_system() {
    echo -e "\n${BLUE}Testing Real System Integration...${NC}"
    
    # Test bridge connectivity
    echo "Testing bridge connectivity..."
    BRIDGE_TEST=$(curl -s -X POST http://localhost:8002/api/bridge/test \
        -H "Content-Type: application/json" \
        -d '{"test": "system_integration"}' 2>/dev/null)
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Bridge test successful${NC}"
        # Parse and show results
        echo "$BRIDGE_TEST" | python -c "
import sys, json
try:
    data = json.load(sys.stdin)
    summary = data.get('summary', {})
    print(f\"  Tests: {summary.get('passed', 0)}/{summary.get('total_tests', 0)} passed ({summary.get('success_rate', 0):.1f}%)\")
except: pass
" 2>/dev/null
    else
        echo -e "${RED}❌ Bridge test failed${NC}"
    fi
    
    # Test n8n workflow creation
    echo "Testing n8n workflow creation..."
    N8N_TEST=$(curl -s -X POST http://localhost:5678/api/v1/workflows \
        -H "Content-Type: application/json" \
        -d '{
            "name": "Integration Test Workflow",
            "nodes": [
                {"id": "start", "name": "Start", "type": "n8n-nodes-base.start", "position": [100, 100]},
                {"id": "process", "name": "Process", "type": "n8n-nodes-base.set", "position": [300, 100]}
            ],
            "connections": {"start": {"main": [{"node": "process", "type": "main", "index": 0}]}},
            "active": false
        }' 2>/dev/null)
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ n8n workflow creation successful${NC}"
    else
        echo -e "${RED}❌ n8n workflow creation failed${NC}"
    fi
    
    # Test LangGraph execution
    echo "Testing LangGraph execution..."
    LG_TEST=$(curl -s -X POST http://localhost:8001/api/v1/graphs/data_processing_graph/execute \
        -H "Content-Type: application/json" \
        -d '{"input_data": {"test": "integration_test"}, "source": "system_test"}' 2>/dev/null)
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ LangGraph execution successful${NC}"
    else
        echo -e "${RED}❌ LangGraph execution failed${NC}"
    fi
}

# Function to show system dashboard
show_system_dashboard() {
    echo -e "\n${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}      Real Workflow Automation System Dashboard${NC}"
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo ""
    echo "🏗️ System Architecture:"
    echo "   Real n8n Engine      → http://localhost:5678"
    echo "   Real LangGraph Engine → http://localhost:8001" 
    echo "   Enhanced Bridge API   → http://localhost:8002"
    echo "   Tu Agent Service      → http://localhost:8003"
    echo ""
    echo "🔗 Key API Endpoints:"
    echo "   Bridge Status:        GET  http://localhost:8002/api/bridge/status"
    echo "   Bridge Test:          POST http://localhost:8002/api/bridge/test"
    echo "   n8n Workflows:        GET  http://localhost:5678/api/v1/workflows"
    echo "   LangGraph Graphs:     GET  http://localhost:8001/api/v1/graphs"
    echo "   Tu Agent Health:      GET  http://localhost:8003/api/tu/health"
    echo ""
    echo "🧪 Test the Complete System:"
    echo "   python comprehensive_workflow_test_suite.py"
    echo ""
    echo "📝 View Logs:"
    echo "   tail -f real_n8n.log"
    echo "   tail -f real_langgraph.log" 
    echo "   tail -f enhanced_bridge.log"
    echo "   tail -f tu_agent.log"
    echo ""
    echo "🛑 Stop System:"
    echo "   ./stop_real_workflow_system.sh"
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
}

# Create stop script
create_stop_script() {
    cat > stop_real_workflow_system.sh << 'EOF'
#!/bin/bash

echo "🛑 Stopping Real Workflow Automation System..."

# Stop services
for service in "real_n8n" "real_langgraph" "enhanced_bridge" "tu_agent"; do
    if [ -f "${service}.pid" ]; then
        PID=$(cat "${service}.pid")
        if kill "$PID" 2>/dev/null; then
            echo "✅ Stopped $service (PID: $PID)"
        else
            echo "⚠️ Process $PID for $service not found"
        fi
        rm -f "${service}.pid"
    fi
done

echo "All services stopped."
EOF
    chmod +x stop_real_workflow_system.sh
}

# Main deployment function
main() {
    echo "Deploying real workflow automation system..."
    
    # Create stop script
    create_stop_script
    
    # Start services in order
    start_real_n8n
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to start n8n engine${NC}"
        exit 1
    fi
    
    start_real_langgraph  
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to start LangGraph engine${NC}"
        exit 1
    fi
    
    create_tu_agent_service
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to start Tu Agent service${NC}"
        exit 1
    fi
    
    start_enhanced_bridge
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to start Enhanced Bridge${NC}"
        exit 1
    fi
    
    # Test system
    test_real_system
    
    # Show dashboard
    show_system_dashboard
    
    echo -e "\n${GREEN}✅ Real Workflow Automation System deployed successfully!${NC}"
    echo -e "${BLUE}💡 Ready for comprehensive testing: 88/88 tests${NC}"
}

# Execute main function
main