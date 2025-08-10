"""
Standardized Error Taxonomy and User-Facing Failure Modes

Implements comprehensive error classification system with remediation hints
and structured fields for searchable logs as specified in P1 requirements.
"""

import logging
import traceback
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Type, Union


class ErrorCategory(Enum):
    """High-level error categories"""
    PROVIDER = "provider"
    TOOL = "tool"
    PLAN = "plan"
    SAFETY = "safety"
    MEMORY = "memory"
    BUDGET = "budget"
    COORDINATION = "coordination"
    VALIDATION = "validation"
    INFRASTRUCTURE = "infrastructure"


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class RemediationHint:
    """Structured remediation guidance"""
    action: str
    description: str
    automated: bool = False
    estimated_time: str = "unknown"
    confidence: float = 0.5
    prerequisites: List[str] = field(default_factory=list)


@dataclass
class ErrorContext:
    """Structured error context for searchable logs"""
    error_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_id: Optional[str] = None
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    correlation_id: Optional[str] = None
    environment: str = "unknown"
    version: str = "unknown"
    request_data: Dict[str, Any] = field(default_factory=dict)
    system_state: Dict[str, Any] = field(default_factory=dict)


class BaseAiCanError(Exception, ABC):
    """Base class for all AiCan errors with structured logging"""
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        remediation_hints: List[RemediationHint] = None,
        context: ErrorContext = None,
        cause: Optional[Exception] = None,
        metadata: Dict[str, Any] = None
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.remediation_hints = remediation_hints or []
        self.context = context or ErrorContext()
        self.cause = cause
        self.metadata = metadata or {}
        
        # Auto-capture stack trace
        self.stack_trace = traceback.format_exc()
        
        # Log error with structured fields
        self._log_error()
    
    @abstractmethod
    def get_user_message(self) -> str:
        """Get user-friendly error message"""
        pass
    
    @abstractmethod
    def get_error_code(self) -> str:
        """Get unique error code for this error type"""
        pass
    
    def _log_error(self):
        """Log error with structured fields for searchability"""
        logger = logging.getLogger(f"aican.errors.{self.category.value}")
        
        log_data = {
            "error_id": self.context.error_id,
            "error_code": self.get_error_code(),
            "category": self.category.value,
            "severity": self.severity.value,
            "error_message": self.message,  # Changed from 'message' to 'error_message'
            "user_message": self.get_user_message(),
            "timestamp": self.context.timestamp.isoformat(),
            "session_id": self.context.session_id,
            "agent_id": self.context.agent_id,
            "task_id": self.context.task_id,
            "correlation_id": self.context.correlation_id,
            "remediation_count": len(self.remediation_hints),
            "has_automated_fix": any(hint.automated for hint in self.remediation_hints),
            "error_metadata": self.metadata  # Changed from 'metadata' to 'error_metadata'
        }
        
        # Log with appropriate level based on severity
        if self.severity == ErrorSeverity.CRITICAL:
            logger.critical("Critical error occurred", extra=log_data)
        elif self.severity == ErrorSeverity.HIGH:
            logger.error("High severity error", extra=log_data)
        elif self.severity == ErrorSeverity.MEDIUM:
            logger.warning("Medium severity error", extra=log_data)
        else:
            logger.info("Low severity error", extra=log_data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for API responses"""
        return {
            "error_id": self.context.error_id,
            "error_code": self.get_error_code(),
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "user_message": self.get_user_message(),
            "timestamp": self.context.timestamp.isoformat(),
            "remediation_hints": [
                {
                    "action": hint.action,
                    "description": hint.description,
                    "automated": hint.automated,
                    "estimated_time": hint.estimated_time,
                    "confidence": hint.confidence,
                    "prerequisites": hint.prerequisites
                }
                for hint in self.remediation_hints
            ],
            "metadata": self.metadata,
            "context": {
                "session_id": self.context.session_id,
                "agent_id": self.context.agent_id,
                "task_id": self.context.task_id,
                "correlation_id": self.context.correlation_id
            }
        }


# Provider Error Classes

class ProviderRateLimit(BaseAiCanError):
    """Provider API rate limit exceeded"""
    
    def __init__(self, provider: str, retry_after: Optional[int] = None, **kwargs):
        self.provider = provider
        self.retry_after = retry_after
        
        hints = [
            RemediationHint(
                action="wait_and_retry",
                description=f"Wait {retry_after or 60} seconds before retrying",
                automated=True,
                estimated_time=f"{retry_after or 60} seconds",
                confidence=0.9
            ),
            RemediationHint(
                action="switch_provider",
                description="Switch to alternative provider if available",
                automated=False,
                estimated_time="immediate",
                confidence=0.7
            )
        ]
        
        super().__init__(
            message=f"Rate limit exceeded for provider {provider}",
            category=ErrorCategory.PROVIDER,
            severity=ErrorSeverity.MEDIUM,
            remediation_hints=hints,
            metadata={"provider": provider, "retry_after": retry_after},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return f"Service temporarily unavailable due to high demand. Please try again in {self.retry_after or 60} seconds."
    
    def get_error_code(self) -> str:
        return "PROVIDER_RATE_LIMIT"


class ProviderTimeout(BaseAiCanError):
    """Provider request timeout"""
    
    def __init__(self, provider: str, timeout_seconds: float, **kwargs):
        self.provider = provider
        self.timeout_seconds = timeout_seconds
        
        hints = [
            RemediationHint(
                action="retry_with_backoff",
                description="Retry with exponential backoff",
                automated=True,
                estimated_time="30 seconds",
                confidence=0.8
            ),
            RemediationHint(
                action="increase_timeout",
                description="Increase timeout threshold for complex requests",
                automated=False,
                estimated_time="configuration change",
                confidence=0.6
            )
        ]
        
        super().__init__(
            message=f"Request to {provider} timed out after {timeout_seconds}s",
            category=ErrorCategory.PROVIDER,
            severity=ErrorSeverity.HIGH,
            remediation_hints=hints,
            metadata={"provider": provider, "timeout_seconds": timeout_seconds},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return "Request took longer than expected. Please try again."
    
    def get_error_code(self) -> str:
        return "PROVIDER_TIMEOUT"


# Tool Error Classes

class ToolTimeout(BaseAiCanError):
    """Tool execution timeout"""
    
    def __init__(self, tool_name: str, timeout_seconds: float, **kwargs):
        self.tool_name = tool_name
        self.timeout_seconds = timeout_seconds
        
        hints = [
            RemediationHint(
                action="retry_with_increased_timeout",
                description="Retry with longer timeout period",
                automated=True,
                estimated_time="immediate",
                confidence=0.8
            ),
            RemediationHint(
                action="break_down_task",
                description="Break large task into smaller chunks",
                automated=False,
                estimated_time="manual intervention",
                confidence=0.7
            )
        ]
        
        super().__init__(
            message=f"Tool {tool_name} execution timed out after {timeout_seconds}s",
            category=ErrorCategory.TOOL,
            severity=ErrorSeverity.HIGH,
            remediation_hints=hints,
            metadata={"tool_name": tool_name, "timeout_seconds": timeout_seconds},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return f"The {self.tool_name} operation took longer than expected and was stopped for safety."
    
    def get_error_code(self) -> str:
        return "TOOL_TIMEOUT"


class ToolPermissionDenied(BaseAiCanError):
    """Tool execution permission denied"""
    
    def __init__(self, tool_name: str, required_permission: str, **kwargs):
        self.tool_name = tool_name
        self.required_permission = required_permission
        
        hints = [
            RemediationHint(
                action="request_approval",
                description="Request human approval for elevated permissions",
                automated=True,
                estimated_time="pending approval",
                confidence=0.9
            ),
            RemediationHint(
                action="use_alternative_tool",
                description="Use alternative tool with lower permission requirements",
                automated=False,
                estimated_time="immediate",
                confidence=0.6
            )
        ]
        
        super().__init__(
            message=f"Tool {tool_name} requires {required_permission} permission",
            category=ErrorCategory.TOOL,
            severity=ErrorSeverity.MEDIUM,
            remediation_hints=hints,
            metadata={"tool_name": tool_name, "required_permission": required_permission},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return f"Additional permissions needed to complete this operation. Please approve the request."
    
    def get_error_code(self) -> str:
        return "TOOL_PERMISSION_DENIED"


# Plan Error Classes

class PlanDivergence(BaseAiCanError):
    """Plan execution diverged from expected path"""
    
    def __init__(self, expected_step: str, actual_step: str, divergence_score: float, **kwargs):
        self.expected_step = expected_step
        self.actual_step = actual_step
        self.divergence_score = divergence_score
        
        hints = [
            RemediationHint(
                action="replan_from_current_state",
                description="Generate new plan from current state",
                automated=True,
                estimated_time="2-5 minutes",
                confidence=0.8
            ),
            RemediationHint(
                action="manual_review",
                description="Request human review of plan deviation",
                automated=False,
                estimated_time="manual intervention",
                confidence=0.9
            )
        ]
        
        super().__init__(
            message=f"Plan diverged: expected {expected_step}, got {actual_step}",
            category=ErrorCategory.PLAN,
            severity=ErrorSeverity.HIGH if divergence_score > 0.7 else ErrorSeverity.MEDIUM,
            remediation_hints=hints,
            metadata={
                "expected_step": expected_step,
                "actual_step": actual_step,
                "divergence_score": divergence_score
            },
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return "The execution plan deviated from expectations. Adjusting approach..."
    
    def get_error_code(self) -> str:
        return "PLAN_DIVERGENCE"


# Safety Error Classes

class SafetyViolation(BaseAiCanError):
    """Safety constraint violation"""
    
    def __init__(self, violation_type: str, risk_level: str, **kwargs):
        self.violation_type = violation_type
        self.risk_level = risk_level
        
        hints = [
            RemediationHint(
                action="abort_operation",
                description="Immediately stop current operation",
                automated=True,
                estimated_time="immediate",
                confidence=1.0
            ),
            RemediationHint(
                action="escalate_to_human",
                description="Escalate to human supervisor for review",
                automated=True,
                estimated_time="pending human response",
                confidence=1.0
            )
        ]
        
        super().__init__(
            message=f"Safety violation detected: {violation_type} (risk: {risk_level})",
            category=ErrorCategory.SAFETY,
            severity=ErrorSeverity.CRITICAL,
            remediation_hints=hints,
            metadata={"violation_type": violation_type, "risk_level": risk_level},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return "Operation stopped due to safety concerns. Please review and try again."
    
    def get_error_code(self) -> str:
        return "SAFETY_VIOLATION"


# Memory Error Classes

class MemoryMiss(BaseAiCanError):
    """Memory retrieval failed to find relevant information"""
    
    def __init__(self, query: str, memory_type: str, **kwargs):
        self.query = query
        self.memory_type = memory_type
        
        hints = [
            RemediationHint(
                action="expand_search_criteria",
                description="Broaden search parameters",
                automated=True,
                estimated_time="immediate",
                confidence=0.7
            ),
            RemediationHint(
                action="search_alternative_sources",
                description="Search in alternative memory layers",
                automated=True,
                estimated_time="30 seconds",
                confidence=0.6
            )
        ]
        
        super().__init__(
            message=f"No relevant information found for query: {query}",
            category=ErrorCategory.MEMORY,
            severity=ErrorSeverity.LOW,
            remediation_hints=hints,
            metadata={"query": query, "memory_type": memory_type},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return "No relevant information found in memory. Trying alternative approaches..."
    
    def get_error_code(self) -> str:
        return "MEMORY_MISS"


# Budget Error Classes

class BudgetExceeded(BaseAiCanError):
    """Budget or resource limit exceeded"""
    
    def __init__(self, budget_type: str, limit: float, current: float, **kwargs):
        self.budget_type = budget_type
        self.limit = limit
        self.current = current
        
        hints = [
            RemediationHint(
                action="pause_operations",
                description="Pause operations until budget resets",
                automated=True,
                estimated_time="next billing cycle",
                confidence=1.0
            ),
            RemediationHint(
                action="optimize_resource_usage",
                description="Optimize operations to use fewer resources",
                automated=False,
                estimated_time="configuration change",
                confidence=0.7
            )
        ]
        
        super().__init__(
            message=f"{budget_type} budget exceeded: {current}/{limit}",
            category=ErrorCategory.BUDGET,
            severity=ErrorSeverity.HIGH,
            remediation_hints=hints,
            metadata={"budget_type": budget_type, "limit": limit, "current": current},
            **kwargs
        )
    
    def get_user_message(self) -> str:
        return f"Resource limit reached for {self.budget_type}. Operations paused to prevent overuse."
    
    def get_error_code(self) -> str:
        return "BUDGET_EXCEEDED"


# Error Handler and Registry

class ErrorHandler:
    """Central error handler with logging and metrics"""
    
    def __init__(self):
        self.error_counts: Dict[str, int] = {}
        self.error_history: List[BaseAiCanError] = []
        self.max_history = 1000
    
    def handle_error(self, error: BaseAiCanError) -> Dict[str, Any]:
        """Handle error with logging and metrics"""
        error_code = error.get_error_code()
        
        # Update metrics
        self.error_counts[error_code] = self.error_counts.get(error_code, 0) + 1
        
        # Store in history
        self.error_history.append(error)
        if len(self.error_history) > self.max_history:
            self.error_history = self.error_history[-self.max_history:]
        
        # Return structured response
        return error.to_dict()
    
    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics"""
        return {
            "total_errors": len(self.error_history),
            "error_counts_by_code": self.error_counts,
            "error_counts_by_category": self._count_by_category(),
            "error_counts_by_severity": self._count_by_severity(),
            "recent_errors": [
                error.to_dict() for error in self.error_history[-10:]
            ]
        }
    
    def _count_by_category(self) -> Dict[str, int]:
        """Count errors by category"""
        counts = {}
        for error in self.error_history:
            category = error.category.value
            counts[category] = counts.get(category, 0) + 1
        return counts
    
    def _count_by_severity(self) -> Dict[str, int]:
        """Count errors by severity"""
        counts = {}
        for error in self.error_history:
            severity = error.severity.value
            counts[severity] = counts.get(severity, 0) + 1
        return counts


# Global error handler instance
_error_handler = ErrorHandler()

def get_error_handler() -> ErrorHandler:
    """Get global error handler instance"""
    return _error_handler


# Convenience functions for error creation

def create_provider_rate_limit(provider: str, retry_after: Optional[int] = None, **kwargs) -> ProviderRateLimit:
    """Create provider rate limit error"""
    return ProviderRateLimit(provider, retry_after, **kwargs)

def create_tool_timeout(tool_name: str, timeout_seconds: float, **kwargs) -> ToolTimeout:
    """Create tool timeout error"""
    return ToolTimeout(tool_name, timeout_seconds, **kwargs)

def create_plan_divergence(expected: str, actual: str, score: float, **kwargs) -> PlanDivergence:
    """Create plan divergence error"""
    return PlanDivergence(expected, actual, score, **kwargs)

def create_safety_violation(violation_type: str, risk_level: str, **kwargs) -> SafetyViolation:
    """Create safety violation error"""
    return SafetyViolation(violation_type, risk_level, **kwargs)

def create_memory_miss(query: str, memory_type: str, **kwargs) -> MemoryMiss:
    """Create memory miss error"""
    return MemoryMiss(query, memory_type, **kwargs)

def create_budget_exceeded(budget_type: str, limit: float, current: float, **kwargs) -> BudgetExceeded:
    """Create budget exceeded error"""
    return BudgetExceeded(budget_type, limit, current, **kwargs)


# Error taxonomy registration for external error types

ERROR_REGISTRY: Dict[str, Type[BaseAiCanError]] = {
    "PROVIDER_RATE_LIMIT": ProviderRateLimit,
    "PROVIDER_TIMEOUT": ProviderTimeout,
    "TOOL_TIMEOUT": ToolTimeout,
    "TOOL_PERMISSION_DENIED": ToolPermissionDenied,
    "PLAN_DIVERGENCE": PlanDivergence,
    "SAFETY_VIOLATION": SafetyViolation,
    "MEMORY_MISS": MemoryMiss,
    "BUDGET_EXCEEDED": BudgetExceeded,
}

def register_error_type(error_code: str, error_class: Type[BaseAiCanError]):
    """Register custom error type"""
    ERROR_REGISTRY[error_code] = error_class

def get_error_type(error_code: str) -> Optional[Type[BaseAiCanError]]:
    """Get error class by error code"""
    return ERROR_REGISTRY.get(error_code)