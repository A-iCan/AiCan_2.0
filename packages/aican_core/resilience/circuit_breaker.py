"""
Circuit Breaker Implementation for External Dependencies
Prevents cascade failures and provides automatic recovery
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Callable, Union
from collections import deque
import json

class CircuitBreakerState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Blocking requests due to failures  
    HALF_OPEN = "half_open"  # Testing if service recovered

@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    failure_threshold: int = 5           # Failures to trigger OPEN
    recovery_timeout: float = 60.0       # Seconds before trying HALF_OPEN
    success_threshold: int = 3           # Successes to return to CLOSED
    timeout_duration: float = 30.0       # Request timeout in seconds
    slow_call_threshold: float = 10.0    # Slow call threshold in seconds
    slow_call_rate_threshold: float = 0.5 # Percentage of slow calls to trigger
    volume_threshold: int = 10           # Minimum calls before evaluating
    enable_metrics: bool = True

@dataclass
class CallResult:
    """Result of a circuit breaker call"""
    success: bool
    duration: float
    error: Optional[Exception] = None
    timestamp: datetime = field(default_factory=datetime.now)

class CircuitBreakerMetrics:
    """Metrics collection for circuit breaker"""
    
    def __init__(self, window_size: int = 100):
        self.window_size = window_size
        self.call_results: deque = deque(maxlen=window_size)
        self.total_calls = 0
        self.total_failures = 0
        self.total_successes = 0
        self.total_timeouts = 0
        self.avg_response_time = 0.0
        
    def record_call(self, result: CallResult):
        """Record call result"""
        self.call_results.append(result)
        self.total_calls += 1
        
        if result.success:
            self.total_successes += 1
        else:
            self.total_failures += 1
            if isinstance(result.error, asyncio.TimeoutError):
                self.total_timeouts += 1
        
        # Update average response time
        if self.total_calls > 0:
            self.avg_response_time = (
                (self.avg_response_time * (self.total_calls - 1) + result.duration) / 
                self.total_calls
            )
    
    def get_failure_rate(self) -> float:
        """Get current failure rate"""
        if len(self.call_results) == 0:
            return 0.0
        
        failures = sum(1 for result in self.call_results if not result.success)
        return failures / len(self.call_results)
    
    def get_slow_call_rate(self, slow_threshold: float) -> float:
        """Get rate of slow calls"""
        if len(self.call_results) == 0:
            return 0.0
        
        slow_calls = sum(
            1 for result in self.call_results 
            if result.duration > slow_threshold
        )
        return slow_calls / len(self.call_results)
    
    def get_recent_stats(self, seconds: int = 60) -> Dict[str, Any]:
        """Get statistics for recent time window"""
        cutoff_time = datetime.now() - timedelta(seconds=seconds)
        recent_calls = [
            result for result in self.call_results 
            if result.timestamp > cutoff_time
        ]
        
        if not recent_calls:
            return {
                "total_calls": 0,
                "success_rate": 0.0,
                "failure_rate": 0.0,
                "avg_response_time": 0.0
            }
        
        successes = sum(1 for result in recent_calls if result.success)
        total = len(recent_calls)
        avg_time = sum(result.duration for result in recent_calls) / total
        
        return {
            "total_calls": total,
            "success_rate": successes / total,
            "failure_rate": (total - successes) / total,
            "avg_response_time": avg_time
        }

class AdvancedCircuitBreaker:
    """Advanced circuit breaker with comprehensive failure detection"""
    
    def __init__(self, name: str, config: CircuitBreakerConfig = None):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitBreakerState.CLOSED
        
        # State tracking
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.last_state_change = datetime.now()
        
        # Metrics
        self.metrics = CircuitBreakerMetrics() if self.config.enable_metrics else None
        
        # Logging
        self.logger = logging.getLogger(f"circuit_breaker.{name}")
        
        # Callbacks
        self.on_state_change_callbacks: List[Callable] = []
    
    def add_state_change_callback(self, callback: Callable):
        """Add callback for state changes"""
        self.on_state_change_callbacks.append(callback)
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if not self._can_execute():
            raise CircuitBreakerOpenError(
                f"Circuit breaker {self.name} is OPEN"
            )
        
        start_time = time.time()
        call_result = None
        
        try:
            # Execute with timeout
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=self.config.timeout_duration
                )
            else:
                result = func(*args, **kwargs)
            
            # Record success
            duration = time.time() - start_time
            call_result = CallResult(success=True, duration=duration)
            self._record_success(call_result)
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            call_result = CallResult(success=False, duration=duration, error=e)
            self._record_failure(call_result)
            raise
        
        finally:
            if call_result and self.metrics:
                self.metrics.record_call(call_result)
    
    def _can_execute(self) -> bool:
        """Check if circuit breaker allows execution"""
        if self.state == CircuitBreakerState.CLOSED:
            return True
        elif self.state == CircuitBreakerState.OPEN:
            return self._should_attempt_reset()
        elif self.state == CircuitBreakerState.HALF_OPEN:
            return True
        
        return False
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time passed to attempt reset"""
        if not self.last_failure_time:
            return True
        
        time_since_failure = time.time() - self.last_failure_time
        if time_since_failure >= self.config.recovery_timeout:
            self._transition_to_half_open()
            return True
        
        return False
    
    def _record_success(self, call_result: CallResult):
        """Record successful call"""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            
            if self.success_count >= self.config.success_threshold:
                self._transition_to_closed()
        
        elif self.state == CircuitBreakerState.CLOSED:
            # Reset failure count on success
            self.failure_count = max(0, self.failure_count - 1)
    
    def _record_failure(self, call_result: CallResult):
        """Record failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        # Check if we should open the circuit
        if self.state == CircuitBreakerState.CLOSED:
            if self._should_open_circuit():
                self._transition_to_open()
        
        elif self.state == CircuitBreakerState.HALF_OPEN:
            # Any failure in half-open immediately opens circuit
            self._transition_to_open()
    
    def _should_open_circuit(self) -> bool:
        """Determine if circuit should be opened"""
        # Simple failure count threshold
        if self.failure_count >= self.config.failure_threshold:
            return True
        
        # Advanced metrics-based decisions
        if self.metrics and len(self.metrics.call_results) >= self.config.volume_threshold:
            failure_rate = self.metrics.get_failure_rate()
            slow_call_rate = self.metrics.get_slow_call_rate(self.config.slow_call_threshold)
            
            # Open if failure rate too high or too many slow calls
            if (failure_rate > 0.5 or 
                slow_call_rate > self.config.slow_call_rate_threshold):
                return True
        
        return False
    
    def _transition_to_open(self):
        """Transition to OPEN state"""
        if self.state != CircuitBreakerState.OPEN:
            old_state = self.state
            self.state = CircuitBreakerState.OPEN
            self.last_state_change = datetime.now()
            self.success_count = 0
            
            self.logger.warning(
                f"Circuit breaker {self.name} transitioned from {old_state.value} to OPEN"
            )
            self._notify_state_change(old_state, self.state)
    
    def _transition_to_half_open(self):
        """Transition to HALF_OPEN state"""
        if self.state != CircuitBreakerState.HALF_OPEN:
            old_state = self.state
            self.state = CircuitBreakerState.HALF_OPEN
            self.last_state_change = datetime.now()
            self.success_count = 0
            
            self.logger.info(
                f"Circuit breaker {self.name} transitioned from {old_state.value} to HALF_OPEN"
            )
            self._notify_state_change(old_state, self.state)
    
    def _transition_to_closed(self):
        """Transition to CLOSED state"""
        if self.state != CircuitBreakerState.CLOSED:
            old_state = self.state
            self.state = CircuitBreakerState.CLOSED
            self.last_state_change = datetime.now()
            self.failure_count = 0
            self.success_count = 0
            
            self.logger.info(
                f"Circuit breaker {self.name} transitioned from {old_state.value} to CLOSED"
            )
            self._notify_state_change(old_state, self.state)
    
    def _notify_state_change(self, old_state: CircuitBreakerState, 
                           new_state: CircuitBreakerState):
        """Notify callbacks of state change"""
        for callback in self.on_state_change_callbacks:
            try:
                callback(self.name, old_state, new_state)
            except Exception as e:
                self.logger.error(f"State change callback failed: {e}")
    
    def force_open(self):
        """Manually force circuit breaker to OPEN state"""
        self._transition_to_open()
    
    def force_closed(self):
        """Manually force circuit breaker to CLOSED state"""
        self._transition_to_closed()
    
    def reset(self):
        """Reset circuit breaker to initial state"""
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.last_state_change = datetime.now()
        
        if self.metrics:
            self.metrics.call_results.clear()
        
        self.logger.info(f"Circuit breaker {self.name} reset")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status"""
        status = {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "last_state_change": self.last_state_change.isoformat(),
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "success_threshold": self.config.success_threshold,
                "timeout_duration": self.config.timeout_duration
            }
        }
        
        if self.metrics:
            status["metrics"] = {
                "total_calls": self.metrics.total_calls,
                "total_failures": self.metrics.total_failures,
                "total_successes": self.metrics.total_successes,
                "failure_rate": self.metrics.get_failure_rate(),
                "avg_response_time": self.metrics.avg_response_time,
                "recent_stats": self.metrics.get_recent_stats()
            }
        
        return status

