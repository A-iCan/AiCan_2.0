from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel, ValidationError


class ToolError(Exception):
    """Base exception for tool errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "TOOL_ERROR",
        details: Dict[str, Any] = None,
    ):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}


class ToolValidationError(ToolError):
    """Raised when tool input validation fails."""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "VALIDATION_ERROR", details)


class ToolExecutionError(ToolError):
    """Raised when tool execution fails."""

    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "EXECUTION_ERROR", details)


class ToolTimeoutError(ToolError):
    """Raised when tool execution times out."""

    def __init__(self, message: str, timeout_seconds: float):
        super().__init__(message, "TIMEOUT_ERROR", {"timeout_seconds": timeout_seconds})


class BaseTool(ABC):
    """Production-grade base tool with validation and error handling."""

    def __init__(
        self,
        name: str,
        description: str = "",
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        retry_delay_seconds: float = 1.0,
    ):
        self.name = name
        self.description = description
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._call_count = 0
        self._success_count = 0
        self._error_count = 0

    @abstractmethod
    async def _execute(self, **kwargs: Any) -> Any:
        """Execute the tool with given parameters."""
        pass

    @abstractmethod
    def _validate_input(self, **kwargs: Any) -> None:
        """Validate input parameters."""
        pass

    def _validate_output(self, result: Any) -> Any:
        """Validate output result."""
        return result

    async def execute(self, **kwargs: Any) -> Any:
        """Execute tool with validation, retries, and error handling."""
        self._call_count += 1
        invocation_id = str(uuid.uuid4())
        start_time = datetime.utcnow()

        # Validate input
        try:
            self._validate_input(**kwargs)
        except Exception as e:
            self._error_count += 1
            raise ToolValidationError(
                f"Input validation failed: {str(e)}", {"kwargs": kwargs}
            )

        # Execute with retries
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                # Execute with timeout
                result = await asyncio.wait_for(
                    self._execute(**kwargs), timeout=self.timeout_seconds
                )

                # Validate output
                validated_result = self._validate_output(result)
                self._success_count += 1

                return {
                    "result": validated_result,
                    "invocation_id": invocation_id,
                    "execution_time_ms": (
                        datetime.utcnow() - start_time
                    ).total_seconds()
                    * 1000,
                    "attempt": attempt + 1,
                    "success": True,
                }

            except asyncio.TimeoutError:
                last_error = ToolTimeoutError(
                    f"Tool '{self.name}' timed out after {self.timeout_seconds} seconds",
                    self.timeout_seconds,
                )
            except ToolError:
                raise  # Re-raise tool errors without wrapping
            except Exception as e:
                last_error = ToolExecutionError(
                    f"Tool '{self.name}' execution failed: {str(e)}",
                    {"attempt": attempt + 1, "error_type": type(e).__name__},
                )

            # Wait before retry (except on last attempt)
            if attempt < self.max_retries:
                await asyncio.sleep(
                    self.retry_delay_seconds * (2**attempt)
                )  # Exponential backoff

        # All retries failed
        self._error_count += 1
        if last_error:
            raise last_error
        else:
            raise ToolExecutionError(
                f"Tool '{self.name}' failed after {self.max_retries + 1} attempts"
            )

    def get_schema(self) -> Dict[str, Any]:
        """Get tool schema for introspection."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self._get_input_schema(),
            "output_schema": self._get_output_schema(),
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
        }

    def _get_input_schema(self) -> Dict[str, Any]:
        """Get input schema - override in subclasses."""
        return {"type": "object"}

    def _get_output_schema(self) -> Dict[str, Any]:
        """Get output schema - override in subclasses."""
        return {"type": "object"}

    def get_stats(self) -> Dict[str, Any]:
        """Get tool execution statistics."""
        success_rate = (
            (self._success_count / self._call_count) if self._call_count > 0 else 0.0
        )
        return {
            "name": self.name,
            "call_count": self._call_count,
            "success_count": self._success_count,
            "error_count": self._error_count,
            "success_rate": success_rate,
        }

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "name": self.name,
            "status": "healthy",
            "stats": self.get_stats(),
            "timestamp": datetime.utcnow().isoformat(),
        }
