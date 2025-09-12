#!/usr/bin/env python3
"""
Production-Grade Resilience Patterns
Implements Netflix, Uber, and Google SRE patterns for microservices resilience
"""

import asyncio
import json
import logging
import random
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Callable, Any
import threading
from dataclasses import dataclass, field
import statistics

logger = logging.getLogger(__name__)

class CircuitBreakerState(Enum):
    """Circuit breaker states following Netflix patterns"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, rejecting calls
    HALF_OPEN = "half_open"  # Testing if service recovered

@dataclass
class RetryConfig:
    """Retry configuration with exponential backoff"""
    max_attempts: int = 5
    initial_delay_ms: float = 100.0
    max_delay_ms: float = 30000.0  # 30 seconds max
    backoff_multiplier: float = 2.0
    jitter_factor: float = 0.1  # 10% jitter
    timeout_ms: float = 5000.0

@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration following Google SRE patterns"""
    failure_threshold: int = 5
    success_threshold: int = 3
    timeout_ms: float = 60000.0  # 1 minute timeout
    error_rate_threshold: float = 50.0  # 50% error rate
    minimum_requests: int = 10

@dataclass
class HealthMetrics:
    """Health metrics for monitoring and alerting"""
    timestamp: datetime = field(default_factory=datetime.now)
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    average_response_time_ms: float = 0.0
    error_rate_percent: float = 0.0
    availability_percent: float = 100.0

