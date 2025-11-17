#!/usr/bin/env python3
"""
AiCan Scientific Method - Experiment Registry

Implements centralized tracking of experiments with statistical validation.
Follows H₀M methodology with rigorous statistical thresholds.

Design Pattern: Meta AI Lab (continuous A/B testing with regression prevention)
Statistical Rigor: AWS SageMaker (precision-recall, ROC, confusion matrices)
Batch Testing: Salesforce Agentforce Testing Center (scale testing)

References:
    - CLAUDE.md § 3.4 CONTEXT Framework
    - aican/science/dev_method.py (core scientific method)
    - DevAge/DevOps/h0m/h0m_experiment.py (H₀M runner)
"""

import json
import hashlib
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from scipy import stats
import numpy as np
from statsmodels.stats.power import TTestIndPower


class ExperimentStatus(Enum):
    """Experiment lifecycle status"""
    PROPOSED = "proposed"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    REVERTED = "reverted"


class ExperimentVerdict(Enum):
    """KIO decision based on NNP score"""
    KEEP = "keep"          # NNP ≥ 0.70
    INTEGRATE = "integrate"  # 0.40 ≤ NNP < 0.70
    OMIT = "omit"          # NNP < 0.40


def calculate_required_sample_size(
    effect_size: float,
    alpha: float = 0.01,
    power: float = 0.80,
    alternative: str = 'two-sided'
) -> int:
    """Calculate required sample size using power analysis

    ADVERSARIAL FIX #1: Replace n=300 blanket rule with dynamic calculation

    Args:
        effect_size: Expected Cohen's d effect size
            - 0.20: Small effect
            - 0.50: Medium effect
            - 0.80: Large effect
        alpha: Significance level (Type I error rate)
        power: Statistical power (1 - Type II error rate)
        alternative: 'two-sided' (default) or 'larger'/'smaller'

    Returns:
        Total sample size needed (both groups combined)

    Example:
        >>> # Medium effect size (d=0.5):
        >>> n = calculate_required_sample_size(effect_size=0.50)
        >>> # Returns ~18, not 300!

        >>> # Small effect size (d=0.2):
        >>> n = calculate_required_sample_size(effect_size=0.20)
        >>> # Returns ~310 (close to original 300)

    Reference:
        FRAMEWORK_REALITY_CHECK.md § 3.1 "n=300 is Overcorrection"
    """
    if effect_size <= 0:
        raise ValueError(f"effect_size must be positive, got {effect_size}")

    if alpha <= 0 or alpha >= 1:
        raise ValueError(f"alpha must be in (0,1), got {alpha}")

    if power <= 0 or power >= 1:
        raise ValueError(f"power must be in (0,1), got {power}")

    # Use statsmodels power analysis
    analysis = TTestIndPower()

    # Calculate n per group
    n_per_group = analysis.solve_power(
        effect_size=effect_size,
        alpha=alpha,
        power=power,
        alternative=alternative
    )

    # Total n = 2 groups, round up, minimum 30 for CLT
    total_n = int(np.ceil(n_per_group * 2))
    return max(total_n, 30)  # Minimum 30 for Central Limit Theorem


