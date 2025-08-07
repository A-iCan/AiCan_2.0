"""
Protocol definitions for SOLID compliance.

This module defines interfaces and protocols that enable dependency inversion
and interface segregation principles throughout the AiCan system.
"""

from .agent_protocols import (
    AgentInterface,
    EmailProcessorInterface,
    WorkflowExecutorInterface,
    StateManagerInterface,
)

from .service_protocols import (
    HTTPHandlerInterface,
    VideoProcessorInterface,
    AudioProcessorInterface,
    FileServerInterface,
)

from .orchestration_protocols import (
    OrchestratorInterface,
    TaskSchedulerInterface,
    ErrorHandlerInterface,
)

__all__ = [
    "AgentInterface",
    "EmailProcessorInterface",
    "WorkflowExecutorInterface",
    "StateManagerInterface",
    "HTTPHandlerInterface",
    "VideoProcessorInterface",
    "AudioProcessorInterface",
    "FileServerInterface",
    "OrchestratorInterface",
    "TaskSchedulerInterface",
    "ErrorHandlerInterface",
]
