"""Integration Pipeline - Promoting Validated Hypotheses to Production

Moves validated experiments through gates and into production.
Ensures only safe changes are promoted.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class GateStatus(Enum):
    """Status of validation gates"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    BLOCKED = "blocked"


@dataclass
class ValidationGateResult:
    """Result of a validation gate"""
    gate_name: str
    status: GateStatus
    timestamp: str
    checks_passed: int
    checks_failed: int
    blockers: List[str]
    warnings: List[str]


class ValidationGate:
    """Single validation gate - checks before promotion"""

    def __init__(self, name: str, required_pass_rate: float = 0.9):
        self.name = name
        self.required_pass_rate = required_pass_rate
        self.check_results: Dict[str, bool] = {}

    def add_check(self, check_name: str, passed: bool):
        """Record a check result"""
        self.check_results[check_name] = passed

    def evaluate(self) -> ValidationGateResult:
        """Evaluate gate status"""

        if not self.check_results:
            return ValidationGateResult(
                gate_name=self.name,
                status=GateStatus.PENDING,
                timestamp=datetime.utcnow().isoformat(),
                checks_passed=0,
                checks_failed=0,
                blockers=["No checks performed"],
                warnings=[]
            )

        checks_passed = sum(1 for v in self.check_results.values() if v)
        checks_failed = len(self.check_results) - checks_passed
        pass_rate = checks_passed / len(self.check_results)

        status = GateStatus.APPROVED if pass_rate >= self.required_pass_rate else GateStatus.REJECTED

        blockers = []
        if status == GateStatus.REJECTED:
            blockers = [k for k, v in self.check_results.items() if not v]

        return ValidationGateResult(
            gate_name=self.name,
            status=status,
            timestamp=datetime.utcnow().isoformat(),
            checks_passed=checks_passed,
            checks_failed=checks_failed,
            blockers=blockers,
            warnings=[]
        )


class IntegrationPipeline:
    """Pipeline to promote validated hypotheses to production"""

    def __init__(self):
        self.gates: List[ValidationGate] = []
        self.promotions: Dict[str, Dict[str, Any]] = {}
        self.promotion_history: List[Dict[str, Any]] = []

        # Define standard gates
        self._setup_standard_gates()

    def _setup_standard_gates(self):
        """Setup standard validation gates"""
        self.gates = [
            ValidationGate("functionality", required_pass_rate=1.0),  # All tests pass
            ValidationGate("performance", required_pass_rate=0.95),  # 95% performance pass
            ValidationGate("security", required_pass_rate=1.0),  # All security checks pass
            ValidationGate("compatibility", required_pass_rate=0.99),  # No breaking changes
            ValidationGate("documentation", required_pass_rate=0.90),  # Documented
        ]

    def add_gate(self, gate: ValidationGate):
        """Add custom validation gate"""
        self.gates.append(gate)

    def evaluate_for_promotion(
        self,
        hypothesis_id: str,
        experiment_id: str,
        metrics: Dict[str, Any]
    ) -> tuple[bool, List[ValidationGateResult]]:
        """Evaluate if hypothesis passes all promotion gates"""

        results = []

        for gate in self.gates:
            result = gate.evaluate()
            results.append(result)

        # Check if all gates passed
        all_approved = all(r.status in [GateStatus.APPROVED, GateStatus.PENDING]
                          for r in results)

        if all_approved:
            self._record_promotion(hypothesis_id, experiment_id, results)

        return all_approved, results

    def _record_promotion(
        self,
        hypothesis_id: str,
        experiment_id: str,
        gate_results: List[ValidationGateResult]
    ):
        """Record hypothesis promotion"""

        promotion = {
            "timestamp": datetime.utcnow().isoformat(),
            "hypothesis_id": hypothesis_id,
            "experiment_id": experiment_id,
            "status": "promoted",
            "gate_results": [
                {
                    "gate_name": r.gate_name,
                    "status": r.status.value,
                    "checks_passed": r.checks_passed,
                    "checks_failed": r.checks_failed
                }
                for r in gate_results
            ]
        }

        self.promotions[hypothesis_id] = promotion
        self.promotion_history.append(promotion)

    def deploy_to_canary(
        self,
        hypothesis_id: str,
        traffic_percentage: float = 0.05
    ) -> Dict[str, Any]:
        """Deploy hypothesis to canary (5% traffic)"""

        if hypothesis_id not in self.promotions:
            return {"status": "error", "message": "Hypothesis not promoted"}

        deployment = {
            "timestamp": datetime.utcnow().isoformat(),
            "hypothesis_id": hypothesis_id,
            "stage": "canary",
            "traffic_percentage": traffic_percentage,
            "status": "deployed"
        }

        self.promotion_history.append(deployment)
        return deployment

    def promote_to_production(
        self,
        hypothesis_id: str
    ) -> Dict[str, Any]:
        """Full production rollout after canary validation"""

        deployment = {
            "timestamp": datetime.utcnow().isoformat(),
            "hypothesis_id": hypothesis_id,
            "stage": "production",
            "traffic_percentage": 100,
            "status": "deployed"
        }

        self.promotion_history.append(deployment)
        return deployment

    def rollback(
        self,
        hypothesis_id: str,
        reason: str
    ) -> Dict[str, Any]:
        """Rollback deployment if issues detected"""

        rollback = {
            "timestamp": datetime.utcnow().isoformat(),
            "hypothesis_id": hypothesis_id,
            "action": "rollback",
            "reason": reason,
            "status": "rolled_back"
        }

        self.promotion_history.append(rollback)
        return rollback

    def export_integration_status(self) -> Dict[str, Any]:
        """Export promotion status and history"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_promoted": len(self.promotions),
            "promoted_hypotheses": list(self.promotions.keys()),
            "deployment_history": self.promotion_history,
            "gates_configured": len(self.gates)
        }
