"""
MergeProof-specific claims hygiene.

This module is imported by scripts/verify_claim.py to enforce
allowed vs forbidden language for MergeProof marketing and docs.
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
_FORBIDDEN_PATTERNS = [
    r"\bself[-\s]?serve\b.*\bmergeproof\b",      # "self-serve MergeProof"
    r"\bmergeproof\b.*\bself[-\s]?serve\b",
    r"\bfully\s+autonomous\b.*\bci\b",
    r"\bci\b.*\bautopilot\b",
    r"\bone[-\s]?click\b.*\bci\b",
    r"\bset[-\s]?and[-\s]?forget\b.*\bci\b",
    r"\bproduction[-\s]?ready\b.*\bsaas\b.*\bmergeproof\b",
]

# Phrases that SHOULD appear somewhere in canonical materials
# (to anchor the "pilot service" framing)
_REQUIRED_ANCHORS = [
    r"\bpilot\b",                     # MergeProof is a pilot
    r"\bguided\b.*\bservice\b",       # guided service, not SaaS
    r"\btest[-\s]?hardening\b",       # test-hardening sprint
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

