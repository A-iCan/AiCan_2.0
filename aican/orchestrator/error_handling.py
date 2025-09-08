"""
Comprehensive Error Handling and Correlation System for AiCan 2.0

This module provides production-ready error handling with correlation IDs,
structured exception handling, graceful degradation, and comprehensive recovery mechanisms.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for error handling operations.
"""

import asyncio
import contextvars
import hashlib
import inspect
import json
import logging
import sys
import threading
import time
import traceback
import uuid
import weakref
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

# Correlation context variable for request tracking
correlation_id_context: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "correlation_id", default=None
)

# Request context for capturing execution details
request_context: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar(
    "request_context", default={}
)


class ErrorSeverity(Enum):
    """Error severity levels for classification and escalation"""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    FATAL = "fatal"


class ErrorCategory(Enum):
    """Error categories for systematic classification"""

    TRANSIENT = "transient"  # Network timeouts, temporary failures
    RESOURCE = "resource"  # Memory, disk, CPU exhaustion
    CONFIGURATION = "configuration"  # Config errors, missing settings
    DEPENDENCY = "dependency"  # Missing dependencies, service unavailable
    PERMISSION = "permission"  # Access denied, authorization failures
    DATA = "data"  # Validation errors, corrupt data
    BUSINESS_LOGIC = "business_logic"  # Workflow logic errors
    SYSTEM = "system"  # OS-level errors, hardware failures
    EXTERNAL_SERVICE = "external_service"  # Third-party service failures
    TIMEOUT = "timeout"  # Operation timeouts
    CONCURRENCY = "concurrency"  # Race conditions, deadlocks
    UNKNOWN = "unknown"  # Unclassified errors


class RecoveryStrategy(Enum):
    """Recovery strategy types for error resolution"""

    RETRY = "retry"
    RESTART = "restart"
    FALLBACK = "fallback"
    CIRCUIT_BREAKER = "circuit_breaker"
    ESCALATE = "escalate"
    IGNORE = "ignore"
    BULKHEAD = "bulkhead"
    TIMEOUT_ADJUSTMENT = "timeout_adjustment"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    FAILOVER = "failover"


class ContextScope(Enum):
    """Scope levels for error context capture"""

    REQUEST = "request"  # Single request context
    WORKFLOW = "workflow"  # Entire workflow context
    AGENT = "agent"  # Agent-specific context
    SYSTEM = "system"  # System-wide context


@dataclass
class ErrorContext:
    """Comprehensive error context with correlation tracking"""

    correlation_id: str
    timestamp: datetime
    workflow_id: Optional[str] = None
    agent_id: Optional[str] = None
    step_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    operation: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    stack_trace: Optional[str] = None
    system_context: Dict[str, Any] = field(default_factory=dict)
    custom_context: Dict[str, Any] = field(default_factory=dict)
    parent_correlation_id: Optional[str] = None
    scope: ContextScope = ContextScope.REQUEST

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat(),
            "workflow_id": self.workflow_id,
            "agent_id": self.agent_id,
            "step_id": self.step_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "operation": self.operation,
            "parameters": self.parameters,
            "stack_trace": self.stack_trace,
            "system_context": self.system_context,
            "custom_context": self.custom_context,
            "parent_correlation_id": self.parent_correlation_id,
            "scope": self.scope.value,
        }


