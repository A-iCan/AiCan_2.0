"""
[A]iCan Dev Scientific Method – Core hypothesis definitions.

This module defines the canonical data structures for:
- MetricSpec: how we measure outcomes
- Hypothesis: what we believe will improve the system
- ExperimentResult: what actually happened when we ran it
- evaluate_guardrail: simple guardrail logic

Design goals:
- Minimal dependencies
- Backwards compatible (no imports from other AiCan code yet)
- Easy to plug into TuAgent, EmailAgent, TAA, etc.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Literal


GuardrailDirection = Literal["higher_is_better", "lower_is_better", "target_value"]


@dataclass
class MetricSpec:
    name: str
    direction: GuardrailDirection
    target: Optional[float] = None
    description: str = ""


@dataclass
class Hypothesis:
    """
    Hypothesis-level metadata.

    Example: H61 – "We can keep weekly LLM cost under $40 while maintaining outcomes."
    """
    id: str
    name: str
    description: str
    owner: str
    metrics: List[MetricSpec] = field(default_factory=list)
    guardrail_metric: Optional[str] = None
    guardrail_threshold: Optional[float] = None
    guardrail_direction: GuardrailDirection = "lower_is_better"


@dataclass
class ExperimentResult:
    """
    Outcome of running an experiment for a given hypothesis.
    """
    hypothesis_id: str
    metrics: Dict[str, float]
    passed_guardrail: bool
    notes: str = ""


def evaluate_guardrail(hypothesis: Hypothesis, result: ExperimentResult) -> bool:
    """
    Evaluate the guardrail metric against the hypothesis threshold.

    If no guardrail is defined, we consider it a pass by default (non-blocking).
    """
    metric_name = hypothesis.guardrail_metric
    threshold = hypothesis.guardrail_threshold
    direction = hypothesis.guardrail_direction

    if not metric_name or threshold is None:
        # No guardrail defined; not ideal, but we don't block.
        return True

    if metric_name not in result.metrics:
        # Missing metric; treat as failure to be safe.
        return False

    value = result.metrics[metric_name]

    if direction == "lower_is_better":
        return value <= threshold
    elif direction == "higher_is_better":
        return value >= threshold
    elif direction == "target_value":
        # Simple tolerance: within 1% of target.
        if threshold == 0:
            return value == 0
        return abs(value - threshold) / abs(threshold) <= 0.01

    # Unknown direction – be safe and fail.
    return False
