"""Guardrails Engine - Multi-layer validation gates for zero-regression guarantee

Implements baseline guardrails with configurable thresholds and tolerances.
Prevents deployment if metrics violate safety constraints.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


@dataclass
class GuardrailViolation:
    """Record of a guardrail violation"""
    guardrail_name: str
    metric_name: str
    current_value: float
    threshold: float
    tolerance: float
    message: str
    severity: str  # warning, error, critical
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class BaselineGuardrail:
    """Baseline guardrail with threshold and tolerance"""
    name: str
    metric_name: str
    baseline: float
    tolerance: float  # percentage (e.g., 0.5 = 50%)
    direction: str  # "less_than" or "greater_than"
    
    @property
    def threshold(self) -> float:
        """Calculate threshold based on baseline and tolerance

        For "less_than" (max allowed, e.g., latency < threshold):
            - Normal: baseline * (1 + tolerance)
            - Example: baseline=1%, tolerance=0.5 (50%) → max=1.5%
            - Zero baseline: tolerance already in absolute units
            - Example: baseline=0%, tolerance=20 → max=20%

        For "greater_than" (min allowed, e.g., success_rate > threshold):
            - Normal: baseline * (1 + tolerance)
            - Example: baseline=99%, tolerance=0.1 (10%) → min=108.9%
            - Floor case (negative tolerance): baseline * (1 + tolerance)
            - Example: baseline=99%, tolerance=-0.05 (-5%) → min=94.05%
            - Special: baseline=100%, tolerance=-0.3 (-30%) → min=70%
            - Zero baseline: tolerance is absolute value
            - Example: baseline=0%, tolerance=20 → min=20%
        """
        if self.baseline == 0:
            # When baseline is 0, tolerance is absolute value (not percentage of 0)
            return self.tolerance
        else:
            # Standard percentage-based calculation
            return self.baseline * (1 + self.tolerance)
    
    def check(self, current_value: float) -> Optional[GuardrailViolation]:
        """Check if value violates guardrail"""
        if self.direction == "less_than":
            if current_value > self.threshold:
                return GuardrailViolation(
                    guardrail_name=self.name,
                    metric_name=self.metric_name,
                    current_value=current_value,
                    threshold=self.threshold,
                    tolerance=self.tolerance,
                    message=f"{self.metric_name} ({current_value}) exceeds threshold ({self.threshold})",
                    severity="error"
                )
        else:
            if current_value < self.threshold:
                return GuardrailViolation(
                    guardrail_name=self.name,
                    metric_name=self.metric_name,
                    current_value=current_value,
                    threshold=self.threshold,
                    tolerance=self.tolerance,
                    message=f"{self.metric_name} ({current_value}) below threshold ({self.threshold})",
                    severity="error"
                )
        return None


class GuardrailEngine:
    """Multi-layer validation gate enforcement"""
    
    def __init__(self):
        self.guardrails: Dict[str, BaselineGuardrail] = {}
        self.violation_history: List[GuardrailViolation] = []
        logger.info("GuardrailEngine initialized")
    
    def register_guardrail(self, guardrail: BaselineGuardrail) -> None:
        """Register a guardrail"""
        self.guardrails[guardrail.name] = guardrail
        logger.info(f"Registered guardrail: {guardrail.name}")
    
    def check_all_guardrails(self, metrics: Dict[str, float]) -> tuple[bool, List[GuardrailViolation]]:
        """Check all guardrails against metrics
        
        Returns:
            (passed: bool, violations: List[GuardrailViolation])
        """
        violations = []
        
        for guardrail in self.guardrails.values():
            if guardrail.metric_name in metrics:
                violation = guardrail.check(metrics[guardrail.metric_name])
                if violation:
                    violations.append(violation)
                    self.violation_history.append(violation)
                    logger.error(f"Guardrail violation: {violation.message}")
        
        passed = len(violations) == 0
        return passed, violations
    
    def get_violations(self) -> List[GuardrailViolation]:
        """Get violation history"""
        return self.violation_history


def create_standard_guardrails() -> GuardrailEngine:
    """Create engine with 7 standard production guardrails"""
    engine = GuardrailEngine()
    
    # Standard production guardrails
    guardrails = [
        BaselineGuardrail(
            name="error_rate",
            metric_name="error_rate_percent",
            baseline=1.0,  # 1% baseline
            tolerance=0.5,  # 50% tolerance = 1.5% max
            direction="less_than"
        ),
        BaselineGuardrail(
            name="latency_p95",
            metric_name="latency_p95_ms",
            baseline=5000,  # 5s baseline
            tolerance=0.2,  # 20% tolerance = 6s max
            direction="less_than"
        ),
        BaselineGuardrail(
            name="cost_per_request",
            metric_name="cost_per_request_dollars",
            baseline=0.10,  # $0.10 baseline
            tolerance=0.5,  # 50% tolerance = $0.15 max
            direction="less_than"
        ),
        BaselineGuardrail(
            name="success_rate",
            metric_name="success_rate_percent",
            baseline=99.0,  # 99% baseline
            tolerance=-0.05,  # -5% tolerance = 94% min
            direction="greater_than"
        ),
        BaselineGuardrail(
            name="validation_score",
            metric_name="validation_score_percent",
            baseline=100.0,  # 100% baseline
            tolerance=-0.3,  # -30% tolerance = 70% min
            direction="greater_than"
        ),
        BaselineGuardrail(
            name="performance_regression",
            metric_name="performance_regression_percent",
            baseline=0.0,  # 0% baseline
            tolerance=20.0,  # 20 percentage points max regression (absolute value when baseline=0)
            direction="less_than"
        ),
        BaselineGuardrail(
            name="reliability_regression",
            metric_name="reliability_regression_percent",
            baseline=0.0,  # 0% baseline
            tolerance=10.0,  # 10 percentage points max regression (absolute value when baseline=0)
            direction="less_than"
        ),
    ]
    
    for guardrail in guardrails:
        engine.register_guardrail(guardrail)
    
    logger.info(f"Created {len(guardrails)} standard guardrails")
    return engine