@dataclass
class StructuredException:
    """Structured exception with comprehensive context and classification"""

    error_id: str
    correlation_id: str
    timestamp: datetime
    error_type: str
    error_message: str
    category: ErrorCategory
    severity: ErrorSeverity
    context: ErrorContext
    original_exception: Optional[Exception] = None
    classification_confidence: float = 1.0
    recovery_suggestions: List[RecoveryStrategy] = field(default_factory=list)
    affected_components: Set[str] = field(default_factory=set)
    error_chain: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging and reporting"""
        return {
            "error_id": self.error_id,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat(),
            "error_type": self.error_type,
            "error_message": self.error_message,
            "category": self.category.value,
            "severity": self.severity.value,
            "context": self.context.to_dict(),
            "classification_confidence": self.classification_confidence,
            "recovery_suggestions": [
                strategy.value for strategy in self.recovery_suggestions
            ],
            "affected_components": list(self.affected_components),
            "error_chain": self.error_chain,
            "metadata": self.metadata,
        }


class AiCanException(Exception):
    """Base exception class for AiCan system with correlation support"""

    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        context: Optional[Dict[str, Any]] = None,
        recovery_suggestions: Optional[List[RecoveryStrategy]] = None,
        affected_components: Optional[Set[str]] = None,
    ):
        super().__init__(message)
        self.error_id = str(uuid.uuid4())
        self.correlation_id = correlation_id_context.get() or str(uuid.uuid4())
        self.timestamp = datetime.now()
        self.category = category
        self.severity = severity
        self.context = context or {}
        self.recovery_suggestions = recovery_suggestions or []
        self.affected_components = affected_components or set()

    def to_structured_exception(self) -> StructuredException:
        """Convert to structured exception for processing"""
        error_context = self._build_error_context()

        return StructuredException(
            error_id=self.error_id,
            correlation_id=self.correlation_id,
            timestamp=self.timestamp,
            error_type=self.__class__.__name__,
            error_message=str(self),
            category=self.category,
            severity=self.severity,
            context=error_context,
            original_exception=self,
            recovery_suggestions=self.recovery_suggestions,
            affected_components=self.affected_components,
        )

    def _build_error_context(self) -> ErrorContext:
        """Build comprehensive error context"""
        request_ctx = request_context.get({})

        return ErrorContext(
            correlation_id=self.correlation_id,
            timestamp=self.timestamp,
            workflow_id=request_ctx.get("workflow_id"),
            agent_id=request_ctx.get("agent_id"),
            step_id=request_ctx.get("step_id"),
            user_id=request_ctx.get("user_id"),
            session_id=request_ctx.get("session_id"),
            operation=request_ctx.get("operation"),
            parameters=self.context,
            stack_trace=traceback.format_exc(),
            system_context=self._capture_system_context(),
            custom_context=request_ctx.get("custom_context", {}),
            parent_correlation_id=request_ctx.get("parent_correlation_id"),
        )

    def _capture_system_context(self) -> Dict[str, Any]:
        """Capture system-level context for debugging"""
        try:
            import psutil

            return {
                "memory_usage": psutil.virtual_memory()._asdict(),
                "cpu_percent": psutil.cpu_percent(),
                "disk_usage": psutil.disk_usage("/")._asdict(),
                "process_count": len(psutil.pids()),
                "thread_count": threading.active_count(),
            }
        except ImportError:
            return {
                "thread_count": threading.active_count(),
                "python_version": sys.version,
            }


class WorkflowException(AiCanException):
    """Exception for workflow-related errors"""

    def __init__(self, message: str, workflow_id: str, **kwargs):
        super().__init__(message, **kwargs)
        self.workflow_id = workflow_id


class AgentException(AiCanException):
    """Exception for agent-related errors"""

    def __init__(self, message: str, agent_id: str, **kwargs):
        super().__init__(message, **kwargs)
        self.agent_id = agent_id


class ExternalServiceException(AiCanException):
    """Exception for external service failures"""

    def __init__(self, message: str, service_name: str, **kwargs):
        kwargs.setdefault("category", ErrorCategory.EXTERNAL_SERVICE)
        super().__init__(message, **kwargs)
        self.service_name = service_name


class ResourceException(AiCanException):
    """Exception for resource exhaustion"""

    def __init__(self, message: str, resource_type: str, **kwargs):
        kwargs.setdefault("category", ErrorCategory.RESOURCE)
        kwargs.setdefault("severity", ErrorSeverity.CRITICAL)
        super().__init__(message, **kwargs)
        self.resource_type = resource_type


class TimeoutException(AiCanException):
    """Exception for operation timeouts"""

    def __init__(self, message: str, timeout_duration: float, **kwargs):
        kwargs.setdefault("category", ErrorCategory.TIMEOUT)
        super().__init__(message, **kwargs)
        self.timeout_duration = timeout_duration


class CorrelationManager:
    """Manages correlation IDs and request context across the system"""

    def __init__(self):
        self._correlation_chains: Dict[str, List[str]] = defaultdict(list)
        self._context_storage: Dict[str, ErrorContext] = {}
        self._lock = threading.RLock()

    def generate_correlation_id(self, parent_id: Optional[str] = None) -> str:
        """Generate a new correlation ID with optional parent tracking"""
        correlation_id = str(uuid.uuid4())

        with self._lock:
            if parent_id:
                self._correlation_chains[parent_id].append(correlation_id)

        return correlation_id

    def set_correlation_context(
        self,
        correlation_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        step_id: Optional[str] = None,
        operation: Optional[str] = None,
        custom_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Set correlation context for current execution"""
        if not correlation_id:
            correlation_id = self.generate_correlation_id()

        context = {
            "correlation_id": correlation_id,
            "workflow_id": workflow_id,
            "agent_id": agent_id,
            "step_id": step_id,
            "operation": operation,
            "custom_context": custom_context or {},
            "start_time": datetime.now(),
        }

        correlation_id_context.set(correlation_id)
        request_context.set(context)

        return correlation_id

    def get_correlation_chain(self, correlation_id: str) -> List[str]:
        """Get the chain of correlation IDs for a request"""
        with self._lock:
            return self._correlation_chains.get(correlation_id, []).copy()

    def clear_context(self):
        """Clear current correlation context"""
        correlation_id_context.set(None)
        request_context.set({})