class ExponentialBackoff:
    """Production-grade exponential backoff with jitter"""
    
    def __init__(self, config: RetryConfig):
        self.config = config
        self.attempt_count = 0
        
    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay with exponential backoff and jitter"""
        if attempt <= 0:
            return 0.0
        
        # Base exponential delay
        base_delay = min(
            self.config.initial_delay_ms * (self.config.backoff_multiplier ** (attempt - 1)),
            self.config.max_delay_ms
        )
        
        # Add jitter to prevent thundering herd
        jitter_range = base_delay * self.config.jitter_factor
        jitter = random.uniform(-jitter_range, jitter_range)
        
        final_delay = max(0.0, base_delay + jitter)
        return final_delay / 1000.0  # Convert to seconds
    
    async def execute_with_retry(self, 
                               operation: Callable,
                               operation_name: str = "operation",
                               *args, **kwargs) -> Any:
        """Execute operation with exponential backoff retry"""
        last_exception = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                logger.debug(f"Executing {operation_name}, attempt {attempt}/{self.config.max_attempts}")
                
                # Execute with timeout
                if asyncio.iscoroutinefunction(operation):
                    result = await asyncio.wait_for(
                        operation(*args, **kwargs),
                        timeout=self.config.timeout_ms / 1000.0
                    )
                else:
                    result = operation(*args, **kwargs)
                
                if attempt > 1:
                    logger.info(f"{operation_name} succeeded on attempt {attempt}")
                
                return result
                
            except asyncio.TimeoutError as e:
                last_exception = e
                logger.warning(f"{operation_name} timeout on attempt {attempt}")
                
            except Exception as e:
                last_exception = e
                logger.warning(f"{operation_name} failed on attempt {attempt}: {e}")
            
            # Don't delay after the last attempt
            if attempt < self.config.max_attempts:
                delay = self.calculate_delay(attempt)
                logger.debug(f"Waiting {delay:.2f}s before retry")
                await asyncio.sleep(delay)
        
        # All attempts failed
        logger.error(f"{operation_name} failed after {self.config.max_attempts} attempts")
        raise last_exception or Exception(f"{operation_name} failed after all retry attempts")

class CircuitBreaker:
    """Production-grade circuit breaker following Netflix Hystrix patterns"""
    
    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.request_history = []  # For error rate calculation
        self.lock = threading.RLock()
        self.metrics = HealthMetrics()
        
    def _record_request(self, success: bool, response_time_ms: float = 0.0):
        """Record request for metrics and state management"""
        with self.lock:
            current_time = datetime.now()
            
            # Update metrics
            self.metrics.total_requests += 1
            if success:
                self.metrics.successful_requests += 1
                self.success_count += 1
            else:
                self.metrics.failed_requests += 1
                self.failure_count += 1
                self.last_failure_time = current_time
            
            # Add to request history (keep last 100 requests)
            self.request_history.append({
                "timestamp": current_time,
                "success": success,
                "response_time_ms": response_time_ms
            })
            
            if len(self.request_history) > 100:
                self.request_history = self.request_history[-100:]
            
            # Update derived metrics
            self._update_metrics()
            
            # Update circuit breaker state
            self._update_state()
    
    def _update_metrics(self):
        """Update derived metrics"""
        with self.lock:
            total = self.metrics.total_requests
            if total > 0:
                self.metrics.error_rate_percent = (self.metrics.failed_requests / total) * 100
                self.metrics.availability_percent = (self.metrics.successful_requests / total) * 100
            
            # Calculate average response time from recent requests
            recent_times = [r["response_time_ms"] for r in self.request_history[-20:] 
                          if r["response_time_ms"] > 0]
            if recent_times:
                self.metrics.average_response_time_ms = statistics.mean(recent_times)
    
    def _update_state(self):
        """Update circuit breaker state based on current conditions"""
        with self.lock:
            current_time = datetime.now()
            
            if self.state == CircuitBreakerState.CLOSED:
                # Check if we should open the circuit
                if self._should_open_circuit():
                    logger.warning(f"Circuit breaker {self.name} opening due to failures")
                    self.state = CircuitBreakerState.OPEN
                    
            elif self.state == CircuitBreakerState.OPEN:
                # Check if timeout has passed to try half-open
                if (self.last_failure_time and 
                    current_time - self.last_failure_time >= timedelta(milliseconds=self.config.timeout_ms)):
                    logger.info(f"Circuit breaker {self.name} moving to half-open")
                    self.state = CircuitBreakerState.HALF_OPEN
                    self.success_count = 0  # Reset for half-open testing
                    
            elif self.state == CircuitBreakerState.HALF_OPEN:
                # Check if we should close (enough successes) or open (any failure)
                if self.success_count >= self.config.success_threshold:
                    logger.info(f"Circuit breaker {self.name} closing - service recovered")
                    self.state = CircuitBreakerState.CLOSED
                    self.failure_count = 0
                elif self.failure_count > 0:
                    logger.warning(f"Circuit breaker {self.name} opening again - service still failing")
                    self.state = CircuitBreakerState.OPEN
                    self.last_failure_time = current_time
    
    def _should_open_circuit(self) -> bool:
        """Determine if circuit should open based on failure conditions"""
        # Check failure count threshold
        if self.failure_count >= self.config.failure_threshold:
            return True
        
        # Check error rate threshold (need minimum requests)
        if (self.metrics.total_requests >= self.config.minimum_requests and
            self.metrics.error_rate_percent >= self.config.error_rate_threshold):
            return True
        
        return False
    
    def is_request_allowed(self) -> bool:
        """Check if request is allowed through circuit breaker"""
        with self.lock:
            if self.state == CircuitBreakerState.CLOSED:
                return True
            elif self.state == CircuitBreakerState.HALF_OPEN:
                # Allow limited requests in half-open state
                return self.success_count < self.config.success_threshold
            else:  # OPEN
                return False
    
    async def execute(self, 
                     operation: Callable,
                     operation_name: str = "operation",
                     *args, **kwargs) -> Any:
        """Execute operation with circuit breaker protection"""
        
        if not self.is_request_allowed():
            raise Exception(f"Circuit breaker {self.name} is OPEN - request rejected")
        
        start_time = time.time()
        success = False
        result = None
        
        try:
            if asyncio.iscoroutinefunction(operation):
                result = await operation(*args, **kwargs)
            else:
                result = operation(*args, **kwargs)
            success = True
            return result
            
        except Exception as e:
            logger.error(f"Operation {operation_name} failed in circuit breaker {self.name}: {e}")
            raise
            
        finally:
            response_time_ms = (time.time() - start_time) * 1000
            self._record_request(success, response_time_ms)
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get current health status and metrics"""
        with self.lock:
            return {
                "name": self.name,
                "state": self.state.value,
                "metrics": {
                    "total_requests": self.metrics.total_requests,
                    "successful_requests": self.metrics.successful_requests,
                    "failed_requests": self.metrics.failed_requests,
                    "error_rate_percent": round(self.metrics.error_rate_percent, 2),
                    "availability_percent": round(self.metrics.availability_percent, 2),
                    "average_response_time_ms": round(self.metrics.average_response_time_ms, 2)
                },
                "state_info": {
                    "failure_count": self.failure_count,
                    "success_count": self.success_count,
                    "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None
                },
                "config": {
                    "failure_threshold": self.config.failure_threshold,
                    "success_threshold": self.config.success_threshold,
                    "timeout_ms": self.config.timeout_ms,
                    "error_rate_threshold": self.config.error_rate_threshold,
                    "minimum_requests": self.config.minimum_requests
                }
            }

