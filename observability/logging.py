from __future__ import annotations
import logging
import os
import structlog
from typing import Any, Dict


def _configure_stdlib(level: str = "INFO") -> None:
    """Configure standard library logging."""
    logging.basicConfig(
        format="%(message)s",
        stream=os.stdout,
        level=getattr(logging, level.upper()),
    )
    for logger_name in ["uvicorn", "uvicorn.error", "uvicorn.access"]:
        logger = logging.getLogger(logger_name)
        logger.handlers = []
        logger.propagate = True


def configure_logging(level: str = "INFO", service_name: str = "aican") -> None:
    """Configure structured logging for production."""
    _configure_stdlib(level)
    
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.JSONRenderer(),
    ]
    
    if os.getenv("APP_ENV") != "production":
        processors[-1] = structlog.dev.ConsoleRenderer()
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


def log_agent_event(
    agent_id: str,
    event_type: str,
    **kwargs: Any
) -> None:
    """Log agent-specific events with consistent structure."""
    logger = get_logger("agent_events")
    logger.info(
        "agent_event",
        agent_id=agent_id,
        event_type=event_type,
        **kwargs
    )


def log_workflow_event(
    workflow_id: str,
    step: str,
    status: str,
    **kwargs: Any
) -> None:
    """Log workflow events with consistent structure."""
    logger = get_logger("workflow_events")
    logger.info(
        "workflow_event",
        workflow_id=workflow_id,
        step=step,
        status=status,
        **kwargs
    )