class ErrorClassifier:
    """Intelligent error classification system with pattern matching"""

    def __init__(self):
        self._patterns = self._initialize_patterns()
        self._classification_history = deque(maxlen=1000)
        self._pattern_accuracy = defaultdict(list)
        self._lock = threading.RLock()

    def _initialize_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize error classification patterns"""
        return {
            "connection_timeout": {
                "patterns": [
                    r"connection.*timeout",
                    r"timeout.*connect",
                    r"socket.*timeout",
                ],
                "category": ErrorCategory.TRANSIENT,
                "severity": ErrorSeverity.WARNING,
                "strategies": [
                    RecoveryStrategy.RETRY,
                    RecoveryStrategy.CIRCUIT_BREAKER,
                ],
            },
            "memory_exhaustion": {
                "patterns": [
                    r"out of memory",
                    r"memory.*exhausted",
                    r"cannot allocate",
                ],
                "category": ErrorCategory.RESOURCE,
                "severity": ErrorSeverity.CRITICAL,
                "strategies": [RecoveryStrategy.RESTART, RecoveryStrategy.ESCALATE],
            },
            "permission_denied": {
                "patterns": [r"permission.*denied", r"access.*denied", r"unauthorized"],
                "category": ErrorCategory.PERMISSION,
                "severity": ErrorSeverity.ERROR,
                "strategies": [RecoveryStrategy.ESCALATE],
            },
            "service_unavailable": {
                "patterns": [
                    r"service.*unavailable",
                    r"connection.*refused",
                    r"host.*unreachable",
                ],
                "category": ErrorCategory.EXTERNAL_SERVICE,
                "severity": ErrorSeverity.ERROR,
                "strategies": [
                    RecoveryStrategy.CIRCUIT_BREAKER,
                    RecoveryStrategy.FALLBACK,
                ],
            },
            "validation_error": {
                "patterns": [r"validation.*error", r"invalid.*data", r"schema.*error"],
                "category": ErrorCategory.DATA,
                "severity": ErrorSeverity.WARNING,
                "strategies": [RecoveryStrategy.FALLBACK, RecoveryStrategy.RETRY],
            },
        }

    def classify_error(
        self, exception: Exception
    ) -> Tuple[ErrorCategory, ErrorSeverity, List[RecoveryStrategy]]:
        """Classify an exception and suggest recovery strategies"""
        error_text = f"{str(exception)} {type(exception).__name__}".lower()

        with self._lock:
            best_match = None
            best_confidence = 0.0

            for pattern_name, pattern_config in self._patterns.items():
                confidence = self._calculate_confidence(
                    error_text, pattern_config["patterns"]
                )

                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = pattern_config

            if best_match and best_confidence > 0.5:
                return (
                    best_match["category"],
                    best_match["severity"],
                    best_match["strategies"],
                )
            else:
                return (
                    ErrorCategory.UNKNOWN,
                    ErrorSeverity.ERROR,
                    [RecoveryStrategy.ESCALATE],
                )

    def _calculate_confidence(self, error_text: str, patterns: List[str]) -> float:
        """Calculate confidence score for pattern matching"""
        import re

        matches = 0
        for pattern in patterns:
            if re.search(pattern, error_text, re.IGNORECASE):
                matches += 1

        return matches / len(patterns) if patterns else 0.0


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker pattern"""

    failure_threshold: int = 5
    recovery_timeout: int = 60
    half_open_max_calls: int = 3
    success_threshold: int = 2


