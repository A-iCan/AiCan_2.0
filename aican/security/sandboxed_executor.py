"""Sandboxed Code Execution for Agent-Generated Code.

Implements secure sandboxed execution environment based on:
- Google Vertex AI (managed sandboxed environment)
- AWS (isolated execution environments)

Critical for mitigating risks while enabling advanced agent capabilities
like financial calculations, data science modeling, etc.

Reference: ENTERPRISE_AI_BEST_PRACTICES_2025.md § 1.6
"""

from typing import Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
import asyncio
import subprocess
import tempfile
import shutil
import uuid
import logging
import json

logger = logging.getLogger(__name__)


class SandboxLanguage(Enum):
    """Supported sandbox languages."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    BASH = "bash"
    SQL = "sql"


class SandboxStatus(Enum):
    """Sandbox execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    KILLED = "killed"


@dataclass
class SandboxConfig:
    """Sandbox configuration and resource limits."""

    max_memory_mb: int = 512
    max_cpu_cores: float = 1.0
    timeout_seconds: int = 30
    network_enabled: bool = False
    read_only_filesystem: bool = True
    max_file_size_mb: int = 10
    allowed_imports: Optional[list[str]] = None
    blocked_calls: list[str] = field(default_factory=lambda: [
        "eval", "exec", "compile", "__import__",
        "open", "input", "raw_input"
    ])


@dataclass
class ExecutionResult:
    """Result from sandboxed execution."""

    sandbox_id: str
    status: SandboxStatus
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    execution_time_ms: float = 0.0
    memory_used_mb: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)


