#!/usr/bin/env python3
"""
Enhanced Error Handling and Recovery System for AiCan Coding Agents
Provides intelligent error recovery, circuit breakers, and resilience patterns.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable, List, Type
from dataclasses import dataclass, field
from enum import Enum
import traceback
import functools

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryStrategy(Enum):
    """Error recovery strategies"""
    RETRY = "retry"
    FALLBACK = "fallback"
    CIRCUIT_BREAK = "circuit_break"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    ESCALATE = "escalate"


@dataclass
class ErrorContext:
    """Context information for error handling"""
    operation: str
    file_path: Optional[str] = None
    agent_name: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    attempt_count: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecoveryAction:
    """Represents a recovery action"""
    strategy: RecoveryStrategy
    max_retries: int = 3
    retry_delay: float = 1.0
    fallback_result: Any = None
    escalation_threshold: int = 5


class CircuitBreaker:
    """Circuit breaker pattern implementation"""
    
    def __init__(self, 
                 failure_threshold: int = 5,
                 recovery_timeout: float = 60.0,
                 expected_exceptions: tuple = (Exception,)):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exceptions = expected_exceptions
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exceptions as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset"""
        return (time.time() - self.last_failure_time) > self.recovery_timeout
    
    def _on_success(self):
        """Handle successful execution"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """Handle failed execution"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"


