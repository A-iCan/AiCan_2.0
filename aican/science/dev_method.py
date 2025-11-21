"""
AiCan Dev Scientific Method - Core Evaluation Framework

This module provides provider-agnostic primitives for hypothesis-driven development
with zero regression enforcement. It implements patterns from:

- Meta Gatekeeper: Feature flags + metrics-driven rollout decisions
- AWS SageMaker MLflow: Experiment tracking with automatic logging
- Salesforce Agentforce: Guardrails as operational boundaries
- Azure MLOps: Statistical validation and model registry patterns
- Google Firebase: Frequentist inference for A/B testing

Design Principles:
1. **Fast:** Evaluation logic executes in <10ms
2. **Safe:** Zero regression through mandatory guardrails
3. **Simple:** Single Responsibility, minimal coupling
4. **Scalable:** Provider-agnostic, works for any experiment type

Usage Example:
    >>> from aican.science.dev_method import (
    ...     Hypothesis,
    ...     MetricSpec,
    ...     MetricObservation,
    ...     evaluate_experiment,
    ... )
    >>>
    >>> # Define hypothesis
    >>> hyp = Hypothesis(
    ...     id="H65",
    ...     description="New email subject line improves reply rate",
    ...     change_summary="A/B test: 'Quick question' vs 'Following up'",
    ...     metrics=[
    ...         MetricSpec(
    ...             name="reply_rate",
    ...             direction="higher_is_better",
    ...             tolerance=0.0,
    ...         )
    ...     ],
    ...     guardrail_tests=["test_email_draft_quality"],
    ... )
    >>>
    >>> # Collect observations
    >>> observations = [
    ...     MetricObservation(
    ...         name="reply_rate",
    ...         baseline=0.10,  # 10% baseline
    ...         variant=0.15,   # 15% with new subject (improvement!)
    ...     )
    ... ]
    >>>
    >>> # Evaluate
    >>> result = evaluate_experiment(
    ...     hypothesis=hyp,
    ...     observations=observations,
    ...     guardrail_tests_passed=True,
    ... )
    >>>
    >>> print(f"Accepted: {result.accepted}")
    >>> print(f"Reason: {result.reason}")

Integration with Existing Systems:
- TAA1/Scientific Notebook: Log ExperimentResult to scientific_notebook.db
- H61/H62/H63: Use as evaluation layer for monetization agents
- EmailAgent: Wrap template changes as Hypothesis experiments
- TuAgent: Orchestrate multi-hypothesis workflows

References:
- docs/AICAN_DEV_SCIENTIFIC_METHOD.md (authoritative spec)
- aican/agents/h63_monetization_evaluator.py (proof of concept)
- CLAUDE.md § 3.4 CONTEXT Framework
- SOP v25.2 § 1.0 H0M + KIO Decision Framework
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import datetime as dt


@dataclass
class MetricSpec:
    """
    Defines how a metric should be interpreted and validated.

    This is the "contract" for a metric: what direction is good, what's the target,
    and how much deviation is acceptable.

    Attributes:
        name: Metric identifier (e.g., "reply_rate", "gross_margin_pct")
        direction: One of:
            - "higher_is_better": Variant must be ≥ baseline (within tolerance)
            - "lower_is_better": Variant must be ≤ baseline (within tolerance)
            - "target": Variant must be within tolerance of target value
        target: Optional target value (required for direction="target")
        tolerance: Allowed absolute deviation (default: 0.0 = strict)

    Industry Pattern:
        Salesforce Agentforce: "4 performance dimensions" (coherence, completeness,
        conciseness, speed) with clear success criteria.

    Examples:
        >>> # Email reply rate (higher is better)
        >>> MetricSpec(
        ...     name="reply_rate",
        ...     direction="higher_is_better",
        ...     tolerance=0.0,  # No regression allowed
        ... )

        >>> # API latency (lower is better, allow 5% degradation)
        >>> MetricSpec(
        ...     name="p95_latency_ms",
        ...     direction="lower_is_better",
        ...     tolerance=50.0,  # Allow up to 50ms slower
        ... )

        >>> # Cost target (must hit $0.50 ± $0.05)
        >>> MetricSpec(
        ...     name="cost_usd",
        ...     direction="target",
        ...     target=0.50,
        ...     tolerance=0.05,
        ... )
    """

    name: str
    direction: str
    target: Optional[float] = None
    tolerance: Optional[float] = None

    def __post_init__(self):
        """Validate metric spec on creation"""
        valid_directions = {"higher_is_better", "lower_is_better", "target"}
        if self.direction not in valid_directions:
            raise ValueError(
                f"Invalid direction '{self.direction}'. "
                f"Must be one of: {valid_directions}"
            )

        if self.direction == "target" and self.target is None:
            raise ValueError("direction='target' requires target value")


@dataclass
class Hypothesis:
    """
    A single experiment/hypothesis under test.

    This represents a proposed change to the system with clear success criteria
    and guardrails. Every meaningful platform change should be tied to a Hypothesis.

    Attributes:
        id: Unique identifier (e.g., "H65", "H65-EX1")
        description: What problem are we solving?
        change_summary: What are we changing?
        metrics: List of MetricSpec defining success criteria
        guardrail_tests: List of pytest test names that must pass
        created_at: Timestamp (auto-populated)

    Industry Pattern:
        AWS SageMaker: "Experiment tracking with versioning and lineage"
        Meta Gatekeeper: "Feature flags tied to metrics"

    Examples:
        >>> Hypothesis(
        ...     id="H65",
        ...     description="Email subject lines with personalization improve engagement",
        ...     change_summary="Add {{first_name}} to subject line template",
        ...     metrics=[
        ...         MetricSpec(
        ...             name="reply_rate",
        ...             direction="higher_is_better",
        ...             tolerance=0.0,
        ...         ),
        ...         MetricSpec(
        ...             name="spam_rate",
        ...             direction="lower_is_better",
        ...             tolerance=0.01,  # Allow 1% increase
        ...         ),
        ...     ],
        ...     guardrail_tests=[
        ...         "test_email_draft_quality",
        ...         "test_personalization_fallback",
        ...     ],
        ... )

    Integration:
        - Map to docs/hypotheses/HXX_<slug>.md (per AICAN_DEV_SCIENTIFIC_METHOD.md)
        - Log to scientific_notebook.db via TAA1
        - Reference in PR titles: "feat(H65): add email personalization"
    """

    id: str
    description: str
    change_summary: str
    metrics: List[MetricSpec]
    guardrail_tests: List[str] = field(default_factory=list)
    created_at: dt.datetime = field(default_factory=lambda: dt.datetime.utcnow())


@dataclass
class MetricObservation:
    """
    Observed values for a metric in an experiment.

    This captures the actual measured data: what was the baseline (control),
    and what did we observe in the variant (treatment)?

    Attributes:
        name: Metric name (must match a MetricSpec.name in the Hypothesis)
        baseline: Previous/control value (None if no baseline exists)
        variant: New/experimental value (required)

    Industry Pattern:
        Google Firebase A/B Testing: "Frequentist inference" comparing control vs treatment
        Meta Quick Experiments: "A/B/n testing with variant assignment"

    Examples:
        >>> # Email reply rate improved
        >>> MetricObservation(
        ...     name="reply_rate",
        ...     baseline=0.10,  # 10% baseline
        ...     variant=0.15,   # 15% with new feature
        ... )

        >>> # New feature with no baseline
        >>> MetricObservation(
        ...     name="click_through_rate",
        ...     baseline=None,  # No previous data
        ...     variant=0.08,   # 8% observed
        ... )
    """

    name: str
    baseline: Optional[float]
    variant: float


@dataclass
class ExperimentResult:
    """
    Final decision for a hypothesis evaluation.

    This is the output of evaluate_experiment(): did we accept or reject the change,
    and why?

    Attributes:
        hypothesis_id: ID of the hypothesis being evaluated
        accepted: True if experiment passes all criteria, False otherwise
        reason: Human-readable explanation of the decision
        guardrail_tests_passed: Whether all pytest guardrails passed
        observations: List of metric observations that were evaluated
        evaluated_at: Timestamp of evaluation
        extra: Additional context (e.g., failing metric names)

    Industry Pattern:
        Azure MLOps: "Model registry with metadata tracking"
        Salesforce Agentforce: "Audit trail for all agent actions"

    KIO Framework Mapping:
        - accepted=True → KEEP (deploy to production)
        - accepted=False, reason contains "guardrail" → OMIT (rollback)
        - accepted=False, reason contains "metrics" → INTEGRATE (needs optimization)

    Examples:
        >>> # Successful experiment
        >>> ExperimentResult(
        ...     hypothesis_id="H65",
        ...     accepted=True,
        ...     reason="Accepted: all metrics within constraints and guardrails passed.",
        ...     guardrail_tests_passed=True,
        ...     observations=[...],
        ...     evaluated_at=dt.datetime.utcnow(),
        ... )

        >>> # Failed experiment (regression detected)
        >>> ExperimentResult(
        ...     hypothesis_id="H65",
        ...     accepted=False,
        ...     reason="Rejected: metrics not acceptable -> reply_rate, spam_rate",
        ...     guardrail_tests_passed=True,
        ...     observations=[...],
        ...     evaluated_at=dt.datetime.utcnow(),
        ...     extra={"failing_metrics": ["reply_rate", "spam_rate"]},
        ... )
    """

    hypothesis_id: str
    accepted: bool
    reason: str
    guardrail_tests_passed: bool
    observations: List[MetricObservation]
    evaluated_at: dt.datetime = field(default_factory=lambda: dt.datetime.utcnow())
    extra: Dict[str, Any] = field(default_factory=dict)


def _compare_metric(spec: MetricSpec, obs: MetricObservation) -> bool:
    """
    Returns True if the variant is acceptable for this metric, False otherwise.

    This is the core "no regression" logic: it encodes the rules for when we
    accept vs reject a change based on a single metric.

    Args:
        spec: Metric specification (success criteria)
        obs: Observed values (baseline vs variant)

    Returns:
        True if variant passes the metric constraint, False otherwise

    Logic:
        1. If direction="target": variant must be within tolerance of target
        2. If direction="higher_is_better": variant ≥ baseline - tolerance
        3. If direction="lower_is_better": variant ≤ baseline + tolerance
        4. If no baseline and no target: FAIL (can't validate without reference)

    Industry Pattern:
        Meta FBDetect: "0.005% regression detection sensitivity"
        Azure ML: "Monitoring and alerting on metric drift"

    Examples:
        >>> # Higher is better: variant improved
        >>> spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0)
        >>> obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.15)
        >>> _compare_metric(spec, obs)
        True

        >>> # Higher is better: variant regressed
        >>> obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.05)
        >>> _compare_metric(spec, obs)
        False

        >>> # Target: variant within tolerance
        >>> spec = MetricSpec(name="cost_usd", direction="target", target=0.50, tolerance=0.05)
        >>> obs = MetricObservation(name="cost_usd", baseline=None, variant=0.48)
        >>> _compare_metric(spec, obs)
        True
    """
    tol = spec.tolerance if spec.tolerance is not None else 0.0

    # If we have a target, we treat it as the main reference
    if spec.direction == "target" and spec.target is not None:
        diff = abs(obs.variant - spec.target)
        return diff <= tol

    # Otherwise we compare to baseline when available
    if obs.baseline is None:
        # With no baseline and no target, we can't enforce a regression rule.
        # Be conservative and require that we explicitly specify a target.
        return False

    if spec.direction == "higher_is_better":
        # Variant must not be worse than baseline beyond tolerance
        # Formula: variant + tolerance >= baseline
        # Equivalent: variant >= baseline - tolerance
        return obs.variant + tol >= obs.baseline
    elif spec.direction == "lower_is_better":
        # Variant must not be worse (higher) than baseline beyond tolerance
        # Formula: variant - tolerance <= baseline
        # Equivalent: variant <= baseline + tolerance
        return obs.variant - tol <= obs.baseline

    # Unknown direction – fail closed
    return False


def evaluate_experiment(
    hypothesis: Hypothesis,
    observations: List[MetricObservation],
    guardrail_tests_passed: bool,
) -> ExperimentResult:
    """
    Core decision function for the AiCan Dev Scientific Method.

    This is the "brain" of the framework: it takes a hypothesis, metric observations,
    and guardrail test results, and produces an accept/reject decision with a reason.

    Zero Regression Rules:
        1. If guardrail tests fail → REJECT (regardless of metrics)
        2. For each metric in the hypothesis:
            a. Find the corresponding observation
            b. Apply _compare_metric() to check if variant is acceptable
            c. If ANY metric fails → REJECT
        3. Only if ALL metrics pass AND guardrails pass → ACCEPT

    This is the "no regression" brain: it encodes when we KEEP vs PRUNE.

    Args:
        hypothesis: Hypothesis being tested
        observations: List of metric observations (baseline vs variant)
        guardrail_tests_passed: Whether pytest guardrails passed

    Returns:
        ExperimentResult with accept/reject decision and reason

    Industry Pattern:
        Meta Gatekeeper: "Staged rollout with metrics monitoring and rollback"
        AWS SageMaker: "Hypothesis testing with statistical validation"
        Salesforce Agentforce: "Guardrails prevent unsafe actions"

    Examples:
        >>> # Successful experiment
        >>> hyp = Hypothesis(
        ...     id="H65",
        ...     description="Email personalization improves engagement",
        ...     change_summary="Add {{first_name}} to subject",
        ...     metrics=[
        ...         MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0)
        ...     ],
        ...     guardrail_tests=["test_email_quality"],
        ... )
        >>> obs = [MetricObservation(name="reply_rate", baseline=0.10, variant=0.15)]
        >>> result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)
        >>> print(f"Accepted: {result.accepted}")  # True
        >>> print(result.reason)  # "Accepted: all metrics within constraints..."

        >>> # Failed experiment (guardrails)
        >>> result = evaluate_experiment(hyp, obs, guardrail_tests_passed=False)
        >>> print(f"Accepted: {result.accepted}")  # False
        >>> print(result.reason)  # "Guardrail tests failed."

        >>> # Failed experiment (metric regression)
        >>> obs = [MetricObservation(name="reply_rate", baseline=0.10, variant=0.05)]
        >>> result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)
        >>> print(f"Accepted: {result.accepted}")  # False
        >>> print(result.reason)  # "Rejected: metrics not acceptable -> reply_rate"

    Integration:
        - Call this after running pytest guardrails (use subprocess or pytest.main())
        - Log result to scientific_notebook.db via TAA1/H63 patterns
        - Use result.accepted to decide: merge PR (True) or request changes (False)
    """
    if not guardrail_tests_passed:
        return ExperimentResult(
            hypothesis_id=hypothesis.id,
            accepted=False,
            reason="Guardrail tests failed.",
            guardrail_tests_passed=False,
            observations=observations,
        )

    obs_by_name: Dict[str, MetricObservation] = {o.name: o for o in observations}
    failing_metrics: List[str] = []

    for spec in hypothesis.metrics:
        obs = obs_by_name.get(spec.name)
        if obs is None:
            # Missing observation for a required metric
            failing_metrics.append(spec.name)
            continue

        if not _compare_metric(spec, obs):
            failing_metrics.append(spec.name)

    if failing_metrics:
        reason = (
            "Rejected: metrics not acceptable -> "
            + ", ".join(failing_metrics)
        )
        return ExperimentResult(
            hypothesis_id=hypothesis.id,
            accepted=False,
            reason=reason,
            guardrail_tests_passed=True,
            observations=observations,
            extra={"failing_metrics": failing_metrics},
        )

    return ExperimentResult(
        hypothesis_id=hypothesis.id,
        accepted=True,
        reason="Accepted: all metrics within constraints and guardrails passed.",
        guardrail_tests_passed=True,
        observations=observations,
    )
