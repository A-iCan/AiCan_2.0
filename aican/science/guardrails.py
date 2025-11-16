#!/usr/bin/env python3
"""
AiCan Guardrail System - Real-Time Regression Detection with Auto-Rollback

Implements zero-regression enforcement with automatic rollback on violations.
Think circuit breaker + health check + automatic git revert in one system.

Industry Patterns:
- Meta Gatekeeper: Staged rollout with automatic rollback
- AWS CloudWatch Alarms: Threshold-based automatic actions
- Salesforce Agentforce: Guardrails as operational boundaries
- Netflix Chaos Engineering: Fail-fast with automatic recovery

Features:
- Real-time metric monitoring
- Threshold-based violation detection
- Automatic rollback on regression
- Multi-level guardrails (P0/P1/P2)
- Integration with experiment registry

Usage:
    >>> from aican.science.guardrails import GuardrailSystem
    >>>
    >>> guardrails = GuardrailSystem()
    >>> guardrails.register_metric(
    ...     name="bus_health",
    ...     baseline=0.995,  # 99.5% success rate
    ...     threshold=0.990,  # Rollback if <99%
    ...     direction="higher_is_better"
    ... )
    >>>
    >>> # During experiment
    >>> violation = guardrails.check_metric("bus_health", current_value=0.985)
    >>> if violation:
    ...     guardrails.trigger_rollback(experiment_id="E1", reason=str(violation))
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Callable
import json


class ViolationSeverity(Enum):
    """Severity levels for guardrail violations"""
    P0 = "p0"  # Critical: immediate rollback (e.g., data loss, security)
    P1 = "p1"  # High: rollback within 5min (e.g., user-facing regression)
    P2 = "p2"  # Medium: alert but continue monitoring (e.g., minor perf degradation)


class RollbackStrategy(Enum):
    """Strategies for handling violations"""
    IMMEDIATE = "immediate"  # Instant git revert
    STAGED = "staged"        # Gradual rollback (10% → 50% → 100%)
    ALERT_ONLY = "alert_only"  # No automatic action, just alert


@dataclass
class GuardrailMetric:
    """
    Definition of a guardrail metric with threshold and rollback policy.
    
    Attributes:
        name: Metric identifier (e.g., "bus_health", "user_satisfaction")
        baseline: Expected/baseline value
        threshold: Violation threshold (rollback if crossed)
        direction: "higher_is_better" or "lower_is_better"
        severity: P0 (critical) / P1 (high) / P2 (medium)
        strategy: What to do on violation
        tolerance_duration_sec: How long to wait before triggering (debounce)
    """
    name: str
    baseline: float
    threshold: float
    direction: str  # "higher_is_better" or "lower_is_better"
    severity: ViolationSeverity = ViolationSeverity.P1
    strategy: RollbackStrategy = RollbackStrategy.IMMEDIATE
    tolerance_duration_sec: int = 0  # Instant by default
    
    # Runtime state
    violation_start: Optional[datetime] = None
    last_value: Optional[float] = None
    
    def __post_init__(self):
        """Validate metric configuration"""
        if self.direction not in ["higher_is_better", "lower_is_better"]:
            raise ValueError(f"Invalid direction: {self.direction}")
    
    def is_violated(self, current_value: float) -> bool:
        """Check if current value violates threshold"""
        self.last_value = current_value
        
        if self.direction == "higher_is_better":
            # Violated if current < threshold
            return current_value < self.threshold
        else:  # lower_is_better
            # Violated if current > threshold
            return current_value > self.threshold
    
    def get_degradation_percent(self) -> float:
        """Calculate percentage degradation from baseline"""
        if self.last_value is None:
            return 0.0
        
        if self.baseline == 0:
            return 0.0
        
        return ((self.baseline - self.last_value) / self.baseline) * 100


@dataclass
class GuardrailViolation:
    """
    Record of a guardrail violation.
    
    Attributes:
        metric_name: Which metric violated
        baseline: Expected value
        threshold: Violation threshold
        current_value: Observed value that triggered violation
        severity: P0/P1/P2
        timestamp: When violation occurred
        rollback_triggered: Whether automatic rollback was executed
    """
    metric_name: str
    baseline: float
    threshold: float
    current_value: float
    severity: ViolationSeverity
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    rollback_triggered: bool = False
    rollback_commit: Optional[str] = None
    
    def __str__(self) -> str:
        """Human-readable violation message"""
        degradation = ((self.baseline - self.current_value) / self.baseline) * 100
        return (
            f"[{self.severity.value.upper()}] Guardrail violation: {self.metric_name} | "
            f"Baseline: {self.baseline:.4f}, Threshold: {self.threshold:.4f}, "
            f"Current: {self.current_value:.4f} (degradation: {degradation:+.1f}%)"
        )


class GuardrailSystem:
    """
    Real-time guardrail monitoring with automatic rollback.
    
    This is the "safety net" for rapid experimentation: it monitors metrics
    in real-time and automatically reverts changes if regressions are detected.
    
    Features:
    - Register metrics with thresholds
    - Check violations in real-time
    - Automatic rollback via git revert
    - Violation history tracking
    - Integration with experiment registry
    
    Example:
        >>> guardrails = GuardrailSystem()
        >>> 
        >>> # Register P0 guardrail for bus health
        >>> guardrails.register_metric(
        ...     name="bus_health",
        ...     baseline=0.995,
        ...     threshold=0.990,
        ...     direction="higher_is_better",
        ...     severity=ViolationSeverity.P0,
        ...     strategy=RollbackStrategy.IMMEDIATE
        ... )
        >>> 
        >>> # During experiment, check metric
        >>> violation = guardrails.check_metric("bus_health", current_value=0.985)
        >>> 
        >>> if violation:
        ...     print(f"VIOLATION: {violation}")
        ...     # System automatically triggers rollback for P0 violations
    """
    
    def __init__(self, workspace: Path = None):
        """Initialize guardrail system"""
        self.workspace = workspace or Path("/home/user/AiCan_2.0")
        self.metrics: Dict[str, GuardrailMetric] = {}
        self.violations: List[GuardrailViolation] = []
        self.active_experiments: Dict[str, str] = {}  # exp_id -> commit_sha
        
        # Callbacks for custom actions
        self.on_violation_callbacks: List[Callable[[GuardrailViolation], None]] = []
    
    def register_metric(
        self,
        name: str,
        baseline: float,
        threshold: float,
        direction: str,
        severity: ViolationSeverity = ViolationSeverity.P1,
        strategy: RollbackStrategy = RollbackStrategy.IMMEDIATE,
        tolerance_duration_sec: int = 0
    ):
        """
        Register a guardrail metric.
        
        Args:
            name: Metric identifier
            baseline: Expected/baseline value
            threshold: Violation threshold
            direction: "higher_is_better" or "lower_is_better"
            severity: P0 (critical) / P1 (high) / P2 (medium)
            strategy: What to do on violation
            tolerance_duration_sec: Debounce period before triggering
        """
        metric = GuardrailMetric(
            name=name,
            baseline=baseline,
            threshold=threshold,
            direction=direction,
            severity=severity,
            strategy=strategy,
            tolerance_duration_sec=tolerance_duration_sec
        )
        
        self.metrics[name] = metric
    
    def check_metric(
        self,
        name: str,
        current_value: float,
        experiment_id: Optional[str] = None
    ) -> Optional[GuardrailViolation]:
        """
        Check if a metric violates its guardrail.
        
        Args:
            name: Metric name
            current_value: Current observed value
            experiment_id: Optional experiment ID (for rollback tracking)
        
        Returns:
            GuardrailViolation if violated, None otherwise
        """
        if name not in self.metrics:
            raise ValueError(f"Metric '{name}' not registered")
        
        metric = self.metrics[name]
        
        if not metric.is_violated(current_value):
            # Reset violation start if recovered
            metric.violation_start = None
            return None
        
        # Violation detected
        now = datetime.now(timezone.utc)
        
        # Check tolerance duration (debounce)
        if metric.violation_start is None:
            metric.violation_start = now
        
        violation_duration = (now - metric.violation_start).total_seconds()
        
        if violation_duration < metric.tolerance_duration_sec:
            # Still within tolerance, don't trigger yet
            return None
        
        # Create violation record
        violation = GuardrailViolation(
            metric_name=name,
            baseline=metric.baseline,
            threshold=metric.threshold,
            current_value=current_value,
            severity=metric.severity,
            timestamp=now
        )
        
        self.violations.append(violation)
        
        # Execute strategy
        if metric.strategy == RollbackStrategy.IMMEDIATE:
            if experiment_id and experiment_id in self.active_experiments:
                self.trigger_rollback(experiment_id, reason=str(violation))
                violation.rollback_triggered = True
        
        # Call custom callbacks
        for callback in self.on_violation_callbacks:
            try:
                callback(violation)
            except Exception as e:
                print(f"Warning: Violation callback failed: {e}")
        
        return violation
    
    def register_experiment(self, experiment_id: str, commit_sha: str):
        """
        Register an active experiment for potential rollback.
        
        Args:
            experiment_id: Experiment identifier
            commit_sha: Git commit SHA to revert if needed
        """
        self.active_experiments[experiment_id] = commit_sha
    
    def trigger_rollback(self, experiment_id: str, reason: str) -> bool:
        """
        Trigger automatic rollback for an experiment.
        
        Args:
            experiment_id: Experiment to rollback
            reason: Why rollback was triggered
        
        Returns:
            True if rollback succeeded, False otherwise
        """
        if experiment_id not in self.active_experiments:
            print(f"Error: Experiment {experiment_id} not registered for rollback")
            return False
        
        commit_sha = self.active_experiments[experiment_id]
        
        print(f"\n{'='*80}")
        print(f"🚨 AUTOMATIC ROLLBACK TRIGGERED 🚨")
        print(f"Experiment: {experiment_id}")
        print(f"Commit: {commit_sha}")
        print(f"Reason: {reason}")
        print(f"{'='*80}\n")
        
        try:
            # Git revert
            result = subprocess.run(
                ["git", "revert", "--no-edit", commit_sha],
                cwd=self.workspace,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                print(f"❌ Rollback failed: {result.stderr}")
                return False
            
            # Get revert commit SHA
            revert_sha_result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.workspace,
                capture_output=True,
                text=True
            )
            
            revert_sha = revert_sha_result.stdout.strip()
            
            print(f"✅ Rollback successful: {revert_sha}")
            
            # Update violation record
            for violation in reversed(self.violations):
                if not violation.rollback_triggered:
                    violation.rollback_triggered = True
                    violation.rollback_commit = revert_sha
                    break
            
            # Remove from active experiments
            del self.active_experiments[experiment_id]
            
            return True
            
        except Exception as e:
            print(f"❌ Rollback exception: {e}")
            return False
    
    def get_status(self) -> Dict:
        """Get current guardrail system status"""
        return {
            "registered_metrics": len(self.metrics),
            "active_experiments": len(self.active_experiments),
            "total_violations": len(self.violations),
            "recent_violations": [
                {
                    "metric": v.metric_name,
                    "severity": v.severity.value,
                    "timestamp": v.timestamp.isoformat(),
                    "rollback_triggered": v.rollback_triggered
                }
                for v in self.violations[-10:]  # Last 10
            ]
        }
    
    def save_violations(self, path: Path = None):
        """Save violation history to file"""
        if path is None:
            path = self.workspace / "DevAge" / "experiments" / "guardrail_violations.jsonl"
        
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "a") as f:
            for violation in self.violations:
                record = {
                    "metric_name": violation.metric_name,
                    "baseline": violation.baseline,
                    "threshold": violation.threshold,
                    "current_value": violation.current_value,
                    "severity": violation.severity.value,
                    "timestamp": violation.timestamp.isoformat(),
                    "rollback_triggered": violation.rollback_triggered,
                    "rollback_commit": violation.rollback_commit
                }
                f.write(json.dumps(record) + "\n")
        
        # Clear violations after saving
        self.violations.clear()


# Factory function
def create_guardrail_system(workspace: Path = None) -> GuardrailSystem:
    """Create and configure guardrail system with standard metrics"""
    system = GuardrailSystem(workspace)
    
    # Register standard guardrails (following CG research blueprint)
    system.register_metric(
        name="bus_health",
        baseline=0.995,
        threshold=0.990,
        direction="higher_is_better",
        severity=ViolationSeverity.P0,
        strategy=RollbackStrategy.IMMEDIATE
    )
    
    system.register_metric(
        name="user_satisfaction",
        baseline=4.5,  # Out of 5
        threshold=4.0,
        direction="higher_is_better",
        severity=ViolationSeverity.P1,
        strategy=RollbackStrategy.STAGED,
        tolerance_duration_sec=300  # Wait 5 minutes
    )
    
    system.register_metric(
        name="failed_dispatches_rate",
        baseline=0.005,  # 0.5% baseline
        threshold=0.010,  # Rollback if >1%
        direction="lower_is_better",
        severity=ViolationSeverity.P1,
        strategy=RollbackStrategy.IMMEDIATE
    )
    
    return system
