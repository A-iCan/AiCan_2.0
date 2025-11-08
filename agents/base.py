from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolInvocation(BaseModel):
    name: str
    args: Dict[str, Any]
    timeout_seconds: int = 30
    idempotency_key: Optional[str] = None


class AgentContext(BaseModel):
    run_id: str
    task_id: str
    scratchpad: Dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class Tool(Protocol):
    name: str

    def validate(self, args: Dict[str, Any]) -> None: ...
    async def __call__(self, ctx: AgentContext, **kwargs: Any) -> Dict[str, Any]: ...


class BaseAgent(ABC):
    name: str

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def initialize(self, ctx: AgentContext, input: Message) -> None: ...

    @abstractmethod
    async def plan(self, ctx: AgentContext, history: List[Message]) -> List[ToolInvocation]: ...

    @abstractmethod
    async def act(
        self,
        ctx: AgentContext,
        tool_invocations: List[ToolInvocation],
        tool_registry: Dict[str, Tool],
    ) -> List[Message]: ...

    @abstractmethod
    async def reflect(self, ctx: AgentContext, history: List[Message]) -> Optional[Message]: ...

    @abstractmethod
    def should_terminate(self, ctx: AgentContext, history: List[Message]) -> bool: ...

    async def run(
        self, ctx: AgentContext, input: Message, tool_registry: Dict[str, Tool], max_iters: int = 8
    ) -> List[Message]:
        history: List[Message] = [input]
        await self.initialize(ctx, input)
        for _ in range(max_iters):
            if self.should_terminate(ctx, history):
                break
            plan = await self.plan(ctx, history)
            outputs = await self.act(ctx, plan, tool_registry)
            history.extend(outputs)
            reflection = await self.reflect(ctx, history)
            if reflection:
                history.append(reflection)
        return history