class EnhancedErrorHandler:
    """
    Advanced error handling system with:
    - Intelligent retry mechanisms with exponential backoff
    - Circuit breaker patterns for failing operations
    - Graceful degradation strategies
    - Error analytics and pattern detection
    - Automatic recovery suggestions
    """
    
    def __init__(self):
        """Initialize the enhanced error handler"""
        
        # Error tracking
        self.error_history: List[Dict[str, Any]] = []
        self.error_patterns: Dict[str, int] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
        # Recovery configurations
        self.recovery_configs: Dict[str, RecoveryAction] = {
            "file_read_error": RecoveryAction(
                strategy=RecoveryStrategy.RETRY,
                max_retries=3,
                retry_delay=1.0
            ),
            "analysis_error": RecoveryAction(
                strategy=RecoveryStrategy.FALLBACK,
                max_retries=2,
                retry_delay=0.5,
                fallback_result={"error": "analysis_failed", "partial_result": True}
            ),
            "network_error": RecoveryAction(
                strategy=RecoveryStrategy.CIRCUIT_BREAK,
                max_retries=5,
                retry_delay=2.0
            ),
            "memory_error": RecoveryAction(
                strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
                max_retries=1,
                fallback_result={"error": "memory_limit", "reduced_analysis": True}
            ),
            "critical_system_error": RecoveryAction(
                strategy=RecoveryStrategy.ESCALATE,
                max_retries=0
            )
        }
        
        # Statistics
        self.stats = {
            "total_errors": 0,
            "recovered_errors": 0,
            "escalated_errors": 0,
            "circuit_breaker_trips": 0,
            "graceful_degradations": 0
        }
        
        logger.info("Enhanced error handler initialized")
    
    def handle_error(self, 
                    error: Exception,
                    context: ErrorContext,
                    recovery_action: Optional[RecoveryAction] = None) -> Any:
        """
        Handle error with intelligent recovery
        
        Args:
            error: The exception that occurred
            context: Context information about the error
            recovery_action: Optional specific recovery action
            
        Returns:
            Recovery result or re-raises the exception
        """
        self.stats["total_errors"] += 1
        
        # Record error
        error_record = {
            "timestamp": context.timestamp.isoformat(),
            "operation": context.operation,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "file_path": context.file_path,
            "agent_name": context.agent_name,
            "attempt_count": context.attempt_count,
            "severity": self._determine_severity(error, context)
        }
        
        self.error_history.append(error_record)
        self._update_error_patterns(error_record)
        
        # Determine recovery strategy
        if not recovery_action:
            recovery_action = self._get_recovery_action(error, context)
        
        logger.warning(f"Error in {context.operation}: {error} (Strategy: {recovery_action.strategy.value})")
        
        # Execute recovery strategy
        try:
            result = self._execute_recovery(error, context, recovery_action)
            self.stats["recovered_errors"] += 1
            return result
        except Exception as recovery_error:
            logger.error(f"Recovery failed for {context.operation}: {recovery_error}")
            self.stats["escalated_errors"] += 1
            raise recovery_error
    
    def _determine_severity(self, error: Exception, context: ErrorContext) -> ErrorSeverity:
        """Determine error severity based on error type and context"""
        
        critical_errors = (MemoryError, SystemError, KeyboardInterrupt)
        high_errors = (FileNotFoundError, PermissionError, OSError)
        medium_errors = (ValueError, TypeError, AttributeError)
        
        if isinstance(error, critical_errors):
            return ErrorSeverity.CRITICAL
        elif isinstance(error, high_errors):
            return ErrorSeverity.HIGH
        elif isinstance(error, medium_errors):
            return ErrorSeverity.MEDIUM
        else:
            return ErrorSeverity.LOW
    
    def _get_recovery_action(self, error: Exception, context: ErrorContext) -> RecoveryAction:
        """Determine appropriate recovery action for error"""
        
        error_type = type(error).__name__
        operation = context.operation
        
        # Check for specific configurations
        for pattern, action in self.recovery_configs.items():
            if pattern in operation.lower() or pattern in error_type.lower():
                return action
        
        # Default recovery based on error type
        if isinstance(error, (FileNotFoundError, PermissionError)):
            return RecoveryAction(RecoveryStrategy.RETRY, max_retries=2)
        elif isinstance(error, (MemoryError,)):
            return RecoveryAction(RecoveryStrategy.GRACEFUL_DEGRADATION,
                                fallback_result={"error": "memory_limit"})
        elif isinstance(error, (ConnectionError, TimeoutError)):
            return RecoveryAction(RecoveryStrategy.CIRCUIT_BREAK, max_retries=3)
        else:
            return RecoveryAction(RecoveryStrategy.FALLBACK,
                                fallback_result={"error": "unknown", "details": str(error)})
    
    def _execute_recovery(self, error: Exception, context: ErrorContext, action: RecoveryAction) -> Any:
        """Execute the recovery strategy"""
        
        if action.strategy == RecoveryStrategy.RETRY:
            return self._retry_with_backoff(error, context, action)
        elif action.strategy == RecoveryStrategy.FALLBACK:
            return self._execute_fallback(action)
        elif action.strategy == RecoveryStrategy.CIRCUIT_BREAK:
            return self._handle_circuit_break(error, context, action)
        elif action.strategy == RecoveryStrategy.GRACEFUL_DEGRADATION:
            return self._graceful_degradation(action)
        elif action.strategy == RecoveryStrategy.ESCALATE:
            self._escalate_error(error, context)
            raise error
        else:
            raise error
    
    def _retry_with_backoff(self, error: Exception, context: ErrorContext, action: RecoveryAction) -> Any:
        """Retry operation with exponential backoff"""
        
        if context.attempt_count >= action.max_retries:
            logger.error(f"Max retries ({action.max_retries}) exceeded for {context.operation}")
            raise error
        
        # Calculate backoff delay
        delay = action.retry_delay * (2 ** (context.attempt_count - 1))
        logger.info(f"Retrying {context.operation} in {delay:.1f}s (attempt {context.attempt_count + 1})")
        
        time.sleep(delay)
        
        # This is a placeholder - in real implementation, this would re-execute the original operation
        # For now, return a recovery indicator
        return {"retry_attempted": True, "attempt": context.attempt_count + 1}
    
    def _execute_fallback(self, action: RecoveryAction) -> Any:
        """Execute fallback strategy"""
        logger.info("Executing fallback strategy")
        return action.fallback_result or {"fallback_executed": True}
    
    def _handle_circuit_break(self, error: Exception, context: ErrorContext, action: RecoveryAction) -> Any:
        """Handle circuit breaker pattern"""
        
        circuit_key = f"{context.operation}:{context.agent_name}"
        
        if circuit_key not in self.circuit_breakers:
            self.circuit_breakers[circuit_key] = CircuitBreaker(
                failure_threshold=action.max_retries,
                recovery_timeout=60.0
            )
        
        circuit = self.circuit_breakers[circuit_key]
        
        if circuit.state == "open":
            self.stats["circuit_breaker_trips"] += 1
            logger.warning(f"Circuit breaker OPEN for {context.operation}")
            return {"circuit_breaker": "open", "fallback": True}
        
        # Circuit is closed or half-open, let the error propagate
        raise error
    
    def _graceful_degradation(self, action: RecoveryAction) -> Any:
        """Implement graceful degradation"""
        self.stats["graceful_degradations"] += 1
        logger.info("Executing graceful degradation")
        return action.fallback_result or {"graceful_degradation": True, "limited_functionality": True}
    
    def _escalate_error(self, error: Exception, context: ErrorContext):
        """Escalate error to higher level systems"""
        logger.critical(f"Escalating critical error in {context.operation}: {error}")
        
        # In a real system, this would send alerts, notifications, etc.
        escalation_record = {
            "timestamp": datetime.now().isoformat(),
            "operation": context.operation,
            "error": str(error),
            "traceback": traceback.format_exc(),
            "context": context.__dict__
        }
        
        # Store escalation record (in real system, send to monitoring/alerting)
        logger.error(f"ESCALATION: {escalation_record}")
    
    def _update_error_patterns(self, error_record: Dict[str, Any]):
        """Update error pattern tracking"""
        pattern_key = f"{error_record['error_type']}:{error_record['operation']}"
        self.error_patterns[pattern_key] = self.error_patterns.get(pattern_key, 0) + 1
    
    def get_error_analytics(self) -> Dict[str, Any]:
        """Get error analytics and insights"""
        
        recent_errors = [
            error for error in self.error_history
            if datetime.fromisoformat(error["timestamp"]) > datetime.now() - timedelta(hours=24)
        ]
        
        # Top error patterns
        top_patterns = sorted(self.error_patterns.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Circuit breaker status
        circuit_status = {
            key: {"state": circuit.state, "failures": circuit.failure_count}
            for key, circuit in self.circuit_breakers.items()
        }
        
        return {
            "total_errors": len(self.error_history),
            "recent_errors_24h": len(recent_errors),
            "recovery_rate": (self.stats["recovered_errors"] / max(1, self.stats["total_errors"])) * 100,
            "top_error_patterns": top_patterns[:5],
            "circuit_breakers": circuit_status,
            "stats": self.stats.copy()
        }
    
    def register_recovery_config(self, pattern: str, action: RecoveryAction):
        """Register custom recovery configuration"""
        self.recovery_configs[pattern] = action
        logger.info(f"Registered recovery config for pattern: {pattern}")
    
    def reset_circuit_breaker(self, operation: str, agent_name: str = None):
        """Manually reset a circuit breaker"""
        circuit_key = f"{operation}:{agent_name}"
        if circuit_key in self.circuit_breakers:
            self.circuit_breakers[circuit_key].state = "closed"
            self.circuit_breakers[circuit_key].failure_count = 0
            logger.info(f"Reset circuit breaker for {circuit_key}")


def with_error_handling(recovery_action: Optional[RecoveryAction] = None,
                       operation_name: str = None):
    """
    Decorator for automatic error handling
    
    Args:
        recovery_action: Optional specific recovery action
        operation_name: Name of the operation for context
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            handler = get_error_handler()
            context = ErrorContext(
                operation=operation_name or func.__name__,
                agent_name=getattr(args[0], '__class__.__name__', None) if args else None
            )
            
            try:
                return func(*args, **kwargs)
            except Exception as e:
                return handler.handle_error(e, context, recovery_action)
        
        return wrapper
    return decorator


def with_async_error_handling(recovery_action: Optional[RecoveryAction] = None,
                             operation_name: str = None):
    """
    Async decorator for automatic error handling
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            handler = get_error_handler()
            context = ErrorContext(
                operation=operation_name or func.__name__,
                agent_name=getattr(args[0], '__class__.__name__', None) if args else None
            )
            
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                return handler.handle_error(e, context, recovery_action)
        
        return wrapper
    return decorator


# Global error handler instance
_global_error_handler = None


def get_error_handler() -> EnhancedErrorHandler:
    """Get the global error handler instance"""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = EnhancedErrorHandler()
    return _global_error_handler