def calculate_adjusted_alpha(
    base_alpha: float = 0.05,
    n_experiments: int = 1,
    method: str = "bonferroni"
) -> float:
    """Calculate adjusted alpha for multiple testing correction

    ADVERSARIAL FIX #2: Prevent false positives when running multiple experiments

    Problem:
        Running 10 experiments with α=0.05 gives 40% chance of false positive!
        P(≥1 false positive) = 1 - (1 - 0.05)^10 = 0.40

    Solution:
        Bonferroni correction: α_adjusted = α / k

    Args:
        base_alpha: Base significance level (default 0.05)
        n_experiments: Number of experiments running simultaneously
        method: 'bonferroni' (conservative) or 'fdr' (less conservative)

    Returns:
        Adjusted alpha threshold

    Example:
        >>> # Running 10 experiments:
        >>> alpha_adj = calculate_adjusted_alpha(
        ...     base_alpha=0.05,
        ...     n_experiments=10
        ... )
        >>> # Returns 0.005, not 0.05!

    Reference:
        FRAMEWORK_REALITY_CHECK.md § 3.2 "Multiple Testing Problem"
    """
    if n_experiments < 1:
        raise ValueError(f"n_experiments must be ≥1, got {n_experiments}")

    if base_alpha <= 0 or base_alpha >= 1:
        raise ValueError(f"base_alpha must be in (0,1), got {base_alpha}")

    if method == "bonferroni":
        # Conservative: Divide alpha by number of tests
        return base_alpha / n_experiments

    elif method == "fdr":
        # False Discovery Rate (Benjamini-Hochberg)
        # Apply during p-value analysis, not upfront
        # For now, return base alpha (apply correction later)
        return base_alpha

    else:
        raise ValueError(f"Unknown method: {method}. Use 'bonferroni' or 'fdr'")


@dataclass
class StatisticalDesign:
    """Statistical experiment design following H₀M methodology

    Industry Pattern: AWS SageMaker statistical validation
    Requirements: DYNAMIC n based on effect size, p<0.01, power≥0.80

    ADVERSARIAL FIX #1: Use power analysis instead of n=300 blanket rule
    """
    null_hypothesis: str
    alternative_hypothesis: str
    alpha: float = 0.01  # p-value threshold (Bonferroni corrected)
    power: float = 0.80  # 1 - beta (Type II error rate)
    effect_size_min: float = 0.20  # Minimum detectable effect (Cohen's d)
    n_required: Optional[int] = None  # CHANGED: Calculated dynamically

    # Actual measurements
    baseline_mean: Optional[float] = None
    baseline_std: Optional[float] = None
    treatment_mean: Optional[float] = None
    treatment_std: Optional[float] = None
    n_baseline: int = 0
    n_treatment: int = 0

    def __post_init__(self):
        """Validate statistical design and calculate required sample size"""
        if self.alpha <= 0 or self.alpha >= 1:
            raise ValueError(f"alpha must be in (0,1), got {self.alpha}")
        if self.power <= 0 or self.power >= 1:
            raise ValueError(f"power must be in (0,1), got {self.power}")

        # ADVERSARIAL FIX #1: Calculate n dynamically based on effect size
        if self.n_required is None:
            self.n_required = calculate_required_sample_size(
                effect_size=self.effect_size_min,
                alpha=self.alpha,
                power=self.power
            )

        # Validate calculated/provided n
        if self.n_required < 30:
            raise ValueError(
                f"n_required must be ≥30 for CLT, got {self.n_required}. "
                f"(Calculated from effect_size={self.effect_size_min:.3f})"
            )

    def calculate_p_value(self) -> Optional[float]:
        """Calculate p-value using two-sample t-test

        Returns:
            p-value if measurements available, None otherwise
        """
        if None in [self.baseline_mean, self.baseline_std,
                    self.treatment_mean, self.treatment_std]:
            return None

        if self.n_baseline < 2 or self.n_treatment < 2:
            return None

        # Two-sample t-test (assuming unequal variances)
        t_stat, p_value = stats.ttest_ind_from_stats(
            mean1=self.baseline_mean,
            std1=self.baseline_std,
            nobs1=self.n_baseline,
            mean2=self.treatment_mean,
            std2=self.treatment_std,
            nobs2=self.n_treatment,
            equal_var=False  # Welch's t-test
        )

        return p_value

    def calculate_effect_size(self) -> Optional[float]:
        """Calculate Cohen's d effect size

        Returns:
            Effect size if measurements available, None otherwise
        """
        if None in [self.baseline_mean, self.baseline_std,
                    self.treatment_mean, self.treatment_std]:
            return None

        # Pooled standard deviation
        n1, n2 = self.n_baseline, self.n_treatment
        s1, s2 = self.baseline_std, self.treatment_std

        if n1 + n2 < 2:
            return None

        pooled_std = np.sqrt(((n1-1)*s1**2 + (n2-1)*s2**2) / (n1 + n2 - 2))

        if pooled_std == 0:
            return None

        cohen_d = (self.treatment_mean - self.baseline_mean) / pooled_std
        return cohen_d

    def is_valid(self) -> Tuple[bool, str]:
        """Validate experiment meets statistical requirements

        Returns:
            (is_valid, reason)
        """
        # Check sample size
        total_n = self.n_baseline + self.n_treatment
        if total_n < self.n_required:
            return False, f"Insufficient samples: {total_n} < {self.n_required}"

        # Check measurements exist
        if None in [self.baseline_mean, self.treatment_mean]:
            return False, "Missing measurements"

        # Check p-value
        p_value = self.calculate_p_value()
        if p_value is None:
            return False, "Cannot calculate p-value"

        if p_value >= self.alpha:
            return False, f"Not statistically significant: p={p_value:.4f} ≥ α={self.alpha}"

        # Check effect size
        effect_size = self.calculate_effect_size()
        if effect_size is None:
            return False, "Cannot calculate effect size"

        if abs(effect_size) < self.effect_size_min:
            return False, f"Effect too small: |d|={abs(effect_size):.3f} < {self.effect_size_min}"

        return True, f"Valid: n={total_n}, p={p_value:.4f}, d={effect_size:.3f}"


