"""
Gating decision logic for MergeProof.

Takes CI run analysis and makes allow/block decisions.
"""

from aican.mergeproof.core.models import CiRunAnalysis, GateDecision


def make_gate_decision(analysis: CiRunAnalysis) -> GateDecision:
    """
    Make a gating decision based on CI run analysis.

    Args:
        analysis: Complete analysis of the CI run

    Returns:
        Gate decision (allow/block) with reason and confidence
    """
    blockers = []
    warnings = []

    # Check pass rate
    pass_rate = analysis.signals.get("pass_rate")
    if pass_rate is not None:
        if pass_rate < 0.90:  # Less than 90% pass rate
            blockers.append(f"Pass rate too low: {pass_rate*100:.1f}% (minimum: 90%)")
        elif pass_rate < 0.95:
            warnings.append(f"Pass rate below target: {pass_rate*100:.1f}% (target: 95%)")

    # Check for regressions in delta
    if analysis.delta is not None:
        if analysis.delta.has_regressions:
            blockers.extend(analysis.delta.regression_details)

    # Check flakiness
    flakiness_rate = analysis.signals.get("flakiness_rate")
    if flakiness_rate is not None and flakiness_rate > 0.10:  # More than 10% flaky
        blockers.append(f"Flakiness too high: {flakiness_rate*100:.1f}% (maximum: 10%)")
    elif flakiness_rate is not None and flakiness_rate > 0.05:
        warnings.append(f"Flakiness elevated: {flakiness_rate*100:.1f}% (target: <5%)")

    # Decision
    allow = len(blockers) == 0

    # Reason
    if not allow:
        reason = f"Blocked due to {len(blockers)} blocker(s): {', '.join(blockers[:2])}"
    elif warnings:
        reason = f"Allowed with {len(warnings)} warning(s)"
    else:
        reason = "All checks passed"

    # Confidence (simplified: high if all signals present, lower if some missing)
    confidence = 1.0
    if pass_rate is None:
        confidence *= 0.8
    if flakiness_rate is None:
        confidence *= 0.9
    if analysis.delta is None:
        confidence *= 0.9  # Less confident without baseline comparison

    return GateDecision(
        allow=allow,
        reason=reason,
        confidence=confidence,
        blockers=blockers,
        warnings=warnings,
    )

