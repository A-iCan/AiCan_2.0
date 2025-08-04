#!/usr/bin/env python3
"""
n8n Simulation Server

Simulates n8n functionality for AMNU integration testing
when Docker is not available. Provides REST API endpoints
that mimic n8n behavior for workflow automation.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import uuid

# Simple HTTP server simulation
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import threading


@dataclass
class N8nWorkflow:
    """Simulated n8n workflow"""
    id: str
    name: str
    active: bool
    nodes: List[Dict[str, Any]]
    connections: Dict[str, Any]
    settings: Dict[str, Any]
    executions: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime


@dataclass
class N8nExecution:
    """Simulated n8n execution"""
    id: str
    workflow_id: str
    status: str  # running, success, error
    start_time: datetime
    end_time: Optional[datetime]
    data: Dict[str, Any]
    error: Optional[str] = None


class N8nSimulationServer:
    """Simulates n8n server functionality"""
    
    def __init__(self, port: int = 5678):
        self.port = port
        self.workflows: Dict[str, N8nWorkflow] = {}
        self.executions: Dict[str, N8nExecution] = {}
        self.webhooks: Dict[str, str] = {}  # webhook_id -> workflow_id
        
        # Load sample workflows
        self._initialize_sample_workflows()
        
        self.logger = logging.getLogger(__name__)
        self.server = None
        self.server_thread = None
    
    def _initialize_sample_workflows(self):
        """Initialize sample workflows for testing"""
        # AiCan Core Integration Workflow
        aican_workflow = N8nWorkflow(
            id="aican_core_integration",
            name="AiCan Core Integration",
            active=True,
            nodes=[
                {
                    "id": "webhook_trigger",
                    "name": "AiCan Webhook",
                    "type": "webhook",
                    "parameters": {
                        "path": "aican-webhook",
                        "httpMethod": "POST"
                    },
                    "position": [250, 300]
                },
                {
                    "id": "process_request",
                    "name": "Process Request",
                    "type": "function",
                    "parameters": {
                        "functionCode": "return [{json: {processed: true, timestamp: new Date()}}];"
                    },
                    "position": [450, 300]
                },
                {
                    "id": "notify_tu_agent",
                    "name": "Notify Tu Agent",
                    "type": "http_request",
                    "parameters": {
                        "url": "http://localhost:8080/api/tu/notify",
                        "method": "POST"
                    },
                    "position": [650, 300]
                }
            ],
            connections={
                "webhook_trigger": {"main": [["process_request"]]},
                "process_request": {"main": [["notify_tu_agent"]]}
            },
            settings={
                "saveDataSuccessExecution": "all",
                "saveExecutionProgress": True
            },
            executions=[],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        self.workflows[aican_workflow.id] = aican_workflow
        self.webhooks["aican-webhook"] = aican_workflow.id
        
        # Data Sync Workflow
        data_sync_workflow = N8nWorkflow(
            id="data_sync_workflow",
            name="Multi-Source Data Sync",
            active=True,
            nodes=[
                {
                    "id": "schedule_trigger",
                    "name": "Schedule Trigger",
                    "type": "schedule",
                    "parameters": {
                        "rule": {"interval": [{"field": "minutes", "minutesInterval": 15}]}
                    },
                    "position": [250, 300]
                },
                {
                    "id": "fetch_source_data",
                    "name": "Fetch Source Data",
                    "type": "http_request",
                    "parameters": {
                        "url": "http://localhost:8080/api/data/source",
                        "method": "GET"
                    },
                    "position": [450, 300]
                },
                {
                    "id": "transform_data",
                    "name": "Transform Data",
                    "type": "function",
                    "parameters": {
                        "functionCode": "return [{json: {transformed: true, count: items.length}}];"
                    },
                    "position": [650, 300]
                }
            ],
            connections={
                "schedule_trigger": {"main": [["fetch_source_data"]]},
                "fetch_source_data": {"main": [["transform_data"]]}
            },
            settings={
                "executionOrder": "v1"
            },
            executions=[],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        self.workflows[data_sync_workflow.id] = data_sync_workflow
    
    def start_server(self):
        """Start the simulation server"""
        class N8nRequestHandler(BaseHTTPRequestHandler):
            def __init__(self, simulation_server, *args, **kwargs):
                self.simulation_server = simulation_server
                super().__init__(*args, **kwargs)
            
            def do_GET(self):
                """Handle GET requests"""
                parsed_path = urllib.parse.urlparse(self.path)
                path = parsed_path.path
                
                if path == "/healthz":
                    self._send_json_response({"status": "ok"})
                elif path == "/api/workflows":
                    workflows = [asdict(wf) for wf in self.simulation_server.workflows.values()]
                    self._send_json_response({"data": workflows})
                elif path.startswith("/api/workflows/"):
                    workflow_id = path.split("/")[-1]
                    if workflow_id in self.simulation_server.workflows:
                        workflow = asdict(self.simulation_server.workflows[workflow_id])
                        self._send_json_response({"data": workflow})
                    else:
                        self._send_error_response(404, "Workflow not found")
                elif path == "/api/executions":
                    executions = [asdict(ex) for ex in self.simulation_server.executions.values()]
                    self._send_json_response({"data": executions})
                else:
                    self._send_error_response(404, "Not found")
            
            def do_POST(self):
                """Handle POST requests"""
                parsed_path = urllib.parse.urlparse(self.path)
                path = parsed_path.path
                
                # Read request body
                content_length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else ""
                
                try:
                    data = json.loads(body) if body else {}
                except json.JSONDecodeError:
                    data = {}
                
                if path.startswith("/webhook/"):
                    webhook_path = path.split("/webhook/")[1]
                    result = self.simulation_server._handle_webhook(webhook_path, data)
                    self._send_json_response(result)
                elif path == "/api/workflows":
                    result = self.simulation_server._create_workflow(data)
                    self._send_json_response(result)
                elif path.startswith("/api/workflows/") and path.endswith("/execute"):
                    workflow_id = path.split("/")[3]
                    result = self.simulation_server._execute_workflow(workflow_id, data)
                    self._send_json_response(result)
                else:
                    self._send_error_response(404, "Not found")
            
            def _send_json_response(self, data: Dict[str, Any], status_code: int = 200):
                """Send JSON response"""
                self.send_response(status_code)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                response = json.dumps(data, default=str, indent=2)
                self.wfile.write(response.encode())
            
            def _send_error_response(self, status_code: int, message: str):
                """Send error response"""
                self.send_response(status_code)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                error_response = json.dumps({"error": message})
                self.wfile.write(error_response.encode())
            
            def log_message(self, format, *args):
                """Override to reduce logging noise"""
                pass
        
        # Create handler with simulation server reference
        def handler_factory(*args, **kwargs):
            return N8nRequestHandler(self, *args, **kwargs)
        
        self.server = HTTPServer(('localhost', self.port), handler_factory)
        self.server_thread = threading.Thread(target=self.server.serve_forever)
        self.server_thread.daemon = True
        self.server_thread.start()
        
        self.logger.info(f"n8n Simulation Server started on http://localhost:{self.port}")
    
    def stop_server(self):
        """Stop the simulation server"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            if self.server_thread:
                self.server_thread.join()
            self.logger.info("n8n Simulation Server stopped")
    
    def _handle_webhook(self, webhook_path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle webhook requests"""
        if webhook_path in self.webhooks:
            workflow_id = self.webhooks[webhook_path]
            return self._execute_workflow(workflow_id, data)
        else:
            return {"error": f"Webhook {webhook_path} not found"}
    
    def _create_workflow(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new workflow"""
        workflow_id = str(uuid.uuid4())
        
        workflow = N8nWorkflow(
            id=workflow_id,
            name=workflow_data.get("name", "New Workflow"),
            active=workflow_data.get("active", True),
            nodes=workflow_data.get("nodes", []),
            connections=workflow_data.get("connections", {}),
            settings=workflow_data.get("settings", {}),
            executions=[],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        self.workflows[workflow_id] = workflow
        return {"data": asdict(workflow)}
    
    def _execute_workflow(self, workflow_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a workflow"""
        if workflow_id not in self.workflows:
            return {"error": f"Workflow {workflow_id} not found"}
        
        workflow = self.workflows[workflow_id]
        
        if not workflow.active:
            return {"error": f"Workflow {workflow_id} is not active"}
        
        # Create execution
        execution_id = str(uuid.uuid4())
        execution = N8nExecution(
            id=execution_id,
            workflow_id=workflow_id,
            status="running",
            start_time=datetime.now(),
            end_time=None,
            data=input_data
        )
        
        self.executions[execution_id] = execution
        
        # Simulate workflow execution
        import time
        import random
        
        # Simulate processing time
        time.sleep(random.uniform(0.1, 0.5))
        
        # Simulate success/failure (90% success rate)
        if random.random() < 0.9:
            execution.status = "success"
            execution.end_time = datetime.now()
            
            # Generate mock results
            result_data = {
                "workflow_id": workflow_id,
                "execution_id": execution_id,
                "nodes_executed": len(workflow.nodes),
                "success": True,
                "output": {
                    "processed_items": random.randint(1, 10),
                    "processing_time": random.uniform(0.1, 2.0),
                    "timestamp": datetime.now().isoformat()
                }
            }
            
            execution.data.update(result_data)
            
        else:
            execution.status = "error"
            execution.end_time = datetime.now()
            execution.error = "Simulated workflow execution error"
            
            result_data = {
                "workflow_id": workflow_id,
                "execution_id": execution_id,
                "success": False,
                "error": execution.error
            }
        
        # Add execution to workflow history
        workflow.executions.append({
            "id": execution_id,
            "status": execution.status,
            "start_time": execution.start_time.isoformat(),
            "end_time": execution.end_time.isoformat() if execution.end_time else None
        })
        
        return {
            "data": {
                "executionId": execution_id,
                "status": execution.status,
                "data": execution.data
            }
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get server status"""
        return {
            "status": "running",
            "port": self.port,
            "workflows": len(self.workflows),
            "executions": len(self.executions),
            "webhooks": len(self.webhooks),
            "uptime": "simulated"
        }


async def demo_n8n_simulation():
    """Demo the n8n simulation server"""
    print("🤖 n8n Simulation Server Demo")
    print("=" * 40)
    
    # Start simulation server
    server = N8nSimulationServer(port=5678)
    server.start_server()
    
    print(f"✅ n8n Simulation Server started on http://localhost:5678")
    
    # Wait for server to be ready
    await asyncio.sleep(1)
    
    # Test server endpoints
    import urllib.request
    import urllib.error
    
    print(f"\n🔍 Testing Server Endpoints:")
    
    try:
        # Test health endpoint
        with urllib.request.urlopen("http://localhost:5678/healthz") as response:
            health_data = json.loads(response.read().decode())
            print(f"   ✅ Health Check: {health_data['status']}")
    except urllib.error.URLError:
        print(f"   ❌ Health Check: Failed")
    
    try:
        # Test workflows endpoint
        with urllib.request.urlopen("http://localhost:5678/api/workflows") as response:
            workflows_data = json.loads(response.read().decode())
            print(f"   ✅ Workflows API: {len(workflows_data['data'])} workflows available")
    except urllib.error.URLError:
        print(f"   ❌ Workflows API: Failed")
    
    # Test webhook execution
    print(f"\n🔗 Testing Webhook Execution:")
    try:
        webhook_data = json.dumps({
            "task": "test_webhook_execution",
            "source": "amnu_demo",
            "timestamp": datetime.now().isoformat()
        }).encode()
        
        req = urllib.request.Request(
            "http://localhost:5678/webhook/aican-webhook",
            data=webhook_data,
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req) as response:
            webhook_result = json.loads(response.read().decode())
            print(f"   ✅ Webhook Execution: {webhook_result['data']['status']}")
            print(f"      • Execution ID: {webhook_result['data']['executionId']}")
            print(f"      • Success: {webhook_result['data']['data'].get('success', False)}")
    except urllib.error.URLError as e:
        print(f"   ❌ Webhook Execution: Failed - {e}")
    
    # Display server status
    print(f"\n📊 Server Status:")
    status = server.get_status()
    print(f"   • Status: {status['status']}")
    print(f"   • Port: {status['port']}")
    print(f"   • Workflows: {status['workflows']}")
    print(f"   • Executions: {status['executions']}")
    print(f"   • Webhooks: {status['webhooks']}")
    
    # Show available workflows
    print(f"\n📋 Available Workflows:")
    for workflow_id, workflow in server.workflows.items():
        print(f"   🔄 {workflow.name}")
        print(f"      • ID: {workflow_id}")
        print(f"      • Active: {'✅' if workflow.active else '❌'}")
        print(f"      • Nodes: {len(workflow.nodes)}")
        print(f"      • Executions: {len(workflow.executions)}")
    
    print(f"\n🌐 n8n Simulation Server Access:")
    print(f"   • Base URL: http://localhost:5678")
    print(f"   • Health Check: http://localhost:5678/healthz")
    print(f"   • Workflows API: http://localhost:5678/api/workflows")
    print(f"   • Webhook: http://localhost:5678/webhook/aican-webhook")
    
    print(f"\n⏱️  Server will run for 10 seconds for testing...")
    await asyncio.sleep(10)
    
    # Stop server
    server.stop_server()
    print(f"\n🛑 n8n Simulation Server stopped")
    print(f"✨ n8n Simulation Demo Complete!")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(demo_n8n_simulation())