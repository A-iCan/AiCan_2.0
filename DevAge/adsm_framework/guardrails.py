#!/usr/bin/env python3
"""
ADSM Guardrails - Zero Regression Protection
Circuit breakers, canary deployment, auto-rollback
"""

import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum


class CircuitState(Enum):
    CLOSED = "CLOSED"      # Normal operation
    OPEN = "OPEN"          # Failing, block requests
    HALF_OPEN = "HALF_OPEN"  # Testing recovery


@dataclass
class GoldenSignals:
    """The 4 golden signals of monitoring"""
    latency_p95_ms: float
    error_rate_percent: float
    throughput_ops_sec: float
    saturation_percent: float
    
    def is_healthy(self, baseline: 'GoldenSignals', tolerance: float = 0.1) -> bool:
        """Check if within tolerance of baseline"""
        return (
            self.latency_p95_ms <= baseline.latency_p95_ms * (1 + tolerance) and
            self.error_rate_percent <= baseline.error_rate_percent * (1 + tolerance) and
            self.throughput_ops_sec >= baseline.throughput_ops_sec * (1 - tolerance) and
            self.saturation_percent <= baseline.saturation_percent * (1 + tolerance)
        )


class CircuitBreaker:
    """Circuit breaker pattern for fault tolerance"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout_seconds: int = 60,
        success_threshold: int = 3
    ):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.success_threshold = success_threshold
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
    
    def call(self, func: Callable, *args, **kwargs):
        """Execute function through circuit breaker"""
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                print(f"[CircuitBreaker] OPEN → HALF_OPEN (timeout expired)")
            else:
                raise Exception("Circuit breaker is OPEN - calls blocked")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _on_success(self):
        """Handle successful call"""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                print(f"[CircuitBreaker] HALF_OPEN → CLOSED (recovery confirmed)")
        elif self.state == CircuitState.CLOSED:
            self.failure_count = max(0, self.failure_count - 1)
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            print(f"[CircuitBreaker] CLOSED → OPEN (failure threshold reached)")
    
    def _should_attempt_reset(self) -> bool:
        """Check if timeout has expired"""
        if self.last_failure_time is None:
            return False
        elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
        return elapsed >= self.timeout_seconds


class CanaryDeployment:
    """Gradual rollout with automatic rollback"""
    
    def __init__(
        self,
        stages: List[int] = [10, 25, 50, 100],
        stage_duration_minutes: int = 60,
        baseline: Optional[GoldenSignals] = None
    ):
        self.stages = stages
        self.stage_duration_minutes = stage_duration_minutes
        self.baseline = baseline
        
        self.current_stage = 0
        self.stage_start_time: Optional[datetime] = None
        self.is_rolled_back = False
    
    def start(self):
        """Start canary deployment"""
        self.current_stage = 0
        self.stage_start_time = datetime.utcnow()
        print(f"[Canary] Started at {self.stages[0]}% traffic")
    
    def check_and_advance(self, current_signals: GoldenSignals) -> bool:
        """Check health and advance to next stage if safe"""
        if self.is_rolled_back:
            return False
        
        # Check if current stage is healthy
        if self.baseline and not current_signals.is_healthy(self.baseline):
            self._rollback(current_signals)
            return False
        
        # Check if enough time has passed
        elapsed = (datetime.utcnow() - self.stage_start_time).total_seconds() / 60
        if elapsed < self.stage_duration_minutes:
            return False  # Still in current stage
        
        # Advance to next stage
        if self.current_stage < len(self.stages) - 1:
            self.current_stage += 1
            self.stage_start_time = datetime.utcnow()
            print(f"[Canary] Advanced to {self.stages[self.current_stage]}% traffic")
            return True
        else:
            print(f"[Canary] Deployment complete - 100% traffic")
            return True
    
    def _rollback(self, signals: GoldenSignals):
        """Automatic rollback on health check failure"""
        self.is_rolled_back = True
        print(f"[Canary] ❌ ROLLBACK TRIGGERED")
        print(f"  Latency: {signals.latency_p95_ms}ms (baseline: {self.baseline.latency_p95_ms}ms)")
        print(f"  Error Rate: {signals.error_rate_percent}% (baseline: {self.baseline.error_rate_percent}%)")
        print(f"  Throughput: {signals.throughput_ops_sec} ops/s (baseline: {self.baseline.throughput_ops_sec} ops/s)")


class FeatureFlag:
    """Feature flag for instant rollback"""
    
    def __init__(self, name: str, enabled: bool = False):
        self.name = name
        self.enabled = enabled
        self.rollout_percentage = 0
    
    def is_enabled(self, user_id: Optional[str] = None) -> bool:
        """Check if feature is enabled"""
        if not self.enabled:
            return False
        
        if self.rollout_percentage == 100:
            return True
        
        if user_id and self.rollout_percentage > 0:
            # Consistent hashing for gradual rollout
            hash_val = hash(f"{self.name}:{user_id}") % 100
            return hash_val < self.rollout_percentage
        
        return False
    
    def enable(self):
        """Enable feature for all"""
        self.enabled = True
        self.rollout_percentage = 100
    
    def disable(self):
        """Instant rollback"""
        self.enabled = False
        self.rollout_percentage = 0
        print(f"[FeatureFlag] '{self.name}' disabled (instant rollback)")


class GuardrailMonitor:
    """Monitor guardrails and trigger rollbacks"""
    
    def __init__(self):
        self.baseline: Optional[GoldenSignals] = None
        self.rollback_triggers: List[Callable] = []
        self.alerts: List[str] = []
    
    def set_baseline(self, signals: GoldenSignals):
        """Set baseline golden signals"""
        self.baseline = signals
        print(f"[Guardrails] Baseline set:")
        print(f"  Latency P95: {signals.latency_p95_ms}ms")
        print(f"  Error Rate: {signals.error_rate_percent}%")
        print(f"  Throughput: {signals.throughput_ops_sec} ops/s")
    
    def check(self, current: GoldenSignals) -> bool:
        """Check if current signals are within safe bounds"""
        if not self.baseline:
            return True  # No baseline, assume safe
        
        violations = []
        
        # P0: Error rate (zero tolerance)
        if current.error_rate_percent > 1.0:
            violations.append(f"ERROR_RATE_CRITICAL: {current.error_rate_percent}% > 1%")
        
        # P1: Latency degradation
        if current.latency_p95_ms > self.baseline.latency_p95_ms * 1.5:
            violations.append(f"LATENCY_DEGRADATION: {current.latency_p95_ms}ms > {self.baseline.latency_p95_ms * 1.5}ms")
        
        # P1: Throughput drop
        if current.throughput_ops_sec < self.baseline.throughput_ops_sec * 0.8:
            violations.append(f"THROUGHPUT_DROP: {current.throughput_ops_sec} < {self.baseline.throughput_ops_sec * 0.8}")
        
        if violations:
            for violation in violations:
                self.alerts.append(violation)
                print(f"[Guardrails] ⚠️  {violation}")
            return False
        
        return True
    
    def add_rollback_trigger(self, trigger: Callable):
        """Add custom rollback trigger"""
        self.rollback_triggers.append(trigger)
    
    def execute_rollback(self):
        """Execute all rollback triggers"""
        print(f"[Guardrails] 🚨 EXECUTING ROLLBACK")
        for trigger in self.rollback_triggers:
            try:
                trigger()
            except Exception as e:
                print(f"[Guardrails] Rollback trigger failed: {e}")


if __name__ == "__main__":
    print("=== ADSM Guardrails Demo ===\n")
    
    # Circuit Breaker
    print("1. Circuit Breaker Test:")
    cb = CircuitBreaker(failure_threshold=3, timeout_seconds=5)
    
    def flaky_service():
        import random
        if random.random() < 0.7:
            raise Exception("Service failure")
        return "Success"
    
    for i in range(10):
        try:
            result = cb.call(flaky_service)
            print(f"  Call {i+1}: {result}")
        except Exception as e:
            print(f"  Call {i+1}: {e}")
        time.sleep(0.5)
    
    # Canary Deployment
    print("\n2. Canary Deployment Test:")
    baseline = GoldenSignals(
        latency_p95_ms=100,
        error_rate_percent=0.1,
        throughput_ops_sec=1000,
        saturation_percent=50
    )
    
    canary = CanaryDeployment(
        stages=[10, 25, 50, 100],
        stage_duration_minutes=1,
        baseline=baseline
    )
    canary.start()
    
    # Simulate degraded performance
    degraded = GoldenSignals(
        latency_p95_ms=200,  # 2x baseline
        error_rate_percent=0.2,
        throughput_ops_sec=900,
        saturation_percent=60
    )
    canary.check_and_advance(degraded)
    
    # Feature Flag
    print("\n3. Feature Flag Test:")
    flag = FeatureFlag("new_caching_layer", enabled=True)
    print(f"  Flag enabled: {flag.is_enabled()}")
    flag.disable()
    print(f"  After rollback: {flag.is_enabled()}")

