"""
Tu Orchestrator Agent - Master System Coordinator

This agent serves as the central orchestrator for the AiCan 2.0 multi-agent system,
managing coordination, workflow supervision, and inter-agent communication.
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set
from enum import Enum
from pathlib import Path
import uuid

from aican.agents.base_specialized_agent import (
    BaseSpecializedAgent,
    AgentMessage,
    MessagePriority,
    AgentStatus
)
from aican.utils.logger import get_logger


class WorkflowStatus(Enum):
    """Workflow execution status"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkflowStep:
    """Individual step in a workflow"""
    
    def __init__(
        self,
        step_id: str,
        agent_id: str,
        action: str,
        payload: Dict[str, Any],
        dependencies: List[str] = None,
        timeout: int = 300
    ):
        self.step_id = step_id
        self.agent_id = agent_id
        self.action = action
        self.payload = payload
        self.dependencies = dependencies or []
        self.timeout = timeout
        self.status = WorkflowStatus.PENDING
        self.result = None
        self.error = None
        self.started_at = None
        self.completed_at = None


class Workflow:
    """Multi-agent workflow definition"""
    
    def __init__(
        self,
        workflow_id: str,
        name: str,
        description: str,
        steps: List[WorkflowStep],
        priority: MessagePriority = MessagePriority.MEDIUM
    ):
        self.workflow_id = workflow_id
        self.name = name
        self.description = description
        self.steps = {step.step_id: step for step in steps}
        self.priority = priority
        self.status = WorkflowStatus.PENDING
        self.created_at = datetime.utcnow()
        self.started_at = None
        self.completed_at = None
        self.current_step = None
        self.results = {}


