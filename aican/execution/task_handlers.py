"""
Base task handlers implementing specific task types.

Each handler follows Single Responsibility Principle by handling only
one specific task type. This promotes Interface Segregation Principle
by keeping interfaces focused and cohesive.
"""

import asyncio
import logging
import subprocess
from abc import ABC
from typing import Any, Dict, List

from ..core.interfaces import ITaskHandler


class BaseTaskHandler(ITaskHandler, ABC):
    """Base class for task handlers providing common functionality."""

    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)

    async def validate(self, task_data: Dict[str, Any]) -> List[str]:
        """Default validation - checks for required parameters."""
        errors = []
        required_params = self.get_required_parameters()

        parameters = task_data.get("parameters", {})
        for param in required_params:
            if param not in parameters:
                errors.append(f"Missing required parameter: {param}")

        return errors

    def get_required_parameters(self) -> List[str]:
        """Override in subclasses to define required parameters."""
        return []


class ShellCommandHandler(BaseTaskHandler):
    """Handler for shell command execution tasks."""

    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process shell command tasks."""
        return task_type == "shell_command"

    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute shell command task."""
        parameters = task_data.get("parameters", {})
        command = parameters.get("command")
        timeout = parameters.get("timeout", 30)

        if not command:
            raise ValueError("Command parameter is required")

        self.logger.info(f"Executing shell command: {command}")

        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True, timeout=timeout
            )

            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": command,
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Command timed out after {timeout} seconds",
                "command": command,
            }
        except Exception as e:
            return {"success": False, "error": str(e), "command": command}

    def get_required_parameters(self) -> List[str]:
        """Required parameters for shell command execution."""
        return ["command"]


class PythonScriptHandler(BaseTaskHandler):
    """Handler for Python script execution tasks."""

    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process Python script tasks."""
        return task_type == "python_script"

    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute Python script task."""
        parameters = task_data.get("parameters", {})
        script = parameters.get("script")

        if not script:
            raise ValueError("Script parameter is required")

        self.logger.info("Executing Python script")

        try:
            # Create a safe execution context
            safe_globals = {
                "__builtins__": {
                    "print": print,
                    "len": len,
                    "str": str,
                    "int": int,
                    "float": float,
                    "bool": bool,
                    "list": list,
                    "dict": dict,
                    "tuple": tuple,
                    "set": set,
                }
            }

            # Add context variables
            script_locals = context.copy()

            # Execute the script
            exec(script, safe_globals, script_locals)

            return {"success": True, "script": script, "context_updates": script_locals}

        except Exception as e:
            return {"success": False, "error": str(e), "script": script}

    def get_required_parameters(self) -> List[str]:
        """Required parameters for Python script execution."""
        return ["script"]


class WaitHandler(BaseTaskHandler):
    """Handler for wait/delay tasks."""

    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process wait tasks."""
        return task_type == "wait"

    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute wait task."""
        parameters = task_data.get("parameters", {})
        duration = parameters.get("duration", 1.0)

        if not isinstance(duration, (int, float)) or duration < 0:
            raise ValueError("Duration must be a non-negative number")

        self.logger.info(f"Waiting for {duration} seconds")

        try:
            await asyncio.sleep(duration)

            return {
                "success": True,
                "duration": duration,
                "message": f"Waited for {duration} seconds",
            }

        except Exception as e:
            return {"success": False, "error": str(e), "duration": duration}

    def get_required_parameters(self) -> List[str]:
        """Required parameters for wait task."""
        return ["duration"]


class ApiCallHandler(BaseTaskHandler):
    """Handler for API call tasks."""

    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process API call tasks."""
        return task_type == "api_call"

    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute API call task."""
        parameters = task_data.get("parameters", {})
        url = parameters.get("url")
        method = parameters.get("method", "GET").upper()
        headers = parameters.get("headers", {})
        data = parameters.get("data")

        if not url:
            raise ValueError("URL parameter is required")

        self.logger.info(f"Making {method} request to {url}")

        try:
            # For now, simulate API call
            # In a real implementation, you would use aiohttp or similar
            await asyncio.sleep(0.1)  # Simulate network delay

            return {
                "success": True,
                "url": url,
                "method": method,
                "status_code": 200,
                "response": f"Simulated response from {url}",
                "headers": headers,
            }

        except Exception as e:
            return {"success": False, "error": str(e), "url": url, "method": method}

    def get_required_parameters(self) -> List[str]:
        """Required parameters for API call."""
        return ["url"]


class ConditionalHandler(BaseTaskHandler):
    """Handler for conditional logic tasks."""

    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process conditional tasks."""
        return task_type == "conditional"

    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute conditional task."""
        parameters = task_data.get("parameters", {})
        condition = parameters.get("condition")

        if not condition:
            raise ValueError("Condition parameter is required")

        self.logger.info(f"Evaluating condition: {condition}")

        try:
            # Safe evaluation of condition
            result = self._evaluate_condition(condition, context)

            return {
                "success": True,
                "condition": condition,
                "result": result,
                "next_tasks": parameters.get(
                    "true_tasks" if result else "false_tasks", []
                ),
            }

        except Exception as e:
            return {"success": False, "error": str(e), "condition": condition}

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Safely evaluate condition expression."""
        safe_context = {"True": True, "False": False, "None": None, **context}

        try:
            result = eval(condition, {"__builtins__": {}}, safe_context)
            return bool(result)
        except Exception:
            return False

    def get_required_parameters(self) -> List[str]:
        """Required parameters for conditional task."""
        return ["condition"]
