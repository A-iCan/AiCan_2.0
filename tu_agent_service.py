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