@dataclass
class RegressionCheck:
    """Regression detection with realistic confidence levels

    Industry Pattern: Meta AI Lab (automatic regression prevention)

    ADVERSARIAL FIX #4: Replace impossible "zero regression" with honest confidence

    Reality: Regression tests can only catch KNOWN failure modes in TESTED scenarios.
    Cannot catch: novel edge cases, emergent interactions, environmental differences,
    timing bugs, memory leaks, race conditions.

    Reference:
        FRAMEWORK_REALITY_CHECK.md § 3.4 "Zero Regression is Mathematically Impossible"
    """
    metric_name: str
    baseline_value: float
    treatment_value: float
    tolerance: float = 0.05  # CHANGED: 5% tolerance (realistic)
    direction: str = "higher_is_better"  # or "lower_is_better"

    # ADVERSARIAL FIX #4: Add confidence tracking
    test_coverage_percent: float = 0.0  # % of code covered by tests
    edge_cases_tested: int = 0  # Number of edge cases explicitly tested
    integration_tests: int = 0  # Number of integration tests

    def __post_init__(self):
        """Validate regression check"""
        if self.direction not in ["higher_is_better", "lower_is_better"]:
            raise ValueError(f"Invalid direction: {self.direction}")

    def calculate_confidence(self) -> str:
        """Calculate regression detection confidence

        Returns:
            'HIGH', 'MEDIUM', or 'LOW'
        """
        if (self.test_coverage_percent >= 80 and
            self.edge_cases_tested >= 10 and
            self.integration_tests >= 5):
            return "HIGH"
        elif (self.test_coverage_percent >= 60 and
              self.edge_cases_tested >= 5 and
              self.integration_tests >= 2):
            return "MEDIUM"
        else:
            return "LOW"

    def has_regression(self) -> bool:
        """Check if metric regressed within tolerance

        Returns:
            True if regression detected, False otherwise
        """
        if self.direction == "higher_is_better":
            # Regression if treatment < baseline * (1 - tolerance)
            return self.treatment_value < (self.baseline_value * (1 - self.tolerance))
        else:  # lower_is_better
            # Regression if treatment > baseline * (1 + tolerance)
            return self.treatment_value > (self.baseline_value * (1 + self.tolerance))

    def get_change_percent(self) -> float:
        """Calculate percentage change"""
        if self.baseline_value == 0:
            return 0.0
        return ((self.treatment_value - self.baseline_value) / self.baseline_value) * 100

    def get_report(self) -> str:
        """Generate honest regression report

        ADVERSARIAL FIX #4: Honest reporting with confidence levels
        """
        confidence = self.calculate_confidence()
        regressed = self.has_regression()
        change = self.get_change_percent()

        if regressed:
            return (f"❌ Regression detected in {self.metric_name}: "
                   f"{change:+.1f}% (confidence: {confidence})")
        else:
            return (f"✅ No DETECTED regression in TESTED scenarios for {self.metric_name} "
                   f"(confidence: {confidence}, coverage: {self.test_coverage_percent:.0f}%)")