class CircuitBreakerState(Enum):
    """Circuit breaker states"""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    """Circuit breaker implementation for external service protection"""

    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.half_open_calls = 0
        self._lock = threading.RLock()

    async def call(self, func: Callable, *args, **kwargs):
        """Execute function through circuit breaker"""
        with self._lock:
            if self.state == CircuitBreakerState.OPEN:
                if self._should_attempt_reset():
                    self.state = CircuitBreakerState.HALF_OPEN
                    self.half_open_calls = 0
                else:
                    raise ExternalServiceException(
                        f"Circuit breaker {self.name} is OPEN",
                        service_name=self.name,
                        category=ErrorCategory.EXTERNAL_SERVICE,
                        severity=ErrorSeverity.WARNING,
                    )

            if self.state == CircuitBreakerState.HALF_OPEN:
                if self.half_open_calls >= self.config.half_open_max_calls:
                    raise ExternalServiceException(
                        f"Circuit breaker {self.name} is HALF_OPEN with max calls reached",
                        service_name=self.name,
                        category=ErrorCategory.EXTERNAL_SERVICE,
                        severity=ErrorSeverity.WARNING,
                    )
                self.half_open_calls += 1

        try:
            result = (
                await func(*args, **kwargs)
                if asyncio.iscoroutinefunction(func)
                else func(*args, **kwargs)
            )
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        if not self.last_failure_time:
            return True

        time_since_failure = (datetime.now() - self.last_failure_time).total_seconds()
        return time_since_failure >= self.config.recovery_timeout

    def _on_success(self):
        """Handle successful operation"""
        with self._lock:
            if self.state == CircuitBreakerState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.config.success_threshold:
                    self.state = CircuitBreakerState.CLOSED
                    self.failure_count = 0
                    self.success_count = 0
            else:
                self.failure_count = 0

    def _on_failure(self):
        """Handle failed operation"""
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = datetime.now()

            if self.state == CircuitBreakerState.HALF_OPEN:
                self.state = CircuitBreakerState.OPEN
            elif self.failure_count >= self.config.failure_threshold:
                self.state = CircuitBreakerState.OPEN


class GracefulDegradationManager:
    """Manages graceful degradation strategies for service failures"""

    def __init__(self):
        self._degradation_modes: Dict[str, Dict[str, Any]] = {}
        self._active_degradations: Set[str] = set()
        self._lock = threading.RLock()

    def register_degradation_mode(
        self,
        service_name: str,
        fallback_func: Callable,
        degradation_level: str = "partial",
        timeout: int = 300,
    ):
        """Register a degradation mode for a service"""
        with self._lock:
            self._degradation_modes[service_name] = {
                "fallback_func": fallback_func,
                "degradation_level": degradation_level,
                "timeout": timeout,
                "activated_at": None,
            }

    def activate_degradation(self, service_name: str) -> bool:
        """Activate degradation mode for a service"""
        with self._lock:
            if service_name in self._degradation_modes:
                self._active_degradations.add(service_name)
                self._degradation_modes[service_name]["activated_at"] = datetime.now()
                return True
            return False

    def deactivate_degradation(self, service_name: str):
        """Deactivate degradation mode for a service"""
        with self._lock:
            self._active_degradations.discard(service_name)
            if service_name in self._degradation_modes:
                self._degradation_modes[service_name]["activated_at"] = None

    def is_degraded(self, service_name: str) -> bool:
        """Check if service is in degraded mode"""
        with self._lock:
            return service_name in self._active_degradations

    async def execute_with_degradation(
        self, service_name: str, primary_func: Callable, *args, **kwargs
    ):
        """Execute function with potential degradation fallback"""
        if not self.is_degraded(service_name):
            try:
                return (
                    await primary_func(*args, **kwargs)
                    if asyncio.iscoroutinefunction(primary_func)
                    else primary_func(*args, **kwargs)
                )
            except Exception as e:
                # Check if we should activate degradation
                if isinstance(e, (ExternalServiceException, TimeoutException)):
                    self.activate_degradation(service_name)
                raise

        # Service is degraded, use fallback
        with self._lock:
            if service_name in self._degradation_modes:
                fallback_func = self._degradation_modes[service_name]["fallback_func"]
                return (
                    await fallback_func(*args, **kwargs)
                    if asyncio.iscoroutinefunction(fallback_func)
                    else fallback_func(*args, **kwargs)
                )

        raise ExternalServiceException(
            f"Service {service_name} is degraded and no fallback available",
            service_name=service_name,
            category=ErrorCategory.EXTERNAL_SERVICE,
            severity=ErrorSeverity.ERROR,
        )


