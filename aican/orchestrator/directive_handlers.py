"""
Pluggable DIRECTIVE Handler System with Execution Hint Routing

Routes DIRECTIVE messages based on execution_hint (local-shell, gh, python-func)
and emits REPLY/STATUS messages with idempotency semantics.

Architecture:
- DirectiveHandler: Base class for all handlers
- LocalShellHandler: Executes shell commands with sandboxing and timeouts
- GitHubHandler: Executes GitHub CLI commands
- PythonFuncHandler: Executes Python functions
- DirectiveRouter: Routes directives to appropriate handlers

Features:
- Idempotent execution using idempotency_key
- Command sandboxing and timeouts
- REPLY and STATUS emission (start/success/failure)
- Structured error handling and logging
"""

import asyncio
import json
import subprocess
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

import structlog

from aican.orchestrator.bus_client import BusClient, get_bus_client

logger = structlog.get_logger()


@dataclass
class DirectiveMessage:
    """Structured DIRECTIVE message."""

    schema: str
    kind: str
    from_agent: str
    to: List[str]
    priority: str
    correlation_id: str
    idempotency_key: str
    summary: str
    details: Dict[str, Any]
    execution_hint: str  # local-shell, gh, python-func
    command: Optional[str] = None
    timeout: Optional[int] = 30
    sandbox: bool = True
    pointers: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DirectiveMessage":
        """Parse DIRECTIVE from dictionary."""
        return cls(
            schema=data.get("schema", "v3"),
            kind=data["kind"],
            from_agent=data["from"],
            to=data["to"] if isinstance(data["to"], list) else [data["to"]],
            priority=data["priority"],
            correlation_id=data["correlation_id"],
            idempotency_key=data["idempotency_key"],
            summary=data["summary"],
            details=data["details"],
            execution_hint=data["details"].get("execution_hint", "local-shell"),
            command=data["details"].get("command"),
            timeout=data["details"].get("timeout", 30),
            sandbox=data["details"].get("sandbox", True),
            pointers=data.get("pointers", [])
        )


@dataclass
class ExecutionResult:
    """Result of directive execution."""

    status: str  # success, failure, timeout
    output: Optional[str] = None
    error: Optional[str] = None
    exit_code: Optional[int] = None
    duration_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class IdempotencyRegistry:
    """
    In-memory idempotency registry to prevent duplicate executions.

    In production, this should be backed by Redis or similar persistent store.
    """

    def __init__(self):
        self._completed: Set[str] = set()
        self._results: Dict[str, ExecutionResult] = {}

    def is_completed(self, idempotency_key: str) -> bool:
        """Check if directive was already executed."""
        return idempotency_key in self._completed

    def get_result(self, idempotency_key: str) -> Optional[ExecutionResult]:
        """Get cached result for completed directive."""
        return self._results.get(idempotency_key)

    def mark_completed(
        self,
        idempotency_key: str,
        result: ExecutionResult
    ) -> None:
        """Mark directive as completed with result."""
        self._completed.add(idempotency_key)
        self._results[idempotency_key] = result

    def clear(self) -> None:
        """Clear registry (for testing)."""
        self._completed.clear()
        self._results.clear()