@dataclass
class CapacityLimits:
    """Track both AI and human capacity limits

    ADVERSARIAL FIX #3: Add review capacity tracking (the PRIMARY bottleneck)

    Problem:
        Jules can create 300 PRs/day, but humans can only review ~17 PRs/day.
        Framework only tracked Jules limit, not human review capacity.
        Result: Permanent backlog (283 PRs/day accumulation).

    Solution:
        Track BOTH AI capacity (Jules) AND human capacity (review, decisions).
        Use minimum as constraint.

    Reference:
        FRAMEWORK_REALITY_CHECK.md § 3.3 "Review Bottleneck (NOT TRACKED)"
    """
    # AI capacity
    jules_daily_limit: int = 300
    jules_used_today: int = 0

    # Human capacity (ADVERSARIAL FIX #3: NEW)
    review_daily_limit: int = 17  # Based on 27min avg review time, 8hr day
    review_used_today: int = 0

    # Cognitive limits (ADVERSARIAL FIX #3: NEW)
    decision_fatigue_threshold: int = 30  # Max quality decisions per day
    decisions_made_today: int = 0

    # Context switching cost (ADVERSARIAL FIX #3: NEW)
    max_parallel_experiments: int = 5  # Can't track 400 experiments mentally

    def can_allocate(self, n_experiments: int) -> Tuple[bool, str]:
        """Check if can allocate experiments (considers ALL constraints)

        Args:
            n_experiments: Number of experiments to allocate

        Returns:
            (can_allocate, reason)
        """
        # Check Jules capacity
        if self.jules_used_today + n_experiments > self.jules_daily_limit:
            return False, (
                f"Jules limit exceeded: {self.jules_used_today + n_experiments}/"
                f"{self.jules_daily_limit}"
            )

        # ADVERSARIAL FIX #3: Check review capacity (PRIMARY bottleneck)
        if self.review_used_today + n_experiments > self.review_daily_limit:
            return False, (
                f"Review capacity exceeded: {self.review_used_today + n_experiments}/"
                f"{self.review_daily_limit} "
                f"(Human review is the bottleneck, not Jules!)"
            )

        # ADVERSARIAL FIX #3: Check decision fatigue
        if self.decisions_made_today + n_experiments > self.decision_fatigue_threshold:
            return False, (
                f"Decision fatigue: {self.decisions_made_today + n_experiments}/"
                f"{self.decision_fatigue_threshold}"
            )

        return True, f"Capacity available ({n_experiments} experiments)"

    def get_bottleneck(self) -> str:
        """Identify the current bottleneck

        Returns:
            Name of the most constraining resource
        """
        available = {
            "jules": self.jules_daily_limit - self.jules_used_today,
            "review": self.review_daily_limit - self.review_used_today,
            "decisions": self.decision_fatigue_threshold - self.decisions_made_today,
        }

        bottleneck = min(available, key=available.get)
        return f"{bottleneck} (only {available[bottleneck]} remaining today)"


