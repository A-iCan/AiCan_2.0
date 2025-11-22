"""Sandboxed execution tools for secure command execution."""

from dataclasses import dataclass, field
from datetime import timedelta
from enum import Enum
from typing import Dict, List, Any, Optional
import logging


class ExecutionMode(Enum):
    """Execution mode for sandboxed execution."""

    DRY_RUN = "dry_run"
    SIMULATED = "simulated"
    ISOLATED = "isolated"
    PRODUCTION = "production"


class ToolType(Enum):
    """Type of tool being executed."""

    SHELL = "shell"
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    CUSTOM = "custom"


class SecurityLevel(Enum):
    """Security level for execution."""

    RESTRICTED = "restricted"
    MODERATE = "moderate"
    FULL = "full"


@dataclass
class ToolDefinition:
    """Definition of a tool that can be executed."""

    name: str
    description: str
    tool_type: ToolType
    security_level: SecurityLevel
    default_mode: ExecutionMode = ExecutionMode.DRY_RUN

    # OpenAPI-style schema
    parameters: Dict[str, Any] = field(default_factory=dict)
    response_schema: Dict[str, Any] = field(default_factory=dict)

    # Execution configuration
    timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    requires_approval: bool = False
    allowed_paths: List[str] = field(default_factory=list)
    forbidden_commands: List[str] = field(default_factory=list)
    environment_vars: Dict[str, str] = field(default_factory=dict)


@dataclass
class ExecutionRequest:
    """Request for tool execution."""

    tool_name: str
    parameters: Dict[str, Any]
    mode: ExecutionMode = ExecutionMode.DRY_RUN
    working_directory: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    timeout: Optional[timedelta] = None
    correlation_id: Optional[str] = None


@dataclass
class ExecutionResult:
    """Structured result from tool execution."""

    success: bool
    exit_code: int
    stdout: str
    stderr: str
    execution_time: float
    mode: ExecutionMode

    # Structured outputs
    files_created: List[str] = field(default_factory=list)
    files_modified: List[str] = field(default_factory=list)
    files_deleted: List[str] = field(default_factory=list)

    # Metadata
    sandbox_id: Optional[str] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    security_warnings: List[str] = field(default_factory=list)

    # Error information
    error_type: Optional[str] = None
    error_details: Optional[str] = None


class SecurityChecker:
    """Enhanced security checker for command validation."""

    def __init__(self):
        """Initialize security checker."""
        self.logger = logging.getLogger(__name__)
        self.dangerous_commands = {
            "rm": "Remove files",
            "dd": "Direct device write",
            "mkfs": "Format filesystem",
            "format": "Format disk",
            "fdisk": "Partition disk",
        }

    def check_command(self, command: str) -> bool:
        """Check if command is safe to execute."""
        for dangerous in self.dangerous_commands:
            if dangerous in command.lower():
                return False
        return True