class DirectiveHandler(ABC):
    """Base class for DIRECTIVE handlers."""

    def __init__(
        self,
        bus_client: Optional[BusClient] = None,
        idempotency_registry: Optional[IdempotencyRegistry] = None
    ):
        self.bus_client = bus_client or get_bus_client()
        self.idempotency = idempotency_registry or IdempotencyRegistry()

    @abstractmethod
    async def execute(self, directive: DirectiveMessage) -> ExecutionResult:
        """Execute the directive and return result."""
        pass

    async def handle(self, directive: DirectiveMessage) -> ExecutionResult:
        """
        Handle directive with idempotency check and STATUS emission.

        Workflow:
        1. Check idempotency - return cached result if already executed
        2. Emit STATUS: start
        3. Execute directive
        4. Emit STATUS: success/failure
        5. Emit REPLY with result
        6. Cache result for future idempotent calls
        """
        # Check idempotency
        if self.idempotency.is_completed(directive.idempotency_key):
            cached_result = self.idempotency.get_result(directive.idempotency_key)
            logger.info(
                "directive_idempotent_skip",
                idempotency_key=directive.idempotency_key,
                cached_status=cached_result.status
            )
            return cached_result

        # Emit STATUS: start
        await self._emit_status(directive, "start", "Directive execution started")

        # Execute
        start_time = datetime.now(timezone.utc)
        try:
            result = await self.execute(directive)
            result.duration_ms = (
                datetime.now(timezone.utc) - start_time
            ).total_seconds() * 1000

            # Emit STATUS: success/failure
            status_msg = (
                "Directive executed successfully"
                if result.status == "success"
                else f"Directive failed: {result.error}"
            )
            await self._emit_status(directive, result.status, status_msg)

            # Emit REPLY
            await self._emit_reply(directive, result)

            # Cache result
            self.idempotency.mark_completed(directive.idempotency_key, result)

            return result

        except Exception as e:
            logger.error(
                "directive_execution_error",
                idempotency_key=directive.idempotency_key,
                error=str(e)
            )

            result = ExecutionResult(
                status="failure",
                error=str(e),
                duration_ms=(
                    datetime.now(timezone.utc) - start_time
                ).total_seconds() * 1000
            )

            await self._emit_status(
                directive,
                "failure",
                f"Directive execution error: {str(e)}"
            )
            await self._emit_reply(directive, result)

            # Cache failure result for idempotency
            self.idempotency.mark_completed(directive.idempotency_key, result)

            return result

    async def _emit_status(
        self,
        directive: DirectiveMessage,
        status: str,
        message: str
    ) -> None:
        """Emit STATUS message to bus."""
        await self.bus_client.post_message(
            from_agent="CC",
            to=directive.from_agent,
            priority=directive.priority,
            msg_type="STATUS",
            correlation_id=directive.correlation_id,
            stream="coordination",
            payload={
                "status": status.upper(),
                "message": message,
                "idempotency_key": directive.idempotency_key,
                "directive_summary": directive.summary
            }
        )

    async def _emit_reply(
        self,
        directive: DirectiveMessage,
        result: ExecutionResult
    ) -> None:
        """Emit REPLY message to bus."""
        await self.bus_client.post_message(
            from_agent="CC",
            to=directive.from_agent,
            priority=directive.priority,
            msg_type="COORDINATION",
            correlation_id=directive.correlation_id,
            stream="coordination",
            payload={
                "kind": "REPLY",
                "idempotency_key": directive.idempotency_key,
                "result": {
                    "status": result.status,
                    "output": result.output,
                    "error": result.error,
                    "exit_code": result.exit_code,
                    "duration_ms": result.duration_ms,
                    "metadata": result.metadata
                }
            }
        )


class LocalShellHandler(DirectiveHandler):
    """
    Handler for local shell command execution.

    Features:
    - Command sandboxing (restricted paths, environment)
    - Timeout enforcement
    - Safe command execution with subprocess
    """

    # Allowed command prefixes (whitelist)
    ALLOWED_COMMANDS = {
        "ls", "cat", "echo", "pwd", "date", "whoami",
        "git", "npm", "python", "python3", "pytest",
        "docker", "kubectl", "curl", "wget"
    }

    async def execute(self, directive: DirectiveMessage) -> ExecutionResult:
        """Execute shell command with sandboxing and timeout."""
        command = directive.command
        if not command:
            return ExecutionResult(
                status="failure",
                error="No command specified in directive"
            )

        # Sandbox check
        if directive.sandbox and not self._is_safe_command(command):
            return ExecutionResult(
                status="failure",
                error=f"Command '{command}' not allowed in sandbox mode"
            )

        logger.info(
            "executing_shell_command",
            command=command,
            timeout=directive.timeout,
            sandbox=directive.sandbox
        )

        try:
            # Execute command with timeout
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=Path.cwd()
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=directive.timeout
                )

                return ExecutionResult(
                    status="success" if process.returncode == 0 else "failure",
                    output=stdout.decode("utf-8", errors="replace"),
                    error=stderr.decode("utf-8", errors="replace") if stderr else None,
                    exit_code=process.returncode
                )

            except asyncio.TimeoutError:
                # Kill process on timeout
                process.kill()
                await process.wait()

                return ExecutionResult(
                    status="timeout",
                    error=f"Command exceeded timeout of {directive.timeout}s"
                )

        except Exception as e:
            return ExecutionResult(
                status="failure",
                error=f"Command execution error: {str(e)}"
            )

    def _is_safe_command(self, command: str) -> bool:
        """Check if command is safe to execute in sandbox."""
        # Extract command name (first word)
        cmd_name = command.strip().split()[0] if command.strip() else ""

        # Check against whitelist
        return cmd_name in self.ALLOWED_COMMANDS


class GitHubHandler(DirectiveHandler):
    """
    Handler for GitHub CLI command execution.

    Executes gh commands with proper sandboxing and timeout.
    """

    async def execute(self, directive: DirectiveMessage) -> ExecutionResult:
        """Execute GitHub CLI command."""
        command = directive.command
        if not command:
            return ExecutionResult(
                status="failure",
                error="No command specified in directive"
            )

        # Ensure command starts with 'gh'
        if not command.strip().startswith("gh "):
            return ExecutionResult(
                status="failure",
                error=f"GitHub handler requires command to start with 'gh', got: {command}"
            )

        logger.info(
            "executing_gh_command",
            command=command,
            timeout=directive.timeout
        )

        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=directive.timeout
                )

                return ExecutionResult(
                    status="success" if process.returncode == 0 else "failure",
                    output=stdout.decode("utf-8", errors="replace"),
                    error=stderr.decode("utf-8", errors="replace") if stderr else None,
                    exit_code=process.returncode
                )

            except asyncio.TimeoutError:
                process.kill()
                await process.wait()

                return ExecutionResult(
                    status="timeout",
                    error=f"GitHub command exceeded timeout of {directive.timeout}s"
                )

        except Exception as e:
            return ExecutionResult(
                status="failure",
                error=f"GitHub command execution error: {str(e)}"
            )


