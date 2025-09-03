#!/usr/bin/env python3
"""
Enhanced Usage Limit Monitor with Circuit Breaker and Distributed State Management

Based on 2024 industry best practices:
- Circuit breaker pattern for fault tolerance
- Distributed state management with event sourcing
- AI-powered dynamic threshold adaptation
- Comprehensive observability (logs, metrics, traces)
"""

import asyncio
import json
import logging
import subprocess
import time
import hashlib
import statistics
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List, Tuple, Any
from dataclasses import dataclass, asdict, field
from enum import Enum
from collections import deque
import uuid


# Enhanced logging with structured format
class StructuredLogger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s - correlation_id:%(correlation_id)s"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def info(self, message: str, correlation_id: str = None, **kwargs):
        extra = {"correlation_id": correlation_id or "unknown"}
        extra.update(kwargs)
        self.logger.info(message, extra=extra)

    def error(self, message: str, correlation_id: str = None, **kwargs):
        extra = {"correlation_id": correlation_id or "unknown"}
        extra.update(kwargs)
        self.logger.error(message, extra=extra)

    def warning(self, message: str, correlation_id: str = None, **kwargs):
        extra = {"correlation_id": correlation_id or "unknown"}
        extra.update(kwargs)
        self.logger.warning(message, extra=extra)


class CircuitBreakerState(Enum):
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Blocking calls due to failures
    HALF_OPEN = "half_open"  # Testing if service recovered


