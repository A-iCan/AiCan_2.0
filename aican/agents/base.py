from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Awaitable, Dict, List, Optional, Protocol, runtime_checkable
from pydantic import BaseModel, Field


class Message(BaseModel):
    """A message in an agent conversation."""
    role: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolInvocation(BaseModel):
    """A tool invocation request."""
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    invocation_id: str


class AgentResponse(BaseModel):
    """Response from an agent."""
    message: Optional[Message] = None
    tool_invocations: List[ToolInvocation] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class AgentContext(Protocol):
    """Context provided to agents during execution."""
    
    def get_variable(self, key: str) -> Any:
        """Get a context variable."""
        ...
    
    def set_variable(self, key: str, value: Any) -> None:
        """Set a context variable."""
        ...
    
    async def invoke_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Invoke a tool and return the result."""
        ...


class BaseAgent(ABC):
    """Base class for all agents."""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
    
    @abstractmethod
    async def process(
        self, 
        messages: List[Message], 
        context: AgentContext
    ) -> AgentResponse:
        """Process messages and return a response."""
        pass
    
    @property
    @abstractmethod
    def required_tools(self) -> List[str]:
        """Return list of tool names this agent requires."""
        pass
    
    def validate_context(self, context: AgentContext) -> bool:
        """Validate that the context has required tools available."""
        return True  # Override in subclasses as needed


class SimpleAgent(BaseAgent):
    """A simple implementation of BaseAgent for testing."""
    
    def __init__(self, name: str, description: str = "", response_template: str = ""):
        super().__init__(name, description)
        self.response_template = response_template or f"Response from {name}"
    
    async def process(
        self, 
        messages: List[Message], 
        context: AgentContext
    ) -> AgentResponse:
        """Simple implementation that returns a templated response."""
        return AgentResponse(
            message=Message(
                role="assistant",
                content=self.response_template,
                metadata={"agent": self.name}
            )
        )
    
    @property
    def required_tools(self) -> List[str]:
        """No tools required for simple agent."""
        return []