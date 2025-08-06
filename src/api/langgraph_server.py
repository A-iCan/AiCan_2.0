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
