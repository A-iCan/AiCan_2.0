"""
MergeProof-specific claims hygiene.

This module is imported by scripts/verify_claim.py to enforce
allowed vs forbidden language for MergeProof marketing and docs.

Aligned with DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.md
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


@dataclass
class ClaimViolation:
    location: str  # e.g., filename or "stdin"
    message: str
    severity: str = "error"  # "error" | "warning"


# Phrases we do NOT want to see in outbound copy yet
# Aligned with MERGEPROOF_CLAIMS_SPEC.md
_FORBIDDEN_PATTERNS = [
    # Over-promising autonomy
    r"\bfully\s+autonomous\b.*\bci\b.*\bautopilot\b",
    r"\bci\b.*\bautopilot\b",
    r"\bself[-\s]?serve\b.*\bmergeproof\b",      # "self-serve MergeProof"
    r"\bmergeproof\b.*\bself[-\s]?serve\b",
    r"\bone[-\s]?click\b.*\bci\b",
    r"\bset[-\s]?and[-\s]?forget\b.*\bci\b",
    r"\bautomated\b.*\bci\b.*\bbot\b",
    r"\bci\b.*\bruns\s+itself\b",
    
    # Guarantees
    r"\bguaranteed\b.*\bregression[-\s]?free\b",
    r"\bguaranteed\b.*\b\d+%?\s+improvement\b",
    r"\beliminates\s+all\b.*\bflakiness\b",
    r"\b100%\b.*\bci\b.*\bstability\b",
    
    # Product maturity
    r"\bproduction[-\s]?ready\b.*\bsaas\b.*\bmergeproof\b",
    r"\bgenerally\s+available\b.*\bproduct\b",
    r"\bself[-\s]?serve\s+signup\s+available\b",
    r"\bready\s+for\s+enterprise\b",
    
    # Universal claims
    r"\bworks\s+for\s+all\s+teams\b",
    r"\buniversal\s+solution\b",
    r"\btested\s+across\s+hundreds\s+of\s+repos\b",
    r"\bproven\s+at\s+scale\b",
]

# Phrases that SHOULD appear somewhere in canonical materials
# (to anchor the "pilot service" framing)
_REQUIRED_ANCHORS = [
    r"\bpilot\b",                     # MergeProof is a pilot
    r"\bguided\s+service\b",          # guided service, not SaaS
    r"\bguided\s+ci\s+hardening\b",   # guided CI hardening sprint
    r"\btest[-\s]?hardening\s+sprint\b",  # test-hardening sprint
    r"\btime[-\s]?boxed\s+pilot\b",   # time-boxed pilot
    r"\blimited\s+availability\b",    # limited availability
]


def check_mergeproof_text(text: str, location: str) -> List[ClaimViolation]:
    """Return a list of MergeProof claims violations for given text."""
    lowered = text.lower()
    violations: List[ClaimViolation] = []

    # Hard violations: forbidden phrases
    for pattern in _FORBIDDEN_PATTERNS:
        if re.search(pattern, lowered):
            violations.append(
                ClaimViolation(
                    location=location,
                    message=f"Forbidden MergeProof claim matched pattern: {pattern}",
                    severity="error",
                )
            )

    # Soft check: for canonical assets, require at least one anchor phrase
    # (CU can choose to only apply this to specific files, e.g. service definition,
    # landing page copy, etc.)
    if "mergeproof" in lowered:
        if not any(re.search(p, lowered) for p in _REQUIRED_ANCHORS):
            violations.append(
                ClaimViolation(
                    location=location,
                    message=(
                        "MergeProof mentioned but missing any of the recommended "
                        "anchor phrases: 'pilot', 'guided service', 'test-hardening'. "
                        "Ensure we are framing MergeProof as a guided pilot service, "
                        "not a self-serve SaaS."
                    ),
                    severity="warning",
                )
            )

    return violations

