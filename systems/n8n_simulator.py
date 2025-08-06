#!/usr/bin/env python3
"""
n8n Workflow Simulator
Simulates n8n functionality without Docker for immediate integration testing
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
import time

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class WorkflowExecution:
    """Workflow execution record"""
    id: str
    workflow_id: str
    status: str  # running, completed, failed
    started_at: datetime
    completed_at: Optional[datetime] = None
    input_data: Dict[str, Any] = None
    output_data: Dict[str, Any] = None
    error: Optional[str] = None

class N8nSimulator:
    """Simulates n8n workflow engine functionality"""
    
    def __init__(self):
        self.workflows: Dict[str, Dict] = {}
        self.executions: Dict[str, WorkflowExecution] = {}
        self.webhooks: Dict[str, str] = {}  # webhook_id -> workflow_id
        self.running = False
        
    def load_workflows(self):
        """Load workflows from JSON files"""
        workflows_dir = Path("n8n-deployment/workflows")
        if not workflows_dir.exists():
            logger.warning("Workflows directory not found")
            return
            
        for workflow_file in workflows_dir.glob("*.json"):
            try:
                with open(workflow_file, 'r') as f:
                    workflow = json.load(f)
                    workflow_id = workflow.get('id', workflow_file.stem)
                    self.workflows[workflow_id] = workflow
                    logger.info(f"Loaded workflow: {workflow_id}")
            except Exception as e:
                logger.error(f"Error loading workflow {workflow_file}: {e}")
    
    async def execute_workflow(self, workflow_id: str, input_data: Dict[str, Any] = None) -> str:
        """Execute a workflow and return execution ID"""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        execution_id = f"exec_{int(time.time() * 1000)}"
        execution = WorkflowExecution(
            id=execution_id,
            workflow_id=workflow_id,
            status="running",
            started_at=datetime.now(),
            input_data=input_data or {}
        )
        
        self.executions[execution_id] = execution
        
        # Simulate workflow execution
        asyncio.create_task(self._simulate_execution(execution))
        
        return execution_id
    
    async def _simulate_execution(self, execution: WorkflowExecution):
        """Simulate workflow execution"""
        try:
            workflow = self.workflows[execution.workflow_id]
            logger.info(f"Executing workflow: {execution.workflow_id}")
            
            # Simulate processing time
            await asyncio.sleep(2)
            
            # Generate simulated output based on workflow type
            output_data = await self._generate_output(workflow, execution.input_data)
            
            execution.status = "completed"
            execution.completed_at = datetime.now()
            execution.output_data = output_data
            
            logger.info(f"Workflow {execution.workflow_id} completed: {execution.id}")
            
        except Exception as e:
            execution.status = "failed"
            execution.completed_at = datetime.now()
            execution.error = str(e)
            logger.error(f"Workflow {execution.workflow_id} failed: {e}")
    
    async def _generate_output(self, workflow: Dict, input_data: Dict) -> Dict[str, Any]:
        """Generate simulated output based on workflow"""
        workflow_name = workflow.get('name', '').lower()
        
        if 'data_sync' in workflow_name:
            return {
                "status": "success",
                "records_processed": 150,
                "sync_time": datetime.now().isoformat(),
                "source": "aican_agents",
                "destination": "external_system"
            }
        elif 'ai_orchestration' in workflow_name:
            return {
                "status": "success",
                "agents_coordinated": ["autonomous_code_improver", "tu_agent"],
                "tasks_completed": 5,
                "quality_improvement": 0.23
            }
        elif 'event_driven' in workflow_name:
            return {
                "status": "success",
                "events_processed": 12,
                "triggers_fired": 3,
                "notifications_sent": 2
            }
        else:
            return {
                "status": "success",
                "message": "Workflow completed successfully",
                "processed_at": datetime.now().isoformat(),
                "input_received": len(str(input_data))
            }
    
    def get_execution_status(self, execution_id: str) -> Optional[Dict]:
        """Get execution status"""
        if execution_id not in self.executions:
            return None
            
        execution = self.executions[execution_id]
        return asdict(execution)
    
    def list_workflows(self) -> List[Dict]:
        """List all available workflows"""
        return [
            {
                "id": wf_id,
                "name": workflow.get("name", wf_id),
                "description": workflow.get("description", ""),
                "nodes": len(workflow.get("nodes", [])),
                "active": workflow.get("active", True)
            }
            for wf_id, workflow in self.workflows.items()
        ]

# Global simulator instance
simulator = N8nSimulator()

# Flask app for n8n API simulation
app = Flask(__name__)
CORS(app)

@app.route('/api/v1/workflows')
def list_workflows():
    """List all workflows"""
    return jsonify(simulator.list_workflows())

@app.route('/api/v1/workflows/<workflow_id>/execute', methods=['POST'])
def execute_workflow(workflow_id):
    """Execute a workflow"""
    try:
        input_data = request.get_json() or {}
        
        # Run async execution in thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        execution_id = loop.run_until_complete(
            simulator.execute_workflow(workflow_id, input_data)
        )
        
        return jsonify({
            "success": True,
            "execution_id": execution_id,
            "status": "running"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400

@app.route('/api/v1/executions/<execution_id>')
def get_execution_status(execution_id):
    """Get execution status"""
    status = simulator.get_execution_status(execution_id)
    if status is None:
        return jsonify({"error": "Execution not found"}), 404
    
    # Convert datetime objects to strings for JSON serialization
    if status['started_at']:
        status['started_at'] = status['started_at'].isoformat()
    if status['completed_at']:
        status['completed_at'] = status['completed_at'].isoformat()
    
    return jsonify(status)

@app.route('/webhook/<webhook_id>', methods=['POST'])
def webhook_handler(webhook_id):
    """Handle webhook calls"""
    try:
        data = request.get_json() or {}
        
        # Find workflow for this webhook
        workflow_id = simulator.webhooks.get(webhook_id)
        if not workflow_id:
            # Auto-assign webhook to first available workflow
            workflows = simulator.list_workflows()
            if workflows:
                workflow_id = workflows[0]['id']
                simulator.webhooks[webhook_id] = workflow_id
        
        if workflow_id:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            execution_id = loop.run_until_complete(
                simulator.execute_workflow(workflow_id, data)
            )
            
            return jsonify({
                "success": True,
                "execution_id": execution_id,
                "webhook_id": webhook_id
            })
        else:
            return jsonify({"error": "No workflow configured for webhook"}), 400
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/status')
def get_status():
    """Get n8n simulator status"""
    return jsonify({
        "status": "running",
        "workflows_loaded": len(simulator.workflows),
        "active_executions": len([e for e in simulator.executions.values() if e.status == "running"]),
        "total_executions": len(simulator.executions),
        "uptime": "simulated",
        "version": "simulator-1.0"
    })

def run_simulator():
    """Run the n8n simulator"""
    print("🤖 Starting n8n Workflow Simulator")
    print("=" * 50)
    
    # Load workflows
    simulator.load_workflows()
    
    print(f"✅ Loaded {len(simulator.workflows)} workflows")
    print("🌐 API endpoints available:")
    print("  - GET  /api/v1/workflows - List workflows")
    print("  - POST /api/v1/workflows/<id>/execute - Execute workflow")
    print("  - GET  /api/v1/executions/<id> - Get execution status")
    print("  - POST /webhook/<id> - Webhook handler")
    print("  - GET  /api/v1/status - Simulator status")
    print("")
    print("🚀 n8n Simulator running on http://localhost:5678")
    print("💡 This simulates n8n functionality without Docker")
    
    # Run Flask app
    app.run(host='0.0.0.0', port=5678, debug=False)

if __name__ == "__main__":
    run_simulator()