class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open"""
    pass

class CircuitBreakerManager:
    """Manages multiple circuit breakers"""
    
    def __init__(self):
        self.circuit_breakers: Dict[str, AdvancedCircuitBreaker] = {}
        self.logger = logging.getLogger(__name__)
    
    def create_circuit_breaker(self, name: str, config: CircuitBreakerConfig = None) -> AdvancedCircuitBreaker:
        """Create or get circuit breaker"""
        if name not in self.circuit_breakers:
            breaker = AdvancedCircuitBreaker(name, config)
            self.circuit_breakers[name] = breaker
            self.logger.info(f"Created circuit breaker: {name}")
        
        return self.circuit_breakers[name]
    
    def get_circuit_breaker(self, name: str) -> Optional[AdvancedCircuitBreaker]:
        """Get circuit breaker by name"""
        return self.circuit_breakers.get(name)
    
    def remove_circuit_breaker(self, name: str):
        """Remove circuit breaker"""
        if name in self.circuit_breakers:
            del self.circuit_breakers[name]
            self.logger.info(f"Removed circuit breaker: {name}")
    
    def get_all_status(self) -> Dict[str, Any]:
        """Get status of all circuit breakers"""
        return {
            name: breaker.get_status()
            for name, breaker in self.circuit_breakers.items()
        }
    
    def reset_all(self):
        """Reset all circuit breakers"""
        for breaker in self.circuit_breakers.values():
            breaker.reset()
        self.logger.info("Reset all circuit breakers")

# Global circuit breaker manager
circuit_breaker_manager = CircuitBreakerManager()

# Convenience decorator
def circuit_breaker(name: str, config: CircuitBreakerConfig = None):
    """Decorator for circuit breaker protection"""
    def decorator(func):
        breaker = circuit_breaker_manager.create_circuit_breaker(name, config)
        
        async def wrapper(*args, **kwargs):
            return await breaker.call(func, *args, **kwargs)
        
        return wrapper
    return decorator