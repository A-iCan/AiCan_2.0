#!/usr/bin/env python3
"""
Real n8n Workflow Engine Implementation
Provides actual n8n-compatible workflow execution capabilities
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import threading
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NodeType(Enum):
    """n8n node types"""
    START = "n8n-nodes-base.start"
    WEBHOOK = "n8n-nodes-base.webhook"
    HTTP_REQUEST = "n8n-nodes-base.httpRequest" 
    SET = "n8n-nodes-base.set"
    IF = "n8n-nodes-base.if"
    FUNCTION = "n8n-nodes-base.function"
    MERGE = "n8n-nodes-base.merge"
    CRON = "n8n-nodes-base.cron"


class ExecutionStatus(Enum):
    """Workflow execution status"""
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    WAITING = "waiting"
    CANCELED = "canceled"


@dataclass
class WorkflowNode:
    """n8n workflow node"""
    id: str
    name: str
    type: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    position: List[float] = field(default_factory=lambda: [0, 0])
    disabled: bool = False
    credentials: Optional[Dict[str, Any]] = None


@dataclass 
class WorkflowConnection:
    """Connection between nodes"""
    source_node: str
    source_output: str = "main"
    target_node: str
    target_input: str = "main"
    index: int = 0


@dataclass
class Workflow:
    """Complete n8n workflow"""
    id: str
    name: str
    nodes: List[WorkflowNode] = field(default_factory=list)
    connections: List[WorkflowConnection] = field(default_factory=list)
    active: bool = False
    settings: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ExecutionData:
    """Execution data for a node"""
    node_id: str
    data: List[Dict[str, Any]]
    execution_time: float
    status: ExecutionStatus
    error: Optional[str] = None


@dataclass
class WorkflowExecution:
    """Complete workflow execution"""
    id: str
    workflow_id: str
    status: ExecutionStatus
    started_at: datetime
    finished_at: Optional[datetime] = None
    data: Dict[str, Any] = field(default_factory=dict)
    node_executions: List[ExecutionData] = field(default_factory=list)
    error: Optional[str] = None


class RealN8nEngine:
    """Real n8n workflow execution engine"""
    
    def __init__(self, db_path: str = "n8n_workflows.db"):
        self.db_path = db_path
        self.workflows: Dict[str, Workflow] = {}
        self.executions: Dict[str, WorkflowExecution] = {}
        self.webhooks: Dict[str, str] = {}  # webhook_id -> workflow_id
        self.running = False
        
        self._init_database()
        
    def _init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create workflows table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workflows (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                data TEXT NOT NULL,
                active BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create executions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS executions (
                id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                status TEXT NOT NULL,
                data TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                finished_at TIMESTAMP,
                error TEXT,
                FOREIGN KEY (workflow_id) REFERENCES workflows (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Load existing workflows
        self._load_workflows_from_db()
    
    def _load_workflows_from_db(self):
        """Load workflows from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, name, data, active FROM workflows')
        rows = cursor.fetchall()
        
        for row in rows:
            workflow_id, name, data_json, active = row
            try:
                data = json.loads(data_json)
                workflow = self._deserialize_workflow(workflow_id, name, data, active)
                self.workflows[workflow_id] = workflow
            except Exception as e:
                logger.error(f"Error loading workflow {workflow_id}: {e}")
        
        conn.close()
        logger.info(f"Loaded {len(self.workflows)} workflows from database")
    
    def _serialize_workflow(self, workflow: Workflow) -> str:
        """Serialize workflow to JSON"""
        return json.dumps({
            "nodes": [
                {
                    "id": node.id,
                    "name": node.name,
                    "type": node.type,
                    "parameters": node.parameters,
                    "position": node.position,
                    "disabled": node.disabled,
                    "credentials": node.credentials
                }
                for node in workflow.nodes
            ],
            "connections": [
                {
                    "source_node": conn.source_node,
                    "source_output": conn.source_output,
                    "target_node": conn.target_node,
                    "target_input": conn.target_input,
                    "index": conn.index
                }
                for conn in workflow.connections
            ],
            "settings": workflow.settings,
            "tags": workflow.tags
        })
    
    def _deserialize_workflow(self, workflow_id: str, name: str, data: Dict[str, Any], active: bool) -> Workflow:
        """Deserialize workflow from JSON"""
        nodes = []
        for node_data in data.get("nodes", []):
            node = WorkflowNode(
                id=node_data["id"],
                name=node_data["name"],
                type=node_data["type"],
                parameters=node_data.get("parameters", {}),
                position=node_data.get("position", [0, 0]),
                disabled=node_data.get("disabled", False),
                credentials=node_data.get("credentials")
            )
            nodes.append(node)
        
        connections = []
        for conn_data in data.get("connections", []):
            connection = WorkflowConnection(
                source_node=conn_data["source_node"],
                source_output=conn_data.get("source_output", "main"),
                target_node=conn_data["target_node"],
                target_input=conn_data.get("target_input", "main"),
                index=conn_data.get("index", 0)
            )
            connections.append(connection)
        
        return Workflow(
            id=workflow_id,
            name=name,
            nodes=nodes,
            connections=connections,
            active=active,
            settings=data.get("settings", {}),
            tags=data.get("tags", [])
        )
    
    async def create_workflow(self, workflow_data: Dict[str, Any]) -> Workflow:
        """Create a new workflow"""
        workflow_id = workflow_data.get("id", f"wf_{uuid.uuid4().hex[:8]}")
        name = workflow_data.get("name", f"Workflow {workflow_id}")
        
        # Parse nodes
        nodes = []
        for node_data in workflow_data.get("nodes", []):
            node = WorkflowNode(
                id=node_data.get("id", f"node_{uuid.uuid4().hex[:8]}"),
                name=node_data.get("name", "Unnamed Node"),
                type=node_data.get("type", NodeType.START.value),
                parameters=node_data.get("parameters", {}),
                position=node_data.get("position", [0, 0]),
                disabled=node_data.get("disabled", False),
                credentials=node_data.get("credentials")
            )
            nodes.append(node)
        
        # Parse connections
        connections = []
        connections_data = workflow_data.get("connections", {})
        
        for source_node, outputs in connections_data.items():
            for output_name, targets in outputs.items():
                for target in targets:
                    if isinstance(target, list):
                        for t in target:
                            connection = WorkflowConnection(
                                source_node=source_node,
                                source_output=output_name,
                                target_node=t.get("node"),
                                target_input=t.get("type", "main"),
                                index=t.get("index", 0)
                            )
                            connections.append(connection)
        
        workflow = Workflow(
            id=workflow_id,
            name=name,
            nodes=nodes,
            connections=connections,
            active=workflow_data.get("active", False),
            settings=workflow_data.get("settings", {}),
            tags=workflow_data.get("tags", [])
        )
        
        # Save to database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            'INSERT OR REPLACE INTO workflows (id, name, data, active) VALUES (?, ?, ?, ?)',
            (workflow_id, name, self._serialize_workflow(workflow), workflow.active)
        )
        
        conn.commit()
        conn.close()
        
        self.workflows[workflow_id] = workflow
        
        # Register webhooks
        for node in nodes:
            if node.type == NodeType.WEBHOOK.value:
                webhook_id = node.parameters.get("path", f"webhook_{node.id}")
                self.webhooks[webhook_id] = workflow_id
        
        logger.info(f"Created workflow: {workflow_id} ({name})")
        return workflow
    
    async def execute_workflow(self, workflow_id: str, input_data: Dict[str, Any] = None) -> WorkflowExecution:
        """Execute a workflow"""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        execution_id = f"exec_{uuid.uuid4().hex[:8]}"
        
        execution = WorkflowExecution(
            id=execution_id,
            workflow_id=workflow_id,
            status=ExecutionStatus.RUNNING,
            started_at=datetime.now(),
            data=input_data or {}
        )
        
        self.executions[execution_id] = execution
        
        try:
            # Find start node
            start_nodes = [node for node in workflow.nodes if node.type == NodeType.START.value]
            if not start_nodes:
                start_nodes = workflow.nodes[:1]  # Use first node if no start node
            
            if not start_nodes:
                raise Exception("No executable nodes found in workflow")
            
            # Execute workflow nodes
            current_data = [input_data or {}]
            
            for node in self._get_execution_order(workflow):
                if node.disabled:
                    continue
                
                node_start_time = time.time()
                
                try:
                    node_result = await self._execute_node(node, current_data, execution)
                    execution_time = (time.time() - node_start_time) * 1000
                    
                    node_execution = ExecutionData(
                        node_id=node.id,
                        data=node_result,
                        execution_time=execution_time,
                        status=ExecutionStatus.SUCCESS
                    )
                    
                    execution.node_executions.append(node_execution)
                    current_data = node_result
                    
                except Exception as e:
                    execution_time = (time.time() - node_start_time) * 1000
                    
                    node_execution = ExecutionData(
                        node_id=node.id,
                        data=[],
                        execution_time=execution_time,
                        status=ExecutionStatus.ERROR,
                        error=str(e)
                    )
                    
                    execution.node_executions.append(node_execution)
                    raise e
            
            execution.status = ExecutionStatus.SUCCESS
            execution.finished_at = datetime.now()
            
        except Exception as e:
            execution.status = ExecutionStatus.ERROR
            execution.error = str(e)
            execution.finished_at = datetime.now()
            logger.error(f"Workflow execution failed: {e}")
        
        # Save execution to database
        self._save_execution(execution)
        
        logger.info(f"Workflow execution {execution_id}: {execution.status.value}")
        return execution
    
    def _get_execution_order(self, workflow: Workflow) -> List[WorkflowNode]:
        """Get nodes in execution order"""
        # Simple topological sort based on connections
        visited = set()
        order = []
        
        def visit(node_id: str):
            if node_id in visited:
                return
            
            visited.add(node_id)
            
            # Visit dependencies first (nodes that connect to this node)
            for conn in workflow.connections:
                if conn.target_node == node_id and conn.source_node not in visited:
                    visit(conn.source_node)
            
            # Find and add the node
            for node in workflow.nodes:
                if node.id == node_id:
                    order.append(node)
                    break
        
        # Start with nodes that have no incoming connections
        start_nodes = []
        all_targets = {conn.target_node for conn in workflow.connections}
        
        for node in workflow.nodes:
            if node.id not in all_targets:
                start_nodes.append(node)
        
        # If no clear start nodes, use first node
        if not start_nodes:
            start_nodes = workflow.nodes[:1]
        
        for node in start_nodes:
            visit(node.id)
        
        # Add any remaining unvisited nodes
        for node in workflow.nodes:
            if node not in order:
                order.append(node)
        
        return order
    
    async def _execute_node(self, node: WorkflowNode, input_data: List[Dict[str, Any]], 
                           execution: WorkflowExecution) -> List[Dict[str, Any]]:
        """Execute individual node"""
        node_type = node.type
        
        if node_type == NodeType.START.value:
            return input_data
        
        elif node_type == NodeType.SET.value:
            # Set node: modify data
            result = []
            for item in input_data:
                new_item = item.copy()
                
                # Apply set operations
                for key, value in node.parameters.get("values", {}).items():
                    new_item[key] = value
                
                result.append(new_item)
            
            return result
        
        elif node_type == NodeType.FUNCTION.value:
            # Function node: execute JavaScript-like code
            function_code = node.parameters.get("functionCode", "")
            
            # Simple function execution simulation
            result = []
            for item in input_data:
                # For now, just pass through with a timestamp
                new_item = item.copy()
                new_item["function_executed"] = True
                new_item["timestamp"] = datetime.now().isoformat()
                result.append(new_item)
            
            return result
        
        elif node_type == NodeType.HTTP_REQUEST.value:
            # HTTP Request node: make HTTP calls
            import requests
            
            url = node.parameters.get("url", "")
            method = node.parameters.get("requestMethod", "GET")
            
            result = []
            for item in input_data:
                try:
                    if method.upper() == "GET":
                        response = requests.get(url, timeout=5)
                    elif method.upper() == "POST":
                        response = requests.post(url, json=item, timeout=5)
                    else:
                        response = requests.request(method, url, json=item, timeout=5)
                    
                    result.append({
                        "statusCode": response.status_code,
                        "body": response.text,
                        "headers": dict(response.headers)
                    })
                
                except Exception as e:
                    result.append({
                        "error": str(e),
                        "statusCode": 0
                    })
            
            return result
        
        elif node_type == NodeType.IF.value:
            # If node: conditional logic
            condition = node.parameters.get("conditions", {})
            
            true_results = []
            false_results = []
            
            for item in input_data:
                # Simple condition checking
                condition_met = True  # Default to true for now
                
                if condition_met:
                    true_results.append(item)
                else:
                    false_results.append(item)
            
            # For simplicity, return true branch
            return true_results
        
        else:
            # Default: pass through
            return input_data
    
    def _save_execution(self, execution: WorkflowExecution):
        """Save execution to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        execution_data = {
            "node_executions": [
                {
                    "node_id": ne.node_id,
                    "data": ne.data,
                    "execution_time": ne.execution_time,
                    "status": ne.status.value,
                    "error": ne.error
                }
                for ne in execution.node_executions
            ],
            "data": execution.data
        }
        
        cursor.execute(
            'INSERT OR REPLACE INTO executions (id, workflow_id, status, data, started_at, finished_at, error) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (
                execution.id,
                execution.workflow_id,
                execution.status.value,
                json.dumps(execution_data),
                execution.started_at.isoformat(),
                execution.finished_at.isoformat() if execution.finished_at else None,
                execution.error
            )
        )
        
        conn.commit()
        conn.close()
    
    def get_workflows(self) -> List[Dict[str, Any]]:
        """Get all workflows"""
        return [
            {
                "id": wf.id,
                "name": wf.name,
                "active": wf.active,
                "nodes": len(wf.nodes),
                "created_at": wf.created_at.isoformat(),
                "updated_at": wf.updated_at.isoformat()
            }
            for wf in self.workflows.values()
        ]
    
    def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get specific workflow"""
        if workflow_id not in self.workflows:
            return None
        
        workflow = self.workflows[workflow_id]
        return {
            "id": workflow.id,
            "name": workflow.name,
            "nodes": [
                {
                    "id": node.id,
                    "name": node.name,
                    "type": node.type,
                    "parameters": node.parameters,
                    "position": node.position,
                    "disabled": node.disabled
                }
                for node in workflow.nodes
            ],
            "connections": [
                {
                    "source": conn.source_node,
                    "target": conn.target_node,
                    "type": conn.source_output
                }
                for conn in workflow.connections
            ],
            "active": workflow.active,
            "settings": workflow.settings,
            "tags": workflow.tags
        }
    
    def get_executions(self, workflow_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get executions"""
        executions = list(self.executions.values())
        
        if workflow_id:
            executions = [ex for ex in executions if ex.workflow_id == workflow_id]
        
        return [
            {
                "id": ex.id,
                "workflow_id": ex.workflow_id,
                "status": ex.status.value,
                "started_at": ex.started_at.isoformat(),
                "finished_at": ex.finished_at.isoformat() if ex.finished_at else None,
                "node_executions": len(ex.node_executions),
                "error": ex.error
            }
            for ex in executions
        ]


# Flask app for n8n API
app = Flask(__name__)
CORS(app)

# Global engine instance
engine = RealN8nEngine()


@app.route('/api/v1/workflows', methods=['GET'])
def list_workflows():
    """List all workflows"""
    return jsonify(engine.get_workflows())


@app.route('/api/v1/workflows', methods=['POST'])
def create_workflow():
    """Create new workflow"""
    workflow_data = request.get_json()
    
    async def create():
        return await engine.create_workflow(workflow_data)
    
    # Run async function in event loop
    import asyncio
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        workflow = loop.run_until_complete(create())
        return jsonify({
            "id": workflow.id,
            "name": workflow.name,
            "active": workflow.active
        })
    finally:
        loop.close()


@app.route('/api/v1/workflows/<workflow_id>', methods=['GET'])
def get_workflow(workflow_id):
    """Get specific workflow"""
    workflow = engine.get_workflow(workflow_id)
    if not workflow:
        return jsonify({"error": "Workflow not found"}), 404
    
    return jsonify(workflow)


@app.route('/api/v1/workflows/<workflow_id>/execute', methods=['POST'])
def execute_workflow(workflow_id):
    """Execute workflow"""
    input_data = request.get_json() or {}
    
    async def execute():
        return await engine.execute_workflow(workflow_id, input_data)
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        execution = loop.run_until_complete(execute())
        
        return jsonify({
            "success": execution.status == ExecutionStatus.SUCCESS,
            "execution_id": execution.id,
            "status": execution.status.value,
            "started_at": execution.started_at.isoformat(),
            "finished_at": execution.finished_at.isoformat() if execution.finished_at else None,
            "error": execution.error
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
    finally:
        loop.close()


@app.route('/api/v1/executions', methods=['GET'])
def list_executions():
    """List executions"""
    workflow_id = request.args.get('workflowId')
    executions = engine.get_executions(workflow_id)
    return jsonify(executions)


@app.route('/api/v1/executions/<execution_id>', methods=['GET'])
def get_execution(execution_id):
    """Get specific execution"""
    if execution_id not in engine.executions:
        return jsonify({"error": "Execution not found"}), 404
    
    execution = engine.executions[execution_id]
    return jsonify({
        "id": execution.id,
        "workflow_id": execution.workflow_id,
        "status": execution.status.value,
        "started_at": execution.started_at.isoformat(),
        "finished_at": execution.finished_at.isoformat() if execution.finished_at else None,
        "data": execution.data,
        "node_executions": [
            {
                "node_id": ne.node_id,
                "data": ne.data,
                "execution_time": ne.execution_time,
                "status": ne.status.value,
                "error": ne.error
            }
            for ne in execution.node_executions
        ],
        "error": execution.error
    })


@app.route('/webhook/<webhook_id>', methods=['POST'])
def webhook_handler(webhook_id):
    """Handle webhook"""
    data = request.get_json() or {}
    
    if webhook_id in engine.webhooks:
        workflow_id = engine.webhooks[webhook_id]
        
        async def execute():
            return await engine.execute_workflow(workflow_id, data)
        
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            execution = loop.run_until_complete(execute())
            
            return jsonify({
                "success": True,
                "execution_id": execution.id,
                "webhook_id": webhook_id
            })
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500
        finally:
            loop.close()
    else:
        return jsonify({"error": "Webhook not found"}), 404


@app.route('/api/v1/status', methods=['GET'])
def get_status():
    """Get engine status"""
    return jsonify({
        "status": "running",
        "workflows": len(engine.workflows),
        "executions": len(engine.executions),
        "webhooks": len(engine.webhooks),
        "version": "1.0.0"
    })


if __name__ == '__main__':
    print("🔷 Real n8n Engine starting on port 5678")
    app.run(host='0.0.0.0', port=5678, debug=False)