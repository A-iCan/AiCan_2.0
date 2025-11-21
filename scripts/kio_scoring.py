#!/usr/bin/env python3
"""
K/I/O scoring helpers used by Scientific Gate + Pruner workflows.

Implements:
    * Score – captures NNP + risk inputs (0-1 bounded)
    * KIOThresholds – configurable thresholds for KEEP / INTEGRATE / OMIT
    * KIODecision – Enum describing outcomes
    * classify / classify_from_raw helpers

The Net New Positive (NNP) score rewards positive evidence while the risk score
penalises volatility.  The final "decision score" is computed as:

    decision_score = nnp - (risk * risk_weight)

By default, risk weight = 0.5 (risk counts half as much as raw NNP).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple


class KIODecision(str, Enum):
    KEEP = "KEEP"
    INTEGRATE = "INTEGRATE"
    OMIT = "OMIT"


@dataclass(frozen=True)
class Score:
    """Container for normalized (0-1) NNP + risk scores."""

    nnp: float
    risk: float

    def __post_init__(self) -> None:
        for field_name, value in (("nnp", self.nnp), ("risk", self.risk)):
            if not (0.0 <= value <= 1.0):
                raise ValueError(f"{field_name} must be within [0, 1], got {value!r}")


@dataclass(frozen=True)
class KIOThresholds:
    """
    Thresholds that determine decisions.

    keep_min: decision_score required to KEEP
    integrate_min: minimum decision_score to INTEGRATE (otherwise OMIT)
    """

    keep_min: float = 0.75
    integrate_min: float = 0.4

    def __post_init__(self) -> None:
        for name, value in (("keep_min", self.keep_min), ("integrate_min", self.integrate_min)):
            if not (0.0 <= value <= 1.0):
                raise ValueError(f"{name} must be within [0, 1]; got {value!r}")
        if self.keep_min <= self.integrate_min:
            raise ValueError(
                "keep_min must be greater than integrate_min "
                f"(keep_min={self.keep_min}, integrate_min={self.integrate_min})"
            )


def _validate_risk_weight(risk_weight: float) -> None:
    if not (0.0 <= risk_weight <= 1.0):
        raise ValueError(f"risk_weight must be within [0, 1]; got {risk_weight!r}")


def classify(score: Score, thresholds: KIOThresholds, risk_weight: float = 0.5) -> Tuple[KIODecision, float]:
    """
    Classify a Score into KEEP / INTEGRATE / OMIT.

    Returns:
        (decision, adjusted_score)
    """

    _validate_risk_weight(risk_weight)
    adjusted = max(0.0, min(1.0, score.nnp - (score.risk * risk_weight)))

    if adjusted >= thresholds.keep_min:
        decision = KIODecision.KEEP
    elif adjusted >= thresholds.integrate_min:
        decision = KIODecision.INTEGRATE
    else:
        decision = KIODecision.OMIT

    return decision, adjusted


def classify_from_raw(
    nnp: float,
    risk: float,
    thresholds: KIOThresholds | None = None,
    risk_weight: float = 0.5,
) -> Tuple[KIODecision, float]:
    """
    Helper for callers that have primitive floats instead of a Score instance.
    """

    thresholds = thresholds or KIOThresholds()
    score = Score(nnp=nnp, risk=risk)
    return classify(score, thresholds, risk_weight=risk_weight)


__all__ = [
    "KIODecision",
    "KIOThresholds",
    "Score",
    "classify",
    "classify_from_raw",
]

