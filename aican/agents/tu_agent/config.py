"""
Configuration and utility functions for Tu Agent.

This module provides centralized configuration management, decorators,
and utility functions used across the Tu Agent system.
"""

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Dict, List, Optional, Union


class Config:
    """Centralized configuration management with environment-aware defaults."""

    # API Configuration
    NOTION_API_VERSION = "2022-06-28"
    NOTION_API_BASE_URL = "https://api.notion.com/v1"
    DEFAULT_TIMEOUT = 30
    MAX_RETRIES = 3

    # Performance Configuration
    CACHE_TTL_SECONDS = 300
    MAX_CONTENT_LENGTH = 1900
    MAX_NOTION_BLOCKS = 100

    # Rate Limiting
    RATE_LIMIT_CALLS = 10
    RATE_LIMIT_PERIOD = 60

    # Security
    MIN_CREDENTIAL_LENGTH = 10

    # Workflow Configuration
    MAX_WORKFLOW_TIMEOUT = 3600  # 1 hour
    DEFAULT_PHASE_TIMEOUT = 300  # 5 minutes


class TuAgentError(Exception):
    """Base exception for Tu Agent errors with enhanced error context."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.error_code = error_code
        self.context = context or {}
        self.timestamp = datetime.now()


class NotionAPIError(TuAgentError):
    """Notion API specific errors with HTTP status context."""

    pass


class ValidationError(TuAgentError):
    """Input validation errors with field-specific details."""

    pass


class WorkflowError(TuAgentError):
    """Workflow execution errors with phase-specific context."""

    pass


@dataclass
class NotionPage:
    """Notion page representation with comprehensive validation."""

    id: str
    title: str
    content: Dict[str, Any]
    properties: Dict[str, Any]
    created_time: str
    last_edited_time: str
    url: str

    def __post_init__(self):
        """Validate page data integrity."""
        if not self.id or not self.title:
            raise ValidationError("Page ID and title are required", "INVALID_PAGE_DATA")

        if not isinstance(self.content, dict):
            raise ValidationError(
                "Content must be a dictionary", "INVALID_CONTENT_TYPE"
            )


@dataclass
class WorkflowTemplate:
    """Enhanced workflow template with comprehensive validation."""

    id: str
    name: str
    description: str
    phases: List[str]
    agents_required: List[str]
    estimated_duration: int
    success_criteria: Dict[str, Any]

    def __post_init__(self):
        """Validate template data completeness."""
        if not self.phases:
            raise ValidationError(
                "Template must have at least one phase", "EMPTY_PHASES"
            )

        if self.estimated_duration <= 0:
            raise ValidationError(
                "Estimated duration must be positive", "INVALID_DURATION"
            )

        if not self.agents_required:
            raise ValidationError(
                "Template must specify required agents", "NO_AGENTS_SPECIFIED"
            )


def rate_limit(calls: int, period: int):
    """
    Rate limiting decorator with sliding window implementation.

    Args:
        calls: Maximum number of calls allowed
        period: Time period in seconds

    Returns:
        Decorated function with rate limiting
    """

    def decorator(func):
        calls_made = []

        @wraps(func)
        async def wrapper(*args, **kwargs):
            now = datetime.now()

            # Remove calls older than the period (sliding window)
            calls_made[:] = [
                call_time
                for call_time in calls_made
                if now - call_time < timedelta(seconds=period)
            ]

            # Check if rate limit would be exceeded
            if len(calls_made) >= calls:
                sleep_time = period - (now - calls_made[0]).total_seconds()
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)

            calls_made.append(now)
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def validate_input(schema: Dict[str, type]):
    """
    Input validation decorator with type checking.

    Args:
        schema: Dictionary mapping parameter names to expected types

    Returns:
        Decorated function with input validation
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Validate required parameters based on schema
            for param, expected_type in schema.items():
                if param in kwargs:
                    value = kwargs[param]
                    if value is not None and not isinstance(value, expected_type):
                        raise ValidationError(
                            f"Parameter {param} must be of type {expected_type.__name__}",
                            "TYPE_MISMATCH",
                            {
                                "parameter": param,
                                "expected": expected_type.__name__,
                                "received": type(value).__name__,
                            },
                        )
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def timeout_handler(timeout_seconds: int):
    """
    Timeout decorator for async functions.

    Args:
        timeout_seconds: Maximum execution time in seconds

    Returns:
        Decorated function with timeout handling
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(
                    func(*args, **kwargs), timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                raise WorkflowError(
                    f"Function {func.__name__} timed out after {timeout_seconds}s",
                    "EXECUTION_TIMEOUT",
                    {"function": func.__name__, "timeout": timeout_seconds},
                )

        return wrapper

    return decorator


def generate_cache_key(*args, **kwargs) -> str:
    """
    Generate deterministic cache key from function arguments.

    Args:
        *args: Positional arguments
        **kwargs: Keyword arguments

    Returns:
        MD5 hash of serialized arguments
    """
    key_data = str(args) + str(sorted(kwargs.items()))
    return hashlib.sha256(key_data.encode()).hexdigest()


def sanitize_text(text: str, max_length: int = 2000) -> str:
    """
    Sanitize text for safe API usage.

    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized text safe for API consumption
    """
    if not text:
        return ""

    # Remove potentially harmful characters and normalize
    sanitized = str(text).replace("\x00", "").strip()

    # Truncate if necessary
    if len(sanitized) > max_length:
        sanitized = sanitized[: max_length - 3] + "..."

    return sanitized


def truncate_content(content: str, max_length: int = Config.MAX_CONTENT_LENGTH) -> str:
    """
    Intelligently truncate content while preserving readability.

    Args:
        content: Content to truncate
        max_length: Maximum length allowed

    Returns:
        Truncated content with proper formatting
    """
    if not content or len(content) <= max_length:
        return content or ""

    # Find the last complete sentence or paragraph within the limit
    truncated = content[:max_length]
    last_period = truncated.rfind(".")
    last_newline = truncated.rfind("\n")

    # Use the later of period or newline for clean truncation
    cut_point = max(last_period, last_newline)
    if cut_point > max_length * 0.8:  # Only if we don't lose too much content
        return content[: cut_point + 1] + "\n\n[Content truncated for display...]"
    else:
        return content[: max_length - 50] + "\n\n[Content truncated...]"


class LoggerMixin:
    """Mixin class providing standardized logging functionality."""

    @property
    def logger(self) -> logging.Logger:
        """Get logger instance for the class."""
        if not hasattr(self, "_logger"):
            self._logger = logging.getLogger(
                f"{self.__class__.__module__}.{self.__class__.__name__}"
            )
        return self._logger

    def log_operation(self, operation: str, success: bool, **kwargs):
        """Log operation with standardized format."""
        level = logging.INFO if success else logging.ERROR
        self.logger.log(
            level,
            f"Operation {operation}: {'SUCCESS' if success else 'FAILED'}",
            extra={"operation": operation, "success": success, **kwargs},
        )