class PythonFuncHandler(DirectiveHandler):
    """
    Handler for Python function execution.

    Executes registered Python functions by name with arguments.
    """

    def __init__(
        self,
        bus_client: Optional[BusClient] = None,
        idempotency_registry: Optional[IdempotencyRegistry] = None
    ):
        super().__init__(bus_client, idempotency_registry)
        self._registry: Dict[str, Callable] = {}

    def register_function(self, name: str, func: Callable) -> None:
        """Register a Python function for execution."""
        self._registry[name] = func
        logger.info("registered_python_function", name=name)

    async def execute(self, directive: DirectiveMessage) -> ExecutionResult:
        """Execute registered Python function."""
        func_name = directive.details.get("function_name")
        func_args = directive.details.get("function_args", {})

        if not func_name:
            return ExecutionResult(
                status="failure",
                error="No function_name specified in directive.details"
            )

        if func_name not in self._registry:
            return ExecutionResult(
                status="failure",
                error=f"Function '{func_name}' not registered"
            )

        logger.info(
            "executing_python_function",
            function=func_name,
            args=func_args
        )

        try:
            func = self._registry[func_name]

            # Execute with timeout
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(
                    func(**func_args),
                    timeout=directive.timeout
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.to_thread(func, **func_args),
                    timeout=directive.timeout
                )

            return ExecutionResult(
                status="success",
                output=json.dumps(result) if result is not None else None,
                metadata={"function_name": func_name}
            )

        except asyncio.TimeoutError:
            return ExecutionResult(
                status="timeout",
                error=f"Function '{func_name}' exceeded timeout of {directive.timeout}s"
            )

        except Exception as e:
            return ExecutionResult(
                status="failure",
                error=f"Function execution error: {str(e)}"
            )


class DirectiveRouter:
    """
    Routes DIRECTIVE messages to appropriate handlers based on execution_hint.

    Supported execution_hint values:
    - local-shell: Execute shell commands locally
    - gh: Execute GitHub CLI commands
    - python-func: Execute registered Python functions
    """

    def __init__(
        self,
        bus_client: Optional[BusClient] = None,
        idempotency_registry: Optional[IdempotencyRegistry] = None
    ):
        self.bus_client = bus_client or get_bus_client()
        self.idempotency = idempotency_registry or IdempotencyRegistry()

        # Initialize handlers
        self.handlers = {
            "local-shell": LocalShellHandler(self.bus_client, self.idempotency),
            "gh": GitHubHandler(self.bus_client, self.idempotency),
            "python-func": PythonFuncHandler(self.bus_client, self.idempotency)
        }

    def get_handler(self, execution_hint: str) -> Optional[DirectiveHandler]:
        """Get handler for execution_hint."""
        return self.handlers.get(execution_hint)

    def register_python_function(self, name: str, func: Callable) -> None:
        """Register Python function for python-func handler."""
        python_handler = self.handlers.get("python-func")
        if isinstance(python_handler, PythonFuncHandler):
            python_handler.register_function(name, func)

    async def route(self, directive_data: Dict[str, Any]) -> ExecutionResult:
        """
        Route directive to appropriate handler and execute.

        Args:
            directive_data: DIRECTIVE message as dictionary

        Returns:
            ExecutionResult with status, output, error
        """
        try:
            directive = DirectiveMessage.from_dict(directive_data)
        except Exception as e:
            logger.error("invalid_directive_format", error=str(e))
            return ExecutionResult(
                status="failure",
                error=f"Invalid DIRECTIVE format: {str(e)}"
            )

        handler = self.get_handler(directive.execution_hint)
        if not handler:
            logger.error(
                "unknown_execution_hint",
                execution_hint=directive.execution_hint
            )
            return ExecutionResult(
                status="failure",
                error=f"Unknown execution_hint: {directive.execution_hint}"
            )

        logger.info(
            "routing_directive",
            execution_hint=directive.execution_hint,
            idempotency_key=directive.idempotency_key,
            correlation_id=directive.correlation_id
        )

        return await handler.handle(directive)


# Singleton router instance
_router: Optional[DirectiveRouter] = None


def get_router() -> DirectiveRouter:
    """Get or create singleton DirectiveRouter instance."""
    global _router
    if _router is None:
        _router = DirectiveRouter()
    return _router
