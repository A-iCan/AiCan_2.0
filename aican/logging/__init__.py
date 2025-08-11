"""
AiCan 2.0 Logging Module
Provides structured JSON logging with correlation tracking and performance monitoring
"""

from .structured_logging import (
    CorrelationManager,
    JSONFormatter,
    LogCategory,
    LogContext,
    LoggingConfiguration,
    LogLevel,
    PerformanceLogger,
    SecurityLogger,
    StructuredLogger,
    StructuredLogRecord,
    correlation_manager,
    get_logger,
    get_performance_logger,
    get_security_logger,
    setup_logging,
    with_correlation,
)

__all__ = [
    "StructuredLogger",
    "LogLevel",
    "LogCategory",
    "LogContext",
    "StructuredLogRecord",
    "JSONFormatter",
    "CorrelationManager",
    "PerformanceLogger",
    "SecurityLogger",
    "LoggingConfiguration",
    "correlation_manager",
    "get_logger",
    "get_performance_logger",
    "get_security_logger",
    "setup_logging",
    "with_correlation",
]