class ResilientExecutor:
    """Combines exponential backoff with circuit breaker for maximum resilience"""
    
    def __init__(self, 
                 name: str,
                 retry_config: Optional[RetryConfig] = None,
                 circuit_config: Optional[CircuitBreakerConfig] = None):
        self.name = name
        self.retry_config = retry_config or RetryConfig()
        self.circuit_breaker = CircuitBreaker(name, circuit_config or CircuitBreakerConfig())
        
    async def execute(self,
                     operation: Callable,
                     operation_name: Optional[str] = None,
                     *args, **kwargs) -> Any:
        """Execute operation with both circuit breaker and retry logic"""
        op_name = operation_name or f"{self.name}_operation"
        
        # Create retry executor with circuit breaker integration
        async def protected_operation(*args, **kwargs):
            return await self.circuit_breaker.execute(operation, op_name, *args, **kwargs)
        
        backoff = ExponentialBackoff(self.retry_config)
        return await backoff.execute_with_retry(protected_operation, op_name, *args, **kwargs)
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive health status"""
        return {
            "executor_name": self.name,
            "circuit_breaker": self.circuit_breaker.get_health_status(),
            "retry_config": {
                "max_attempts": self.retry_config.max_attempts,
                "initial_delay_ms": self.retry_config.initial_delay_ms,
                "max_delay_ms": self.retry_config.max_delay_ms,
                "timeout_ms": self.retry_config.timeout_ms
            }
        }

class GracefulShutdownManager:
    """Implements graceful shutdown patterns following Kubernetes best practices"""
    
    def __init__(self, shutdown_timeout_seconds: float = 30.0):
        self.shutdown_timeout = shutdown_timeout_seconds
        self.shutdown_handlers = []
        self.is_shutting_down = False
        
    def register_shutdown_handler(self, handler: Callable, priority: int = 0):
        """Register shutdown handler (higher priority runs first)"""
        self.shutdown_handlers.append((priority, handler))
        self.shutdown_handlers.sort(key=lambda x: x[0], reverse=True)
    
    async def shutdown(self):
        """Execute graceful shutdown sequence"""
        if self.is_shutting_down:
            logger.warning("Shutdown already in progress")
            return
        
        self.is_shutting_down = True
        logger.info(f"Starting graceful shutdown (timeout: {self.shutdown_timeout}s)")
        
        start_time = time.time()
        
        for priority, handler in self.shutdown_handlers:
            try:
                remaining_time = self.shutdown_timeout - (time.time() - start_time)
                if remaining_time <= 0:
                    logger.warning("Shutdown timeout reached, forcing exit")
                    break
                
                logger.info(f"Executing shutdown handler (priority: {priority})")
                
                if asyncio.iscoroutinefunction(handler):
                    await asyncio.wait_for(handler(), timeout=remaining_time)
                else:
                    handler()
                    
            except Exception as e:
                logger.error(f"Shutdown handler failed: {e}")
        
        logger.info("Graceful shutdown completed")

# Integration helpers for existing DevAge system
def create_devage_resilient_executor() -> ResilientExecutor:
    """Create resilient executor with DevAge-optimized settings"""
    retry_config = RetryConfig(
        max_attempts=3,
        initial_delay_ms=500.0,
        max_delay_ms=10000.0,  # 10 seconds max
        backoff_multiplier=2.0,
        jitter_factor=0.2,  # 20% jitter for distributed systems
        timeout_ms=10000.0  # 10 second timeout
    )
    
    circuit_config = CircuitBreakerConfig(
        failure_threshold=3,
        success_threshold=2,
        timeout_ms=30000.0,  # 30 second circuit breaker timeout
        error_rate_threshold=40.0,  # 40% error rate threshold
        minimum_requests=5
    )
    
    return ResilientExecutor("devage_system", retry_config, circuit_config)

# Usage example for integration
async def example_resilient_service_call():
    """Example of how to use resilient patterns"""
    executor = create_devage_resilient_executor()
    
    async def potentially_failing_service():
        # Simulate service that might fail
        if random.random() < 0.3:  # 30% failure rate
            raise Exception("Service temporarily unavailable")
        return "Service response"
    
    try:
        result = await executor.execute(
            potentially_failing_service,
            "example_service_call"
        )
        logger.info(f"Service call succeeded: {result}")
        return result
    except Exception as e:
        logger.error(f"Service call failed after all retries: {e}")
        raise

if __name__ == "__main__":
    # Test the resilience patterns
    async def test_resilience():
        await example_resilient_service_call()
    
    asyncio.run(test_resilience())