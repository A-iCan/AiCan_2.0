from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict
from pydantic import BaseModel, ValidationError


class ToolError(Exception):
    """Base exception for tool errors."""
    pass


class ToolValidationError(ToolError):
    """Raised when tool input validation fails."""
    pass


class ToolExecutionError(ToolError):
    """Raised when tool execution fails."""
    pass


class ToolResult(BaseModel):
    """Result from a tool execution."""
    success: bool
    result: Any = None
    error: str = ""
    metadata: Dict[str, Any] = {}


class ToolSchema(BaseModel):
    """Schema definition for a tool."""
    name: str
    description: str
    parameters: Dict[str, Any]  # JSON Schema for parameters
    required_permissions: list[str] = []


class BaseTool(ABC):
    """Base class for all tools."""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
    
    @property
    @abstractmethod
    def schema(self) -> ToolSchema:
        """Return the tool's schema."""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """Execute the tool with given parameters."""
        pass
    
    def validate_input(self, **kwargs) -> None:
        """Validate input parameters against schema."""
        # Basic validation - override in subclasses for more specific validation
        schema = self.schema
        required_params = schema.parameters.get("required", [])
        
        for param in required_params:
            if param not in kwargs:
                raise ToolValidationError(f"Missing required parameter: {param}")
    
    async def safe_execute(self, **kwargs) -> ToolResult:
        """Execute the tool with error handling."""
        try:
            self.validate_input(**kwargs)
            return await self.execute(**kwargs)
        except ToolValidationError as e:
            return ToolResult(success=False, error=f"Validation error: {str(e)}")
        except ToolExecutionError as e:
            return ToolResult(success=False, error=f"Execution error: {str(e)}")
        except Exception as e:
            return ToolResult(success=False, error=f"Unexpected error: {str(e)}")


class EchoTool(BaseTool):
    """A simple echo tool for testing."""
    
    def __init__(self):
        super().__init__("echo", "Echoes back the input message")
    
    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The message to echo back"
                    }
                },
                "required": ["message"]
            }
        )
    
    async def execute(self, **kwargs) -> ToolResult:
        message = kwargs.get("message", "")
        return ToolResult(
            success=True,
            result=f"Echo: {message}",
            metadata={"original_message": message}
        )


class DelayTool(BaseTool):
    """A tool that introduces a delay for testing async behavior."""
    
    def __init__(self):
        super().__init__("delay", "Introduces a delay in seconds")
    
    @property
    def schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {
                    "seconds": {
                        "type": "number",
                        "description": "Number of seconds to delay",
                        "minimum": 0,
                        "maximum": 60
                    }
                },
                "required": ["seconds"]
            }
        )
    
    async def execute(self, **kwargs) -> ToolResult:
        seconds = kwargs.get("seconds", 0)
        if seconds < 0 or seconds > 60:
            raise ToolValidationError("Delay must be between 0 and 60 seconds")
        
        await asyncio.sleep(seconds)
        return ToolResult(
            success=True,
            result=f"Delayed for {seconds} seconds",
            metadata={"delay_seconds": seconds}
        )