class SecureCodeExecutor:
    """Production-grade sandboxed code executor.

    Executes agent-generated code in isolated Docker containers with:
    - Resource limits (CPU, memory, disk)
    - Network isolation (no network access by default)
    - Read-only filesystem
    - Timeout enforcement
    - Security scanning before execution

    Example:
        >>> executor = SecureCodeExecutor()
        >>> code = "print('Hello from sandbox')"
        >>> result = await executor.execute_in_sandbox(
        ...     code, SandboxLanguage.PYTHON
        ... )
        >>> print(result.stdout)
        Hello from sandbox
    """

    def __init__(self, config: Optional[SandboxConfig] = None):
        """Initialize secure code executor.

        Args:
            config: Optional sandbox configuration
        """
        self.config = config or SandboxConfig()
        self._active_sandboxes: dict[str, asyncio.Task] = {}

    async def execute_in_sandbox(
        self,
        code: str,
        language: SandboxLanguage,
        timeout: Optional[int] = None,
        config: Optional[SandboxConfig] = None
    ) -> ExecutionResult:
        """Execute code in isolated sandbox.

        Args:
            code: Code to execute
            language: Programming language
            timeout: Optional timeout override
            config: Optional config override

        Returns:
            Execution result

        Raises:
            SandboxError: On execution error
            SandboxTimeoutError: On timeout
        """
        sandbox_config = config or self.config
        timeout_sec = timeout or sandbox_config.timeout_seconds
        sandbox_id = f"sandbox_{uuid.uuid4().hex[:8]}"

        logger.info(
            f"Executing code in sandbox {sandbox_id} "
            f"(language={language.value}, timeout={timeout_sec}s)"
        )

        # Security check before execution
        if not self._security_check(code, language, sandbox_config):
            return ExecutionResult(
                sandbox_id=sandbox_id,
                status=SandboxStatus.FAILED,
                stderr="Security check failed: blocked function calls detected",
                exit_code=1
            )

        # Create sandbox environment
        sandbox_path = await self._create_sandbox(sandbox_id)

        try:
            start_time = datetime.utcnow()

            # Execute code
            result = await self._execute_code(
                code,
                language,
                sandbox_id,
                sandbox_path,
                timeout_sec,
                sandbox_config
            )

            # Calculate execution time
            duration = (
                datetime.utcnow() - start_time
            ).total_seconds() * 1000
            result.execution_time_ms = duration

            return result

        finally:
            # Cleanup sandbox
            await self._cleanup_sandbox(sandbox_path)

    async def _create_sandbox(self, sandbox_id: str) -> Path:
        """Create isolated sandbox directory.

        Args:
            sandbox_id: Unique sandbox identifier

        Returns:
            Path to sandbox directory
        """
        sandbox_path = Path(tempfile.mkdtemp(prefix=f"aican_sandbox_{sandbox_id}_"))
        logger.debug(f"Created sandbox at {sandbox_path}")
        return sandbox_path

    async def _execute_code(
        self,
        code: str,
        language: SandboxLanguage,
        sandbox_id: str,
        sandbox_path: Path,
        timeout: int,
        config: SandboxConfig
    ) -> ExecutionResult:
        """Execute code in Docker container.

        Args:
            code: Code to execute
            language: Programming language
            sandbox_id: Sandbox identifier
            sandbox_path: Sandbox directory
            timeout: Timeout in seconds
            config: Sandbox configuration

        Returns:
            Execution result
        """
        # Write code to file
        code_file = sandbox_path / f"code.{self._get_extension(language)}"
        code_file.write_text(code)

        # Build Docker command
        docker_cmd = self._build_docker_command(
            language,
            sandbox_path,
            code_file.name,
            config
        )

        try:
            # Execute with timeout
            process = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )

                return ExecutionResult(
                    sandbox_id=sandbox_id,
                    status=SandboxStatus.COMPLETED,
                    stdout=stdout.decode('utf-8', errors='replace'),
                    stderr=stderr.decode('utf-8', errors='replace'),
                    exit_code=process.returncode or 0
                )

            except asyncio.TimeoutError:
                # Kill the process
                process.kill()
                await process.wait()

                return ExecutionResult(
                    sandbox_id=sandbox_id,
                    status=SandboxStatus.TIMEOUT,
                    stderr=f"Execution timed out after {timeout}s",
                    exit_code=124  # Timeout exit code
                )

        except Exception as e:
            logger.error(f"Execution error in {sandbox_id}: {e}")
            return ExecutionResult(
                sandbox_id=sandbox_id,
                status=SandboxStatus.FAILED,
                stderr=str(e),
                exit_code=1
            )

    def _build_docker_command(
        self,
        language: SandboxLanguage,
        sandbox_path: Path,
        code_filename: str,
        config: SandboxConfig
    ) -> list[str]:
        """Build Docker command with security restrictions.

        Args:
            language: Programming language
            sandbox_path: Sandbox directory
            code_filename: Code file name
            config: Sandbox configuration

        Returns:
            Docker command as list of arguments
        """
        cmd = [
            "docker", "run",
            "--rm",  # Remove container after execution
            f"--memory={config.max_memory_mb}m",
            f"--cpus={config.max_cpu_cores}",
            "--pids-limit=50",  # Limit processes
            f"--volume={sandbox_path}:/workspace:ro"
            if config.read_only_filesystem
            else f"--volume={sandbox_path}:/workspace",
        ]

        # Network isolation
        if not config.network_enabled:
            cmd.append("--network=none")

        # Security options
        cmd.extend([
            "--security-opt=no-new-privileges",
            "--cap-drop=ALL",  # Drop all capabilities
            "--read-only",  # Read-only root filesystem
            "--tmpfs=/tmp:rw,noexec,nosuid,size=100m",
        ])

        # Language-specific image and command
        if language == SandboxLanguage.PYTHON:
            cmd.extend([
                "python:3.11-slim",
                "python", f"/workspace/{code_filename}"
            ])
        elif language == SandboxLanguage.JAVASCRIPT:
            cmd.extend([
                "node:18-slim",
                "node", f"/workspace/{code_filename}"
            ])
        elif language == SandboxLanguage.BASH:
            cmd.extend([
                "bash:5.2",
                "bash", f"/workspace/{code_filename}"
            ])
        else:
            raise ValueError(f"Unsupported language: {language}")

        return cmd

    def _security_check(
        self,
        code: str,
        language: SandboxLanguage,
        config: SandboxConfig
    ) -> bool:
        """Security check for code before execution.

        Args:
            code: Code to check
            language: Programming language
            config: Sandbox configuration

        Returns:
            True if code passes security check
        """
        # Check for blocked function calls
        code_lower = code.lower()

        for blocked in config.blocked_calls:
            if blocked in code_lower:
                logger.warning(
                    f"Blocked function call detected: {blocked}"
                )
                return False

        # Language-specific checks
        if language == SandboxLanguage.PYTHON:
            # Check for dangerous imports
            dangerous_imports = [
                "import os", "import sys", "import subprocess",
                "from os ", "from sys ", "from subprocess "
            ]

            for dangerous in dangerous_imports:
                if dangerous in code_lower:
                    logger.warning(
                        f"Dangerous import detected: {dangerous}"
                    )
                    return False

        return True

    def _get_extension(self, language: SandboxLanguage) -> str:
        """Get file extension for language.

        Args:
            language: Programming language

        Returns:
            File extension
        """
        extensions = {
            SandboxLanguage.PYTHON: "py",
            SandboxLanguage.JAVASCRIPT: "js",
            SandboxLanguage.BASH: "sh",
            SandboxLanguage.SQL: "sql"
        }
        return extensions.get(language, "txt")

    async def _cleanup_sandbox(self, sandbox_path: Path) -> None:
        """Clean up sandbox directory.

        Args:
            sandbox_path: Path to cleanup
        """
        try:
            if sandbox_path.exists():
                shutil.rmtree(sandbox_path, ignore_errors=True)
                logger.debug(f"Cleaned up sandbox at {sandbox_path}")
        except Exception as e:
            logger.warning(f"Sandbox cleanup failed: {e}")

    async def execute_with_validation(
        self,
        code: str,
        language: SandboxLanguage,
        expected_output: Optional[str] = None,
        **kwargs
    ) -> tuple[ExecutionResult, bool]:
        """Execute code and validate output.

        Args:
            code: Code to execute
            language: Programming language
            expected_output: Expected output for validation
            **kwargs: Additional arguments for execute_in_sandbox

        Returns:
            Tuple of (execution result, validation success)
        """
        result = await self.execute_in_sandbox(code, language, **kwargs)

        # Validate output if expected output provided
        if expected_output:
            validation_passed = expected_output in result.stdout
            return result, validation_passed

        # If no expected output, validation passes if execution succeeded
        return result, result.status == SandboxStatus.COMPLETED

    def get_active_sandboxes(self) -> list[str]:
        """Get list of active sandbox IDs.

        Returns:
            List of active sandbox IDs
        """
        return list(self._active_sandboxes.keys())


class SandboxError(Exception):
    """Base sandbox error."""
    pass


class SandboxTimeoutError(SandboxError):
    """Sandbox execution timeout."""
    pass


class SandboxSecurityError(SandboxError):
    """Sandbox security violation."""
    pass
