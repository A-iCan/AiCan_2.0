"""
Orchestration-related protocol definitions for interface segregation.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable, Callable
from datetime import datetime
from enum import Enum


class TaskStatus(Enum):
    """Status enumeration for tasks."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@runtime_checkable
class OrchestratorInterface(Protocol):
    """Interface for orchestration operations."""

    async def start(self) -> None:
        """Start the orchestrator."""
        ...

    async def stop(self) -> None:
        """Stop the orchestrator gracefully."""
        ...

    async def add_agent(self, agent_id: str, agent_config: Dict[str, Any]) -> None:
        """Add an agent to the orchestration."""
        ...

    async def remove_agent(self, agent_id: str) -> None:
        """Remove an agent from orchestration."""
        ...

    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get current orchestrator status."""
        ...


@runtime_checkable
class TaskSchedulerInterface(Protocol):
    """Interface for task scheduling operations."""

    async def schedule_task(
        self, task_id: str, task_func: Callable, schedule_time: Optional[datetime] = None
    ) -> None:
        """Schedule a task for execution."""
        ...

    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a scheduled task."""
        ...

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get status of a specific task."""
        ...

    def list_tasks(self) -> List[Dict[str, Any]]:
        """List all scheduled tasks."""
        ...


@runtime_checkable
class ErrorHandlerInterface(Protocol):
    """Interface for error handling operations."""

    async def handle_error(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle an error with given context."""
        ...

    def register_error_handler(
        self, error_type: type, handler: Callable[[Exception, Dict[str, Any]], Any]
    ) -> None:
        """Register a custom error handler for specific error types."""
        ...

    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error handling statistics."""
        ...


class BaseOrchestrator(ABC):
    """Base orchestrator implementation following SRP."""

    def __init__(self, orchestrator_id: str):
        self.orchestrator_id = orchestrator_id
        self._agents: Dict[str, Any] = {}
        self._running = False
        self._start_time: Optional[datetime] = None

    async def start(self) -> None:
        """Start the orchestrator."""
        if self._running:
            raise RuntimeError("Orchestrator is already running")

        self._running = True
        self._start_time = datetime.now()
        await self._on_start()

    async def stop(self) -> None:
        """Stop the orchestrator gracefully."""
        if not self._running:
            return

        await self._on_stop()
        self._running = False

    async def add_agent(self, agent_id: str, agent_config: Dict[str, Any]) -> None:
        """Add an agent to the orchestration."""
        if agent_id in self._agents:
            raise ValueError(f"Agent {agent_id} already exists")

        self._agents[agent_id] = agent_config
        await self._on_agent_added(agent_id, agent_config)

    async def remove_agent(self, agent_id: str) -> None:
        """Remove an agent from orchestration."""
        if agent_id not in self._agents:
            raise ValueError(f"Agent {agent_id} not found")

        agent_config = self._agents.pop(agent_id)
        await self._on_agent_removed(agent_id, agent_config)

    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get current orchestrator status."""
        return {
            "orchestrator_id": self.orchestrator_id,
            "running": self._running,
            "start_time": self._start_time.isoformat() if self._start_time else None,
            "agent_count": len(self._agents),
            "agents": list(self._agents.keys()),
        }

    @abstractmethod
    async def _on_start(self) -> None:
        """Called when orchestrator starts - implement in subclasses."""
        pass

    @abstractmethod
    async def _on_stop(self) -> None:
        """Called when orchestrator stops - implement in subclasses."""
        pass

    @abstractmethod
    async def _on_agent_added(self, agent_id: str, agent_config: Dict[str, Any]) -> None:
        """Called when agent is added - implement in subclasses."""
        pass

    @abstractmethod
    async def _on_agent_removed(self, agent_id: str, agent_config: Dict[str, Any]) -> None:
        """Called when agent is removed - implement in subclasses."""
        pass
