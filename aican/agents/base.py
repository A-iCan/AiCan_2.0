from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Awaitable, Dict, List, Optional, Protocol, runtime_checkable
from pydantic import BaseModel, Field
import uuid
from datetime import datetime


class Message(BaseModel):
    """Standard message format for agent communication."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    role: str = "user"  # user, assistant, system
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolInvocation(BaseModel):
    """Standard tool invocation format."""
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    invocation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolResult(BaseModel):
    """Standard tool result format."""
    invocation_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentContext(BaseModel):
    """Context passed to agents during execution."""
    agent_id: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    workflow_id: Optional[str] = None
    step_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    available_tools: List[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """Standard agent response format."""
    message: Optional[Message] = None
    tool_invocations: List[ToolInvocation] = Field(default_factory=list)
    next_agent: Optional[str] = None
    completed: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class AgentCapability(Protocol):
    """Protocol for agent capabilities."""
    
    def can_handle(self, task_type: str, context: AgentContext) -> bool:
        """Check if agent can handle the task."""
        ...
    
    def estimate_cost(self, context: AgentContext) -> float:
        """Estimate cost for handling the task."""
        ...


class BaseAgent(ABC):
    """Production-grade base agent with observability and error handling."""
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str = "",
        capabilities: List[str] = None,
        max_retries: int = 3,
        timeout_seconds: int = 120,
    ):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.capabilities = capabilities or []
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self._is_running = False
    
    @abstractmethod
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute the agent with given messages and context."""
        pass
    
    @abstractmethod
    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """Validate input before execution."""
        pass
    
    async def can_handle(self, task_type: str, context: AgentContext) -> bool:
        """Check if agent can handle the task type."""
        return task_type in self.capabilities
    
    async def estimate_cost(self, context: AgentContext) -> float:
        """Estimate cost for handling the task."""
        return 0.0
    
    def get_schema(self) -> Dict[str, Any]:
        """Get agent schema for introspection."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities,
            "input_schema": self._get_input_schema(),
            "output_schema": self._get_output_schema(),
        }
    
    def _get_input_schema(self) -> Dict[str, Any]:
        """Get input schema."""
        return {
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "items": Message.model_json_schema()
                },
                "context": AgentContext.model_json_schema()
            },
            "required": ["messages", "context"]
        }
    
    def _get_output_schema(self) -> Dict[str, Any]:
        """Get output schema."""
        return AgentResponse.model_json_schema()
    
    @property
    def is_running(self) -> bool:
        """Check if agent is currently running."""
        return self._is_running
    
    async def start(self) -> None:
        """Start the agent."""
        self._is_running = True
    
    async def stop(self) -> None:
        """Stop the agent."""
        self._is_running = False
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "agent_id": self.agent_id,
            "status": "healthy" if self._is_running else "stopped",
            "capabilities": self.capabilities,
            "timestamp": datetime.utcnow().isoformat(),
        }