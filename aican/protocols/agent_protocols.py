"""
Agent-related protocol definitions for interface segregation.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable
from datetime import datetime

from ..state.models import AiCanAgentState, Artifact


@runtime_checkable
class AgentInterface(Protocol):
    """Core interface that all agents must implement."""

    @property
    def agent_id(self) -> str:
        """Unique identifier for the agent."""
        ...

    async def initialize(self) -> None:
        """Initialize the agent and its dependencies."""
        ...

    async def process(self, state: AiCanAgentState) -> AiCanAgentState:
        """Process the given state and return updated state."""
        ...

    async def shutdown(self) -> None:
        """Clean shutdown of the agent."""
        ...


@runtime_checkable
class EmailProcessorInterface(Protocol):
    """Interface for email processing capabilities."""

    async def analyze_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze email content and metadata."""
        ...

    async def categorize_email(self, email_data: Dict[str, Any]) -> str:
        """Categorize email into predefined categories."""
        ...

    async def generate_response(self, email_data: Dict[str, Any]) -> str:
        """Generate appropriate response for the email."""
        ...


@runtime_checkable
class WorkflowExecutorInterface(Protocol):
    """Interface for workflow execution capabilities."""

    async def execute_workflow(self, workflow_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a specific workflow with given context."""
        ...

    async def validate_workflow(self, workflow_definition: Dict[str, Any]) -> bool:
        """Validate workflow definition for correctness."""
        ...

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get current status of a workflow execution."""
        ...


@runtime_checkable
class StateManagerInterface(Protocol):
    """Interface for state management operations."""

    async def save_state(self, agent_id: str, state: AiCanAgentState) -> None:
        """Save agent state persistently."""
        ...

    async def load_state(self, agent_id: str) -> Optional[AiCanAgentState]:
        """Load agent state from persistence."""
        ...

    async def delete_state(self, agent_id: str) -> None:
        """Delete agent state from persistence."""
        ...

    async def list_states(self) -> List[str]:
        """List all available agent state IDs."""
        ...


class BaseAgent(ABC):
    """Abstract base class implementing common agent functionality."""

    def __init__(self, agent_id: str):
        self._agent_id = agent_id
        self._initialized = False

    @property
    def agent_id(self) -> str:
        return self._agent_id

    async def initialize(self) -> None:
        """Base initialization - subclasses should call super().initialize()."""
        self._initialized = True

    async def shutdown(self) -> None:
        """Base shutdown - subclasses should call super().shutdown()."""
        self._initialized = False

    @abstractmethod
    async def process(self, state: AiCanAgentState) -> AiCanAgentState:
        """Process method must be implemented by concrete agents."""
        pass

    def _ensure_initialized(self) -> None:
        """Ensure the agent is properly initialized."""
        if not self._initialized:
            raise RuntimeError(f"Agent {self.agent_id} is not initialized")