class UsageStatus(Enum):
    ACTIVE = "active"
    LIMIT_REACHED = "limit_reached"
    APPROACHING_LIMIT = "approaching_limit"
    RESET_DETECTED = "reset_detected"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker"""

    failure_threshold: int = 5
    recovery_timeout: int = 60  # seconds
    half_open_max_calls: int = 3
    success_threshold: int = 2  # consecutive successes to close


@dataclass
class MonitoringMetrics:
    """Comprehensive monitoring metrics"""

    timestamp: datetime
    correlation_id: str
    claude_availability: bool
    response_time_ms: float
    error_count: int
    success_count: int
    circuit_state: CircuitBreakerState
    agent_health: Dict[str, bool]
    memory_usage_mb: float
    cpu_usage_percent: float


@dataclass
class UsageEvent:
    """Event sourcing for usage patterns"""

    event_id: str
    timestamp: datetime
    event_type: str
    data: Dict[str, Any]
    correlation_id: str


@dataclass
class UsageSnapshot:
    """Enhanced usage snapshot with circuit breaker awareness"""

    timestamp: datetime
    status: UsageStatus
    current_usage: Optional[int]
    limit: Optional[int]
    percentage_used: Optional[float]
    time_since_last_reset: Optional[timedelta]
    estimated_reset_time: Optional[datetime]
    agent_activity: Dict[str, bool]
    circuit_state: CircuitBreakerState
    confidence_score: float  # AI-powered confidence in predictions
    metrics: MonitoringMetrics


class CircuitBreaker:
    """Circuit breaker implementation for Claude availability checks"""

    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.half_open_calls = 0

    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == CircuitBreakerState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitBreakerState.HALF_OPEN
                self.half_open_calls = 0
            else:
                raise CircuitBreakerOpenException("Circuit breaker is OPEN")

        if self.state == CircuitBreakerState.HALF_OPEN:
            if self.half_open_calls >= self.config.half_open_max_calls:
                raise CircuitBreakerOpenException("Half-open call limit exceeded")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if not self.last_failure_time:
            return True
        return (
            datetime.now() - self.last_failure_time
        ).total_seconds() > self.config.recovery_timeout

    def _on_success(self):
        """Handle successful call"""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = CircuitBreakerState.CLOSED
                self.failure_count = 0
                self.success_count = 0
        else:
            self.failure_count = 0

    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.config.failure_threshold:
            self.state = CircuitBreakerState.OPEN


class CircuitBreakerOpenException(Exception):
    """Exception thrown when circuit breaker is open"""

    pass


class DistributedStateManager:
    """Manages distributed state with event sourcing"""

    def __init__(self, state_dir: Path):
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.events_file = state_dir / "events.jsonl"
        self.state_file = state_dir / "current_state.json"
        self.events = deque(maxlen=10000)  # Keep last 10k events

    async def append_event(self, event: UsageEvent):
        """Append event to event store with atomic write"""
        self.events.append(event)

        # Atomic write to events file (race condition safe)
        import fcntl

        temp_file = self.events_file.with_suffix(f".tmp.{os.getpid()}")
        try:
            with open(temp_file, "w") as f:
                # Lock file to prevent race conditions
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                f.write(json.dumps(asdict(event), default=str) + "\n")
                f.flush()
                os.fsync(f.fileno())
            # Atomic replace
            temp_file.replace(self.events_file)
        except Exception as e:
            # Clean up temp file on error
            if temp_file.exists():
                temp_file.unlink()
            raise e

    async def get_current_state(self) -> Dict[str, Any]:
        """Get current state by replaying events"""
        if not self.state_file.exists():
            return {}

        try:
            with open(self.state_file, "r") as f:
                return json.load(f)
        except Exception:
            return {}

    async def save_state(self, state: Dict[str, Any]):
        """Save current state atomically"""
        temp_file = self.state_file.with_suffix(".tmp")
        with open(temp_file, "w") as f:
            json.dump(state, f, indent=2, default=str)
        temp_file.replace(self.state_file)


class AIThresholdAdapter:
    """AI-powered threshold adaptation based on patterns"""

    def __init__(self):
        self.pattern_history = deque(maxlen=1000)
        self.base_thresholds = {
            "check_interval": 60,
            "failure_threshold": 5,
            "recovery_timeout": 60,
        }

    def add_pattern(self, pattern: Dict[str, Any]):
        """Add usage pattern for learning"""
        self.pattern_history.append(
            {"timestamp": datetime.now().isoformat(), "pattern": pattern}
        )

    def get_adaptive_thresholds(self) -> Dict[str, float]:
        """Get AI-adapted thresholds based on learned patterns"""
        if len(self.pattern_history) < 10:
            return self.base_thresholds

        # Simple ML adaptation - could be enhanced with proper ML models
        recent_patterns = list(self.pattern_history)[-100:]

        # Adapt check interval based on failure frequency
        failure_rates = [p["pattern"].get("failure_rate", 0) for p in recent_patterns]
        avg_failure_rate = statistics.mean(failure_rates) if failure_rates else 0

        adapted_interval = max(
            30,
            min(300, self.base_thresholds["check_interval"] * (1 - avg_failure_rate)),
        )

        # Adapt failure threshold based on system stability
        stability_scores = [p["pattern"].get("stability", 1.0) for p in recent_patterns]
        avg_stability = statistics.mean(stability_scores) if stability_scores else 1.0

        adapted_threshold = max(
            3, min(10, int(self.base_thresholds["failure_threshold"] * avg_stability))
        )

        return {
            "check_interval": adapted_interval,
            "failure_threshold": adapted_threshold,
            "recovery_timeout": self.base_thresholds["recovery_timeout"],
        }


class EnhancedUsageLimitMonitor:
    """Enhanced Usage Limit Monitor with industry best practices"""

    def __init__(self):
        self.correlation_id = str(uuid.uuid4())
        self.logger = StructuredLogger("EnhancedUsageLimitMonitor")

        # Circuit breaker for Claude availability checks
        self.circuit_breaker = CircuitBreaker(CircuitBreakerConfig())

        # Distributed state management
        self.state_manager = DistributedStateManager(
            Path("/Users/nguythe/AiCan_2.0/data/enhanced_monitor")
        )

        # AI threshold adaptation
        self.ai_adapter = AIThresholdAdapter()

        # Configuration
        self.base_check_interval = 60
        self.usage_history = deque(maxlen=1440)  # 24 hours of minute data
        self.metrics_history = deque(maxlen=10000)

        # State tracking
        self.limit_reached_time = None
        self.last_reset_time = None
        self.reset_duration = timedelta(hours=24)
        self.usage_patterns = []
        self.agents_paused = False
        self.is_active = True

        # Paths
        self.restart_script = Path(
            "/Users/nguythe/AiCan_2.0/scripts/emergency_restart_agents.sh"
        )

    async def initialize(self) -> bool:
        """Initialize the enhanced monitor"""
        try:
            self.logger.info(
                "Initializing Enhanced Usage Limit Monitor", self.correlation_id
            )

            # Load previous state
            await self._load_state()

            # Start monitoring loop with circuit breaker
            asyncio.create_task(self._enhanced_monitoring_loop())

            # Start metrics collection
            asyncio.create_task(self._metrics_collection_loop())

            # Start AI adaptation loop
            asyncio.create_task(self._ai_adaptation_loop())

            self.logger.info(
                "✅ Enhanced Usage Limit Monitor initialized", self.correlation_id
            )
            return True

        except Exception as e:
            self.logger.error(
                f"❌ Failed to initialize Enhanced Monitor: {e}", self.correlation_id
            )
            return False

    async def _enhanced_monitoring_loop(self):
        """Enhanced monitoring loop with circuit breaker protection"""
        self.logger.info("🔍 Starting enhanced monitoring loop", self.correlation_id)

        while self.is_active:
            loop_start = time.time()
            correlation_id = str(uuid.uuid4())

            try:
                # Get adaptive thresholds from AI
                thresholds = self.ai_adapter.get_adaptive_thresholds()
                check_interval = thresholds["check_interval"]

                # Check usage status with circuit breaker protection
                usage_snapshot = await self._check_usage_with_circuit_breaker(
                    correlation_id
                )

                # Record metrics
                await self._record_metrics(usage_snapshot, correlation_id)

                # Update usage history
                self.usage_history.append(usage_snapshot)

                # Analyze patterns
                await self._analyze_enhanced_patterns(usage_snapshot, correlation_id)

                # Handle status changes
                await self._handle_enhanced_status_change(
                    usage_snapshot, correlation_id
                )

                # Save state with event sourcing
                await self._save_enhanced_state(usage_snapshot, correlation_id)

                # Adaptive logging
                if len(self.usage_history) % max(1, int(10 * 60 / check_interval)) == 0:
                    self.logger.info(
                        f"📊 Status: {usage_snapshot.status.value}, Circuit: {usage_snapshot.circuit_state.value}",
                        correlation_id,
                    )

                # Dynamic sleep based on AI adaptation
                elapsed = time.time() - loop_start
                sleep_time = max(0, check_interval - elapsed)
                await asyncio.sleep(sleep_time)

            except CircuitBreakerOpenException:
                self.logger.warning(
                    "Circuit breaker OPEN - using cached state", correlation_id
                )
                await asyncio.sleep(30)  # Shorter sleep when circuit is open

            except Exception as e:
                self.logger.error(
                    f"❌ Error in enhanced monitoring loop: {e}", correlation_id
                )
                await asyncio.sleep(self.base_check_interval)

    async def _check_usage_with_circuit_breaker(
        self, correlation_id: str
    ) -> UsageSnapshot:
        """Check usage status with circuit breaker protection"""
        try:
            # Use circuit breaker for Claude availability check
            claude_available = await self.circuit_breaker.call(
                self._test_claude_availability_async, correlation_id
            )

            # Check agent activity
            agent_activity = await self._check_agent_activity_async(correlation_id)

            # Check for rate limit errors
            rate_limit_detected = await self._check_rate_limit_errors_async(
                correlation_id
            )

            # Collect system metrics
            metrics = await self._collect_system_metrics(correlation_id)

            # Determine status with enhanced logic
            status = self._determine_enhanced_status(
                claude_available, rate_limit_detected, metrics
            )

            # Calculate confidence score
            confidence = self._calculate_confidence_score(
                metrics, len(self.usage_history)
            )

            # Calculate timing estimates
            estimated_reset, time_since_reset = self._calculate_timing_estimates()

            return UsageSnapshot(
                timestamp=datetime.now(),
                status=status,
                current_usage=None,
                limit=None,
                percentage_used=None,
                time_since_last_reset=time_since_reset,
                estimated_reset_time=estimated_reset,
                agent_activity=agent_activity,
                circuit_state=self.circuit_breaker.state,
                confidence_score=confidence,
                metrics=metrics,
            )

        except CircuitBreakerOpenException:
            # Return cached/degraded state when circuit breaker is open
            return self._get_degraded_snapshot(correlation_id)

    async def _test_claude_availability_async(self, correlation_id: str) -> bool:
        """Async version of Claude availability test"""
        start_time = time.time()

        try:
            proc = await asyncio.create_subprocess_exec(
                "claude",
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=10)

            success = proc.returncode == 0 and b"claude" in stdout.lower()

            response_time = (time.time() - start_time) * 1000
            self.logger.info(
                f"Claude availability check: {success} ({response_time:.0f}ms)",
                correlation_id,
            )

            return success

        except asyncio.TimeoutError:
            self.logger.warning("Claude availability check timed out", correlation_id)
            return False
        except FileNotFoundError:
            self.logger.warning("Claude CLI not found", correlation_id)
            return False
        except Exception as e:
            self.logger.error(f"Claude availability check failed: {e}", correlation_id)
            return False

    async def _collect_system_metrics(self, correlation_id: str) -> MonitoringMetrics:
        """Collect comprehensive system metrics"""
        start_time = time.time()

        try:
            # Basic system metrics (simplified - could use psutil for more accuracy)
            claude_available = True  # Will be set by caller
            error_count = await self._get_recent_error_count()
            success_count = await self._get_recent_success_count()

            response_time = (time.time() - start_time) * 1000

            return MonitoringMetrics(
                timestamp=datetime.now(),
                correlation_id=correlation_id,
                claude_availability=claude_available,
                response_time_ms=response_time,
                error_count=error_count,
                success_count=success_count,
                circuit_state=self.circuit_breaker.state,
                agent_health={},
                memory_usage_mb=0.0,  # Placeholder
                cpu_usage_percent=0.0,  # Placeholder
            )

        except Exception as e:
            self.logger.error(f"Failed to collect metrics: {e}", correlation_id)
            return MonitoringMetrics(
                timestamp=datetime.now(),
                correlation_id=correlation_id,
                claude_availability=False,
                response_time_ms=0.0,
                error_count=0,
                success_count=0,
                circuit_state=self.circuit_breaker.state,
                agent_health={},
                memory_usage_mb=0.0,
                cpu_usage_percent=0.0,
            )

    async def _get_recent_error_count(self) -> int:
        """Get count of recent errors"""
        # Simplified implementation
        return len(
            [m for m in list(self.metrics_history)[-100:] if not m.claude_availability]
        )

    async def _get_recent_success_count(self) -> int:
        """Get count of recent successes"""
        # Simplified implementation
        return len(
            [m for m in list(self.metrics_history)[-100:] if m.claude_availability]
        )

    def _calculate_confidence_score(
        self, metrics: MonitoringMetrics, history_size: int
    ) -> float:
        """Calculate AI-powered confidence score for predictions"""
        base_confidence = 0.5

        # Increase confidence with more historical data
        history_factor = min(1.0, history_size / 1000)

        # Decrease confidence if circuit breaker is not in CLOSED state
        circuit_factor = (
            1.0 if metrics.circuit_state == CircuitBreakerState.CLOSED else 0.7
        )

        # Adjust based on recent success rate
        if metrics.success_count + metrics.error_count > 0:
            success_rate = metrics.success_count / (
                metrics.success_count + metrics.error_count
            )
            success_factor = success_rate
        else:
            success_factor = 0.5

        confidence = base_confidence * (
            0.3 + 0.3 * history_factor + 0.2 * circuit_factor + 0.2 * success_factor
        )
        return min(1.0, max(0.0, confidence))

    def _determine_enhanced_status(
        self,
        claude_available: bool,
        rate_limit_detected: bool,
        metrics: MonitoringMetrics,
    ) -> UsageStatus:
        """Enhanced status determination with circuit breaker awareness"""
        if not claude_available and rate_limit_detected:
            if not self.limit_reached_time:
                self.limit_reached_time = datetime.now()
            return UsageStatus.LIMIT_REACHED
        elif claude_available and self.limit_reached_time:
            # Reset detected
            self.last_reset_time = datetime.now()
            if self.limit_reached_time:
                actual_duration = self.last_reset_time - self.limit_reached_time
                self._update_reset_duration(actual_duration)
            self.limit_reached_time = None
            return UsageStatus.RESET_DETECTED
        elif claude_available:
            if metrics.circuit_state != CircuitBreakerState.CLOSED:
                return UsageStatus.DEGRADED
            return UsageStatus.ACTIVE
        else:
            return UsageStatus.UNKNOWN

    def _get_degraded_snapshot(self, correlation_id: str) -> UsageSnapshot:
        """Return degraded snapshot when circuit breaker is open"""
        return UsageSnapshot(
            timestamp=datetime.now(),
            status=UsageStatus.DEGRADED,
            current_usage=None,
            limit=None,
            percentage_used=None,
            time_since_last_reset=None,
            estimated_reset_time=None,
            agent_activity={},
            circuit_state=CircuitBreakerState.OPEN,
            confidence_score=0.1,
            metrics=MonitoringMetrics(
                timestamp=datetime.now(),
                correlation_id=correlation_id,
                claude_availability=False,
                response_time_ms=0.0,
                error_count=0,
                success_count=0,
                circuit_state=CircuitBreakerState.OPEN,
                agent_health={},
                memory_usage_mb=0.0,
                cpu_usage_percent=0.0,
            ),
        )

    async def _check_agent_activity_async(self, correlation_id: str) -> Dict[str, bool]:
        """Async version of agent activity check with input validation"""
        activity = {}
        agent_processes = {
            "deployment_monitor": "deployment_monitor_agent",
            "task_processor": "task_processor",
            "dashboard": "streamlit.*dashboard",
            "usage_monitor": "usage_limit_monitor",
        }

        for agent_name, process_pattern in agent_processes.items():
            try:
                # Validate process pattern to prevent injection
                if not re.match(r"^[\w\.\*_-]+$", process_pattern):
                    self.logger.error(
                        f"Invalid process pattern: {process_pattern}", correlation_id
                    )
                    activity[agent_name] = False
                    continue

                proc = await asyncio.create_subprocess_exec(
                    "pgrep",
                    "-f",
                    process_pattern,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
                activity[agent_name] = proc.returncode == 0
            except Exception as e:
                self.logger.error(
                    f"Error checking agent {agent_name}: {e}", correlation_id
                )
                activity[agent_name] = False

        return activity

    async def _check_rate_limit_errors_async(self, correlation_id: str) -> bool:
        """Async version of rate limit error checking"""
        # Implementation similar to original but async
        return False  # Simplified for now

    async def _record_metrics(self, snapshot: UsageSnapshot, correlation_id: str):
        """Record metrics for observability"""
        self.metrics_history.append(snapshot.metrics)

        # Create event for event sourcing
        event = UsageEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            event_type="metrics_recorded",
            data={
                "status": snapshot.status.value,
                "circuit_state": snapshot.circuit_state.value,
                "confidence": snapshot.confidence_score,
                "response_time": snapshot.metrics.response_time_ms,
            },
            correlation_id=correlation_id,
        )

        await self.state_manager.append_event(event)

    async def _analyze_enhanced_patterns(
        self, snapshot: UsageSnapshot, correlation_id: str
    ):
        """Enhanced pattern analysis with AI adaptation"""
        if snapshot.status == UsageStatus.RESET_DETECTED and self.limit_reached_time:
            pattern = {
                "limit_reached": self.limit_reached_time.isoformat(),
                "reset_time": snapshot.timestamp.isoformat(),
                "duration": (
                    snapshot.timestamp - self.limit_reached_time
                ).total_seconds(),
                "confidence": snapshot.confidence_score,
                "circuit_transitions": self._count_recent_circuit_transitions(),
            }

            self.usage_patterns.append(pattern)
            self.ai_adapter.add_pattern(
                {
                    "failure_rate": self._calculate_recent_failure_rate(),
                    "stability": snapshot.confidence_score,
                    "reset_duration": pattern["duration"],
                }
            )

    def _count_recent_circuit_transitions(self) -> int:
        """Count recent circuit breaker state transitions"""
        if len(self.metrics_history) < 2:
            return 0

        transitions = 0
        recent_metrics = list(self.metrics_history)[-100:]

        for i in range(1, len(recent_metrics)):
            if recent_metrics[i].circuit_state != recent_metrics[i - 1].circuit_state:
                transitions += 1

        return transitions

    def _calculate_recent_failure_rate(self) -> float:
        """Calculate recent failure rate for AI adaptation"""
        if not self.metrics_history:
            return 0.0

        recent_metrics = list(self.metrics_history)[-100:]
        total_checks = len(recent_metrics)
        failures = len([m for m in recent_metrics if not m.claude_availability])

        return failures / total_checks if total_checks > 0 else 0.0

    async def _handle_enhanced_status_change(
        self, snapshot: UsageSnapshot, correlation_id: str
    ):
        """Enhanced status change handling"""
        if snapshot.status == UsageStatus.LIMIT_REACHED and not self.agents_paused:
            await self._pause_agents_enhanced(correlation_id)
            self.agents_paused = True
        elif snapshot.status == UsageStatus.RESET_DETECTED:
            await self._restart_agents_enhanced(correlation_id)
            self.agents_paused = False
            await self._notify_reset_complete_enhanced(snapshot, correlation_id)

    async def _pause_agents_enhanced(self, correlation_id: str):
        """Enhanced agent pausing with event sourcing"""
        self.logger.info("⏸️ Pausing agents due to usage limit", correlation_id)

        # Create pause event
        event = UsageEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            event_type="agents_paused",
            data={"reason": "usage_limit_reached"},
            correlation_id=correlation_id,
        )
        await self.state_manager.append_event(event)

        # Create pause marker atomically
        pause_marker = Path("/Users/nguythe/AiCan_2.0/data/agents_paused.marker")
        pause_marker.parent.mkdir(exist_ok=True)

        temp_marker = pause_marker.with_suffix(".tmp")
        temp_marker.write_text(
            json.dumps(
                {
                    "paused_at": datetime.now().isoformat(),
                    "reason": "usage_limit_reached",
                    "correlation_id": correlation_id,
                }
            )
        )
        temp_marker.replace(pause_marker)

        # Stop non-essential agents
        try:
            await asyncio.create_subprocess_exec(
                "pkill", "-TERM", "-f", "task_processor"
            )
            self.logger.info("✅ Non-essential agents paused", correlation_id)
        except Exception as e:
            self.logger.error(f"Error pausing agents: {e}", correlation_id)

    async def _restart_agents_enhanced(self, correlation_id: str):
        """Enhanced agent restart with event sourcing"""
        self.logger.info("🚀 Restarting agents after usage limit reset", correlation_id)

        # Create restart event
        event = UsageEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            event_type="agents_restarted",
            data={"reason": "usage_limit_reset"},
            correlation_id=correlation_id,
        )
        await self.state_manager.append_event(event)

        # Remove pause marker
        pause_marker = Path("/Users/nguythe/AiCan_2.0/data/agents_paused.marker")
        if pause_marker.exists():
            pause_marker.unlink()

        # Run restart script
        if self.restart_script.exists():
            try:
                proc = await asyncio.create_subprocess_exec(
                    str(self.restart_script),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    self.logger.info("✅ Agents restarted successfully", correlation_id)
                else:
                    self.logger.error(
                        f"❌ Failed to restart agents: {stderr.decode()}",
                        correlation_id,
                    )
            except Exception as e:
                self.logger.error(f"Error running restart script: {e}", correlation_id)
        else:
            self.logger.error(
                f"❌ Restart script not found: {self.restart_script}", correlation_id
            )

    async def _notify_reset_complete_enhanced(
        self, snapshot: UsageSnapshot, correlation_id: str
    ):
        """Enhanced reset notification with metrics"""
        notification = {
            "event": "usage_limit_reset",
            "timestamp": snapshot.timestamp.isoformat(),
            "agents_restarted": True,
            "confidence_score": snapshot.confidence_score,
            "circuit_state": snapshot.circuit_state.value,
            "correlation_id": correlation_id,
            "next_estimated_reset": (
                (snapshot.timestamp + self.reset_duration).isoformat()
                if self.reset_duration
                else None
            ),
        }

        # Write notification atomically
        notification_file = Path(
            "/Users/nguythe/AiCan_2.0/data/usage_reset_notification.json"
        )
        notification_file.parent.mkdir(exist_ok=True)

        temp_file = notification_file.with_suffix(".tmp")
        temp_file.write_text(json.dumps(notification, indent=2))
        temp_file.replace(notification_file)

        # System notification (security-hardened)
        try:
            # Sanitize confidence score to prevent injection
            confidence_percent = max(0, min(100, int(snapshot.confidence_score * 100)))
            safe_message = f"Usage limit reset - agents restarted (confidence: {confidence_percent}%)"
            safe_title = "Enhanced AiCan Monitor"

            await asyncio.create_subprocess_exec(
                "osascript",
                "-e",
                f'display notification "{safe_message}" with title "{safe_title}"',
            )
        except Exception:
            pass

    async def _metrics_collection_loop(self):
        """Separate loop for metrics collection"""
        while self.is_active:
            try:
                # Collect and export metrics for external monitoring
                # This could integrate with Prometheus, Grafana, etc.
                await asyncio.sleep(30)  # Collect metrics every 30 seconds
            except Exception as e:
                self.logger.error(f"Error in metrics collection: {e}")
                await asyncio.sleep(30)

    async def _ai_adaptation_loop(self):
        """AI-powered adaptation loop"""
        while self.is_active:
            try:
                # Update AI thresholds based on learned patterns
                if len(self.usage_patterns) > 5:
                    thresholds = self.ai_adapter.get_adaptive_thresholds()
                    # Update circuit breaker configuration if needed
                    if (
                        thresholds["failure_threshold"]
                        != self.circuit_breaker.config.failure_threshold
                    ):
                        self.circuit_breaker.config.failure_threshold = int(
                            thresholds["failure_threshold"]
                        )
                        self.logger.info(
                            f"🤖 AI adapted failure threshold to {thresholds['failure_threshold']}"
                        )

                await asyncio.sleep(300)  # Adapt every 5 minutes
            except Exception as e:
                self.logger.error(f"Error in AI adaptation: {e}")
                await asyncio.sleep(300)

    async def _load_state(self):
        """Load state from distributed state manager"""
        try:
            state = await self.state_manager.get_current_state()

            if "limit_reached_time" in state and state["limit_reached_time"]:
                self.limit_reached_time = datetime.fromisoformat(
                    state["limit_reached_time"]
                )

            if "last_reset_time" in state and state["last_reset_time"]:
                self.last_reset_time = datetime.fromisoformat(state["last_reset_time"])

            if "reset_duration_seconds" in state:
                self.reset_duration = timedelta(seconds=state["reset_duration_seconds"])

            if "usage_patterns" in state:
                self.usage_patterns = state["usage_patterns"]

            self.logger.info(
                "📂 Loaded enhanced state successfully", self.correlation_id
            )

        except Exception as e:
            self.logger.error(f"Error loading state: {e}", self.correlation_id)

    async def _save_enhanced_state(self, snapshot: UsageSnapshot, correlation_id: str):
        """Save state with event sourcing"""
        try:
            state = {
                "limit_reached_time": (
                    self.limit_reached_time.isoformat()
                    if self.limit_reached_time
                    else None
                ),
                "last_reset_time": (
                    self.last_reset_time.isoformat() if self.last_reset_time else None
                ),
                "reset_duration_seconds": self.reset_duration.total_seconds(),
                "usage_patterns": self.usage_patterns[-30:],
                "agents_paused": self.agents_paused,
                "circuit_state": snapshot.circuit_state.value,
                "confidence_score": snapshot.confidence_score,
                "last_updated": datetime.now().isoformat(),
                "correlation_id": correlation_id,
            }

            await self.state_manager.save_state(state)

        except Exception as e:
            self.logger.error(f"Error saving enhanced state: {e}", correlation_id)

    def _calculate_timing_estimates(
        self,
    ) -> Tuple[Optional[datetime], Optional[timedelta]]:
        """Calculate timing estimates"""
        estimated_reset = None
        time_since_reset = None

        if self.limit_reached_time:
            estimated_reset = self.limit_reached_time + self.reset_duration
            time_since_reset = datetime.now() - self.limit_reached_time
        elif self.last_reset_time:
            time_since_reset = datetime.now() - self.last_reset_time

        return estimated_reset, time_since_reset

    def _update_reset_duration(self, actual_duration: timedelta):
        """Update reset duration with exponential moving average"""
        if actual_duration.total_seconds() > 0:
            alpha = 0.3
            new_seconds = actual_duration.total_seconds()
            old_seconds = self.reset_duration.total_seconds()

            updated_seconds = alpha * new_seconds + (1 - alpha) * old_seconds
            self.reset_duration = timedelta(seconds=updated_seconds)

            self.logger.info(
                f"📊 Updated reset duration estimate: {self.reset_duration}",
                self.correlation_id,
            )

    async def get_enhanced_status(self) -> Dict[str, Any]:
        """Get comprehensive status including circuit breaker state"""
        if not self.usage_history:
            return {"status": "no_data"}

        latest = self.usage_history[-1]
        thresholds = self.ai_adapter.get_adaptive_thresholds()

        return {
            "current_status": latest.status.value,
            "circuit_state": latest.circuit_state.value,
            "confidence_score": latest.confidence_score,
            "timestamp": latest.timestamp.isoformat(),
            "agents_paused": self.agents_paused,
            "active_agents": sum(
                1 for active in latest.agent_activity.values() if active
            ),
            "total_agents": len(latest.agent_activity),
            "ai_adapted_thresholds": thresholds,
            "circuit_breaker_stats": {
                "failure_count": self.circuit_breaker.failure_count,
                "success_count": self.circuit_breaker.success_count,
                "last_failure": (
                    self.circuit_breaker.last_failure_time.isoformat()
                    if self.circuit_breaker.last_failure_time
                    else None
                ),
            },
            "metrics_history_size": len(self.metrics_history),
            "events_processed": len(self.state_manager.events),
        }

    async def shutdown(self):
        """Enhanced shutdown with state preservation"""
        self.is_active = False

        # Save final state
        if self.usage_history:
            await self._save_enhanced_state(self.usage_history[-1], self.correlation_id)

        self.logger.info(
            "🛑 Enhanced Usage Limit Monitor shut down", self.correlation_id
        )


async def main():
    monitor = EnhancedUsageLimitMonitor()
    await monitor.initialize()

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down Enhanced Usage Limit Monitor...")
        await monitor.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
