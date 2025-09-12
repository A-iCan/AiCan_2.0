"""
Agent Mesh Network
Based on Google's Borg and AWS Bedrock multi-agent patterns
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import time
from concurrent.futures import ThreadPoolExecutor

from .service_mesh import ServiceMesh, ServiceEndpoint
from ..agents.base import BaseAgent, Message, AgentContext, AgentResponse

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


@dataclass
class AgentNode:
    """Agent node in the mesh network"""
    agent_id: str
    agent_type: str
    capabilities: List[str]
    status: AgentStatus = AgentStatus.IDLE
    load_factor: float = 0.0
    last_heartbeat: float = field(default_factory=time.time)
    endpoint: Optional[ServiceEndpoint] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskAssignment:
    """Task assignment in the mesh"""
    task_id: str
    agent_id: str
    priority: int
    created_at: float = field(default_factory=time.time)
    assigned_at: Optional[float] = None
    completed_at: Optional[float] = None
    status: str = "pending"


class AgentMesh:
    """Agent mesh network for distributed agent execution"""
    
    def __init__(self, service_mesh: ServiceMesh):
        self.service_mesh = service_mesh
        self.agents: Dict[str, AgentNode] = {}
        self.task_queue: List[TaskAssignment] = []
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.heartbeat_interval = 30  # seconds
        self._heartbeat_task = None
        self._task_processor_task = None
    
    async def start(self):
        """Start the agent mesh"""
        logger.info("Starting agent mesh...")
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        self._task_processor_task = asyncio.create_task(self._task_processor_loop())
        logger.info("Agent mesh started")
    
    async def stop(self):
        """Stop the agent mesh"""
        logger.info("Stopping agent mesh...")
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._task_processor_task:
            self._task_processor_task.cancel()
        self.executor.shutdown(wait=True)
        logger.info("Agent mesh stopped")
    
    def register_agent(self, agent: BaseAgent, endpoint: Optional[ServiceEndpoint] = None):
        """Register an agent in the mesh"""
        agent_node = AgentNode(
            agent_id=agent.agent_id,
            agent_type=agent.__class__.__name__,
            capabilities=agent.capabilities,
            endpoint=endpoint
        )
        
        self.agents[agent.agent_id] = agent_node
        logger.info(f"Registered agent {agent.agent_id} in mesh")
    
    def unregister_agent(self, agent_id: str):
        """Unregister an agent from the mesh"""
        if agent_id in self.agents:
            del self.agents[agent_id]
            logger.info(f"Unregistered agent {agent_id} from mesh")
    
    def get_available_agents(self, required_capabilities: List[str] = None) -> List[AgentNode]:
        """Get available agents with optional capability filtering"""
        available = []
        
        for agent in self.agents.values():
            if agent.status == AgentStatus.IDLE:
                if required_capabilities:
                    if all(cap in agent.capabilities for cap in required_capabilities):
                        available.append(agent)
                else:
                    available.append(agent)
        
        # Sort by load factor (lower is better)
        available.sort(key=lambda x: x.load_factor)
        return available
    
    async def submit_task(self, task_type: str, data: Dict[str, Any], 
                         required_capabilities: List[str] = None,
                         priority: int = 0) -> str:
        """Submit a task to the mesh"""
        task_id = str(uuid.uuid4())
        
        task = TaskAssignment(
            task_id=task_id,
            agent_id="",  # Will be assigned by task processor
            priority=priority
        )
        
        # Add task metadata
        task.metadata = {
            "task_type": task_type,
            "data": data,
            "required_capabilities": required_capabilities or []
        }
        
        self.task_queue.append(task)
        
        # Sort by priority (higher priority first)
        self.task_queue.sort(key=lambda x: x.priority, reverse=True)
        
        logger.info(f"Submitted task {task_id} with priority {priority}")
        return task_id
    
    async def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a task"""
        for task in self.task_queue:
            if task.task_id == task_id:
                return {
                    "task_id": task_id,
                    "agent_id": task.agent_id,
                    "status": task.status,
                    "priority": task.priority,
                    "created_at": task.created_at,
                    "assigned_at": task.assigned_at,
                    "completed_at": task.completed_at
                }
        return None
    
    async def _heartbeat_loop(self):
        """Heartbeat loop to monitor agent health"""
        while True:
            try:
                await self._check_agent_health()
                await asyncio.sleep(self.heartbeat_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
                await asyncio.sleep(5)
    
    async def _check_agent_health(self):
        """Check health of all agents"""
        current_time = time.time()
        
        for agent_id, agent in self.agents.items():
            # Check if agent is responsive
            if current_time - agent.last_heartbeat > self.heartbeat_interval * 2:
                agent.status = AgentStatus.OFFLINE
                logger.warning(f"Agent {agent_id} is offline")
            else:
                # Update load factor based on current tasks
                agent.load_factor = self._calculate_load_factor(agent_id)
    
    def _calculate_load_factor(self, agent_id: str) -> float:
        """Calculate load factor for an agent"""
        active_tasks = sum(1 for task in self.task_queue 
                          if task.agent_id == agent_id and task.status == "running")
        return min(active_tasks / 10.0, 1.0)  # Normalize to 0-1
    
    async def _task_processor_loop(self):
        """Task processor loop to assign and execute tasks"""
        while True:
            try:
                await self._process_tasks()
                await asyncio.sleep(1)  # Check every second
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Task processor error: {e}")
                await asyncio.sleep(5)
    
    async def _process_tasks(self):
        """Process pending tasks"""
        for task in self.task_queue:
            if task.status == "pending":
                # Find suitable agent
                required_capabilities = task.metadata.get("required_capabilities", [])
                available_agents = self.get_available_agents(required_capabilities)
                
                if available_agents:
                    # Assign to best agent
                    agent = available_agents[0]
                    task.agent_id = agent.agent_id
                    task.assigned_at = time.time()
                    task.status = "running"
                    
                    # Update agent status
                    agent.status = AgentStatus.BUSY
                    
                    # Execute task asynchronously
                    asyncio.create_task(self._execute_task(task))
                    
                    logger.info(f"Assigned task {task.task_id} to agent {agent.agent_id}")
    
    async def _execute_task(self, task: TaskAssignment):
        """Execute a task on the assigned agent"""
        try:
            agent_id = task.agent_id
            agent = self.agents[agent_id]
            
            # Get task data
            task_type = task.metadata["task_type"]
            data = task.metadata["data"]
            
            # Create agent context
            context = AgentContext(
                agent_id=agent_id,
                session_id=str(uuid.uuid4()),
                workflow_id=task.task_id,
                metadata={"task_type": task_type}
            )
            
            # Create message
            message = Message(
                content=f"Execute {task_type} task",
                role="user",
                metadata=data
            )
            
            # Execute task
            if agent.endpoint:
                # Remote execution via service mesh
                result = await self._execute_remote_task(agent, task, context, message)
            else:
                # Local execution
                result = await self._execute_local_task(agent, task, context, message)
            
            # Mark task as completed
            task.status = "completed"
            task.completed_at = time.time()
            
            # Update agent status
            agent.status = AgentStatus.IDLE
            agent.last_heartbeat = time.time()
            
            logger.info(f"Completed task {task.task_id}")
            
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            task.status = "failed"
            agent = self.agents[task.agent_id]
            agent.status = AgentStatus.ERROR
    
    async def _execute_remote_task(self, agent: AgentNode, task: TaskAssignment, 
                                  context: AgentContext, message: Message) -> Any:
        """Execute task on remote agent via service mesh"""
        if not agent.endpoint:
            raise Exception("No endpoint available for remote execution")
        
        # Call agent service
        result = await self.service_mesh.call_service(
            service_name=f"agent-{agent.agent_type.lower()}",
            path="/execute",
            method="POST",
            data={
                "context": context.__dict__,
                "message": message.__dict__,
                "task_metadata": task.metadata
            }
        )
        
        return result
    
    async def _execute_local_task(self, agent: AgentNode, task: TaskAssignment,
                                 context: AgentContext, message: Message) -> Any:
        """Execute task on local agent"""
        # This would require access to the actual agent instance
        # For now, simulate execution
        await asyncio.sleep(0.1)  # Simulate work
        return {"status": "completed", "result": "Task executed successfully"}
    
    def get_mesh_status(self) -> Dict[str, Any]:
        """Get status of the agent mesh"""
        total_agents = len(self.agents)
        idle_agents = len([a for a in self.agents.values() if a.status == AgentStatus.IDLE])
        busy_agents = len([a for a in self.agents.values() if a.status == AgentStatus.BUSY])
        offline_agents = len([a for a in self.agents.values() if a.status == AgentStatus.OFFLINE])
        
        pending_tasks = len([t for t in self.task_queue if t.status == "pending"])
        running_tasks = len([t for t in self.task_queue if t.status == "running"])
        completed_tasks = len([t for t in self.task_queue if t.status == "completed"])
        
        return {
            "agents": {
                "total": total_agents,
                "idle": idle_agents,
                "busy": busy_agents,
                "offline": offline_agents
            },
            "tasks": {
                "pending": pending_tasks,
                "running": running_tasks,
                "completed": completed_tasks
            },
            "mesh_health": "healthy" if offline_agents == 0 else "degraded"
        }


class AgentService:
    """Service wrapper for agents in the mesh"""
    
    def __init__(self, agent: BaseAgent, mesh: AgentMesh):
        self.agent = agent
        self.mesh = mesh
        self.endpoint = None
    
    async def start_service(self, port: int = 8000):
        """Start the agent as a service"""
        # Create service endpoint
        self.endpoint = ServiceEndpoint(
            name=f"agent-{self.agent.agent_id}",
            url=f"http://localhost:{port}",
            port=port,
            health_check_path="/health"
        )
        
        # Register with service mesh
        await self.mesh.service_mesh.register_service(
            f"agent-{self.agent.__class__.__name__.lower()}",
            self.endpoint
        )
        
        # Register with agent mesh
        self.mesh.register_agent(self.agent, self.endpoint)
        
        logger.info(f"Started agent service {self.agent.agent_id} on port {port}")
    
    async def stop_service(self):
        """Stop the agent service"""
        if self.endpoint:
            self.mesh.unregister_agent(self.agent.agent_id)
            logger.info(f"Stopped agent service {self.agent.agent_id}")


# Global agent mesh instance
agent_mesh = None


async def get_agent_mesh() -> AgentMesh:
    """Get the global agent mesh instance"""
    global agent_mesh
    if agent_mesh is None:
        service_mesh = await get_service_mesh()
        agent_mesh = AgentMesh(service_mesh)
        await agent_mesh.start()
    return agent_mesh
