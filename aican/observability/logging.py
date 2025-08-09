from __future__ import annotations
import logging
import os
import sys
from typing import Any, Dict, Optional
import structlog
from pythonjsonlogger import jsonlogger


def _configure_stdlib(level: str = "INFO") -> None:
    """Configure standard library logging."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )


def _configure_structlog(
    log_level: str = "INFO",
    log_format: str = "json",
    service_name: str = "aican",
    service_version: str = "2.0.0"
) -> None:
    """Configure structured logging with structlog."""
    
    # Common processors for all formats
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    # Add service info to all logs
    def add_service_info(logger, name, event_dict):
        event_dict["service"] = service_name
        event_dict["version"] = service_version
        return event_dict
    
    shared_processors.append(add_service_info)
    
    if log_format.lower() == "json":
        # JSON format for production
        shared_processors.extend([
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ])
    else:
        # Console format for development
        shared_processors.extend([
            structlog.dev.ConsoleRenderer(colors=True)
        ])
    
    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        logger_factory=structlog.WriteLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def setup_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    log_file: Optional[str] = None,
    service_name: str = "aican",
    service_version: str = "2.0.0"
) -> structlog.BoundLogger:
    """Setup comprehensive logging configuration."""
    
    # Configure standard library logging
    _configure_stdlib(log_level)
    
    # Setup file logging if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        if log_format.lower() == "json":
            formatter = jsonlogger.JsonFormatter()
        else:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        file_handler.setFormatter(formatter)
        logging.getLogger().addHandler(file_handler)
    
    # Configure structlog
    _configure_structlog(log_level, log_format, service_name, service_version)
    
    # Return a bound logger for immediate use
    return structlog.get_logger()


def get_logger(name: str = None) -> structlog.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


# Context managers for adding structured context

class LogContext:
    """Context manager for adding structured logging context."""
    
    def __init__(self, **context):
        self.context = context
        self.tokens = []
    
    def __enter__(self):
        for key, value in self.context.items():
            token = structlog.contextvars.bind_contextvars(**{key: value})
            self.tokens.append(token)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        for token in reversed(self.tokens):
            structlog.contextvars.unbind_contextvars(token)


def log_workflow_step(workflow_id: str, step_name: str):
    """Context manager for logging workflow steps."""
    return LogContext(
        workflow_id=workflow_id,
        step_name=step_name,
        component="workflow"
    )


def log_agent_operation(agent_name: str, operation: str):
    """Context manager for logging agent operations."""
    return LogContext(
        agent_name=agent_name,
        operation=operation,
        component="agent"
    )


def log_tool_execution(tool_name: str, execution_id: str):
    """Context manager for logging tool executions."""
    return LogContext(
        tool_name=tool_name,
        execution_id=execution_id,
        component="tool"
    )


def log_provider_request(provider: str, model: str, request_id: str):
    """Context manager for logging provider requests."""
    return LogContext(
        provider=provider,
        model=model,
        request_id=request_id,
        component="provider"
    )


# Example usage and testing functions

def test_logging():
    """Test the logging setup."""
    logger = setup_logging(log_level="DEBUG", log_format="console")
    
    logger.info("Testing basic logging")
    logger.debug("Debug message", extra_field="debug_value")
    logger.warning("Warning message", user_id=123)
    logger.error("Error message", error_code="E001")
    
    # Test context managers
    with log_workflow_step("test-workflow", "test-step"):
        logger.info("Inside workflow step")
        
        with log_agent_operation("test-agent", "process"):
            logger.info("Inside agent operation")
    
    logger.info("Back to global context")


if __name__ == "__main__":
    test_logging()