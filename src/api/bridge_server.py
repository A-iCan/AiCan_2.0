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