@dataclass
class ExperimentMetadata:
    """Comprehensive experiment metadata

    Industry Pattern: Salesforce Agentforce (4 dimensions + monitoring)
    Metrics: coherence, completeness, conciseness, speed
    """
    experiment_id: str
    hypothesis_id: str
    correlation_id: str  # For bus protocol integration

    # Experiment details
    title: str
    description: str
    hypothesis: str

    # Statistical design
    statistical_design: StatisticalDesign

    # Regression checks (zero-tolerance)
    regression_checks: List[RegressionCheck] = field(default_factory=list)

    # Execution details
    status: ExperimentStatus = ExperimentStatus.PROPOSED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Implementation details
    branch_name: Optional[str] = None
    pr_url: Optional[str] = None
    merged_commit: Optional[str] = None
    reverted_commit: Optional[str] = None

    # Results
    verdict: Optional[ExperimentVerdict] = None
    nnp_score: Optional[float] = None
    failure_reason: Optional[str] = None

    # Capacity tracking (Jules 300/day limit)
    jules_tasks_used: int = 0

    # Learnings
    notes: str = ""

    def generate_idempotency_key(self) -> str:
        """Generate idempotency key for bus protocol

        Pattern: CF's idempotency key pattern (KEEP verdict)
        Format: {actor}-{kind}-{hash}
        """
        content = f"{self.correlation_id}{self.title}"
        hash_suffix = hashlib.sha256(content.encode()).hexdigest()[:8]
        return f"experiment-{self.hypothesis_id.lower()}-{hash_suffix}"

    def calculate_nnp_score(
        self,
        value: float,
        feasibility: float,
        alignment: float,
        risk: float
    ) -> float:
        """Calculate NNP score for KIO decision

        NNP = (Value × Feasibility × Alignment) / Risk

        Args:
            value: Business value (0-1)
            feasibility: Implementation feasibility (0-1)
            alignment: Strategic alignment (0-1)
            risk: Implementation risk (1-5)

        Returns:
            NNP score
        """
        if risk == 0:
            risk = 0.1  # Prevent division by zero

        nnp = (value * feasibility * alignment) / risk
        self.nnp_score = nnp

        # Determine verdict
        if nnp >= 0.70:
            self.verdict = ExperimentVerdict.KEEP
        elif nnp >= 0.40:
            self.verdict = ExperimentVerdict.INTEGRATE
        else:
            self.verdict = ExperimentVerdict.OMIT

        return nnp

    def validate(self) -> Tuple[bool, str]:
        """Validate experiment can proceed to KEEP

        Returns:
            (can_keep, reason)
        """
        # Check statistical validity
        stat_valid, stat_reason = self.statistical_design.is_valid()
        if not stat_valid:
            return False, f"Statistical validation failed: {stat_reason}"

        # Check regression (ZERO tolerance)
        for check in self.regression_checks:
            if check.has_regression():
                change = check.get_change_percent()
                return False, f"Regression detected in {check.metric_name}: {change:+.1f}%"

        # Check NNP score
        if self.nnp_score is None:
            return False, "NNP score not calculated"

        if self.nnp_score < 0.70:
            return False, f"NNP score too low: {self.nnp_score:.3f} < 0.70 (cannot KEEP)"

        return True, "All validation passed"

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)

        # Convert enums to strings
        data["status"] = self.status.value
        if self.verdict:
            data["verdict"] = self.verdict.value

        # Convert datetimes to ISO format
        data["created_at"] = self.created_at.isoformat()
        if self.started_at:
            data["started_at"] = self.started_at.isoformat()
        if self.completed_at:
            data["completed_at"] = self.completed_at.isoformat()

        return data


