#!/usr/bin/env python3
"""
Workflow Automation Bridge - n8n and LangGraph Integration

This module provides a unified interface bridging n8n workflow automation
with LangGraph agent orchestration, enabling seamless coordination between
visual workflow design and intelligent agent execution.

Chain of Command: Claude Code → Tu Agent → User
SOLID Principles: Strictly enforced throughout implementation
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Callable, TypedDict
from uuid import uuid4
import aiohttp
from pathlib import Path

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.checkpoint import MemorySaver
from langgraph.prebuilt import ToolExecutor, ToolInvocation

# AiCan imports
from aican.state.models import (
    AiCanAgentState, Task, TaskStatus, TaskPriority,
    AgentRole, Artifact, ArtifactType
)
from aican.agents.tu_agent_supervisor import TuAgentSupervisor, OperationType
from aican.orchestration.supervisor_agent import SupervisorAgent

logger = logging.getLogger(__name__)


class BridgeMode(Enum):
    """Operation modes for the bridge"""
    N8N_TO_LANGGRAPH = auto()  # n8n triggers LangGraph workflows
    LANGGRAPH_TO_N8N = auto()  # LangGraph triggers n8n workflows
    BIDIRECTIONAL = auto()      # Full bidirectional communication
    HYBRID = auto()            # Intelligent mode selection


class IntegrationProtocol(Enum):
    """Communication protocols"""
    WEBHOOK = "webhook"
    WEBSOCKET = "websocket"
    REST_API = "rest_api"
    MESSAGE_QUEUE = "message_queue"
    EVENT_STREAM = "event_stream"


@dataclass
class WorkflowState(TypedDict):
    """Unified workflow state for both systems"""
    workflow_id: str
    source_system: str  # 'n8n' or 'langgraph'
    current_step: str
    agents_involved: List[str]
    data_payload: Dict[str, Any]
    execution_history: List[Dict[str, Any]]
    error_state: Optional[Dict[str, Any]]
    tu_approval_status: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class BridgeConfiguration:
    """Configuration for the automation bridge"""
    n8n_base_url: str = "http://localhost:5678"
    n8n_api_key: Optional[str] = None
    langgraph_checkpoint_dir: str = "/tmp/langgraph_checkpoints"
    mode: BridgeMode = BridgeMode.BIDIRECTIONAL
    protocol: IntegrationProtocol = IntegrationProtocol.WEBHOOK
    sync_interval_seconds: int = 30
    max_retry_attempts: int = 3
    enable_tu_approval: bool = True
    enable_metrics: bool = True
    webhook_secret: Optional[str] = None


@dataclass
class WorkflowMapping:
    """Maps n8n workflows to LangGraph graphs"""
    n8n_workflow_id: str
    langgraph_name: str
    trigger_conditions: List[str]
    data_transformations: Dict[str, Callable]
    agent_assignments: Dict[str, str]
    priority: TaskPriority = TaskPriority.NORMAL
    requires_approval: bool = False


class WorkflowAutomationBridge:
    """
    Bridge between n8n and LangGraph for unified workflow automation.
    Implements SOLID principles with clear separation of concerns.
    """
    
    def __init__(self, config: Optional[BridgeConfiguration] = None):
        self.config = config or BridgeConfiguration()
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # System components
        self.tu_supervisor: Optional[TuAgentSupervisor] = None
        self.supervisor_agent: Optional[SupervisorAgent] = None
        self.n8n_client: Optional[N8nAPIClient] = None
        self.langgraph_engine: Optional[LangGraphEngine] = None
        
        # State management
        self.active_workflows: Dict[str, WorkflowState] = {}
        self.workflow_mappings: Dict[str, WorkflowMapping] = {}
        self.execution_cache: Dict[str, Any] = {}
        
        # Metrics
        self.metrics = BridgeMetrics()
        
        # Event handlers
        self.event_handlers: Dict[str, List[Callable]] = {
            "workflow_started": [],
            "workflow_completed": [],
            "workflow_failed": [],
            "agent_invoked": [],
            "approval_required": []
        }
    
    async def initialize(self) -> None:
        """Initialize the bridge components"""
        self.logger.info("Initializing Workflow Automation Bridge...")
        
        # Initialize Tu Agent supervisor for approval flow
        if self.config.enable_tu_approval:
            self.tu_supervisor = TuAgentSupervisor()
            await self.tu_supervisor.initialize()
        
        # Initialize n8n client
        self.n8n_client = N8nAPIClient(
            base_url=self.config.n8n_base_url,
            api_key=self.config.n8n_api_key
        )
        await self.n8n_client.connect()
        
        # Initialize LangGraph engine
        self.langgraph_engine = LangGraphEngine(
            checkpoint_dir=self.config.langgraph_checkpoint_dir
        )
        await self.langgraph_engine.initialize()
        
        # Load workflow mappings
        await self._load_workflow_mappings()
        
        # Start synchronization if configured
        if self.config.mode in [BridgeMode.BIDIRECTIONAL, BridgeMode.HYBRID]:
            asyncio.create_task(self._sync_loop())
        
        self.logger.info("Workflow Automation Bridge initialized successfully")
    
    async def shutdown(self) -> None:
        """Shutdown the bridge gracefully"""
        self.logger.info("Shutting down Workflow Automation Bridge...")
        
        # Complete active workflows
        for workflow_id in list(self.active_workflows.keys()):
            await self._complete_workflow(workflow_id, force=True)
        
        # Disconnect clients
        if self.n8n_client:
            await self.n8n_client.disconnect()
        
        if self.langgraph_engine:
            await self.langgraph_engine.shutdown()
        
        self.logger.info("Workflow Automation Bridge shutdown complete")
    
    async def execute_n8n_workflow(
        self,
        workflow_id: str,
        input_data: Dict[str, Any],
        wait_for_completion: bool = True
    ) -> Dict[str, Any]:
        """Execute an n8n workflow from LangGraph"""
        self.logger.info(f"Executing n8n workflow: {workflow_id}")
        
        # Create workflow state
        state = WorkflowState(
            workflow_id=f"n8n_{workflow_id}_{uuid4().hex[:8]}",
            source_system="langgraph",
            current_step="initialization",
            agents_involved=[],
            data_payload=input_data,
            execution_history=[],
            error_state=None,
            tu_approval_status=None,
            metadata={"n8n_workflow_id": workflow_id}
        )
        
        self.active_workflows[state["workflow_id"]] = state
        
        try:
            # Check if approval required
            if await self._requires_approval(workflow_id, input_data):
                approval = await self._request_tu_approval(
                    operation_type=OperationType.WORKFLOW_EXECUTION,
                    details={
                        "workflow_id": workflow_id,
                        "source": "langgraph",
                        "input_data": input_data
                    }
                )
                
                if not approval:
                    raise Exception("Tu Agent approval denied")
                
                state["tu_approval_status"] = "approved"
            
            # Execute n8n workflow
            execution_result = await self.n8n_client.execute_workflow(
                workflow_id=workflow_id,
                data=input_data
            )
            
            state["execution_history"].append({
                "timestamp": datetime.now().isoformat(),
                "system": "n8n",
                "action": "workflow_executed",
                "result": execution_result
            })
            
            # Wait for completion if requested
            if wait_for_completion:
                final_result = await self._wait_for_n8n_completion(
                    execution_result["execution_id"]
                )
                state["execution_history"].append({
                    "timestamp": datetime.now().isoformat(),
                    "system": "n8n",
                    "action": "workflow_completed",
                    "result": final_result
                })
                
                # Process result through LangGraph if mapping exists
                if workflow_id in self.workflow_mappings:
                    langgraph_result = await self._process_through_langgraph(
                        self.workflow_mappings[workflow_id],
                        final_result
                    )
                    state["execution_history"].append({
                        "timestamp": datetime.now().isoformat(),
                        "system": "langgraph",
                        "action": "post_processing",
                        "result": langgraph_result
                    })
            
            # Update metrics
            self.metrics.workflows_executed += 1
            self.metrics.n8n_executions += 1
            
            # Trigger event
            await self._trigger_event("workflow_completed", state)
            
            return {
                "success": True,
                "workflow_id": state["workflow_id"],
                "execution_history": state["execution_history"],
                "final_state": state
            }
            
        except Exception as e:
            self.logger.error(f"Error executing n8n workflow: {e}")
            state["error_state"] = {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            
            self.metrics.failed_executions += 1
            await self._trigger_event("workflow_failed", state)
            
            return {
                "success": False,
                "error": str(e),
                "workflow_id": state["workflow_id"]
            }
        
        finally:
            # Clean up state
            if state["workflow_id"] in self.active_workflows:
                del self.active_workflows[state["workflow_id"]]
    
    async def execute_langgraph_workflow(
        self,
        graph_name: str,
        input_state: Dict[str, Any],
        n8n_trigger_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a LangGraph workflow from n8n"""
        self.logger.info(f"Executing LangGraph workflow: {graph_name}")
        
        # Create workflow state
        state = WorkflowState(
            workflow_id=f"lg_{graph_name}_{uuid4().hex[:8]}",
            source_system="n8n" if n8n_trigger_id else "direct",
            current_step="initialization",
            agents_involved=[],
            data_payload=input_state,
            execution_history=[],
            error_state=None,
            tu_approval_status=None,
            metadata={"langgraph_name": graph_name}
        )
        
        self.active_workflows[state["workflow_id"]] = state
        
        try:
            # Build LangGraph workflow
            graph = await self._build_langgraph_workflow(graph_name, input_state)
            
            # Execute graph
            result = await self.langgraph_engine.execute(
                graph=graph,
                input_state=input_state,
                checkpointer=MemorySaver()
            )
            
            state["execution_history"].append({
                "timestamp": datetime.now().isoformat(),
                "system": "langgraph",
                "action": "workflow_executed",
                "result": result
            })
            
            # If triggered by n8n, send result back
            if n8n_trigger_id:
                await self._send_result_to_n8n(n8n_trigger_id, result)
            
            # Update metrics
            self.metrics.workflows_executed += 1
            self.metrics.langgraph_executions += 1
            
            # Trigger event
            await self._trigger_event("workflow_completed", state)
            
            return {
                "success": True,
                "workflow_id": state["workflow_id"],
                "result": result,
                "execution_history": state["execution_history"]
            }
            
        except Exception as e:
            self.logger.error(f"Error executing LangGraph workflow: {e}")
            state["error_state"] = {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
            
            self.metrics.failed_executions += 1
            await self._trigger_event("workflow_failed", state)
            
            return {
                "success": False,
                "error": str(e),
                "workflow_id": state["workflow_id"]
            }
        
        finally:
            # Clean up state
            if state["workflow_id"] in self.active_workflows:
                del self.active_workflows[state["workflow_id"]]
    
    async def create_hybrid_workflow(
        self,
        name: str,
        n8n_components: List[str],
        langgraph_components: List[str],
        coordination_logic: Dict[str, Any]
    ) -> WorkflowMapping:
        """Create a hybrid workflow combining n8n and LangGraph"""
        self.logger.info(f"Creating hybrid workflow: {name}")
        
        # Create n8n workflow
        n8n_workflow = await self.n8n_client.create_workflow({
            "name": f"{name}_n8n",
            "nodes": await self._generate_n8n_nodes(n8n_components),
            "settings": {
                "executionOrder": "v1",
                "saveManualExecutions": True
            }
        })
        
        # Create LangGraph components
        langgraph_name = f"{name}_langgraph"
        await self._register_langgraph_workflow(
            name=langgraph_name,
            components=langgraph_components,
            coordination=coordination_logic
        )
        
        # Create mapping
        mapping = WorkflowMapping(
            n8n_workflow_id=n8n_workflow["id"],
            langgraph_name=langgraph_name,
            trigger_conditions=coordination_logic.get("triggers", []),
            data_transformations={},
            agent_assignments=coordination_logic.get("agents", {}),
            priority=TaskPriority.NORMAL,
            requires_approval=coordination_logic.get("requires_approval", False)
        )
        
        self.workflow_mappings[n8n_workflow["id"]] = mapping
        
        self.logger.info(f"Hybrid workflow created: {name}")
        return mapping
    
    async def handle_webhook(
        self,
        webhook_id: str,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> Dict[str, Any]:
        """Handle incoming webhook from n8n or external sources"""
        self.logger.debug(f"Handling webhook: {webhook_id}")
        
        # Validate webhook if secret configured
        if self.config.webhook_secret:
            if not self._validate_webhook_signature(headers, payload):
                return {"error": "Invalid webhook signature"}
        
        # Determine source and route accordingly
        if webhook_id.startswith("n8n_"):
            return await self._handle_n8n_webhook(webhook_id, payload)
        elif webhook_id.startswith("lg_"):
            return await self._handle_langgraph_webhook(webhook_id, payload)
        else:
            return await self._handle_external_webhook(webhook_id, payload)
    
    async def _build_langgraph_workflow(
        self,
        graph_name: str,
        input_state: Dict[str, Any]
    ) -> StateGraph:
        """Build a LangGraph workflow dynamically"""
        
        # Create state graph
        graph = StateGraph(WorkflowState)
        
        # Add initialization node
        async def initialize_workflow(state: WorkflowState) -> WorkflowState:
            state["current_step"] = "processing"
            state["execution_history"].append({
                "timestamp": datetime.now().isoformat(),
                "action": "workflow_initialized"
            })
            return state
        
        # Add agent coordination node
        async def coordinate_agents(state: WorkflowState) -> WorkflowState:
            # Select agents based on task
            selected_agents = await self._select_agents_for_task(state["data_payload"])
            state["agents_involved"] = selected_agents
            
            # Coordinate agent execution
            for agent_id in selected_agents:
                agent_result = await self._invoke_agent(agent_id, state["data_payload"])
                state["execution_history"].append({
                    "timestamp": datetime.now().isoformat(),
                    "agent": agent_id,
                    "result": agent_result
                })
            
            state["current_step"] = "synthesis"
            return state
        
        # Add synthesis node
        async def synthesize_results(state: WorkflowState) -> WorkflowState:
            # Aggregate agent results
            results = [
                h["result"] for h in state["execution_history"]
                if "agent" in h
            ]
            
            state["data_payload"]["synthesized_result"] = {
                "agent_count": len(state["agents_involved"]),
                "combined_output": results,
                "timestamp": datetime.now().isoformat()
            }
            
            state["current_step"] = "completed"
            return state
        
        # Build graph
        graph.add_node("initialize", initialize_workflow)
        graph.add_node("coordinate", coordinate_agents)
        graph.add_node("synthesize", synthesize_results)
        
        # Add edges
        graph.set_entry_point("initialize")
        graph.add_edge("initialize", "coordinate")
        graph.add_edge("coordinate", "synthesize")
        graph.add_edge("synthesize", END)
        
        return graph.compile()
    
    async def _select_agents_for_task(self, task_data: Dict[str, Any]) -> List[str]:
        """Select appropriate agents for a task"""
        # Simplified agent selection logic
        task_type = task_data.get("type", "general")
        
        agent_mapping = {
            "code": ["autonomous_code_improver", "code_reviewer"],
            "data": ["data_processor", "analytics_agent"],
            "workflow": ["workflow_manager", "orchestrator"],
            "general": ["tu_agent_supervisor", "coordinator"]
        }
        
        return agent_mapping.get(task_type, agent_mapping["general"])
    
    async def _invoke_agent(self, agent_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke a specific agent"""
        # Simulate agent invocation
        await self._trigger_event("agent_invoked", {"agent_id": agent_id, "data": data})
        
        return {
            "agent_id": agent_id,
            "status": "completed",
            "output": f"Processed by {agent_id}",
            "timestamp": datetime.now().isoformat()
        }
    
    async def _request_tu_approval(
        self,
        operation_type: OperationType,
        details: Dict[str, Any]
    ) -> bool:
        """Request approval from Tu Agent"""
        if not self.tu_supervisor:
            return True  # Auto-approve if Tu not configured
        
        request_id = await self.tu_supervisor.request_approval(
            operation_type=operation_type,
            description="Workflow execution approval",
            details=details,
            requesting_agent="workflow_automation_bridge"
        )
        
        # Wait for approval (with timeout)
        timeout = 30  # seconds
        start_time = datetime.now()
        
        while (datetime.now() - start_time).seconds < timeout:
            status = await self.tu_supervisor.get_approval_status(request_id)
            if status and status.decision.value == "APPROVED":
                return True
            elif status and status.decision.value == "DENIED":
                return False
            
            await asyncio.sleep(1)
        
        return False  # Timeout = denial
    
    async def _sync_loop(self) -> None:
        """Synchronization loop for bidirectional mode"""
        while True:
            try:
                # Sync n8n workflows
                n8n_workflows = await self.n8n_client.list_workflows()
                
                # Sync LangGraph states
                langgraph_states = await self.langgraph_engine.list_active_graphs()
                
                # Update metrics
                self.metrics.last_sync = datetime.now()
                
            except Exception as e:
                self.logger.error(f"Sync loop error: {e}")
            
            await asyncio.sleep(self.config.sync_interval_seconds)
    
    async def _trigger_event(self, event_type: str, data: Any) -> None:
        """Trigger event handlers"""
        if event_type in self.event_handlers:
            for handler in self.event_handlers[event_type]:
                try:
                    await handler(data)
                except Exception as e:
                    self.logger.error(f"Event handler error: {e}")
    
    def register_event_handler(self, event_type: str, handler: Callable) -> None:
        """Register an event handler"""
        if event_type in self.event_handlers:
            self.event_handlers[event_type].append(handler)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get bridge metrics"""
        return asdict(self.metrics)


@dataclass
class BridgeMetrics:
    """Metrics for the automation bridge"""
    workflows_executed: int = 0
    n8n_executions: int = 0
    langgraph_executions: int = 0
    failed_executions: int = 0
    average_execution_time_ms: float = 0.0
    last_sync: Optional[datetime] = None
    active_workflows: int = 0


class N8nAPIClient:
    """Client for n8n API interactions"""
    
    def __init__(self, base_url: str, api_key: Optional[str] = None):
        self.base_url = base_url
        self.api_key = api_key
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def connect(self) -> None:
        """Establish connection to n8n"""
        headers = {}
        if self.api_key:
            headers["X-N8N-API-KEY"] = self.api_key
        
        self.session = aiohttp.ClientSession(
            base_url=self.base_url,
            headers=headers
        )
    
    async def disconnect(self) -> None:
        """Close connection"""
        if self.session:
            await self.session.close()
    
    async def execute_workflow(self, workflow_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an n8n workflow"""
        async with self.session.post(
            f"/api/v1/workflows/{workflow_id}/execute",
            json=data
        ) as response:
            return await response.json()
    
    async def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows"""
        async with self.session.get("/api/v1/workflows") as response:
            return await response.json()
    
    async def create_workflow(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new workflow"""
        async with self.session.post(
            "/api/v1/workflows",
            json=workflow_data
        ) as response:
            return await response.json()


class LangGraphEngine:
    """Engine for LangGraph execution"""
    
    def __init__(self, checkpoint_dir: str):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.active_graphs: Dict[str, StateGraph] = {}
    
    async def initialize(self) -> None:
        """Initialize the engine"""
        pass
    
    async def shutdown(self) -> None:
        """Shutdown the engine"""
        self.active_graphs.clear()
    
    async def execute(
        self,
        graph: StateGraph,
        input_state: Dict[str, Any],
        checkpointer: Optional[MemorySaver] = None
    ) -> Dict[str, Any]:
        """Execute a LangGraph workflow"""
        # Execute the compiled graph
        result = await graph.ainvoke(input_state, {"checkpointer": checkpointer})
        return result
    
    async def list_active_graphs(self) -> List[str]:
        """List active graph names"""
        return list(self.active_graphs.keys())


# Factory function
def create_workflow_automation_bridge(
    config: Optional[BridgeConfiguration] = None
) -> WorkflowAutomationBridge:
    """Factory function to create the automation bridge"""
    return WorkflowAutomationBridge(config)