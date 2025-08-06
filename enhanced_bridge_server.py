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
