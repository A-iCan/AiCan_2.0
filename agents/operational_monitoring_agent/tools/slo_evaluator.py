"""
SLOEvaluator Tool (H67): Evaluates SLIs against Service Level Objectives.

Implements Google SRE SLO best practices:
- Reference: https://sre.google/sre-book/service-level-objectives/
- Multi-window, multi-burn-rate alerting
- Error budget calculation and tracking
- SLO compliance reporting

SLOs defined (Production targets):
1. Availability: ≥99.9% (3 nines)
2. Latency P95: ≤5000ms (5 seconds)
3. Error Rate: ≤2%
4. Cost Compliance: <40% of weekly budget
5. Data Quality: ≥99.8%
6. Persistence: ≥99.5%
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional

try:
    from .sli_collector import ServiceLevelIndicator
except ImportError:
    # Allow direct execution
    import sys
    sys.path.insert(0, '/home/user/AiCan_2.0')
    from agents.operational_monitoring_agent.tools.sli_collector import ServiceLevelIndicator


class SLOStatus(str, Enum):
    """SLO compliance status"""
    COMPLIANT = "compliant"  # SLI meets SLO
    WARNING = "warning"  # SLI approaching SLO boundary (within 10%)
    BREACHED = "breached"  # SLI violates SLO


@dataclass
class ServiceLevelObjective:
    """
    Service Level Objective definition.

    Pattern: Google SRE SLO framework
    Reference: https://sre.google/workbook/implementing-slos/
    """
    name: str
    target_value: float  # Target value for SLI
    comparison: str  # ">=", "<=", "=="
    error_budget_percent: float = 0.1  # 0.1% error budget (industry standard)
    description: str = ""


@dataclass
class SLOEvaluation:
    """Result of SLO evaluation"""
    slo_name: str
    status: SLOStatus
    current_value: float
    target_value: float
    compliance_percent: float  # How far from target (0-100%)
    error_budget_remaining: float  # % of error budget left
    message: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ErrorBudgetStatus:
    """
    Error budget tracking.

    Pattern: Google SRE Error Budget Policy
    Reference: https://sre.google/workbook/error-budget-policy/
    """
    slo_name: str
    total_budget_percent: float
    consumed_percent: float
    remaining_percent: float
    burn_rate: float  # Current rate of budget consumption (1.0 = normal, >1.0 = fast burn)
    estimated_time_to_exhaustion_hours: Optional[float] = None
    recommendation: str = ""


class SLOEvaluator:
    """
    Evaluates SLIs against SLOs and calculates error budgets.

    Design Pattern: Google SRE Multi-window, Multi-burn-rate Alerting
    Reference: https://sre.google/workbook/alerting-on-slos/
    """

    def __init__(self):
        """Initialize SLO evaluator with production targets."""
        self.slos = self._define_slos()
        print(f"[SLOEvaluator] Initialized with {len(self.slos)} SLOs")

    def _define_slos(self) -> Dict[str, ServiceLevelObjective]:
        """
        Define production SLOs following industry best practices.

        Targets based on:
        - Google SRE: 99.9% availability (3 nines) for non-critical services
        - AWS Well-Architected: P95 latency ≤5s for batch operations
        - Industry standard: 2% error rate for ML/AI services
        """
        return {
            "availability": ServiceLevelObjective(
                name="availability",
                target_value=0.999,  # 99.9% uptime
                comparison=">=",
                error_budget_percent=0.1,  # 0.1% error budget
                description="System must be available 99.9% of the time"
            ),
            "latency_p95": ServiceLevelObjective(
                name="latency_p95",
                target_value=5000.0,  # 5 seconds
                comparison="<=",
                error_budget_percent=500.0,  # 500ms buffer
                description="95th percentile response time must be ≤5 seconds"
            ),
            "error_rate": ServiceLevelObjective(
                name="error_rate",
                target_value=0.02,  # 2% max error rate
                comparison="<=",
                error_budget_percent=0.005,  # 0.5% buffer
                description="Error rate must be ≤2%"
            ),
            "saturation": ServiceLevelObjective(
                name="saturation",
                target_value=0.80,  # 80% max utilization
                comparison="<=",
                error_budget_percent=0.10,  # 10% buffer
                description="Resource utilization must be ≤80%"
            ),
            "cost_compliance": ServiceLevelObjective(
                name="cost_compliance",
                target_value=0.40,  # 40% of $40/week budget
                comparison="<=",
                error_budget_percent=0.05,  # 5% buffer
                description="Weekly budget utilization must be <40%"
            ),
            "data_quality": ServiceLevelObjective(
                name="data_quality",
                target_value=0.998,  # 99.8% data quality
                comparison=">=",
                error_budget_percent=0.002,  # 0.2% buffer
                description="Data quality must be ≥99.8%"
            ),
            "persistence_reliability": ServiceLevelObjective(
                name="persistence_reliability",
                target_value=0.995,  # 99.5% scheduler success
                comparison=">=",
                error_budget_percent=0.005,  # 0.5% buffer
                description="Scheduler success rate must be ≥99.5%"
            ),
            "pruning_efficiency": ServiceLevelObjective(
                name="pruning_efficiency",
                target_value=0.25,  # $0.25 minimum savings per run
                comparison=">=",
                error_budget_percent=0.10,  # $0.10 buffer
                description="Pruning must save ≥$0.25 per CI run"
            ),
        }

    def evaluate_sli(
        self,
        sli: ServiceLevelIndicator,
        slo: ServiceLevelObjective
    ) -> SLOEvaluation:
        """
        Evaluate single SLI against its SLO.

        Args:
            sli: Current SLI measurement
            slo: Target SLO definition

        Returns:
            SLOEvaluation with status and error budget
        """
        current_value = sli.value
        target_value = slo.target_value

        # Determine compliance
        if slo.comparison == ">=":
            is_compliant = current_value >= target_value
            warning_threshold = target_value * 1.01  # Within 1% of target
            is_warning = current_value < warning_threshold and is_compliant
            compliance_percent = (current_value / target_value) * 100
            error_budget_consumed = max(0, (target_value - current_value) / slo.error_budget_percent)
        elif slo.comparison == "<=":
            is_compliant = current_value <= target_value
            warning_threshold = target_value * 0.90  # Within 10% of limit
            is_warning = current_value > warning_threshold and is_compliant
            compliance_percent = (target_value / max(current_value, 0.001)) * 100
            error_budget_consumed = max(0, (current_value - target_value) / slo.error_budget_percent)
        else:  # ==
            is_compliant = abs(current_value - target_value) < slo.error_budget_percent
            is_warning = False
            compliance_percent = 100.0 if is_compliant else 0.0
            error_budget_consumed = abs(current_value - target_value) / slo.error_budget_percent

        # Calculate error budget remaining
        error_budget_remaining = max(0, 1.0 - error_budget_consumed)

        # Determine status
        if not is_compliant:
            status = SLOStatus.BREACHED
            message = f"❌ SLO BREACHED: {sli.name} is {current_value:.4f} (target: {slo.comparison}{target_value:.4f})"
        elif is_warning:
            status = SLOStatus.WARNING
            message = f"⚠️  WARNING: {sli.name} is {current_value:.4f} (approaching limit: {target_value:.4f})"
        else:
            status = SLOStatus.COMPLIANT
            message = f"✅ COMPLIANT: {sli.name} is {current_value:.4f} (target: {slo.comparison}{target_value:.4f})"

        return SLOEvaluation(
            slo_name=sli.name,
            status=status,
            current_value=current_value,
            target_value=target_value,
            compliance_percent=min(compliance_percent, 100.0),
            error_budget_remaining=error_budget_remaining * 100,  # Convert to percentage
            message=message
        )

    def evaluate_all_slos(
        self,
        slis: Dict[str, ServiceLevelIndicator]
    ) -> Dict[str, SLOEvaluation]:
        """
        Evaluate all SLIs against their SLOs.

        Args:
            slis: Dictionary of SLI measurements

        Returns:
            Dictionary of SLO evaluations
        """
        print("\n[SLOEvaluator] Evaluating SLOs...")

        evaluations = {}

        for sli_name, sli in slis.items():
            if sli_name in self.slos:
                slo = self.slos[sli_name]
                evaluation = self.evaluate_sli(sli, slo)
                evaluations[sli_name] = evaluation
                print(f"  {evaluation.message}")
            else:
                print(f"  ⚠️  No SLO defined for {sli_name}")

        return evaluations

    def calculate_error_budgets(
        self,
        evaluations: Dict[str, SLOEvaluation],
        time_window_hours: float = 24.0
    ) -> Dict[str, ErrorBudgetStatus]:
        """
        Calculate error budget status with burn rate analysis.

        Pattern: Google SRE Multi-burn-rate Alerting
        Reference: https://sre.google/workbook/alerting-on-slos/

        Args:
            evaluations: SLO evaluation results
            time_window_hours: Time window for burn rate calculation

        Returns:
            Error budget status for each SLO
        """
        error_budgets = {}

        for slo_name, evaluation in evaluations.items():
            slo = self.slos.get(slo_name)
            if not slo:
                continue

            # Calculate burn rate
            # Burn rate = (actual error rate) / (target error rate)
            # 1.0 = normal, >1.0 = burning faster than expected
            if slo.comparison == ">=":
                # For metrics that should be high (availability, etc.)
                error_rate_actual = max(0, slo.target_value - evaluation.current_value)
                error_rate_target = slo.error_budget_percent
            else:
                # For metrics that should be low (latency, errors, etc.)
                error_rate_actual = max(0, evaluation.current_value - slo.target_value)
                error_rate_target = slo.error_budget_percent

            burn_rate = error_rate_actual / max(error_rate_target, 0.0001)

            # Estimate time to budget exhaustion
            if burn_rate > 0:
                time_to_exhaustion = (evaluation.error_budget_remaining / burn_rate) * time_window_hours
            else:
                time_to_exhaustion = None  # Not burning budget

            # Generate recommendation
            if burn_rate > 2.0:
                recommendation = "🚨 CRITICAL: Fast burn detected! Immediate action required."
            elif burn_rate > 1.0:
                recommendation = "⚠️  WARNING: Burning budget faster than expected."
            elif evaluation.error_budget_remaining < 10:
                recommendation = "⚠️  WARNING: Error budget nearly exhausted."
            else:
                recommendation = "✅ Healthy error budget consumption."

            error_budgets[slo_name] = ErrorBudgetStatus(
                slo_name=slo_name,
                total_budget_percent=100.0,
                consumed_percent=100.0 - evaluation.error_budget_remaining,
                remaining_percent=evaluation.error_budget_remaining,
                burn_rate=burn_rate,
                estimated_time_to_exhaustion_hours=time_to_exhaustion,
                recommendation=recommendation
            )

        return error_budgets

    def get_slo_summary(
        self,
        evaluations: Dict[str, SLOEvaluation],
        error_budgets: Dict[str, ErrorBudgetStatus]
    ) -> str:
        """Generate human-readable SLO compliance summary."""
        summary_lines = [
            "╔═══════════════════════════════════════════════════════════╗",
            "║      SERVICE LEVEL OBJECTIVES (SLO) EVALUATION           ║",
            "╚═══════════════════════════════════════════════════════════╝",
            ""
        ]

        # Count status
        status_counts = {
            SLOStatus.COMPLIANT: 0,
            SLOStatus.WARNING: 0,
            SLOStatus.BREACHED: 0
        }

        for evaluation in evaluations.values():
            status_counts[evaluation.status] += 1

        # Overall health
        total = len(evaluations)
        if status_counts[SLOStatus.BREACHED] > 0:
            overall_health = "🔴 DEGRADED"
        elif status_counts[SLOStatus.WARNING] > 0:
            overall_health = "🟡 WARNING"
        else:
            overall_health = "🟢 HEALTHY"

        summary_lines.append(f"Overall System Health: {overall_health}")
        summary_lines.append(f"SLO Compliance: {status_counts[SLOStatus.COMPLIANT]}/{total} compliant")
        summary_lines.append(f"Warnings: {status_counts[SLOStatus.WARNING]}")
        summary_lines.append(f"Breaches: {status_counts[SLOStatus.BREACHED]}")
        summary_lines.append("")

        # Detailed SLO status
        for slo_name, evaluation in evaluations.items():
            error_budget = error_budgets.get(slo_name)

            summary_lines.append(f"📊 {slo_name}:")
            summary_lines.append(f"   Status: {evaluation.status.value.upper()}")
            summary_lines.append(f"   Value: {evaluation.current_value:.4f} (target: {evaluation.target_value:.4f})")
            summary_lines.append(f"   Error Budget: {evaluation.error_budget_remaining:.1f}% remaining")

            if error_budget:
                summary_lines.append(f"   Burn Rate: {error_budget.burn_rate:.2f}x")
                summary_lines.append(f"   {error_budget.recommendation}")

            summary_lines.append("")

        return "\n".join(summary_lines)


if __name__ == "__main__":
    """Self-test: Verify SLO evaluation works"""
    import sys
    sys.path.insert(0, '/home/user/AiCan_2.0')
    from agents.operational_monitoring_agent.tools.sli_collector import SLICollector

    print("\n" + "=" * 60)
    print("SLOEvaluator Self-Test")
    print("=" * 60)

    # Collect SLIs
    collector = SLICollector(lookback_minutes=60)
    slis = collector.collect_all_slis()

    # Evaluate SLOs
    evaluator = SLOEvaluator()
    evaluations = evaluator.evaluate_all_slos(slis)
    error_budgets = evaluator.calculate_error_budgets(evaluations)

    print("\n" + evaluator.get_slo_summary(evaluations, error_budgets))

    print("\n✅ [Self-Test Complete]")