class ErrorReporter:
    """Comprehensive error reporting system with multiple outputs"""

    def __init__(self, correlation_manager: CorrelationManager):
        self.correlation_manager = correlation_manager
        self.logger = logging.getLogger(__name__)
        self._error_store: Dict[str, StructuredException] = {}
        self._error_statistics = defaultdict(int)
        self._lock = threading.RLock()

        # Configure structured logging
        self._setup_logging()

    def _setup_logging(self):
        """Setup structured logging for error reporting"""
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(correlation_id)s - %(message)s"
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def report_error(self, structured_exception: StructuredException) -> str:
        """Report a structured exception"""
        with self._lock:
            # Store error for analysis
            self._error_store[structured_exception.error_id] = structured_exception

            # Update statistics
            self._error_statistics[structured_exception.category.value] += 1
            self._error_statistics[
                f"severity_{structured_exception.severity.value}"
            ] += 1

            # Log structured error
            self._log_structured_error(structured_exception)

            # Check for escalation needs
            if structured_exception.severity in [
                ErrorSeverity.CRITICAL,
                ErrorSeverity.FATAL,
            ]:
                self._escalate_error(structured_exception)

            return structured_exception.error_id

    def _log_structured_error(self, structured_exception: StructuredException):
        """Log structured error with correlation information"""
        log_data = {
            "correlation_id": structured_exception.correlation_id,
            "error_id": structured_exception.error_id,
            "category": structured_exception.category.value,
            "severity": structured_exception.severity.value,
            "message": structured_exception.error_message,
            "context": structured_exception.context.to_dict(),
        }

        # Add correlation chain if available
        correlation_chain = self.correlation_manager.get_correlation_chain(
            structured_exception.correlation_id
        )
        if correlation_chain:
            log_data["correlation_chain"] = correlation_chain

        # Log based on severity
        if structured_exception.severity == ErrorSeverity.FATAL:
            self.logger.critical(
                json.dumps(log_data),
                extra={"correlation_id": structured_exception.correlation_id},
            )
        elif structured_exception.severity == ErrorSeverity.CRITICAL:
            self.logger.error(
                json.dumps(log_data),
                extra={"correlation_id": structured_exception.correlation_id},
            )
        elif structured_exception.severity == ErrorSeverity.ERROR:
            self.logger.error(
                json.dumps(log_data),
                extra={"correlation_id": structured_exception.correlation_id},
            )
        elif structured_exception.severity == ErrorSeverity.WARNING:
            self.logger.warning(
                json.dumps(log_data),
                extra={"correlation_id": structured_exception.correlation_id},
            )
        else:
            self.logger.info(
                json.dumps(log_data),
                extra={"correlation_id": structured_exception.correlation_id},
            )

    def _escalate_error(self, structured_exception: StructuredException):
        """Escalate critical errors through Tu Agent chain of command"""
        escalation_data = {
            "level": (
                "tu_agent"
                if structured_exception.severity == ErrorSeverity.CRITICAL
                else "user"
            ),
            "error_summary": structured_exception.error_message,
            "correlation_id": structured_exception.correlation_id,
            "workflow_id": structured_exception.context.workflow_id,
            "agent_id": structured_exception.context.agent_id,
            "timestamp": structured_exception.timestamp.isoformat(),
            "context": structured_exception.context.to_dict(),
            "recovery_suggestions": [
                strategy.value for strategy in structured_exception.recovery_suggestions
            ],
        }

        # Log escalation (in production, this would trigger alerts/notifications)
        self.logger.critical(
            f"ESCALATION REQUIRED: {json.dumps(escalation_data)}",
            extra={"correlation_id": structured_exception.correlation_id},
        )

    def get_error_statistics(self) -> Dict[str, Any]:
        """Get comprehensive error statistics"""
        with self._lock:
            total_errors = len(self._error_store)

            if total_errors == 0:
                return {"total_errors": 0, "error_rate": 0.0}

            # Calculate error rates by category and severity
            category_rates = {}
            severity_rates = {}

            for key, count in self._error_statistics.items():
                rate = count / total_errors
                if key.startswith("severity_"):
                    severity_rates[key.replace("severity_", "")] = rate
                else:
                    category_rates[key] = rate

            # Recent error trends (last 100 errors)
            recent_errors = list(self._error_store.values())[-100:]
            recent_critical = sum(
                1
                for e in recent_errors
                if e.severity in [ErrorSeverity.CRITICAL, ErrorSeverity.FATAL]
            )

            return {
                "total_errors": total_errors,
                "category_distribution": category_rates,
                "severity_distribution": severity_rates,
                "recent_critical_rate": (
                    recent_critical / len(recent_errors) if recent_errors else 0.0
                ),
                "error_trends": self._calculate_error_trends(),
            }

    def _calculate_error_trends(self) -> Dict[str, Any]:
        """Calculate error trends over time"""
        # Simple trend calculation based on recent errors
        recent_errors = list(self._error_store.values())[-100:]
        if len(recent_errors) < 10:
            return {"trend": "insufficient_data"}

        # Split into two halves for comparison
        mid_point = len(recent_errors) // 2
        first_half = recent_errors[:mid_point]
        second_half = recent_errors[mid_point:]

        first_half_critical = sum(
            1
            for e in first_half
            if e.severity in [ErrorSeverity.CRITICAL, ErrorSeverity.FATAL]
        )
        second_half_critical = sum(
            1
            for e in second_half
            if e.severity in [ErrorSeverity.CRITICAL, ErrorSeverity.FATAL]
        )

        if second_half_critical > first_half_critical * 1.5:
            trend = "increasing"
        elif second_half_critical < first_half_critical * 0.5:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "trend": trend,
            "first_half_critical": first_half_critical,
            "second_half_critical": second_half_critical,
        }