class TuOrchestratorAgent(BaseSpecializedAgent):
    """
    Tu Orchestrator Agent - Master coordinator for the multi-agent system
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize Tu orchestrator"""
        super().__init__(config)
        self.agent_type = "TuOrchestrator"
        # Background tasks list for async management
        self._background_tasks = []
        # Agent registry
        self.registered_agents: Dict[str, Dict[str, Any]] = {}
        self.agent_health_status: Dict[str, Dict[str, Any]] = {}
        # Workflow management
        self.active_workflows: Dict[str, Workflow] = {}
        self.workflow_queue: asyncio.Queue = asyncio.Queue()
        self.max_concurrent_workflows = config.get("max_concurrent_workflows", 10)
        # Error handling
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        self.max_retries = config.get("max_retries", 3)
        self.retry_delay = config.get("retry_delay", 5)
        # Monitoring
        self.orchestration_metrics = {
            "workflows_executed": 0,
            "workflows_failed": 0,
            "agents_coordinated": 0,
            "messages_routed": 0,
            "average_workflow_time": 0
        }
        self.logger.info("Tu Orchestrator initialized")
    
    async def _agent_specific_init(self) -> None:
        """Initialize orchestrator-specific functionality"""
        # Register orchestrator-specific handlers
        self.register_handler("register_agent", self._handle_agent_registration)
        self.register_handler("workflow_execute", self._handle_workflow_execution)
        self.register_handler("workflow_status", self._handle_workflow_status)
        self.register_handler("agent_message", self._handle_agent_message)
        self.register_handler("emergency_stop", self._handle_emergency_stop)
        
        # Start workflow processor
        self._background_tasks.append(
            asyncio.create_task(self._process_workflows())
        )
        
        # Start agent health monitoring
        self._background_tasks.append(
            asyncio.create_task(self._monitor_agent_health())
        )
        
        self.logger.info("Tu Orchestrator specific initialization complete")
    
    async def register_agent(
        self,
        agent_id: str,
        agent_type: str,
        capabilities: List[str],
        config: Dict[str, Any] = None
    ) -> bool:
        """Register a new agent with the orchestrator"""
        try:
            agent_info = {
                "agent_id": agent_id,
                "agent_type": agent_type,
                "capabilities": capabilities,
                "config": config or {},
                "registered_at": datetime.utcnow().isoformat(),
                "last_seen": datetime.utcnow().isoformat(),
                "status": AgentStatus.READY.value
            }
            
            self.registered_agents[agent_id] = agent_info
            self.agent_health_status[agent_id] = {
                "status": "healthy",
                "last_check": datetime.utcnow().isoformat(),
                "consecutive_failures": 0
            }
            
            self.orchestration_metrics["agents_coordinated"] += 1
            
            self.logger.info(f"Registered agent: {agent_id} ({agent_type})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_id}: {e}")
            return False
    
    async def create_workflow(
        self,
        name: str,
        description: str,
        steps: List[Dict[str, Any]],
        priority: MessagePriority = MessagePriority.MEDIUM
    ) -> str:
        """Create a new workflow"""
        workflow_id = str(uuid.uuid4())
        
        # Convert step dictionaries to WorkflowStep objects
        workflow_steps = []
        for step_data in steps:
            step = WorkflowStep(
                step_id=step_data["step_id"],
                agent_id=step_data["agent_id"],
                action=step_data["action"],
                payload=step_data["payload"],
                dependencies=step_data.get("dependencies", []),
                timeout=step_data.get("timeout", 300)
            )
            workflow_steps.append(step)
        
        workflow = Workflow(
            workflow_id=workflow_id,
            name=name,
            description=description,
            steps=workflow_steps,
            priority=priority
        )
        
        # Queue workflow for execution
        await self.workflow_queue.put(workflow)
        
        self.logger.info(f"Created workflow: {name} ({workflow_id})")
        return workflow_id
    
    async def _process_workflows(self) -> None:
        """Process queued workflows"""
        while self.status != AgentStatus.SHUTTING_DOWN:
            try:
                # Check if we can process more workflows
                if len(self.active_workflows) >= self.max_concurrent_workflows:
                    await asyncio.sleep(1)
                    continue
                
                # Get next workflow
                workflow = await asyncio.wait_for(
                    self.workflow_queue.get(),
                    timeout=1.0
                )
                
                # Start workflow execution
                self.active_workflows[workflow.workflow_id] = workflow
                asyncio.create_task(self._execute_workflow(workflow))
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Error in workflow processor: {e}")
    
    async def _execute_workflow(self, workflow: Workflow) -> None:
        """Execute a workflow"""
        try:
            self.logger.info(f"Starting workflow: {workflow.name}")
            workflow.status = WorkflowStatus.RUNNING
            workflow.started_at = datetime.utcnow()
            
            # Execute steps based on dependencies
            completed_steps = set()
            
            while len(completed_steps) < len(workflow.steps):
                # Find executable steps (dependencies met)
                executable_steps = []
                for step_id, step in workflow.steps.items():
                    if (step.status == WorkflowStatus.PENDING and
                        all(dep in completed_steps for dep in step.dependencies)):
                        executable_steps.append(step)
                
                if not executable_steps:
                    if completed_steps:
                        # Deadlock or circular dependency
                        raise Exception("Workflow deadlock detected")
                    else:
                        # No steps ready (shouldn't happen)
                        raise Exception("No executable steps found")
                
                # Execute steps in parallel
                tasks = []
                for step in executable_steps:
                    task = asyncio.create_task(self._execute_step(workflow, step))
                    tasks.append(task)
                
                # Wait for all steps to complete
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for i, result in enumerate(results):
                    step = executable_steps[i]
                    if isinstance(result, Exception):
                        step.status = WorkflowStatus.FAILED
                        step.error = str(result)
                        workflow.status = WorkflowStatus.FAILED
                        raise result
                    else:
                        step.status = WorkflowStatus.COMPLETED
                        step.result = result
                        completed_steps.add(step.step_id)
                        workflow.results[step.step_id] = result
            
            # Workflow completed successfully
            workflow.status = WorkflowStatus.COMPLETED
            workflow.completed_at = datetime.utcnow()
            self.orchestration_metrics["workflows_executed"] += 1
            
            self.logger.info(f"Workflow completed: {workflow.name}")
            
        except Exception as e:
            workflow.status = WorkflowStatus.FAILED
            workflow.completed_at = datetime.utcnow()
            self.orchestration_metrics["workflows_failed"] += 1
            
            self.logger.error(f"Workflow failed: {workflow.name} - {e}")
            
        finally:
            # Remove from active workflows
            if workflow.workflow_id in self.active_workflows:
                del self.active_workflows[workflow.workflow_id]
    
    async def _execute_step(self, workflow: Workflow, step: WorkflowStep) -> Any:
        """Execute a single workflow step"""
        try:
            self.logger.debug(f"Executing step: {step.step_id} on agent: {step.agent_id}")
            
            # Check if agent is available
            if step.agent_id not in self.registered_agents:
                raise Exception(f"Agent not registered: {step.agent_id}")
            
            # Check agent health
            agent_health = self.agent_health_status.get(step.agent_id, {})
            if agent_health.get("status") != "healthy":
                raise Exception(f"Agent unhealthy: {step.agent_id}")
            
            step.started_at = datetime.utcnow()
            
            # Send message to agent
            message = AgentMessage(
                sender=self.agent_id,
                recipient=step.agent_id,
                action=step.action,
                payload=step.payload,
                priority=workflow.priority,
                correlation_id=f"workflow_{workflow.workflow_id}_step_{step.step_id}"
            )
            
            # For now, simulate message sending and response
            # In a real implementation, this would use the actual message routing
            await asyncio.sleep(0.1)  # Simulate processing time
            
            step.completed_at = datetime.utcnow()
            
            # Return mock result
            return {
                "status": "success",
                "step_id": step.step_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            step.error = str(e)
            raise
    
    async def _monitor_agent_health(self) -> None:
        """Monitor health of registered agents"""
        while self.status != AgentStatus.SHUTTING_DOWN:
            try:
                # Check each registered agent
                for agent_id, agent_info in self.registered_agents.items():
                    # Send health check
                    health_check_message = AgentMessage(
                        sender=self.agent_id,
                        recipient=agent_id,
                        action="health_check",
                        payload={},
                        priority=MessagePriority.HIGH
                    )
                    
                    # Update health status based on response
                    # For now, simulate health check
                    health_status = self.agent_health_status.get(agent_id, {})
                    health_status["last_check"] = datetime.utcnow().isoformat()
                    
                    # In real implementation, this would wait for actual response
                    # and update health accordingly
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error monitoring agent health: {e}")
                await asyncio.sleep(5)
    
    async def _handle_agent_registration(self, message: AgentMessage) -> None:
        """Handle agent registration request"""
        payload = message.payload
        success = await self.register_agent(
            agent_id=payload["agent_id"],
            agent_type=payload["agent_type"],
            capabilities=payload["capabilities"],
            config=payload.get("config", {})
        )
        
        # Send response
        await self.send_message(
            recipient=message.sender,
            action="registration_response",
            payload={"success": success}
        )
    
    async def _handle_workflow_execution(self, message: AgentMessage) -> None:
        """Handle workflow execution request"""
        payload = message.payload
        workflow_id = await self.create_workflow(
            name=payload["name"],
            description=payload["description"],
            steps=payload["steps"],
            priority=MessagePriority(payload.get("priority", MessagePriority.MEDIUM.value))
        )
        
        # Send response
        await self.send_message(
            recipient=message.sender,
            action="workflow_created",
            payload={"workflow_id": workflow_id}
        )
    
    async def _handle_workflow_status(self, message: AgentMessage) -> None:
        """Handle workflow status request"""
        workflow_id = message.payload.get("workflow_id")
        
        if workflow_id in self.active_workflows:
            workflow = self.active_workflows[workflow_id]
            status = {
                "workflow_id": workflow_id,
                "status": workflow.status.value,
                "started_at": workflow.started_at.isoformat() if workflow.started_at else None,
                "completed_at": workflow.completed_at.isoformat() if workflow.completed_at else None,
                "steps": {
                    step_id: {
                        "status": step.status.value,
                        "result": step.result,
                        "error": step.error
                    }
                    for step_id, step in workflow.steps.items()
                }
            }
        else:
            status = {"workflow_id": workflow_id, "status": "not_found"}
        
        await self.send_message(
            recipient=message.sender,
            action="workflow_status_response",
            payload=status
        )
    
    async def _handle_agent_message(self, message: AgentMessage) -> None:
        """Handle inter-agent message routing"""
        # Route message to target agent
        target_agent = message.payload.get("target_agent")
        if target_agent and target_agent in self.registered_agents:
            # Forward message
            forwarded_message = AgentMessage(
                sender=message.sender,
                recipient=target_agent,
                action=message.payload.get("action"),
                payload=message.payload.get("payload", {}),
                priority=message.priority,
                correlation_id=message.correlation_id
            )
            
            # In real implementation, this would route to the actual agent
            self.orchestration_metrics["messages_routed"] += 1
            self.logger.debug(f"Routed message from {message.sender} to {target_agent}")
    
    async def _handle_emergency_stop(self, message: AgentMessage) -> None:
        """Handle emergency stop request"""
        self.logger.warning(f"Emergency stop requested by {message.sender}")
        
        # Pause all active workflows
        for workflow in self.active_workflows.values():
            if workflow.status == WorkflowStatus.RUNNING:
                workflow.status = WorkflowStatus.PAUSED
        
        await self.send_message(
            recipient=message.sender,
            action="emergency_stop_acknowledged",
            payload={"paused_workflows": len(self.active_workflows)}
        )
    
    async def _agent_specific_health_check(self) -> Dict[str, Any]:
        """Tu-specific health check"""
        return {
            "registered_agents": len(self.registered_agents),
            "active_workflows": len(self.active_workflows),
            "orchestration_metrics": self.orchestration_metrics,
            "agent_health_summary": {
                agent_id: health["status"]
                for agent_id, health in self.agent_health_status.items()
            }
        }
    
    async def _get_agent_state(self) -> Dict[str, Any]:
        """Get Tu-specific state"""
        return {
            "registered_agents": self.registered_agents,
            "orchestration_metrics": self.orchestration_metrics,
            "circuit_breakers": self.circuit_breakers
        }
    
    async def _restore_agent_state(self, state: Dict[str, Any]) -> None:
        """Restore Tu-specific state"""
        self.registered_agents = state.get("registered_agents", {})
        self.orchestration_metrics.update(state.get("orchestration_metrics", {}))
        self.circuit_breakers = state.get("circuit_breakers", {})
    
    async def _agent_specific_shutdown(self) -> None:
        """Tu-specific shutdown"""
        # Cancel all active workflows
        for workflow in self.active_workflows.values():
            workflow.status = WorkflowStatus.CANCELLED
        
        # Notify all registered agents
        for agent_id in self.registered_agents:
            try:
                await self.send_message(
                    recipient=agent_id,
                    action="orchestrator_shutdown",
                    payload={"message": "Tu orchestrator shutting down"},
                    priority=MessagePriority.HIGH
                )
            except Exception as e:
                self.logger.warning(f"Failed to notify agent {agent_id} of shutdown: {e}")
        
        self.logger.info("Tu orchestrator shutdown complete")