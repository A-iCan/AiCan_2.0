from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict
from pydantic import BaseModel, ValidationError

class ToolError(Exception): ...

class ToolInput(BaseModel):  # extend per tool
    ...

class ToolOutput(BaseModel):  # extend per tool
    ...

class BaseTool(ABC):
    name: str = "tool"
    timeout_seconds: int = 30

    InputModel = ToolInput
    OutputModel = ToolOutput

    def validate(self, args: Dict[str, Any]) -> None:
        try:
            self.InputModel(**args)
        except ValidationError as e:
            raise ToolError(f"Invalid arguments for tool {self.name}: {e}") from e

    @abstractmethod
    async def _execute(self, **kwargs: Any) -> Dict[str, Any]:
        ...

    async def __call__(self, **kwargs: Any) -> Dict[str, Any]:
        try:
            self.validate(kwargs)
            return await asyncio.wait_for(self._execute(**kwargs), timeout=self.timeout_seconds)
        except asyncio.TimeoutError as e:
            raise ToolError(f"Tool {self.name} timed out") from e