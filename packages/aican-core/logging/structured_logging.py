"""
Structured Logging System for AiCan 2.0
Provides JSON-formatted logging with correlation IDs and structured data
"""

import json
import logging
import logging.config
import sys
import traceback
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Union, Type
import threading
import contextvars
from pathlib import Path

# Context variable for correlation tracking
correlation_context: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar(
    'correlation_context', default={}
)

class LogLevel(Enum):
    """Log levels"""
    TRACE = "TRACE"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class LogCategory(Enum):
    """Log categories"""
    SYSTEM = "system"
    SECURITY = "security"
    AUDIT = "audit"
    PERFORMANCE = "performance"
    BUSINESS = "business"
    DEBUG = "debug"

@dataclass
class LogContext:
    """Structured log context"""
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_id: Optional[str] = None
    workflow_id: Optional[str] = None
    operation: Optional[str] = None
    component: Optional[str] = None
    request_id: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, excluding None values"""
        return {k: v for k, v in asdict(self).items() if v is not None}

@dataclass
class StructuredLogRecord:
    """Structured log record"""
    timestamp: str
    level: str
    message: str
    logger_name: str
    category: LogCategory = LogCategory.SYSTEM
    context: Optional[LogContext] = None
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[Dict[str, Any]] = None
    performance: Optional[Dict[str, Any]] = None
    security: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        record = {
            "timestamp": self.timestamp,
            "level": self.level,
            "message": self.message,
            "logger": self.logger_name,
            "category": self.category.value,
        }
        
        if self.context:
            record["context"] = self.context.to_dict()
        
        if self.data:
            record["data"] = self.data
        
        if self.error:
            record["error"] = self.error
        
        if self.performance:
            record["performance"] = self.performance
        
        if self.security:
            record["security"] = self.security
        
        return record

class JSONFormatter(logging.Formatter):
    """JSON log formatter"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.hostname = "localhost"  # Can be set to actual hostname
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        
        # Get correlation context
        context_data = correlation_context.get({})
        context = LogContext(**context_data) if context_data else LogContext()
        
        # Create structured record
        structured_record = StructuredLogRecord(
            timestamp=datetime.utcnow().isoformat() + "Z",
            level=record.levelname,
            message=record.getMessage(),
            logger_name=record.name,
            context=context
        )
        
        # Add category if specified
        if hasattr(record, 'category'):
            structured_record.category = record.category
        
        # Add custom data
        if hasattr(record, 'data'):
            structured_record.data = record.data
        
        # Add error information
        if record.exc_info:
            structured_record.error = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        # Add performance data
        if hasattr(record, 'performance'):
            structured_record.performance = record.performance
        
        # Add security data
        if hasattr(record, 'security'):
            structured_record.security = record.security
        
        # Convert to JSON
        try:
            return json.dumps(structured_record.to_dict(), ensure_ascii=False, separators=(',', ':'))
        except (TypeError, ValueError) as e:
            # Fallback to basic logging if JSON serialization fails
            return f"JSON_FORMAT_ERROR: {record.getMessage()} | Error: {e}"

class CorrelationManager:
    """Manages correlation IDs and context tracking"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def set_context(self, **kwargs):
        """Set correlation context"""
        current_context = correlation_context.get({})
        current_context.update(kwargs)
        correlation_context.set(current_context)
    
    def get_context(self) -> Dict[str, Any]:
        """Get current correlation context"""
        return correlation_context.get({})
    
    def clear_context(self):
        """Clear correlation context"""
        correlation_context.set({})
    
    def new_correlation_id(self) -> str:
        """Generate new correlation ID"""
        correlation_id = str(uuid.uuid4())
        self.set_context(correlation_id=correlation_id)
        return correlation_id
    
    def with_context(self, **kwargs):
        """Context manager for temporary context"""
        return CorrelationContextManager(self, kwargs)

class CorrelationContextManager:
    """Context manager for correlation context"""
    
    def __init__(self, manager: CorrelationManager, context: Dict[str, Any]):
        self.manager = manager
        self.new_context = context
        self.original_context = {}
    
    def __enter__(self):
        self.original_context = self.manager.get_context().copy()
        self.manager.set_context(**self.new_context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        correlation_context.set(self.original_context)

class StructuredLogger:
    """Enhanced logger with structured logging capabilities"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.correlation_manager = CorrelationManager()
    
    def _log_structured(self, level: int, message: str, 
                       category: LogCategory = LogCategory.SYSTEM,
                       data: Optional[Dict[str, Any]] = None,
                       error: Optional[Exception] = None,
                       performance: Optional[Dict[str, Any]] = None,
                       security: Optional[Dict[str, Any]] = None,
                       **kwargs):
        """Log structured message"""
        
        # Create log record
        record = self.logger.makeRecord(
            name=self.logger.name,
            level=level,
            fn="",
            lno=0,
            msg=message,
            args=(),
            exc_info=sys.exc_info() if error else None
        )
        
        # Add structured data
        record.category = category
        record.data = data or {}
        record.data.update(kwargs)  # Add any additional kwargs as data
        
        if performance:
            record.performance = performance
        
        if security:
            record.security = security
        
        # Handle the record
        self.logger.handle(record)
    
    def trace(self, message: str, **kwargs):
        """Log trace message"""
        self._log_structured(5, message, **kwargs)  # TRACE level
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log_structured(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log_structured(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log_structured(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log error message"""
        self._log_structured(logging.ERROR, message, error=error, **kwargs)
    
    def critical(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log critical message"""
        self._log_structured(logging.CRITICAL, message, error=error, **kwargs)
    
    def audit(self, message: str, **kwargs):
        """Log audit message"""
        self._log_structured(logging.INFO, message, category=LogCategory.AUDIT, **kwargs)
    
    def security(self, message: str, security_data: Optional[Dict[str, Any]] = None, **kwargs):
        """Log security message"""
        self._log_structured(
            logging.WARNING, message, 
            category=LogCategory.SECURITY,
            security=security_data,
            **kwargs
        )
    
    def performance(self, message: str, performance_data: Optional[Dict[str, Any]] = None, **kwargs):
        """Log performance message"""
        self._log_structured(
            logging.INFO, message,
            category=LogCategory.PERFORMANCE,
            performance=performance_data,
            **kwargs
        )
    
    def business(self, message: str, **kwargs):
        """Log business logic message"""
        self._log_structured(logging.INFO, message, category=LogCategory.BUSINESS, **kwargs)

class LoggingConfiguration:
    """Centralized logging configuration"""
    
    @staticmethod
    def setup_structured_logging(
        log_level: str = "INFO",
        log_file: Optional[Path] = None,
        enable_console: bool = True,
        enable_json: bool = True
    ):
        """Setup structured logging configuration"""
        
        config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": JSONFormatter,
                },
                "standard": {
                    "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
                }
            },
            "handlers": {},
            "loggers": {
                "": {  # Root logger
                    "level": log_level,
                    "handlers": []
                }
            }
        }
        
        # Console handler
        if enable_console:
            config["handlers"]["console"] = {
                "class": "logging.StreamHandler",
                "level": log_level,
                "formatter": "json" if enable_json else "standard",
                "stream": "ext://sys.stdout"
            }
            config["loggers"][""]["handlers"].append("console")
        
        # File handler
        if log_file:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            config["handlers"]["file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "level": log_level,
                "formatter": "json" if enable_json else "standard",
                "filename": str(log_file),
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5
            }
            config["loggers"][""]["handlers"].append("file")
        
        # Apply configuration
        logging.config.dictConfig(config)
        
        # Add custom TRACE level
        logging.addLevelName(5, "TRACE")
    
    @staticmethod
    def setup_component_loggers(components: List[str], log_level: str = "INFO"):
        """Setup loggers for specific components"""
        for component in components:
            logger = logging.getLogger(component)
            logger.setLevel(log_level)

