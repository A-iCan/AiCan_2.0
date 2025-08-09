"""
AiCan 2.0 Tools Package

This package provides base contracts and implementations for tools.
"""

from .base import (
    BaseTool,
    ToolError,
    ToolValidationError,
    ToolExecutionError,
    ToolResult,
    ToolSchema,
    EchoTool,
    DelayTool
)

__all__ = [
    "BaseTool",
    "ToolError",
    "ToolValidationError", 
    "ToolExecutionError",
    "ToolResult",
    "ToolSchema",
    "EchoTool",
    "DelayTool"
]