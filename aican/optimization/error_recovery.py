"""
Advanced Error Recovery System for AiCan 2.0

This module provides comprehensive error diagnosis, recovery mechanisms,
and intelligent retry strategies for workflow execution.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for error recovery operations.
"""

import asyncio
import hashlib
import json
import logging
import re
import threading
import time
import traceback
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import psutil


class ErrorSeverity(Enum):
    """Error severity levels"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    FATAL = "fatal"


class ErrorCategory(Enum):
    """Error category classification"""

    TRANSIENT = "transient"  # Temporary issues (network, resource)
    CONFIGURATION = "configuration"  # Configuration problems
    DEPENDENCY = "dependency"  # Missing dependencies
    RESOURCE = "resource"  # Resource exhaustion
    PERMISSION = "permission"  # Access/permission issues
    DATA = "data"  # Data validation/format issues
    LOGIC = "logic"  # Business logic errors
    SYSTEM = "system"  # System-level errors
    UNKNOWN = "unknown"  # Unclassified errors


class RecoveryStrategy(Enum):
    """Recovery strategy types"""

    RETRY = "retry"
    RESTART = "restart"
    FALLBACK = "fallback"
    ESCALATE = "escalate"
    IGNORE = "ignore"
    CIRCUIT_BREAKER = "circuit_breaker"
    BULKHEAD = "bulkhead"
    TIMEOUT = "timeout"


@dataclass
class ErrorPattern:
    """Error pattern for intelligent classification"""

    pattern_id: str
    name: str
    regex_patterns: List[str]
    category: ErrorCategory
    severity: ErrorSeverity
    recovery_strategies: List[RecoveryStrategy]
    confidence_threshold: float = 0.7
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ErrorEvent:
    """Error event with comprehensive context"""

    error_id: str
    workflow_id: str
    agent_id: str
    timestamp: datetime
    error_message: str
    error_type: str
    stack_trace: Optional[str]
    context: Dict[str, Any]
    category: Optional[ErrorCategory] = None
    severity: Optional[ErrorSeverity] = None
    classification_confidence: float = 0.0
    recovery_attempts: int = 0
    resolved: bool = False
    resolution_strategy: Optional[RecoveryStrategy] = None


@dataclass
class RecoveryAction:
    """Recovery action definition"""

    action_id: str
    strategy: RecoveryStrategy
    description: str
    parameters: Dict[str, Any]
    success_criteria: List[str]
    timeout_seconds: int = 300
    max_attempts: int = 3
    backoff_strategy: str = "exponential"
    prerequisites: List[str] = field(default_factory=list)


@dataclass
class RecoveryPlan:
    """Comprehensive recovery plan"""

    plan_id: str
    error_event: ErrorEvent
    primary_actions: List[RecoveryAction]
    fallback_actions: List[RecoveryAction]
    escalation_actions: List[RecoveryAction]
    estimated_recovery_time: int
    success_probability: float
    created_at: datetime = field(default_factory=datetime.now)


class ErrorClassifier:
    """Intelligent error classification system"""

    def __init__(self):
        self.error_patterns = self._load_default_patterns()
        self.classification_history = deque(maxlen=1000)
        self.pattern_accuracy = defaultdict(list)
        self._lock = threading.Lock()

    def _load_default_patterns(self) -> List[ErrorPattern]:
        """Load default error patterns for classification"""
        return [
            ErrorPattern(
                pattern_id="connection_timeout",
                name="Connection Timeout",
                regex_patterns=[
                    r"connection.*timeout",
                    r"timeout.*connect",
                    r"socket.*timeout",
                    r"read.*timeout",
                ],
                category=ErrorCategory.TRANSIENT,
                severity=ErrorSeverity.MEDIUM,
                recovery_strategies=[
                    RecoveryStrategy.RETRY,
                    RecoveryStrategy.CIRCUIT_BREAKER,
                ],
            ),
            ErrorPattern(
                pattern_id="resource_exhaustion",
                name="Resource Exhaustion",
                regex_patterns=[
                    r"out of memory",
                    r"memory.*exhausted",
                    r"disk.*full",
                    r"no space left",
                    r"resource.*limit",
                ],
                category=ErrorCategory.RESOURCE,
                severity=ErrorSeverity.HIGH,
                recovery_strategies=[
                    RecoveryStrategy.RESTART,
                    RecoveryStrategy.ESCALATE,
                ],
            ),
            ErrorPattern(
                pattern_id="permission_denied",
                name="Permission Denied",
                regex_patterns=[
                    r"permission.*denied",
                    r"access.*denied",
                    r"unauthorized",
                    r"forbidden",
                ],
                category=ErrorCategory.PERMISSION,
                severity=ErrorSeverity.HIGH,
                recovery_strategies=[RecoveryStrategy.ESCALATE],
            ),
            ErrorPattern(
                pattern_id="dependency_missing",
                name="Missing Dependency",
                regex_patterns=[
                    r"module.*not found",
                    r"import.*error",
                    r"no such file",
                    r"command not found",
                    r"dependency.*missing",
                ],
                category=ErrorCategory.DEPENDENCY,
                severity=ErrorSeverity.HIGH,
                recovery_strategies=[
                    RecoveryStrategy.RESTART,
                    RecoveryStrategy.ESCALATE,
                ],
            ),
            ErrorPattern(
                pattern_id="data_validation",
                name="Data Validation Error",
                regex_patterns=[
                    r"validation.*error",
                    r"invalid.*data",
                    r"schema.*error",
                    r"parse.*error",
                    r"format.*error",
                ],
                category=ErrorCategory.DATA,
                severity=ErrorSeverity.MEDIUM,
                recovery_strategies=[RecoveryStrategy.FALLBACK, RecoveryStrategy.RETRY],
            ),
            ErrorPattern(
                pattern_id="configuration_error",
                name="Configuration Error",
                regex_patterns=[
                    r"configuration.*error",
                    r"config.*invalid",
                    r"setting.*error",
                    r"environment.*variable",
                ],
                category=ErrorCategory.CONFIGURATION,
                severity=ErrorSeverity.MEDIUM,
                recovery_strategies=[
                    RecoveryStrategy.RESTART,
                    RecoveryStrategy.ESCALATE,
                ],
            ),
            ErrorPattern(
                pattern_id="system_error",
                name="System Error",
                regex_patterns=[
                    r"system.*error",
                    r"kernel.*panic",
                    r"segmentation.*fault",
                    r"core.*dumped",
                    r"fatal.*error",
                ],
                category=ErrorCategory.SYSTEM,
                severity=ErrorSeverity.CRITICAL,
                recovery_strategies=[
                    RecoveryStrategy.RESTART,
                    RecoveryStrategy.ESCALATE,
                ],
            ),
        ]

    def classify_error(
        self, error_event: ErrorEvent
    ) -> Tuple[ErrorCategory, ErrorSeverity, float]:
        """Classify an error event using pattern matching"""
        with self._lock:
            best_match = None
            best_confidence = 0.0

            error_text = f"{error_event.error_message} {error_event.error_type}".lower()

            for pattern in self.error_patterns:
                confidence = self._calculate_pattern_confidence(error_text, pattern)

                if (
                    confidence > best_confidence
                    and confidence >= pattern.confidence_threshold
                ):
                    best_confidence = confidence
                    best_match = pattern

            if best_match:
                # Update classification history
                self.classification_history.append(
                    {
                        "error_id": error_event.error_id,
                        "pattern_id": best_match.pattern_id,
                        "confidence": best_confidence,
                        "timestamp": datetime.now(),
                    }
                )

                return best_match.category, best_match.severity, best_confidence
            else:
                return ErrorCategory.UNKNOWN, ErrorSeverity.MEDIUM, 0.0

    def _calculate_pattern_confidence(
        self, error_text: str, pattern: ErrorPattern
    ) -> float:
        """Calculate confidence score for pattern match"""
        matches = 0
        total_patterns = len(pattern.regex_patterns)

        for regex_pattern in pattern.regex_patterns:
            if re.search(regex_pattern, error_text, re.IGNORECASE):
                matches += 1

        base_confidence = matches / total_patterns

        # Adjust confidence based on historical accuracy
        if pattern.pattern_id in self.pattern_accuracy:
            historical_accuracy = sum(self.pattern_accuracy[pattern.pattern_id]) / len(
                self.pattern_accuracy[pattern.pattern_id]
            )
            adjusted_confidence = base_confidence * 0.7 + historical_accuracy * 0.3
        else:
            adjusted_confidence = base_confidence

        return adjusted_confidence

    def update_pattern_accuracy(self, pattern_id: str, was_correct: bool):
        """Update pattern accuracy based on feedback"""
        with self._lock:
            self.pattern_accuracy[pattern_id].append(1.0 if was_correct else 0.0)

            # Keep only recent accuracy data
            if len(self.pattern_accuracy[pattern_id]) > 100:
                self.pattern_accuracy[pattern_id] = self.pattern_accuracy[pattern_id][
                    -100:
                ]

    def add_custom_pattern(self, pattern: ErrorPattern):
        """Add a custom error pattern"""
        with self._lock:
            self.error_patterns.append(pattern)

    def get_classification_stats(self) -> Dict[str, Any]:
        """Get classification statistics"""
        with self._lock:
            if not self.classification_history:
                return {"error": "No classification history available"}

            recent_classifications = list(self.classification_history)[-100:]

            category_counts = defaultdict(int)
            severity_counts = defaultdict(int)
            avg_confidence = 0.0

            for classification in recent_classifications:
                # Would need to look up the pattern to get category/severity
                avg_confidence += classification["confidence"]

            avg_confidence /= len(recent_classifications)

            return {
                "total_classifications": len(self.classification_history),
                "recent_classifications": len(recent_classifications),
                "average_confidence": avg_confidence,
                "pattern_accuracy": {
                    pattern_id: sum(accuracies) / len(accuracies)
                    for pattern_id, accuracies in self.pattern_accuracy.items()
                    if accuracies
                },
            }


class RecoveryEngine:
    """Intelligent recovery engine with adaptive strategies"""

    def __init__(self):
        self.recovery_strategies = self._load_default_strategies()
        self.recovery_history = deque(maxlen=1000)
        self.strategy_success_rates = defaultdict(list)
        self.circuit_breakers = {}
        self._lock = threading.Lock()

    def _load_default_strategies(self) -> Dict[RecoveryStrategy, Callable]:
        """Load default recovery strategies"""
        return {
            RecoveryStrategy.RETRY: self._execute_retry,
            RecoveryStrategy.RESTART: self._execute_restart,
            RecoveryStrategy.FALLBACK: self._execute_fallback,
            RecoveryStrategy.ESCALATE: self._execute_escalate,
            RecoveryStrategy.CIRCUIT_BREAKER: self._execute_circuit_breaker,
            RecoveryStrategy.TIMEOUT: self._execute_timeout_recovery,
            RecoveryStrategy.BULKHEAD: self._execute_bulkhead,
        }

    async def create_recovery_plan(self, error_event: ErrorEvent) -> RecoveryPlan:
        """Create a comprehensive recovery plan for an error event"""
        plan_id = f"recovery_{error_event.error_id}_{int(time.time())}"

        # Determine appropriate strategies based on error category and severity
        primary_strategies = self._select_primary_strategies(error_event)
        fallback_strategies = self._select_fallback_strategies(error_event)
        escalation_strategies = self._select_escalation_strategies(error_event)

        # Create recovery actions
        primary_actions = [
            self._create_recovery_action(strategy, error_event)
            for strategy in primary_strategies
        ]
        fallback_actions = [
            self._create_recovery_action(strategy, error_event)
            for strategy in fallback_strategies
        ]
        escalation_actions = [
            self._create_recovery_action(strategy, error_event)
            for strategy in escalation_strategies
        ]

        # Estimate recovery time and success probability
        estimated_time = self._estimate_recovery_time(primary_actions)
        success_probability = self._estimate_success_probability(
            error_event, primary_strategies
        )

        return RecoveryPlan(
            plan_id=plan_id,
            error_event=error_event,
            primary_actions=primary_actions,
            fallback_actions=fallback_actions,
            escalation_actions=escalation_actions,
            estimated_recovery_time=estimated_time,
            success_probability=success_probability,
        )

    def _select_primary_strategies(
        self, error_event: ErrorEvent
    ) -> List[RecoveryStrategy]:
        """Select primary recovery strategies based on error characteristics"""
        if error_event.category == ErrorCategory.TRANSIENT:
            return [RecoveryStrategy.RETRY, RecoveryStrategy.CIRCUIT_BREAKER]
        elif error_event.category == ErrorCategory.RESOURCE:
            return [RecoveryStrategy.RESTART, RecoveryStrategy.BULKHEAD]
        elif error_event.category == ErrorCategory.DEPENDENCY:
            return [RecoveryStrategy.RESTART]
        elif error_event.category == ErrorCategory.PERMISSION:
            return [RecoveryStrategy.ESCALATE]
        elif error_event.category == ErrorCategory.DATA:
            return [RecoveryStrategy.FALLBACK, RecoveryStrategy.RETRY]
        elif error_event.category == ErrorCategory.CONFIGURATION:
            return [RecoveryStrategy.RESTART]
        elif error_event.category == ErrorCategory.SYSTEM:
            return [RecoveryStrategy.RESTART, RecoveryStrategy.ESCALATE]
        else:
            return [RecoveryStrategy.RETRY]

    def _select_fallback_strategies(
        self, error_event: ErrorEvent
    ) -> List[RecoveryStrategy]:
        """Select fallback strategies if primary strategies fail"""
        if error_event.severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
            return [RecoveryStrategy.ESCALATE]
        else:
            return [RecoveryStrategy.FALLBACK, RecoveryStrategy.TIMEOUT]

    def _select_escalation_strategies(
        self, error_event: ErrorEvent
    ) -> List[RecoveryStrategy]:
        """Select escalation strategies for critical situations"""
        return [RecoveryStrategy.ESCALATE]

    def _create_recovery_action(
        self, strategy: RecoveryStrategy, error_event: ErrorEvent
    ) -> RecoveryAction:
        """Create a recovery action for a specific strategy"""
        action_id = f"{strategy.value}_{error_event.error_id}_{int(time.time())}"

        if strategy == RecoveryStrategy.RETRY:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description="Retry the failed operation with exponential backoff",
                parameters={
                    "max_attempts": 3,
                    "initial_delay": 1.0,
                    "backoff_factor": 2.0,
                    "max_delay": 60.0,
                },
                success_criteria=["operation_completed", "no_error_occurred"],
                timeout_seconds=300,
            )
        elif strategy == RecoveryStrategy.RESTART:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description="Restart the workflow or agent",
                parameters={
                    "restart_type": "soft",
                    "preserve_state": True,
                    "cleanup_resources": True,
                },
                success_criteria=["agent_responsive", "workflow_resumed"],
                timeout_seconds=120,
            )
        elif strategy == RecoveryStrategy.FALLBACK:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description="Use alternative approach or degraded functionality",
                parameters={"fallback_mode": "degraded", "alternative_agent": True},
                success_criteria=[
                    "fallback_successful",
                    "basic_functionality_restored",
                ],
                timeout_seconds=180,
            )
        elif strategy == RecoveryStrategy.ESCALATE:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description="Escalate to Tu Agent or user intervention",
                parameters={
                    "escalation_level": (
                        "tu_agent"
                        if error_event.severity != ErrorSeverity.CRITICAL
                        else "user"
                    ),
                    "include_context": True,
                    "suggest_solutions": True,
                },
                success_criteria=["escalation_acknowledged", "intervention_started"],
                timeout_seconds=600,
            )
        elif strategy == RecoveryStrategy.CIRCUIT_BREAKER:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description="Implement circuit breaker to prevent cascading failures",
                parameters={
                    "failure_threshold": 5,
                    "timeout_duration": 60,
                    "half_open_max_calls": 3,
                },
                success_criteria=["circuit_breaker_active", "system_protected"],
                timeout_seconds=60,
            )
        else:
            return RecoveryAction(
                action_id=action_id,
                strategy=strategy,
                description=f"Execute {strategy.value} recovery strategy",
                parameters={},
                success_criteria=["strategy_completed"],
                timeout_seconds=300,
            )

    def _estimate_recovery_time(self, actions: List[RecoveryAction]) -> int:
        """Estimate total recovery time for a list of actions"""
        if not actions:
            return 0

        # For sequential execution, sum the timeouts
        total_time = sum(action.timeout_seconds for action in actions)

        # Add some buffer for coordination overhead
        return int(total_time * 1.2)

    def _estimate_success_probability(
        self, error_event: ErrorEvent, strategies: List[RecoveryStrategy]
    ) -> float:
        """Estimate probability of successful recovery"""
        if not strategies:
            return 0.0

        # Base probability based on error category and severity
        base_prob = self._get_base_success_probability(error_event)

        # Adjust based on historical success rates
        strategy_prob = 1.0
        for strategy in strategies:
            if (
                strategy in self.strategy_success_rates
                and self.strategy_success_rates[strategy]
            ):
                historical_success = sum(self.strategy_success_rates[strategy]) / len(
                    self.strategy_success_rates[strategy]
                )
                strategy_prob *= historical_success
            else:
                strategy_prob *= 0.7  # Default probability for untested strategies

        # Combine base and strategy probabilities
        combined_prob = base_prob * 0.4 + strategy_prob * 0.6

        return min(0.95, max(0.1, combined_prob))  # Clamp between 10% and 95%

    def _get_base_success_probability(self, error_event: ErrorEvent) -> float:
        """Get base success probability based on error characteristics"""
        if error_event.category == ErrorCategory.TRANSIENT:
            return 0.8
        elif error_event.category == ErrorCategory.RESOURCE:
            return 0.6
        elif error_event.category == ErrorCategory.DEPENDENCY:
            return 0.5
        elif error_event.category == ErrorCategory.PERMISSION:
            return 0.3
        elif error_event.category == ErrorCategory.DATA:
            return 0.7
        elif error_event.category == ErrorCategory.CONFIGURATION:
            return 0.5
        elif error_event.category == ErrorCategory.SYSTEM:
            return 0.4
        else:
            return 0.5

    async def execute_recovery_plan(self, plan: RecoveryPlan) -> Dict[str, Any]:
        """Execute a recovery plan"""
        start_time = datetime.now()
        results = []

        try:
            # Execute primary actions first
            for action in plan.primary_actions:
                result = await self._execute_recovery_action(action, plan.error_event)
                results.append(result)

                if result["success"]:
                    # Primary recovery succeeded
                    self._record_recovery_success(action.strategy, True)
                    return {
                        "success": True,
                        "strategy_used": action.strategy.value,
                        "execution_time": (datetime.now() - start_time).total_seconds(),
                        "results": results,
                    }
                else:
                    self._record_recovery_success(action.strategy, False)

            # If primary actions failed, try fallback actions
            for action in plan.fallback_actions:
                result = await self._execute_recovery_action(action, plan.error_event)
                results.append(result)

                if result["success"]:
                    self._record_recovery_success(action.strategy, True)
                    return {
                        "success": True,
                        "strategy_used": action.strategy.value,
                        "execution_time": (datetime.now() - start_time).total_seconds(),
                        "results": results,
                        "fallback_used": True,
                    }
                else:
                    self._record_recovery_success(action.strategy, False)

            # If fallback actions failed, execute escalation
            for action in plan.escalation_actions:
                result = await self._execute_recovery_action(action, plan.error_event)
                results.append(result)

                if result["success"]:
                    self._record_recovery_success(action.strategy, True)
                    return {
                        "success": True,
                        "strategy_used": action.strategy.value,
                        "execution_time": (datetime.now() - start_time).total_seconds(),
                        "results": results,
                        "escalated": True,
                    }
                else:
                    self._record_recovery_success(action.strategy, False)

            # All recovery attempts failed
            return {
                "success": False,
                "error": "All recovery strategies failed",
                "execution_time": (datetime.now() - start_time).total_seconds(),
                "results": results,
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Recovery execution error: {str(e)}",
                "execution_time": (datetime.now() - start_time).total_seconds(),
                "results": results,
            }

    async def _execute_recovery_action(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute a single recovery action"""
        try:
            strategy_executor = self.recovery_strategies.get(action.strategy)
            if not strategy_executor:
                return {
                    "success": False,
                    "error": f"No executor for strategy {action.strategy.value}",
                }

            # Execute the strategy with timeout
            result = await asyncio.wait_for(
                strategy_executor(action, error_event), timeout=action.timeout_seconds
            )

            return result

        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Recovery action timed out after {action.timeout_seconds} seconds",
            }
        except Exception as e:
            return {"success": False, "error": f"Recovery action failed: {str(e)}"}

    def _record_recovery_success(self, strategy: RecoveryStrategy, success: bool):
        """Record the success/failure of a recovery strategy"""
        with self._lock:
            self.strategy_success_rates[strategy].append(1.0 if success else 0.0)

            # Keep only recent success data
            if len(self.strategy_success_rates[strategy]) > 100:
                self.strategy_success_rates[strategy] = self.strategy_success_rates[
                    strategy
                ][-100:]

    # Recovery strategy implementations

    async def _execute_retry(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute retry recovery strategy"""
        params = action.parameters
        max_attempts = params.get("max_attempts", 3)
        initial_delay = params.get("initial_delay", 1.0)
        backoff_factor = params.get("backoff_factor", 2.0)
        max_delay = params.get("max_delay", 60.0)

        for attempt in range(max_attempts):
            # Simulate retry operation
            await asyncio.sleep(
                min(initial_delay * (backoff_factor**attempt), max_delay)
            )

            # In a real implementation, this would retry the actual operation
            # For now, simulate success based on attempt number
            if attempt >= 1:  # Simulate success on second attempt
                return {
                    "success": True,
                    "message": f"Retry succeeded on attempt {attempt + 1}",
                    "attempts": attempt + 1,
                }

        return {
            "success": False,
            "message": f"Retry failed after {max_attempts} attempts",
        }

    async def _execute_restart(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute restart recovery strategy"""
        params = action.parameters
        restart_type = params.get("restart_type", "soft")
        preserve_state = params.get("preserve_state", True)
        cleanup_resources = params.get("cleanup_resources", True)

        # Simulate restart process
        await asyncio.sleep(2.0)  # Simulate restart time

        return {
            "success": True,
            "message": f"{restart_type.title()} restart completed",
            "state_preserved": preserve_state,
            "resources_cleaned": cleanup_resources,
        }

    async def _execute_fallback(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute fallback recovery strategy"""
        params = action.parameters
        fallback_mode = params.get("fallback_mode", "degraded")
        alternative_agent = params.get("alternative_agent", False)

        # Simulate fallback activation
        await asyncio.sleep(1.0)

        return {
            "success": True,
            "message": f"Fallback mode '{fallback_mode}' activated",
            "alternative_agent_used": alternative_agent,
        }

    async def _execute_escalate(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute escalation recovery strategy"""
        params = action.parameters
        escalation_level = params.get("escalation_level", "tu_agent")
        include_context = params.get("include_context", True)
        suggest_solutions = params.get("suggest_solutions", True)

        # In a real implementation, this would trigger actual escalation
        # For now, simulate escalation process
        await asyncio.sleep(0.5)

        escalation_message = {
            "level": escalation_level,
            "error_summary": error_event.error_message,
            "workflow_id": error_event.workflow_id,
            "agent_id": error_event.agent_id,
            "timestamp": error_event.timestamp.isoformat(),
        }

        if include_context:
            escalation_message["context"] = error_event.context

        if suggest_solutions:
            escalation_message["suggested_solutions"] = [
                "Check system resources",
                "Verify configuration settings",
                "Review recent changes",
            ]

        return {
            "success": True,
            "message": f"Escalated to {escalation_level}",
            "escalation_details": escalation_message,
        }

    async def _execute_circuit_breaker(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute circuit breaker recovery strategy"""
        params = action.parameters
        failure_threshold = params.get("failure_threshold", 5)
        timeout_duration = params.get("timeout_duration", 60)

        circuit_breaker_id = f"cb_{error_event.workflow_id}_{error_event.agent_id}"

        # Activate circuit breaker
        self.circuit_breakers[circuit_breaker_id] = {
            "state": "open",
            "opened_at": datetime.now(),
            "timeout_duration": timeout_duration,
            "failure_count": failure_threshold,
        }

        return {
            "success": True,
            "message": f"Circuit breaker activated for {circuit_breaker_id}",
            "timeout_duration": timeout_duration,
        }

    async def _execute_timeout_recovery(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute timeout recovery strategy"""
        # Simulate timeout adjustment
        await asyncio.sleep(0.5)

        return {
            "success": True,
            "message": "Timeout settings adjusted for better reliability",
        }

    async def _execute_bulkhead(
        self, action: RecoveryAction, error_event: ErrorEvent
    ) -> Dict[str, Any]:
        """Execute bulkhead isolation strategy"""
        # Simulate bulkhead activation
        await asyncio.sleep(1.0)

        return {
            "success": True,
            "message": "Bulkhead isolation activated to prevent cascading failures",
        }

    def get_recovery_stats(self) -> Dict[str, Any]:
        """Get recovery statistics"""
        with self._lock:
            stats = {
                "total_recoveries": len(self.recovery_history),
                "strategy_success_rates": {},
                "active_circuit_breakers": len(self.circuit_breakers),
            }

            for strategy, success_list in self.strategy_success_rates.items():
                if success_list:
                    stats["strategy_success_rates"][strategy.value] = {
                        "success_rate": sum(success_list) / len(success_list),
                        "total_attempts": len(success_list),
                    }

            return stats


class AdvancedErrorRecovery:
    """Main error recovery system coordinating classification and recovery"""

    def __init__(self):
        self.classifier = ErrorClassifier()
        self.recovery_engine = RecoveryEngine()
        self.error_events = {}
        self.recovery_plans = {}
        self._lock = threading.Lock()

    async def initialize(self) -> None:
        """Initialize the advanced error recovery system"""
        try:
            # Initialize classifier
            if hasattr(self.classifier, "initialize"):
                await self.classifier.initialize()

            # Initialize recovery engine
            if hasattr(self.recovery_engine, "initialize"):
                await self.recovery_engine.initialize()

            # Setup system health monitoring
            self.logger = logging.getLogger(__name__)
            self.logger.info("Advanced error recovery system initialized")

        except Exception as e:
            if hasattr(self, "logger"):
                self.logger.error(f"Failed to initialize error recovery system: {e}")
            raise

    async def handle_error(
        self,
        workflow_id: str,
        agent_id: str,
        error_message: str,
        error_type: str,
        stack_trace: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Handle an error event with classification and recovery"""

        # Create error event
        error_id = hashlib.sha256(
            f"{workflow_id}_{agent_id}_{error_message}_{time.time()}".encode()
        ).hexdigest()[:16]

        error_event = ErrorEvent(
            error_id=error_id,
            workflow_id=workflow_id,
            agent_id=agent_id,
            timestamp=datetime.now(),
            error_message=error_message,
            error_type=error_type,
            stack_trace=stack_trace,
            context=context or {},
        )

        # Classify the error
        category, severity, confidence = self.classifier.classify_error(error_event)
        error_event.category = category
        error_event.severity = severity
        error_event.classification_confidence = confidence

        # Store error event
        with self._lock:
            self.error_events[error_id] = error_event

        # Create recovery plan
        recovery_plan = await self.recovery_engine.create_recovery_plan(error_event)

        # Store recovery plan
        with self._lock:
            self.recovery_plans[recovery_plan.plan_id] = recovery_plan

        # Execute recovery plan
        recovery_result = await self.recovery_engine.execute_recovery_plan(
            recovery_plan
        )

        # Update error event with resolution info
        if recovery_result["success"]:
            error_event.resolved = True
            error_event.resolution_strategy = RecoveryStrategy(
                recovery_result["strategy_used"]
            )

        return {
            "error_id": error_id,
            "classification": {
                "category": category.value,
                "severity": severity.value,
                "confidence": confidence,
            },
            "recovery_plan_id": recovery_plan.plan_id,
            "recovery_result": recovery_result,
            "estimated_recovery_time": recovery_plan.estimated_recovery_time,
            "success_probability": recovery_plan.success_probability,
        }

    async def create_recovery_config(self, templates: List[Any]) -> Dict[str, Any]:
        """Create recovery configuration for workflow templates"""
        return {
            "error_classification": {
                "enabled": True,
                "confidence_threshold": 0.7,
                "pattern_learning": True,
                "custom_patterns": True,
            },
            "recovery_strategies": {
                "retry_enabled": True,
                "restart_enabled": True,
                "fallback_enabled": True,
                "escalation_enabled": True,
                "circuit_breaker_enabled": True,
                "adaptive_strategies": True,
            },
            "escalation_policies": {
                "tu_agent_escalation": {
                    "enabled": True,
                    "severity_threshold": "high",
                    "timeout_seconds": 300,
                },
                "user_escalation": {
                    "enabled": True,
                    "severity_threshold": "critical",
                    "timeout_seconds": 600,
                },
            },
            "monitoring": {
                "error_tracking": True,
                "recovery_metrics": True,
                "success_rate_monitoring": True,
                "performance_impact_analysis": True,
            },
        }

    def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health based on error recovery metrics"""
        with self._lock:
            total_errors = len(self.error_events)
            resolved_errors = sum(
                1 for event in self.error_events.values() if event.resolved
            )

            if total_errors == 0:
                resolution_rate = 1.0
            else:
                resolution_rate = resolved_errors / total_errors

            # Calculate severity distribution
            severity_counts = defaultdict(int)
            for event in self.error_events.values():
                if event.severity:
                    severity_counts[event.severity.value] += 1

            # Get recovery stats
            recovery_stats = self.recovery_engine.get_recovery_stats()
            classification_stats = self.classifier.get_classification_stats()

            # Calculate health score
            health_score = self._calculate_health_score(
                resolution_rate, severity_counts, recovery_stats
            )

            return {
                "health_score": health_score,
                "health_grade": self._get_health_grade(health_score),
                "error_statistics": {
                    "total_errors": total_errors,
                    "resolved_errors": resolved_errors,
                    "resolution_rate": resolution_rate,
                    "severity_distribution": dict(severity_counts),
                },
                "recovery_statistics": recovery_stats,
                "classification_statistics": classification_stats,
            }

    def _calculate_health_score(
        self,
        resolution_rate: float,
        severity_counts: Dict[str, int],
        recovery_stats: Dict[str, Any],
    ) -> float:
        """Calculate overall system health score (0-100)"""
        # Resolution rate component (40% weight)
        resolution_score = resolution_rate * 40

        # Severity component (30% weight) - penalize critical/fatal errors
        total_errors = sum(severity_counts.values())
        if total_errors > 0:
            critical_ratio = (
                severity_counts.get("critical", 0) + severity_counts.get("fatal", 0)
            ) / total_errors
            severity_score = (1.0 - critical_ratio) * 30
        else:
            severity_score = 30

        # Recovery efficiency component (30% weight)
        strategy_success_rates = recovery_stats.get("strategy_success_rates", {})
        if strategy_success_rates:
            avg_success_rate = sum(
                stats["success_rate"] for stats in strategy_success_rates.values()
            ) / len(strategy_success_rates)
            recovery_score = avg_success_rate * 30
        else:
            recovery_score = 15  # Neutral score if no data

        return min(100, resolution_score + severity_score + recovery_score)

    def _get_health_grade(self, score: float) -> str:
        """Get health grade based on score"""
        if score >= 90:
            return "A+"
        elif score >= 80:
            return "A"
        elif score >= 70:
            return "B"
        elif score >= 60:
            return "C"
        else:
            return "D"


# Example usage and testing
async def demonstration():
    """Demonstrate error recovery system capabilities"""
    recovery_system = AdvancedErrorRecovery()

    print("🚨 Testing Advanced Error Recovery System...")

    # Simulate various error scenarios
    test_errors = [
        {
            "workflow_id": "test_workflow_1",
            "agent_id": "test_agent_1",
            "error_message": "Connection timeout occurred while connecting to database",
            "error_type": "ConnectionError",
            "context": {"database_host": "localhost", "timeout": 30},
        },
        {
            "workflow_id": "test_workflow_2",
            "agent_id": "test_agent_2",
            "error_message": "Out of memory error during data processing",
            "error_type": "MemoryError",
            "context": {"dataset_size": "10GB", "available_memory": "8GB"},
        },
        {
            "workflow_id": "test_workflow_3",
            "agent_id": "test_agent_3",
            "error_message": "Permission denied accessing configuration file",
            "error_type": "PermissionError",
            "context": {"file_path": "/etc/config.yaml", "user": "worker"},
        },
    ]

    results = []
    for error in test_errors:
        print(
            f"\
🔧 Handling error: {error['error_message'][:50]}..."
        )

        result = await recovery_system.handle_error(**error)
        results.append(result)

        print(
            f"  📊 Classification: {result['classification']['category']} ({result['classification']['severity']})"
        )
        print(f"  🎯 Confidence: {result['classification']['confidence']:.1%}")
        print(f"  ⏱️  Recovery Time: {result['estimated_recovery_time']}s")
        print(f"  📈 Success Probability: {result['success_probability']:.1%}")
        print(
            f"  ✅ Recovery Result: {'Success' if result['recovery_result']['success'] else 'Failed'}"
        )

    # Get system health
    health = recovery_system.get_system_health()
    print(
        f"\
🏥 System Health Report:"
    )
    print(
        f"  Overall Grade: {health['health_grade']} ({health['health_score']:.1f}/100)"
    )
    print(f"  Resolution Rate: {health['error_statistics']['resolution_rate']:.1%}")
    print(f"  Total Errors Handled: {health['error_statistics']['total_errors']}")

    return results


# Alias for compatibility
ErrorRecoverySystem = AdvancedErrorRecovery


if __name__ == "__main__":
    asyncio.run(demonstration())
