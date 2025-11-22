"""Integration Pipeline - Canary deployment strategy"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional
from .metrics_engine import GoldenSignals


class DeploymentStage(str, Enum):
    """Canary deployment stages"""
    CANARY_5 = "5%"  # 5% traffic
    CANARY_25 = "25%"  # 25% traffic
    CANARY_50 = "50%"  # 50% traffic
    FULL = "100%"  # Full deployment


@dataclass
class ValidationGate:
    """Validation gate configuration"""
    error_rate_max: float = 1.5
    latency_p95_max_ms: float = 6000
    cost_max_per_request: float = 0.15
    success_rate_min: float = 94.0


class IntegrationPipeline:
    """Safe integration with canary deployments"""

    def __init__(self, validation_gate: Optional[ValidationGate] = None):
        """Initialize pipeline"""
        self.gate = validation_gate or ValidationGate()
        self.current_stage = DeploymentStage.CANARY_5
        self.passed_stages = []

    def validate_metrics(self, signals: GoldenSignals) -> bool:
        """Validate metrics against gate"""
        return (
            signals.error_rate <= self.gate.error_rate_max and
            signals.latency_p95_ms <= self.gate.latency_p95_max_ms and
            signals.success_rate >= self.gate.success_rate_min
        )

    def advance_stage(self) -> bool:
        """Advance to next deployment stage"""
        stages = list(DeploymentStage)
        current_idx = stages.index(self.current_stage)

        if current_idx < len(stages) - 1:
            next_stage = stages[current_idx + 1]
            self.current_stage = next_stage
            self.passed_stages.append(self.current_stage)
            return True

        return False

    def is_fully_deployed(self) -> bool:
        """Check if fully deployed"""
        return self.current_stage == DeploymentStage.FULL

    def rollback(self) -> None:
        """Rollback to previous stage"""
        if len(self.passed_stages) > 0:
            self.passed_stages.pop()
            self.current_stage = self.passed_stages[-1] if self.passed_stages else DeploymentStage.CANARY_5
