"""
Directive Executor
Executes DIRECTIVE messages with allow-listing and idempotency
"""
import subprocess
import hashlib
import json
from pathlib import Path
from typing import Any
from datetime import datetime
from aican.common.schema_v3 import DirectiveMessage, StatusMessage
from aican.common.settings import settings


class DirectiveExecutor:
    """
    Executes DIRECTIVE messages with security and idempotency

    Features:
    - Allow-listed execution modes (local-shell, gh)
    - Idempotency cache to prevent duplicate execution
    - Result tracking and status reporting
    """

    def __init__(self, cache_dir: Path = Path("./.cache/directives")):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.allowed_modes = set(settings.allowed_execution_modes)

    def _is_executed(self, idempotency_key: str) -> bool:
        """Check if directive was already executed"""
        cache_file = self.cache_dir / f"{idempotency_key}.done"
        return cache_file.exists()

    def _mark_executed(self, idempotency_key: str, result: dict[str, Any]) -> None:
        """Mark directive as executed"""
        cache_file = self.cache_dir / f"{idempotency_key}.done"
        cache_file.write_text(json.dumps(result, indent=2))

    def execute(self, directive: DirectiveMessage) -> StatusMessage:
        """
        Execute a DIRECTIVE message

        Args:
            directive: DIRECTIVE message to execute

        Returns:
            STATUS message with execution result
        """
        from aican.common.schema_v3 import create_status

        # Check idempotency
        if self._is_executed(directive.idempotency_key):
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=f"DIRECTIVE {directive.idempotency_key} already executed (cached)",
                pointers=[],
                priority=directive.priority,
            )

        # Validate execution mode
        execution_hint = directive.details.get("execution_hint", "")
        if execution_hint not in self.allowed_modes:
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=f"REJECTED: execution_hint '{execution_hint}' not in allowed modes {self.allowed_modes}",
                pointers=[],
                priority=directive.priority,
            )

        # Execute based on mode
        try:
            if execution_hint == "local-shell":
                result = self._execute_shell(directive)
            elif execution_hint == "gh":
                result = self._execute_gh(directive)
            else:
                result = {"status": "error", "message": f"Unknown mode: {execution_hint}"}

            # Mark as executed
            self._mark_executed(directive.idempotency_key, result)

            # Create status message
            status_summary = f"DIRECTIVE executed: {directive.summary} (status: {result.get('status', 'unknown')})"
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=status_summary,
                pointers=result.get("pointers", []),
                priority=directive.priority,
            )

        except Exception as e:
            error_summary = f"DIRECTIVE failed: {directive.summary} (error: {str(e)})"
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=error_summary,
                pointers=[],
                priority=directive.priority,
            )

    def _execute_shell(self, directive: DirectiveMessage) -> dict[str, Any]:
        """Execute local shell command"""
        cmd = directive.details.get("cmd", "")
        if not cmd:
            return {"status": "error", "message": "No cmd provided"}

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )

        return {
            "status": "success" if result.returncode == 0 else "error",
            "returncode": result.returncode,
            "stdout": result.stdout[:1000],  # Limit output
            "stderr": result.stderr[:1000],
            "pointers": [],
        }

    def _execute_gh(self, directive: DirectiveMessage) -> dict[str, Any]:
        """Execute gh CLI command"""
        cmd = directive.details.get("cmd", "")
        if not cmd or not cmd.startswith("gh "):
            return {"status": "error", "message": "Invalid gh command"}

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300,
        )

        return {
            "status": "success" if result.returncode == 0 else "error",
            "returncode": result.returncode,
            "stdout": result.stdout[:1000],
            "stderr": result.stderr[:1000],
            "pointers": [],
        }