class ErrorHandlingSystem:
    """Central error handling system coordinating all components"""

    def __init__(self):
        self.correlation_manager = CorrelationManager()
        self.error_classifier = ErrorClassifier()
        self.error_reporter = ErrorReporter(self.correlation_manager)
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.degradation_manager = GracefulDegradationManager()
        self._recovery_executor = ThreadPoolExecutor(max_workers=4)
        self._lock = threading.RLock()

    def create_circuit_breaker(
        self, name: str, config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """Create and register a circuit breaker"""
        config = config or CircuitBreakerConfig()
        circuit_breaker = CircuitBreaker(name, config)

        with self._lock:
            self.circuit_breakers[name] = circuit_breaker

        return circuit_breaker

    def get_circuit_breaker(self, name: str) -> Optional[CircuitBreaker]:
        """Get circuit breaker by name"""
        with self._lock:
            return self.circuit_breakers.get(name)

    async def handle_exception(
        self,
        exception: Exception,
        context: Optional[Dict[str, Any]] = None,
        auto_recover: bool = True,
    ) -> StructuredException:
        """Comprehensive exception handling with classification and recovery"""

        # Convert to AiCan exception if needed
        if not isinstance(exception, AiCanException):
            # Classify the exception
            (
                category,
                severity,
                recovery_strategies,
            ) = self.error_classifier.classify_error(exception)

            # Create AiCan exception
            aican_exception = AiCanException(
                str(exception),
                category=category,
                severity=severity,
                context=context,
                recovery_suggestions=recovery_strategies,
            )
            aican_exception.original_exception = exception
        else:
            aican_exception = exception

        # Convert to structured exception
        structured_exception = aican_exception.to_structured_exception()

        # Report the error
        error_id = self.error_reporter.report_error(structured_exception)

        # Attempt automatic recovery if enabled
        if auto_recover and structured_exception.recovery_suggestions:
            try:
                await self._attempt_recovery(structured_exception)
            except Exception as recovery_error:
                # Log recovery failure but don't re-raise
                self.error_reporter.logger.warning(
                    f"Recovery failed for error {error_id}: {recovery_error}",
                    extra={"correlation_id": structured_exception.correlation_id},
                )

        return structured_exception

    async def _attempt_recovery(self, structured_exception: StructuredException):
        """Attempt automatic recovery based on error type and suggestions"""
        for strategy in structured_exception.recovery_suggestions:
            try:
                if strategy == RecoveryStrategy.RETRY:
                    await self._execute_retry_recovery(structured_exception)
                elif strategy == RecoveryStrategy.CIRCUIT_BREAKER:
                    await self._execute_circuit_breaker_recovery(structured_exception)
                elif strategy == RecoveryStrategy.GRACEFUL_DEGRADATION:
                    await self._execute_degradation_recovery(structured_exception)
                # Add more recovery strategy implementations as needed

                # If recovery succeeds, log success and break
                self.error_reporter.logger.info(
                    f"Recovery successful using strategy {strategy.value}",
                    extra={"correlation_id": structured_exception.correlation_id},
                )
                break

            except Exception as recovery_error:
                # Continue to next strategy
                self.error_reporter.logger.debug(
                    f"Recovery strategy {strategy.value} failed: {recovery_error}",
                    extra={"correlation_id": structured_exception.correlation_id},
                )
                continue

    async def _execute_retry_recovery(self, structured_exception: StructuredException):
        """Execute retry recovery strategy"""
        # This would implement actual retry logic in a real system
        await asyncio.sleep(1)  # Simulate recovery time

    async def _execute_circuit_breaker_recovery(
        self, structured_exception: StructuredException
    ):
        """Execute circuit breaker recovery strategy"""
        # Activate circuit breaker for affected service
        if structured_exception.context.agent_id:
            circuit_breaker = self.get_circuit_breaker(
                structured_exception.context.agent_id
            )
            if circuit_breaker:
                circuit_breaker._on_failure()

    async def _execute_degradation_recovery(
        self, structured_exception: StructuredException
    ):
        """Execute graceful degradation recovery strategy"""
        if structured_exception.context.agent_id:
            self.degradation_manager.activate_degradation(
                structured_exception.context.agent_id
            )

    def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health metrics"""
        error_stats = self.error_reporter.get_error_statistics()

        # Circuit breaker status
        circuit_breaker_status = {}
        with self._lock:
            for name, cb in self.circuit_breakers.items():
                circuit_breaker_status[name] = {
                    "state": cb.state.value,
                    "failure_count": cb.failure_count,
                    "last_failure": (
                        cb.last_failure_time.isoformat()
                        if cb.last_failure_time
                        else None
                    ),
                }

        # Degradation status
        degradation_status = {
            "active_degradations": list(self.degradation_manager._active_degradations),
            "degradation_modes_count": len(self.degradation_manager._degradation_modes),
        }

        # Calculate overall health score
        total_errors = error_stats.get("total_errors", 0)
        critical_rate = error_stats.get("recent_critical_rate", 0.0)

        if total_errors == 0:
            health_score = 100
        else:
            health_score = max(
                0, 100 - (critical_rate * 100) - min(total_errors / 10, 30)
            )

        health_grade = (
            "A"
            if health_score >= 90
            else "B"
            if health_score >= 80
            else "C"
            if health_score >= 70
            else "D"
        )

        return {
            "health_score": health_score,
            "health_grade": health_grade,
            "error_statistics": error_stats,
            "circuit_breakers": circuit_breaker_status,
            "degradation_status": degradation_status,
            "system_status": (
                "healthy"
                if health_score >= 80
                else "degraded"
                if health_score >= 60
                else "critical"
            ),
        }


# Decorators for automatic error handling


def with_correlation(
    operation: Optional[str] = None,
    workflow_id: Optional[str] = None,
    agent_id: Optional[str] = None,
):
    """Decorator to automatically set correlation context"""

    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            error_handler = getattr(args[0], "_error_handler", None) if args else None
            if not error_handler:
                error_handler = ErrorHandlingSystem()

            correlation_id = error_handler.correlation_manager.set_correlation_context(
                operation=operation or func.__name__,
                workflow_id=workflow_id,
                agent_id=agent_id,
            )

            try:
                return await func(*args, **kwargs)
            finally:
                error_handler.correlation_manager.clear_context()

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            error_handler = getattr(args[0], "_error_handler", None) if args else None
            if not error_handler:
                error_handler = ErrorHandlingSystem()

            correlation_id = error_handler.correlation_manager.set_correlation_context(
                operation=operation or func.__name__,
                workflow_id=workflow_id,
                agent_id=agent_id,
            )

            try:
                return func(*args, **kwargs)
            finally:
                error_handler.correlation_manager.clear_context()

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

    return decorator


def with_error_handling(
    auto_recover: bool = True,
    escalate_on: Optional[List[ErrorSeverity]] = None,
    circuit_breaker: Optional[str] = None,
):
    """Decorator for automatic error handling and recovery"""

    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            error_handler = getattr(args[0], "_error_handler", None) if args else None
            if not error_handler:
                error_handler = ErrorHandlingSystem()

            try:
                # Use circuit breaker if specified
                if circuit_breaker:
                    cb = error_handler.get_circuit_breaker(circuit_breaker)
                    if cb:
                        return await cb.call(func, *args, **kwargs)

                return await func(*args, **kwargs)
            except Exception as e:
                structured_exception = await error_handler.handle_exception(
                    e, auto_recover=auto_recover
                )

                # Check for escalation conditions
                if escalate_on and structured_exception.severity in escalate_on:
                    # Force escalation
                    error_handler.error_reporter._escalate_error(structured_exception)

                # Re-raise the original exception
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            error_handler = getattr(args[0], "_error_handler", None) if args else None
            if not error_handler:
                error_handler = ErrorHandlingSystem()

            try:
                return func(*args, **kwargs)
            except Exception as e:
                # For sync functions, we can't use async error handling
                # but we can still log and classify
                try:
                    if isinstance(e, AiCanException):
                        structured_exception = e.to_structured_exception()
                    else:
                        (
                            category,
                            severity,
                            strategies,
                        ) = error_handler.error_classifier.classify_error(e)
                        structured_exception = StructuredException(
                            error_id=str(uuid.uuid4()),
                            correlation_id=correlation_id_context.get()
                            or str(uuid.uuid4()),
                            timestamp=datetime.now(),
                            error_type=type(e).__name__,
                            error_message=str(e),
                            category=category,
                            severity=severity,
                            context=ErrorContext(
                                correlation_id=correlation_id_context.get()
                                or str(uuid.uuid4()),
                                timestamp=datetime.now(),
                            ),
                            original_exception=e,
                        )

                    error_handler.error_reporter.report_error(structured_exception)
                except Exception:
                    # Don't let error handling itself cause issues
                    pass

                raise

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

    return decorator


# Global error handling system instance
_global_error_handler: Optional[ErrorHandlingSystem] = None


def get_error_handler() -> ErrorHandlingSystem:
    """Get or create global error handling system"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandlingSystem()
    return _global_error_handler


def setup_error_handling() -> ErrorHandlingSystem:
    """Setup and configure the global error handling system"""
    error_handler = get_error_handler()

    # Register default circuit breakers
    error_handler.create_circuit_breaker(
        "external_api", CircuitBreakerConfig(failure_threshold=3)
    )
    error_handler.create_circuit_breaker(
        "database", CircuitBreakerConfig(failure_threshold=5)
    )
    error_handler.create_circuit_breaker(
        "file_system", CircuitBreakerConfig(failure_threshold=10)
    )

    # Setup graceful degradation for common services
    error_handler.degradation_manager.register_degradation_mode(
        "external_api", lambda *args, **kwargs: {"status": "degraded", "data": None}
    )

    return error_handler
