#!/usr/bin/env python3
"""
AiCan Error Handling and Recovery System

Comprehensive error handling, recovery, and resilience system for the AiCan
workflow engine. This module provides sophisticated error management with
intelligent recovery strategies, circuit breakers, and automated remediation.

Features:
- Multi-level error handling with classification and prioritization
- Adaptive retry mechanisms with exponential backoff and jitter
- Circuit breaker patterns for fault isolation
- Intelligent error recovery with context-aware strategies
- Error correlation and root cause analysis
- Automated incident response and remediation
- Error budgets and SLA monitoring
- Comprehensive error tracking and analytics

Chain of Command: All error handling operations follow Tu Agent oversight.
"""

import asyncio
import logging
import random
import threading
import time
import traceback
from collections import defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Set, Tuple, Callable, Union
from uuid import uuid4
import json
import statistics
import inspect

# Import workflow components
from aican_enhanced_workflow_system import (
    WorkflowExecution, WorkflowStatus, WorkflowTask, TaskStatus
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Error severity levels"""
    CRITICAL = "critical"      # System-breaking errors
    HIGH = "high"             # Major functionality impacted
    MEDIUM = "medium"         # Moderate impact
    LOW = "low"              # Minor issues
    INFO = "info"            # Informational


class ErrorCategory(Enum):
    """Error category classification"""
    SYSTEM = "system"                    # System-level errors
    NETWORK = "network"                  # Network connectivity issues
    RESOURCE = "resource"                # Resource exhaustion/limits
    CONFIGURATION = "configuration"      # Configuration errors
    VALIDATION = "validation"            # Data validation errors
    AUTHENTICATION = "authentication"   # Auth/permission errors
    BUSINESS_LOGIC = "business_logic"   # Business rule violations
    EXTERNAL_SERVICE = "external_service" # Third-party service errors
    TIMEOUT = "timeout"                 # Operation timeouts
    CONCURRENT = "concurrent"           # Concurrency issues
    DATA_CORRUPTION = "data_corruption" # Data integrity issues
    UNKNOWN = "unknown"                 # Unclassified errors


class RecoveryStrategy(Enum):
    """Error recovery strategies"""
    RETRY = "retry"                     # Simple retry
    EXPONENTIAL_BACKOFF = "exponential_backoff"  # Exponential backoff retry
    CIRCUIT_BREAKER = "circuit_breaker"          # Circuit breaker pattern
    FALLBACK = "fallback"                        # Use fallback mechanism
    ESCALATE = "escalate"                        # Escalate to higher level
    RESTART = "restart"                          # Restart component
    ISOLATE = "isolate"                          # Isolate affected component
    COMPENSATE = "compensate"                    # Execute compensation logic
    IGNORE = "ignore"                            # Ignore and continue
    FAIL_FAST = "fail_fast"                     # Fail immediately


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failure state
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class ErrorContext:
    """Context information for an error"""
    error_id: str
    timestamp: datetime
    severity: ErrorSeverity
    category: ErrorCategory
    message: str
    
    # Source information
    workflow_id: Optional[str] = None
    execution_id: Optional[str] = None
    task_id: Optional[str] = None
    component: Optional[str] = None
    
    # Error details
    exception_type: Optional[str] = None
    stack_trace: Optional[str] = None
    error_code: Optional[str] = None
    
    # Context data
    context_data: Dict[str, Any] = field(default_factory=dict)
    environment_data: Dict[str, Any] = field(default_factory=dict)
    
    # Resolution tracking
    resolved: bool = False
    resolution_strategy: Optional[RecoveryStrategy] = None
    resolution_time: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    
    # Related errors
    related_errors: List[str] = field(default_factory=list)
    root_cause_id: Optional[str] = None
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RetryConfig:
    """Retry configuration"""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    jitter_range: Tuple[float, float] = (0.1, 0.2)
    
    # Conditional retry
    retry_on_exceptions: Set[str] = field(default_factory=set)
    no_retry_on_exceptions: Set[str] = field(default_factory=set)
    retry_condition: Optional[Callable] = None
    
    # Backoff strategies
    backoff_strategy: str = "exponential"  # linear, exponential, fixed
    
    # Circuit breaker integration
    circuit_breaker_enabled: bool = True
    failure_threshold: int = 5
    recovery_timeout: int = 60


@dataclass
class CircuitBreaker:
    """Circuit breaker implementation"""
    name: str
    failure_threshold: int = 5
    recovery_timeout: int = 60
    half_open_max_calls: int = 3
    
    # State
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    half_open_calls: int = 0
    
    # Metrics
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    last_success_time: Optional[datetime] = None
    
    # Configuration
    enabled: bool = True
    fast_fail_timeout: float = 0.001
    
    def should_allow_request(self) -> bool:
        """Check if request should be allowed"""
        if not self.enabled:
            return True
        
        now = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            return True
        elif self.state == CircuitState.OPEN:
            if (self.last_failure_time and 
                (now - self.last_failure_time).total_seconds() >= self.recovery_timeout):
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
                return True
            return False
        elif self.state == CircuitState.HALF_OPEN:
            return self.half_open_calls < self.half_open_max_calls
        
        return False
    
    def record_success(self):
        """Record successful call"""
        self.total_calls += 1
        self.successful_calls += 1
        self.last_success_time = datetime.now()
        
        if self.state == CircuitState.HALF_OPEN:
            self.half_open_calls += 1
            if self.half_open_calls >= self.half_open_max_calls:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
    
    def record_failure(self):
        """Record failed call"""
        self.total_calls += 1
        self.failed_calls += 1
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
        elif (self.state == CircuitState.CLOSED and 
              self.failure_count >= self.failure_threshold):
            self.state = CircuitState.OPEN


@dataclass
class ErrorBudget:
    """Error budget tracking"""
    name: str
    budget_period: timedelta
    error_threshold: float  # Percentage (0-100)
    
    # Tracking
    total_requests: int = 0
    error_requests: int = 0
    current_error_rate: float = 0.0
    budget_remaining: float = 100.0
    
    # Time windows
    window_start: datetime = field(default_factory=datetime.now)
    last_reset: datetime = field(default_factory=datetime.now)
    
    # Alerts
    budget_exhausted: bool = False
    alert_thresholds: List[float] = field(default_factory=lambda: [90.0, 95.0, 99.0])
    alerts_triggered: Set[float] = field(default_factory=set)


@dataclass
class IncidentResponse:
    """Automated incident response configuration"""
    incident_id: str
    severity: ErrorSeverity
    title: str
    description: str
    
    # Response actions
    automated_actions: List[str] = field(default_factory=list)
    escalation_rules: Dict[str, Any] = field(default_factory=dict)
    
    # Status
    status: str = "open"  # open, investigating, resolved, closed
    created_at: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    
    # Tracking
    affected_services: List[str] = field(default_factory=list)
    impact_assessment: Dict[str, Any] = field(default_factory=dict)
    
    # Communication
    notifications_sent: List[str] = field(default_factory=list)
    updates: List[Dict[str, Any]] = field(default_factory=list)


class EnhancedErrorHandler:
    """Advanced error handling and recovery system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Error tracking
        self.error_history: deque = deque(maxlen=self.config.get("max_error_history", 10000))
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.error_patterns: Dict[str, List[ErrorContext]] = defaultdict(list)
        
        # Circuit breakers
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        
        # Error budgets
        self.error_budgets: Dict[str, ErrorBudget] = {}
        
        # Incident responses
        self.active_incidents: Dict[str, IncidentResponse] = {}
        
        # Recovery handlers
        self.recovery_handlers: Dict[RecoveryStrategy, Callable] = {}
        self.error_classifiers: List[Callable] = []
        self.error_correlation_rules: List[Callable] = []
        
        # Retry configurations
        self.retry_configs: Dict[str, RetryConfig] = {}
        self.default_retry_config = RetryConfig()
        
        # Event handlers
        self.error_handlers: Dict[str, List[Callable]] = defaultdict(list)
        self.recovery_handlers_map: Dict[str, List[Callable]] = defaultdict(list)
        
        # Background services
        self.running = False
        self.background_tasks = []
        
        # Metrics and analytics
        self.metrics = {
            "total_errors": 0,
            "errors_by_severity": defaultdict(int),
            "errors_by_category": defaultdict(int),
            "recovery_success_rate": 0.0,
            "average_recovery_time": 0.0,
            "circuit_breaker_trips": 0,
            "incidents_created": 0,
            "incidents_resolved": 0
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Initialize components
        self._initialize_default_handlers()
        self._initialize_circuit_breakers()
        self._initialize_error_budgets()
    
    def _initialize_default_handlers(self):
        """Initialize default error and recovery handlers"""
        # Default recovery strategies
        self.recovery_handlers[RecoveryStrategy.RETRY] = self._handle_retry_recovery
        self.recovery_handlers[RecoveryStrategy.EXPONENTIAL_BACKOFF] = self._handle_exponential_backoff_recovery
        self.recovery_handlers[RecoveryStrategy.CIRCUIT_BREAKER] = self._handle_circuit_breaker_recovery
        self.recovery_handlers[RecoveryStrategy.FALLBACK] = self._handle_fallback_recovery
        self.recovery_handlers[RecoveryStrategy.ESCALATE] = self._handle_escalate_recovery
        self.recovery_handlers[RecoveryStrategy.RESTART] = self._handle_restart_recovery
        self.recovery_handlers[RecoveryStrategy.ISOLATE] = self._handle_isolate_recovery
        self.recovery_handlers[RecoveryStrategy.COMPENSATE] = self._handle_compensate_recovery
        self.recovery_handlers[RecoveryStrategy.IGNORE] = self._handle_ignore_recovery
        self.recovery_handlers[RecoveryStrategy.FAIL_FAST] = self._handle_fail_fast_recovery
        
        # Default error classifiers
        self.error_classifiers.append(self._classify_by_exception_type)
        self.error_classifiers.append(self._classify_by_error_message)
        self.error_classifiers.append(self._classify_by_context)
        
        # Default correlation rules
        self.error_correlation_rules.append(self._correlate_by_time_window)
        self.error_correlation_rules.append(self._correlate_by_component)
        self.error_correlation_rules.append(self._correlate_by_pattern)
    
    def _initialize_circuit_breakers(self):
        """Initialize circuit breakers for different components"""
        breaker_configs = self.config.get("circuit_breakers", {})
        
        for name, config in breaker_configs.items():
            self.circuit_breakers[name] = CircuitBreaker(
                name=name,
                failure_threshold=config.get("failure_threshold", 5),
                recovery_timeout=config.get("recovery_timeout", 60),
                half_open_max_calls=config.get("half_open_max_calls", 3)
            )
        
        # Default circuit breakers
        if not self.circuit_breakers:
            default_breakers = ["karaoke_processing", "vietnamese_lyrics", "api_calls", "database"]
            for name in default_breakers:
                self.circuit_breakers[name] = CircuitBreaker(name=name)
    
    def _initialize_error_budgets(self):
        """Initialize error budgets"""
        budget_configs = self.config.get("error_budgets", {})
        
        for name, config in budget_configs.items():
            period_hours = config.get("period_hours", 24)
            self.error_budgets[name] = ErrorBudget(
                name=name,
                budget_period=timedelta(hours=period_hours),
                error_threshold=config.get("error_threshold", 1.0)  # 1% default
            )
    
    async def initialize(self):
        """Initialize the error handling system"""
        try:
            # Start background services
            await self._start_background_services()
            
            self.running = True
            self.logger.info("Enhanced error handling system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error handling system initialization failed: {e}")
            raise
    
    async def _start_background_services(self):
        """Start background services"""
        # Error correlation service
        task = asyncio.create_task(self._error_correlation_service())
        self.background_tasks.append(task)
        
        # Circuit breaker monitor
        task = asyncio.create_task(self._circuit_breaker_monitor())
        self.background_tasks.append(task)
        
        # Error budget monitor
        task = asyncio.create_task(self._error_budget_monitor())
        self.background_tasks.append(task)
        
        # Incident response monitor
        task = asyncio.create_task(self._incident_response_monitor())
        self.background_tasks.append(task)
        
        # Metrics collector
        task = asyncio.create_task(self._metrics_collector())
        self.background_tasks.append(task)
        
        self.logger.info(f"Started {len(self.background_tasks)} background services")
    
    # Core Error Handling Methods
    async def handle_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
        workflow_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        task_id: Optional[str] = None,
        component: Optional[str] = None
    ) -> ErrorContext:
        """Handle an error with comprehensive processing"""
        try:
            # Create error context
            error_context = await self._create_error_context(
                error, context, workflow_id, execution_id, task_id, component
            )
            
            # Record error
            await self._record_error(error_context)
            
            # Classify error
            await self._classify_error(error_context)
            
            # Update metrics
            await self._update_error_metrics(error_context)
            
            # Check error budgets
            await self._check_error_budgets(error_context)
            
            # Trigger error handlers
            await self._trigger_error_handlers(error_context)
            
            # Attempt recovery
            recovery_successful = await self._attempt_recovery(error_context)
            
            # Create incident if necessary
            if not recovery_successful and error_context.severity in [ErrorSeverity.CRITICAL, ErrorSeverity.HIGH]:
                await self._create_incident(error_context)
            
            return error_context
            
        except Exception as e:
            self.logger.error(f"Error handling failed: {e}")
            # Return minimal error context
            return ErrorContext(
                error_id=str(uuid4()),
                timestamp=datetime.now(),
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.SYSTEM,
                message=f"Error handling failed: {str(e)}"
            )
    
    async def _create_error_context(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]],
        workflow_id: Optional[str],
        execution_id: Optional[str],
        task_id: Optional[str],
        component: Optional[str]
    ) -> ErrorContext:
        """Create comprehensive error context"""
        error_id = str(uuid4())
        
        # Extract error information
        exception_type = type(error).__name__
        error_message = str(error)
        stack_trace = traceback.format_exc()
        
        # Determine initial severity and category
        severity = self._determine_initial_severity(error)
        category = self._determine_initial_category(error)
        
        # Collect environment data
        environment_data = {
            "python_version": __import__("sys").version,
            "timestamp": datetime.now().isoformat(),
            "process_id": __import__("os").getpid(),
            "thread_id": threading.current_thread().ident
        }
        
        # Create error context
        error_context = ErrorContext(
            error_id=error_id,
            timestamp=datetime.now(),
            severity=severity,
            category=category,
            message=error_message,
            workflow_id=workflow_id,
            execution_id=execution_id,
            task_id=task_id,
            component=component,
            exception_type=exception_type,
            stack_trace=stack_trace,
            context_data=context or {},
            environment_data=environment_data
        )
        
        return error_context
    
    def _determine_initial_severity(self, error: Exception) -> ErrorSeverity:
        """Determine initial error severity"""
        exception_type = type(error).__name__
        error_message = str(error).lower()
        
        # Critical errors
        if any(keyword in error_message for keyword in ["out of memory", "disk full", "database corrupted"]):
            return ErrorSeverity.CRITICAL
        
        if exception_type in ["SystemExit", "KeyboardInterrupt", "MemoryError"]:
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        if any(keyword in error_message for keyword in ["connection refused", "timeout", "permission denied"]):
            return ErrorSeverity.HIGH
        
        if exception_type in ["ConnectionError", "TimeoutError", "PermissionError"]:
            return ErrorSeverity.HIGH
        
        # Medium severity errors
        if exception_type in ["ValueError", "TypeError", "AttributeError"]:
            return ErrorSeverity.MEDIUM
        
        # Default to medium
        return ErrorSeverity.MEDIUM
    
    def _determine_initial_category(self, error: Exception) -> ErrorCategory:
        """Determine initial error category"""
        exception_type = type(error).__name__
        error_message = str(error).lower()
        
        # Network errors
        if "connection" in error_message or exception_type in ["ConnectionError", "URLError"]:
            return ErrorCategory.NETWORK
        
        # Timeout errors
        if "timeout" in error_message or exception_type in ["TimeoutError", "TimeoutException"]:
            return ErrorCategory.TIMEOUT
        
        # Authentication errors
        if any(keyword in error_message for keyword in ["unauthorized", "forbidden", "authentication"]):
            return ErrorCategory.AUTHENTICATION
        
        # Resource errors
        if any(keyword in error_message for keyword in ["memory", "disk", "cpu", "resource"]):
            return ErrorCategory.RESOURCE
        
        # Validation errors
        if exception_type in ["ValueError", "ValidationError"]:
            return ErrorCategory.VALIDATION
        
        # Configuration errors
        if "config" in error_message or exception_type in ["ConfigurationError"]:
            return ErrorCategory.CONFIGURATION
        
        # Default to system
        return ErrorCategory.SYSTEM
    
    async def _record_error(self, error_context: ErrorContext):
        """Record error in history and update counts"""
        with self.lock:
            self.error_history.append(error_context)
            self.error_counts[error_context.category.value] += 1
            self.error_patterns[error_context.exception_type or "unknown"].append(error_context)
    
    async def _classify_error(self, error_context: ErrorContext):
        """Classify error using registered classifiers"""
        for classifier in self.error_classifiers:
            try:
                await classifier(error_context)
            except Exception as e:
                self.logger.error(f"Error classifier failed: {e}")
    
    async def _update_error_metrics(self, error_context: ErrorContext):
        """Update error metrics"""
        self.metrics["total_errors"] += 1
        self.metrics["errors_by_severity"][error_context.severity.value] += 1
        self.metrics["errors_by_category"][error_context.category.value] += 1
    
    async def _check_error_budgets(self, error_context: ErrorContext):
        """Check and update error budgets"""
        for budget_name, budget in self.error_budgets.items():
            # Check if this error affects this budget
            if self._error_affects_budget(error_context, budget_name):
                budget.total_requests += 1
                budget.error_requests += 1
                
                # Calculate current error rate
                if budget.total_requests > 0:
                    budget.current_error_rate = (budget.error_requests / budget.total_requests) * 100
                    budget.budget_remaining = max(0, budget.error_threshold - budget.current_error_rate)
                
                # Check if budget is exhausted
                if budget.current_error_rate >= budget.error_threshold:
                    budget.budget_exhausted = True
                    await self._handle_budget_exhaustion(budget, error_context)
                
                # Check alert thresholds
                for threshold in budget.alert_thresholds:
                    if (budget.current_error_rate >= (budget.error_threshold * threshold / 100) and
                        threshold not in budget.alerts_triggered):
                        budget.alerts_triggered.add(threshold)
                        await self._trigger_budget_alert(budget, threshold, error_context)
    
    def _error_affects_budget(self, error_context: ErrorContext, budget_name: str) -> bool:
        """Check if error affects specific budget"""
        # Simple implementation - could be more sophisticated
        return budget_name == "global" or error_context.component == budget_name
    
    async def _trigger_error_handlers(self, error_context: ErrorContext):
        """Trigger registered error handlers"""
        handlers = []
        
        # Get handlers for specific error type
        handlers.extend(self.error_handlers.get(error_context.exception_type or "", []))
        
        # Get handlers for error category
        handlers.extend(self.error_handlers.get(error_context.category.value, []))
        
        # Get general handlers
        handlers.extend(self.error_handlers.get("*", []))
        
        # Execute handlers
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(error_context)
                else:
                    handler(error_context)
            except Exception as e:
                self.logger.error(f"Error handler failed: {e}")
    
    async def _attempt_recovery(self, error_context: ErrorContext) -> bool:
        """Attempt error recovery using appropriate strategy"""
        try:
            # Determine recovery strategy
            strategy = await self._determine_recovery_strategy(error_context)
            
            if not strategy:
                return False
            
            # Execute recovery strategy
            recovery_handler = self.recovery_handlers.get(strategy)
            if not recovery_handler:
                self.logger.warning(f"No handler for recovery strategy: {strategy}")
                return False
            
            recovery_start = datetime.now()
            success = await recovery_handler(error_context)
            recovery_time = (datetime.now() - recovery_start).total_seconds()
            
            # Update error context
            error_context.resolved = success
            error_context.resolution_strategy = strategy
            error_context.resolution_time = datetime.now()
            
            # Update metrics
            if success:
                self._update_recovery_metrics(recovery_time, True)
            else:
                self._update_recovery_metrics(recovery_time, False)
            
            return success
            
        except Exception as e:
            self.logger.error(f"Recovery attempt failed: {e}")
            return False
    
    async def _determine_recovery_strategy(self, error_context: ErrorContext) -> Optional[RecoveryStrategy]:
        """Determine appropriate recovery strategy"""
        # Strategy based on error category
        if error_context.category == ErrorCategory.NETWORK:
            return RecoveryStrategy.EXPONENTIAL_BACKOFF
        elif error_context.category == ErrorCategory.TIMEOUT:
            return RecoveryStrategy.RETRY
        elif error_context.category == ErrorCategory.RESOURCE:
            return RecoveryStrategy.CIRCUIT_BREAKER
        elif error_context.category == ErrorCategory.AUTHENTICATION:
            return RecoveryStrategy.ESCALATE
        elif error_context.category == ErrorCategory.VALIDATION:
            return RecoveryStrategy.FAIL_FAST
        elif error_context.category == ErrorCategory.CONFIGURATION:
            return RecoveryStrategy.RESTART
        
        # Strategy based on severity
        if error_context.severity == ErrorSeverity.CRITICAL:
            return RecoveryStrategy.ESCALATE
        elif error_context.severity == ErrorSeverity.HIGH:
            return RecoveryStrategy.CIRCUIT_BREAKER
        elif error_context.severity == ErrorSeverity.MEDIUM:
            return RecoveryStrategy.RETRY
        elif error_context.severity == ErrorSeverity.LOW:
            return RecoveryStrategy.IGNORE
        
        # Default strategy
        return RecoveryStrategy.RETRY
    
    # Recovery Strategy Implementations
    async def _handle_retry_recovery(self, error_context: ErrorContext) -> bool:
        """Handle simple retry recovery"""
        retry_config = self._get_retry_config(error_context.component)
        
        for attempt in range(retry_config.max_attempts):
            try:
                # Wait before retry (except first attempt)
                if attempt > 0:
                    delay = retry_config.base_delay
                    if retry_config.jitter:
                        jitter_min, jitter_max = retry_config.jitter_range
                        jitter = random.uniform(jitter_min, jitter_max)
                        delay *= (1 + jitter)
                    
                    await asyncio.sleep(delay)
                
                # Attempt recovery (placeholder - would need actual retry logic)
                success = await self._execute_recovery_action(error_context, "retry", attempt)
                if success:
                    return True
                    
            except Exception as e:
                self.logger.error(f"Retry attempt {attempt + 1} failed: {e}")
        
        return False
    
    async def _handle_exponential_backoff_recovery(self, error_context: ErrorContext) -> bool:
        """Handle exponential backoff retry recovery"""
        retry_config = self._get_retry_config(error_context.component)
        
        for attempt in range(retry_config.max_attempts):
            try:
                # Wait before retry (except first attempt)
                if attempt > 0:
                    delay = min(
                        retry_config.base_delay * (retry_config.exponential_base ** (attempt - 1)),
                        retry_config.max_delay
                    )
                    
                    if retry_config.jitter:
                        jitter_min, jitter_max = retry_config.jitter_range
                        jitter = random.uniform(jitter_min, jitter_max)
                        delay *= (1 + jitter)
                    
                    await asyncio.sleep(delay)
                
                # Attempt recovery
                success = await self._execute_recovery_action(error_context, "exponential_backoff", attempt)
                if success:
                    return True
                    
            except Exception as e:
                self.logger.error(f"Exponential backoff attempt {attempt + 1} failed: {e}")
        
        return False
    
    async def _handle_circuit_breaker_recovery(self, error_context: ErrorContext) -> bool:
        """Handle circuit breaker recovery"""
        component = error_context.component or "default"
        breaker = self.circuit_breakers.get(component)
        
        if not breaker or not breaker.should_allow_request():
            return False
        
        try:
            # Attempt recovery through circuit breaker
            success = await self._execute_recovery_action(error_context, "circuit_breaker", 0)
            
            if success:
                breaker.record_success()
            else:
                breaker.record_failure()
            
            return success
            
        except Exception as e:
            breaker.record_failure()
            self.logger.error(f"Circuit breaker recovery failed: {e}")
            return False
    
    async def _handle_fallback_recovery(self, error_context: ErrorContext) -> bool:
        """Handle fallback recovery"""
        try:
            # Execute fallback logic (placeholder)
            success = await self._execute_recovery_action(error_context, "fallback", 0)
            return success
        except Exception as e:
            self.logger.error(f"Fallback recovery failed: {e}")
            return False
    
    async def _handle_escalate_recovery(self, error_context: ErrorContext) -> bool:
        """Handle escalation recovery"""
        try:
            # Escalate to higher level (placeholder)
            await self._escalate_error(error_context)
            return True
        except Exception as e:
            self.logger.error(f"Escalation failed: {e}")
            return False
    
    async def _handle_restart_recovery(self, error_context: ErrorContext) -> bool:
        """Handle restart recovery"""
        try:
            # Restart component (placeholder)
            success = await self._restart_component(error_context.component)
            return success
        except Exception as e:
            self.logger.error(f"Restart recovery failed: {e}")
            return False
    
    async def _handle_isolate_recovery(self, error_context: ErrorContext) -> bool:
        """Handle isolation recovery"""
        try:
            # Isolate component (placeholder)
            success = await self._isolate_component(error_context.component)
            return success
        except Exception as e:
            self.logger.error(f"Isolation recovery failed: {e}")
            return False
    
    async def _handle_compensate_recovery(self, error_context: ErrorContext) -> bool:
        """Handle compensation recovery"""
        try:
            # Execute compensation logic (placeholder)
            success = await self._execute_compensation(error_context)
            return success
        except Exception as e:
            self.logger.error(f"Compensation recovery failed: {e}")
            return False
    
    async def _handle_ignore_recovery(self, error_context: ErrorContext) -> bool:
        """Handle ignore recovery"""
        # Simply mark as resolved
        return True
    
    async def _handle_fail_fast_recovery(self, error_context: ErrorContext) -> bool:
        """Handle fail-fast recovery"""
        # Immediately fail without retry
        return False
    
    # Recovery Action Execution (Placeholder Methods)
    async def _execute_recovery_action(self, error_context: ErrorContext, action: str, attempt: int) -> bool:
        """Execute specific recovery action (placeholder)"""
        # This would contain actual recovery logic
        await asyncio.sleep(0.1)  # Simulate work
        
        # Simulate success/failure
        success_rate = 0.7  # 70% success rate for demo
        return random.random() < success_rate
    
    async def _escalate_error(self, error_context: ErrorContext):
        """Escalate error to higher level"""
        self.logger.critical(f"Escalating error {error_context.error_id}: {error_context.message}")
        # Implementation would notify administrators, create tickets, etc.
    
    async def _restart_component(self, component: Optional[str]) -> bool:
        """Restart component"""
        self.logger.info(f"Restarting component: {component}")
        # Implementation would restart the specified component
        return True
    
    async def _isolate_component(self, component: Optional[str]) -> bool:
        """Isolate component"""
        self.logger.info(f"Isolating component: {component}")
        # Implementation would isolate the component
        return True
    
    async def _execute_compensation(self, error_context: ErrorContext) -> bool:
        """Execute compensation logic"""
        self.logger.info(f"Executing compensation for error: {error_context.error_id}")
        # Implementation would execute compensation transactions
        return True
    
    # Utility Methods
    def _get_retry_config(self, component: Optional[str]) -> RetryConfig:
        """Get retry configuration for component"""
        if component and component in self.retry_configs:
            return self.retry_configs[component]
        return self.default_retry_config
    
    def _update_recovery_metrics(self, recovery_time: float, success: bool):
        """Update recovery metrics"""
        if success:
            # Update success rate
            total_recoveries = self.metrics.get("total_recoveries", 0) + 1
            successful_recoveries = self.metrics.get("successful_recoveries", 0) + (1 if success else 0)
            self.metrics["recovery_success_rate"] = (successful_recoveries / total_recoveries) * 100
            
            # Update average recovery time
            current_avg = self.metrics.get("average_recovery_time", 0.0)
            if total_recoveries <= 1:
                self.metrics["average_recovery_time"] = recovery_time
            else:
                self.metrics["average_recovery_time"] = (current_avg * (total_recoveries - 1) + recovery_time) / total_recoveries
            
            self.metrics["total_recoveries"] = total_recoveries
            self.metrics["successful_recoveries"] = successful_recoveries
    
    # Error Classification Methods
    async def _classify_by_exception_type(self, error_context: ErrorContext):
        """Classify error by exception type"""
        exception_type = error_context.exception_type or ""
        
        if "Network" in exception_type or "Connection" in exception_type:
            error_context.category = ErrorCategory.NETWORK
        elif "Timeout" in exception_type:
            error_context.category = ErrorCategory.TIMEOUT
        elif "Memory" in exception_type:
            error_context.category = ErrorCategory.RESOURCE
        elif "Permission" in exception_type or "Auth" in exception_type:
            error_context.category = ErrorCategory.AUTHENTICATION
    
    async def _classify_by_error_message(self, error_context: ErrorContext):
        """Classify error by message content"""
        message = error_context.message.lower()
        
        if any(keyword in message for keyword in ["connection", "network", "unreachable"]):
            error_context.category = ErrorCategory.NETWORK
        elif any(keyword in message for keyword in ["timeout", "timed out"]):
            error_context.category = ErrorCategory.TIMEOUT
        elif any(keyword in message for keyword in ["memory", "resource", "limit"]):
            error_context.category = ErrorCategory.RESOURCE
    
    async def _classify_by_context(self, error_context: ErrorContext):
        """Classify error by context data"""
        context = error_context.context_data
        
        # Implementation would analyze context data for classification hints
        if context.get("operation") == "api_call":
            error_context.category = ErrorCategory.EXTERNAL_SERVICE
        elif context.get("operation") == "database":
            error_context.category = ErrorCategory.SYSTEM
    
    # Error Correlation Methods
    async def _correlate_by_time_window(self, error_contexts: List[ErrorContext]):
        """Correlate errors within time window"""
        # Group errors by time windows
        time_window = timedelta(minutes=5)
        current_time = datetime.now()
        
        recent_errors = [
            err for err in error_contexts 
            if (current_time - err.timestamp) <= time_window
        ]
        
        if len(recent_errors) > 1:
            # Correlate related errors
            root_error = min(recent_errors, key=lambda e: e.timestamp)
            for error in recent_errors:
                if error.error_id != root_error.error_id:
                    error.root_cause_id = root_error.error_id
                    root_error.related_errors.append(error.error_id)
    
    async def _correlate_by_component(self, error_contexts: List[ErrorContext]):
        """Correlate errors by component"""
        # Group errors by component
        component_errors = defaultdict(list)
        for error in error_contexts:
            if error.component:
                component_errors[error.component].append(error)
        
        # Correlate errors within each component
        for component, errors in component_errors.items():
            if len(errors) > 1:
                root_error = min(errors, key=lambda e: e.timestamp)
                for error in errors:
                    if error.error_id != root_error.error_id:
                        error.related_errors.append(root_error.error_id)
    
    async def _correlate_by_pattern(self, error_contexts: List[ErrorContext]):
        """Correlate errors by pattern"""
        # Group errors by exception type and message pattern
        pattern_errors = defaultdict(list)
        
        for error in error_contexts:
            pattern_key = f"{error.exception_type}:{error.category.value}"
            pattern_errors[pattern_key].append(error)
        
        # Correlate similar patterns
        for pattern, errors in pattern_errors.items():
            if len(errors) > 2:  # Pattern threshold
                # Mark as pattern-related
                for error in errors:
                    error.tags.append("pattern_related")
                    error.metadata["pattern_key"] = pattern
    
    # Incident Management
    async def _create_incident(self, error_context: ErrorContext):
        """Create incident for critical/high severity errors"""
        incident_id = str(uuid4())
        
        incident = IncidentResponse(
            incident_id=incident_id,
            severity=error_context.severity,
            title=f"Error in {error_context.component or 'Unknown Component'}",
            description=f"Error: {error_context.message}",
            affected_services=[error_context.component] if error_context.component else [],
            impact_assessment={
                "severity": error_context.severity.value,
                "category": error_context.category.value,
                "workflow_affected": error_context.workflow_id is not None,
                "execution_affected": error_context.execution_id is not None
            }
        )
        
        self.active_incidents[incident_id] = incident
        self.metrics["incidents_created"] += 1
        
        # Trigger automated response
        await self._trigger_incident_response(incident, error_context)
        
        self.logger.critical(f"Incident created: {incident_id} - {incident.title}")
    
    async def _trigger_incident_response(self, incident: IncidentResponse, error_context: ErrorContext):
        """Trigger automated incident response"""
        # Implement automated response actions
        for action in incident.automated_actions:
            try:
                await self._execute_incident_action(action, incident, error_context)
            except Exception as e:
                self.logger.error(f"Incident action '{action}' failed: {e}")
    
    async def _execute_incident_action(self, action: str, incident: IncidentResponse, error_context: ErrorContext):
        """Execute specific incident action"""
        if action == "notify_oncall":
            await self._notify_oncall(incident, error_context)
        elif action == "create_ticket":
            await self._create_support_ticket(incident, error_context)
        elif action == "scale_resources":
            await self._scale_resources(incident, error_context)
        elif action == "enable_debug_mode":
            await self._enable_debug_mode(incident, error_context)
    
    async def _notify_oncall(self, incident: IncidentResponse, error_context: ErrorContext):
        """Notify on-call personnel"""
        self.logger.info(f"Notifying on-call for incident: {incident.incident_id}")
        # Implementation would send notifications
    
    async def _create_support_ticket(self, incident: IncidentResponse, error_context: ErrorContext):
        """Create support ticket"""
        self.logger.info(f"Creating support ticket for incident: {incident.incident_id}")
        # Implementation would create ticket in external system
    
    async def _scale_resources(self, incident: IncidentResponse, error_context: ErrorContext):
        """Scale resources in response to incident"""
        self.logger.info(f"Scaling resources for incident: {incident.incident_id}")
        # Implementation would scale infrastructure
    
    async def _enable_debug_mode(self, incident: IncidentResponse, error_context: ErrorContext):
        """Enable debug mode"""
        self.logger.info(f"Enabling debug mode for incident: {incident.incident_id}")
        # Implementation would enable additional logging/debugging
    
    # Budget and Alert Handling
    async def _handle_budget_exhaustion(self, budget: ErrorBudget, error_context: ErrorContext):
        """Handle error budget exhaustion"""
        self.logger.critical(f"Error budget '{budget.name}' exhausted: {budget.current_error_rate:.2f}%")
        
        # Create incident for budget exhaustion
        await self._create_budget_incident(budget, error_context)
    
    async def _trigger_budget_alert(self, budget: ErrorBudget, threshold: float, error_context: ErrorContext):
        """Trigger budget threshold alert"""
        self.logger.warning(f"Error budget '{budget.name}' alert: {budget.current_error_rate:.2f}% (threshold: {threshold}%)")
    
    async def _create_budget_incident(self, budget: ErrorBudget, error_context: ErrorContext):
        """Create incident for budget exhaustion"""
        incident_id = str(uuid4())
        
        incident = IncidentResponse(
            incident_id=incident_id,
            severity=ErrorSeverity.HIGH,
            title=f"Error Budget Exhausted: {budget.name}",
            description=f"Error budget '{budget.name}' has been exhausted with {budget.current_error_rate:.2f}% error rate",
            affected_services=[budget.name],
            impact_assessment={
                "error_rate": budget.current_error_rate,
                "threshold": budget.error_threshold,
                "budget_remaining": budget.budget_remaining
            }
        )
        
        self.active_incidents[incident_id] = incident
        self.metrics["incidents_created"] += 1
    
    # Background Services
    async def _error_correlation_service(self):
        """Background service for error correlation"""
        while self.running:
            try:
                # Get recent errors for correlation
                recent_errors = list(self.error_history)
                
                if len(recent_errors) > 1:
                    # Apply correlation rules
                    for rule in self.error_correlation_rules:
                        try:
                            await rule(recent_errors)
                        except Exception as e:
                            self.logger.error(f"Error correlation rule failed: {e}")
                
                await asyncio.sleep(60)  # Run every minute
                
            except Exception as e:
                self.logger.error(f"Error correlation service error: {e}")
                await asyncio.sleep(120)
    
    async def _circuit_breaker_monitor(self):
        """Monitor circuit breaker states"""
        while self.running:
            try:
                for name, breaker in self.circuit_breakers.items():
                    if breaker.state == CircuitState.OPEN:
                        # Check if recovery timeout has passed
                        if (breaker.last_failure_time and 
                            (datetime.now() - breaker.last_failure_time).total_seconds() >= breaker.recovery_timeout):
                            breaker.state = CircuitState.HALF_OPEN
                            breaker.half_open_calls = 0
                            self.logger.info(f"Circuit breaker '{name}' moved to HALF_OPEN state")
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Circuit breaker monitor error: {e}")
                await asyncio.sleep(60)
    
    async def _error_budget_monitor(self):
        """Monitor error budgets"""
        while self.running:
            try:
                current_time = datetime.now()
                
                for budget in self.error_budgets.values():
                    # Reset budget if period has passed
                    if (current_time - budget.last_reset) >= budget.budget_period:
                        budget.total_requests = 0
                        budget.error_requests = 0
                        budget.current_error_rate = 0.0
                        budget.budget_remaining = 100.0
                        budget.budget_exhausted = False
                        budget.alerts_triggered.clear()
                        budget.last_reset = current_time
                        budget.window_start = current_time
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Error budget monitor error: {e}")
                await asyncio.sleep(300)
    
    async def _incident_response_monitor(self):
        """Monitor incident responses"""
        while self.running:
            try:
                # Check for incident auto-resolution
                current_time = datetime.now()
                resolved_incidents = []
                
                for incident_id, incident in self.active_incidents.items():
                    # Auto-resolve old incidents (placeholder logic)
                    if (current_time - incident.created_at).total_seconds() > 3600:  # 1 hour
                        incident.status = "auto_resolved"
                        incident.resolved_at = current_time
                        resolved_incidents.append(incident_id)
                        self.metrics["incidents_resolved"] += 1
                
                # Remove resolved incidents
                for incident_id in resolved_incidents:
                    del self.active_incidents[incident_id]
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Incident response monitor error: {e}")
                await asyncio.sleep(300)
    
    async def _metrics_collector(self):
        """Collect error handling metrics"""
        while self.running:
            try:
                # Update circuit breaker metrics
                for name, breaker in self.circuit_breakers.items():
                    if breaker.state == CircuitState.OPEN:
                        self.metrics["circuit_breaker_trips"] += 1
                
                # Calculate derived metrics
                if self.metrics["total_errors"] > 0:
                    total_recoveries = self.metrics.get("total_recoveries", 0)
                    if total_recoveries > 0:
                        success_rate = (self.metrics.get("successful_recoveries", 0) / total_recoveries) * 100
                        self.metrics["recovery_success_rate"] = success_rate
                
                await asyncio.sleep(300)  # Collect every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Metrics collector error: {e}")
                await asyncio.sleep(300)
    
    # Public API Methods
    def register_error_handler(self, error_type: str, handler: Callable):
        """Register error handler for specific error type"""
        self.error_handlers[error_type].append(handler)
    
    def register_recovery_handler(self, strategy: RecoveryStrategy, handler: Callable):
        """Register custom recovery handler"""
        self.recovery_handlers[strategy] = handler
    
    def set_retry_config(self, component: str, config: RetryConfig):
        """Set retry configuration for component"""
        self.retry_configs[component] = config
    
    def add_circuit_breaker(self, name: str, config: Dict[str, Any]):
        """Add circuit breaker"""
        self.circuit_breakers[name] = CircuitBreaker(
            name=name,
            failure_threshold=config.get("failure_threshold", 5),
            recovery_timeout=config.get("recovery_timeout", 60),
            half_open_max_calls=config.get("half_open_max_calls", 3)
        )
    
    def add_error_budget(self, name: str, period_hours: int, error_threshold: float):
        """Add error budget"""
        self.error_budgets[name] = ErrorBudget(
            name=name,
            budget_period=timedelta(hours=period_hours),
            error_threshold=error_threshold
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get error handling statistics"""
        return {
            "running": self.running,
            "error_history_size": len(self.error_history),
            "active_incidents": len(self.active_incidents),
            "circuit_breakers": {
                name: {
                    "state": breaker.state.value,
                    "failure_count": breaker.failure_count,
                    "total_calls": breaker.total_calls,
                    "success_rate": (breaker.successful_calls / max(1, breaker.total_calls)) * 100
                }
                for name, breaker in self.circuit_breakers.items()
            },
            "error_budgets": {
                name: {
                    "current_error_rate": budget.current_error_rate,
                    "budget_remaining": budget.budget_remaining,
                    "budget_exhausted": budget.budget_exhausted,
                    "total_requests": budget.total_requests,
                    "error_requests": budget.error_requests
                }
                for name, budget in self.error_budgets.items()
            },
            "metrics": self.metrics.copy()
        }
    
    async def shutdown(self):
        """Shutdown the error handling system"""
        self.logger.info("Shutting down enhanced error handling system...")
        
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        self.logger.info("Enhanced error handling system shutdown complete")


async def create_enhanced_error_handler(config: Optional[Dict[str, Any]] = None) -> EnhancedErrorHandler:
    """Create and initialize enhanced error handler"""
    handler = EnhancedErrorHandler(config)
    await handler.initialize()
    return handler


if __name__ == "__main__":
    async def demo():
        """Demonstrate enhanced error handling system"""
        config = {
            "max_error_history": 1000,
            "circuit_breakers": {
                "karaoke_processing": {
                    "failure_threshold": 3,
                    "recovery_timeout": 30
                },
                "api_calls": {
                    "failure_threshold": 5,
                    "recovery_timeout": 60
                }
            },
            "error_budgets": {
                "global": {
                    "period_hours": 24,
                    "error_threshold": 1.0
                },
                "karaoke": {
                    "period_hours": 1,
                    "error_threshold": 5.0
                }
            }
        }
        
        handler = await create_enhanced_error_handler(config)
        
        try:
            # Simulate some errors
            test_errors = [
                ValueError("Invalid input parameter"),
                ConnectionError("Failed to connect to service"),
                TimeoutError("Operation timed out"),
                MemoryError("Out of memory")
            ]
            
            for i, error in enumerate(test_errors):
                await handler.handle_error(
                    error,
                    context={"operation": "test", "attempt": i + 1},
                    workflow_id="test_workflow",
                    execution_id="test_execution",
                    component="test_component"
                )
            
            # Get statistics
            stats = handler.get_statistics()
            print("Enhanced Error Handling System Status:")
            print(f"  Running: {stats['running']}")
            print(f"  Error History Size: {stats['error_history_size']}")
            print(f"  Active Incidents: {stats['active_incidents']}")
            print(f"  Circuit Breakers: {len(stats['circuit_breakers'])}")
            print(f"  Error Budgets: {len(stats['error_budgets'])}")
            print(f"  Total Errors: {stats['metrics']['total_errors']}")
            print(f"  Recovery Success Rate: {stats['metrics']['recovery_success_rate']:.1f}%")
            
            print("\nEnhanced error handling system demonstration completed!")
            
        finally:
            await handler.shutdown()
    
    asyncio.run(demo())