"""
Gating decision logic for MergeProof.

Takes CI run analysis and makes allow/block decisions.
"""

from __future__ import annotations

from .models import CiRunAnalysis, GateDecision


# v0 thresholds – CU can tune based on real data and KIO audits
DEFAULT_MAX_RISK = 0.4
DEFAULT_MAX_FAILURE_RATE = 0.0  # no failing tests in v0


def decide_gate(analysis: CiRunAnalysis) -> GateDecision:
    """
    Convert a CiRunAnalysis into an allow/block decision.

    v0 policy (safe, conservative):
    - Block if there are any failing tests.
    - Block if risk_score > DEFAULT_MAX_RISK.
    """
    failure_rate = analysis.summary_metrics.get("failure_rate", 0.0)

    if failure_rate > DEFAULT_MAX_FAILURE_RATE:
        return GateDecision(
            allow=False,
            reason=f"Blocking: failure_rate={failure_rate:.2%} > allowed={DEFAULT_MAX_FAILURE_RATE:.2%}",
            risk_score=analysis.risk_score,
            summary_metrics=analysis.summary_metrics,
            recommendations=analysis.recommendations,
        )

    if analysis.risk_score > DEFAULT_MAX_RISK:
        return GateDecision(
            allow=False,
            reason=(
                f"Blocking: risk_score={analysis.risk_score:.2f} "
                f"> allowed={DEFAULT_MAX_RISK:.2f}"
            ),
            risk_score=analysis.risk_score,
            summary_metrics=analysis.summary_metrics,
            recommendations=analysis.recommendations,
        )

    return GateDecision(
        allow=True,
        reason="Allow: tests passing and risk within bounds.",
        risk_score=analysis.risk_score,
        summary_metrics=analysis.summary_metrics,
        recommendations=analysis.recommendations,
    )
