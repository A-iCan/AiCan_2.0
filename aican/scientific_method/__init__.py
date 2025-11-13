"""
AiCan Dev Scientific Method - Neural Network-Inspired Development

Rapid experimentation with AI-speed iteration and 0-regression guardrails.

Modules:
- hypothesis_framework: H0M + KIO framework for hypothesis-driven development
- auto_pr_merge: Auto-PR creation and merge with validation gates

Usage:
    from aican.scientific_method import ScientificMethodFramework, AutoPRMergeSystem

    # Initialize
    framework = ScientificMethodFramework()
    auto_pr = AutoPRMergeSystem()

    # Propose hypothesis
    h = framework.propose_hypothesis(...)

    # Test rapidly
    await framework.test_hypothesis(h.id, test_func, iterations=30)

    # Validate
    framework.validate_hypothesis(h.id)

    # Auto-create PR and merge
    result = await auto_pr.create_and_merge_pr(h, branch_name)
"""

from .hypothesis_framework import (
    Hypothesis,
    HypothesisStatus,
    HypothesisMetric,
    Decision,
    RegressionGuard,
    ScientificMethodFramework
)

from .auto_pr_merge import (
    ValidationGate,
    ValidationResult,
    PRCreationRequest,
    AutoPRResult,
    AutoPRMergeSystem
)

__all__ = [
    # Hypothesis Framework
    "Hypothesis",
    "HypothesisStatus",
    "HypothesisMetric",
    "Decision",
    "RegressionGuard",
    "ScientificMethodFramework",
    # Auto-PR Merge
    "ValidationGate",
    "ValidationResult",
    "PRCreationRequest",
    "AutoPRResult",
    "AutoPRMergeSystem"
]

__version__ = "1.0.0"
