from __future__ import annotations
import logging
import os
import structlog

def _configure_stdlib(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(message)s",
    )

def _configure_structlog() -> None:
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        cache_logger_on_first_use=True,
    )

def get_logger(**binds):
    logger = structlog.get_logger()
    if binds:
        logger = logger.bind(**binds)
    return logger

def init_logging(level: str | None = None) -> None:
    _configure_stdlib(level or os.getenv("LOG_LEVEL", "INFO"))
    _configure_structlog()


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