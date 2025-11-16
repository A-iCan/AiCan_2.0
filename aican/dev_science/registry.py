"""
[A]iCan Dev Scientific Method – Hypothesis registry.

This provides a simple in-memory registry so all agents and workflows
can share the same definitions for H61/H62/H63/etc.

In future, this could be backed by Notion, a DB, or the Scientific Notebook.
"""

from __future__ import annotations

from typing import Dict
from .hypothesis import Hypothesis, MetricSpec

# Global in-memory registry
HYPOTHESES: Dict[str, Hypothesis] = {}


def register_hypothesis(h: Hypothesis) -> None:
    HYPOTHESES[h.id] = h


def get_hypothesis(hypothesis_id: str) -> Hypothesis:
    if hypothesis_id not in HYPOTHESES:
        raise KeyError(f"Hypothesis '{hypothesis_id}' not found in registry.")
    return HYPOTHESES[hypothesis_id]


# Pre-register a few canonical H-series hypotheses as examples.
# These are placeholders and can be refined as you instrument the system.

def _bootstrap_default_hypotheses() -> None:
    # H61 – Cost Guardrail
    h61 = Hypothesis(
        id="H61",
        name="LLM Cost Guardrail",
        description="Weekly LLM spend can be kept under a defined budget while maintaining performance.",
        owner="Tu / CG",
        metrics=[
            MetricSpec(
                name="weekly_cost_usd",
                direction="lower_is_better",
                target=40.0,
                description="Total weekly spend on LLM APIs in USD.",
            )
        ],
        guardrail_metric="weekly_cost_usd",
        guardrail_threshold=40.0,
        guardrail_direction="lower_is_better",
    )

    # H62 – Codebase Redundancy Guardrail
    h62 = Hypothesis(
        id="H62",
        name="Codebase Redundancy Guardrail",
        description="Code redundancy can be kept under 5% while preserving behavior.",
        owner="Tu / CG",
        metrics=[
            MetricSpec(
                name="redundancy_percent",
                direction="lower_is_better",
                target=5.0,
                description="Percentage of redundant LOC in the codebase.",
            )
        ],
        guardrail_metric="redundancy_percent",
        guardrail_threshold=5.0,
        guardrail_direction="lower_is_better",
    )

    # H63 – Continuous Evaluation Coverage
    h63 = Hypothesis(
        id="H63",
        name="Continuous Evaluation Coverage",
        description="Test coverage and regression guardrails can be increased without breaking deployment velocity.",
        owner="Tu / CG",
        metrics=[
            MetricSpec(
                name="guardrail_test_count",
                direction="higher_is_better",
                target=10.0,
                description="Number of guardrail tests in the suite.",
            )
        ],
        guardrail_metric="guardrail_test_count",
        guardrail_threshold=10.0,
        guardrail_direction="higher_is_better",
    )

    # H64 – Facebook Engagement Guardrail
    h64 = Hypothesis(
        id="H64",
        name="Facebook Engagement Guardrail",
        description="Facebook content can maintain hallucination score under 5% while maximizing engagement.",
        owner="Tu / Social",
        metrics=[
            MetricSpec(
                name="hallucination_score",
                direction="lower_is_better",
                target=0.05,
                description="Percentage of content containing factual errors or unverified claims.",
            )
        ],
        guardrail_metric="hallucination_score",
        guardrail_threshold=0.05,
        guardrail_direction="lower_is_better",
    )

    # H65 – Instagram Brand Compliance Guardrail
    h65 = Hypothesis(
        id="H65",
        name="Instagram Brand Compliance Guardrail",
        description="Instagram content can maintain brand compliance score above 90% while optimizing engagement.",
        owner="Tu / Social",
        metrics=[
            MetricSpec(
                name="brand_compliance_score",
                direction="higher_is_better",
                target=0.90,
                description="Percentage score measuring adherence to brand voice and style guidelines.",
            )
        ],
        guardrail_metric="brand_compliance_score",
        guardrail_threshold=0.90,
        guardrail_direction="higher_is_better",
    )

    for h in (h61, h62, h63, h64, h65):
        register_hypothesis(h)


# Initialize defaults on import
_bootstrap_default_hypotheses()