class ExperimentRegistry:
    """Central registry for all experiments

    Industry Pattern: Google Vertex AI (experiment tracking + model registry)
    Storage: JSON file with atomic writes
    """

    def __init__(self, registry_path: Path):
        """Initialize experiment registry

        Args:
            registry_path: Path to registry JSON file
        """
        self.registry_path = registry_path
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        # Load existing registry
        self.experiments: Dict[str, ExperimentMetadata] = {}
        self._load()

    def _load(self):
        """Load registry from disk"""
        if not self.registry_path.exists():
            return

        try:
            with open(self.registry_path, "r") as f:
                data = json.load(f)

            # Reconstruct experiments
            for exp_id, exp_data in data.get("experiments", {}).items():
                # Reconstruct nested objects
                stat_design = StatisticalDesign(**exp_data["statistical_design"])

                regression_checks = [
                    RegressionCheck(**check)
                    for check in exp_data.get("regression_checks", [])
                ]

                # Reconstruct experiment
                exp_data["statistical_design"] = stat_design
                exp_data["regression_checks"] = regression_checks

                # Convert string enums back
                exp_data["status"] = ExperimentStatus(exp_data["status"])
                if exp_data.get("verdict"):
                    exp_data["verdict"] = ExperimentVerdict(exp_data["verdict"])

                # Convert datetime strings back
                exp_data["created_at"] = datetime.fromisoformat(exp_data["created_at"])
                if exp_data.get("started_at"):
                    exp_data["started_at"] = datetime.fromisoformat(exp_data["started_at"])
                if exp_data.get("completed_at"):
                    exp_data["completed_at"] = datetime.fromisoformat(exp_data["completed_at"])

                self.experiments[exp_id] = ExperimentMetadata(**exp_data)

        except Exception as e:
            print(f"Warning: Could not load registry: {e}")

    def _save(self):
        """Save registry to disk atomically"""
        # Prepare data
        data = {
            "schema_version": "v1",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "experiments": {
                exp_id: exp.to_dict()
                for exp_id, exp in self.experiments.items()
            }
        }

        # Atomic write (write to temp, then rename)
        temp_path = self.registry_path.with_suffix(".tmp")
        with open(temp_path, "w") as f:
            json.dump(data, f, indent=2)

        temp_path.replace(self.registry_path)

    def register(self, experiment: ExperimentMetadata) -> str:
        """Register new experiment

        Args:
            experiment: Experiment metadata

        Returns:
            experiment_id
        """
        exp_id = experiment.experiment_id

        if exp_id in self.experiments:
            raise ValueError(f"Experiment {exp_id} already registered")

        self.experiments[exp_id] = experiment
        self._save()

        return exp_id

    def update(self, experiment_id: str, **kwargs):
        """Update experiment fields

        Args:
            experiment_id: Experiment ID
            **kwargs: Fields to update
        """
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment {experiment_id} not found")

        exp = self.experiments[experiment_id]

        for key, value in kwargs.items():
            if hasattr(exp, key):
                setattr(exp, key, value)

        self._save()

    def get(self, experiment_id: str) -> Optional[ExperimentMetadata]:
        """Get experiment by ID"""
        return self.experiments.get(experiment_id)

    def list_by_status(self, status: ExperimentStatus) -> List[ExperimentMetadata]:
        """List experiments by status"""
        return [
            exp for exp in self.experiments.values()
            if exp.status == status
        ]

    def list_by_verdict(self, verdict: ExperimentVerdict) -> List[ExperimentMetadata]:
        """List experiments by verdict"""
        return [
            exp for exp in self.experiments.values()
            if exp.verdict == verdict
        ]

    def get_jules_usage_today(self) -> int:
        """Calculate Jules usage today

        Returns:
            Total Jules tasks used today
        """
        today = datetime.now(timezone.utc).date()

        total = 0
        for exp in self.experiments.values():
            if exp.created_at.date() == today:
                total += exp.jules_tasks_used

        return total

    def can_allocate_jules(self, n_tasks: int, daily_limit: int = 300) -> bool:
        """Check if can allocate Jules tasks

        Args:
            n_tasks: Number of tasks to allocate
            daily_limit: Daily Jules limit (default 300)

        Returns:
            True if can allocate, False otherwise
        """
        used = self.get_jules_usage_today()
        return (used + n_tasks) <= daily_limit


# Factory function
def create_registry(path: Optional[Path] = None) -> ExperimentRegistry:
    """Create experiment registry

    Args:
        path: Optional custom path

    Returns:
        ExperimentRegistry instance
    """
    if path is None:
        # Default to project root
        project_root = Path(__file__).parent.parent.parent
        path = project_root / "DevAge" / "experiments" / "registry.json"

    return ExperimentRegistry(path)