class PerformanceLogger:
    """Performance-specific logging utilities"""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
    
    def log_operation_time(self, operation: str, duration: float, **kwargs):
        """Log operation execution time"""
        self.logger.performance(
            f"Operation completed: {operation}",
            performance_data={
                "operation": operation,
                "duration_seconds": duration,
                "duration_ms": duration * 1000
            },
            **kwargs
        )
    
    def log_memory_usage(self, component: str, memory_mb: float, **kwargs):
        """Log memory usage"""
        self.logger.performance(
            f"Memory usage: {component}",
            performance_data={
                "component": component,
                "memory_mb": memory_mb
            },
            **kwargs
        )
    
    def log_throughput(self, operation: str, items_per_second: float, **kwargs):
        """Log throughput metrics"""
        self.logger.performance(
            f"Throughput: {operation}",
            performance_data={
                "operation": operation,
                "items_per_second": items_per_second
            },
            **kwargs
        )

class SecurityLogger:
    """Security-specific logging utilities"""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
    
    def log_authentication(self, user_id: str, success: bool, ip_address: Optional[str] = None, **kwargs):
        """Log authentication event"""
        self.logger.security(
            f"Authentication {'successful' if success else 'failed'}: {user_id}",
            security_data={
                "event_type": "authentication",
                "user_id": user_id,
                "success": success,
                "ip_address": ip_address
            },
            **kwargs
        )
    
    def log_authorization(self, user_id: str, resource: str, permission: str, granted: bool, **kwargs):
        """Log authorization event"""
        self.logger.security(
            f"Authorization {'granted' if granted else 'denied'}: {user_id} -> {resource}",
            security_data={
                "event_type": "authorization",
                "user_id": user_id,
                "resource": resource,
                "permission": permission,
                "granted": granted
            },
            **kwargs
        )
    
    def log_security_incident(self, incident_type: str, description: str, severity: str = "medium", **kwargs):
        """Log security incident"""
        self.logger.security(
            f"Security incident: {incident_type}",
            security_data={
                "event_type": "security_incident",
                "incident_type": incident_type,
                "description": description,
                "severity": severity
            },
            **kwargs
        )

# Global instances
correlation_manager = CorrelationManager()

def get_logger(name: str) -> StructuredLogger:
    """Get structured logger for component"""
    return StructuredLogger(name)

def get_performance_logger(name: str) -> PerformanceLogger:
    """Get performance logger for component"""
    return PerformanceLogger(get_logger(name))

def get_security_logger(name: str) -> SecurityLogger:
    """Get security logger for component"""
    return SecurityLogger(get_logger(name))

def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Setup structured logging for the entire system"""
    log_file_path = Path(log_file) if log_file else None
    
    LoggingConfiguration.setup_structured_logging(
        log_level=log_level,
        log_file=log_file_path,
        enable_console=True,
        enable_json=True
    )
    
    # Setup component loggers
    components = [
        "aican.orchestrator",
        "aican.agents",
        "aican.workflows",
        "aican.security",
        "aican.resilience",
        "aican.validation",
        "aican.config",
        "aican.monitoring"
    ]
    
    LoggingConfiguration.setup_component_loggers(components, log_level)

# Decorator for automatic correlation tracking
def with_correlation(correlation_id: Optional[str] = None, **context_kwargs):
    """Decorator to add correlation tracking to functions"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Set correlation context
            context = context_kwargs.copy()
            if correlation_id:
                context['correlation_id'] = correlation_id
            else:
                context['correlation_id'] = str(uuid.uuid4())
            
            with correlation_manager.with_context(**context):
                return func(*args, **kwargs)
        
        return wrapper
    return decorator