#!/usr/bin/env python3
"""
Product Purpose Validator Guard
================================

CRITICAL LESSON LEARNED: MergeProof Strategic Drift (2025-11-20)
-----------------------------------------------------------------

PROBLEM: MergeProof was spec'd as "CI bot for accessibility audits" but implementation
became "monetization pricing experiment tracker" without anyone noticing the drift.

ROOT CAUSE PATTERNS:
1. **Infrastructure Before Product**: Built measurement tools before the thing being measured
2. **Monetization Cart Before Horse**: Optimized pricing experiments before having a product
3. **No Product Ownership**: No one verified "Does MergeProof CI bot actually work?"
4. **Spec-to-Code Gap**: Marketing/product specs written but implementation never validated

GUARD PURPOSE: Prevent strategic drift by requiring explicit product purpose validation
before commits that add new infrastructure or change product direction.

SOP v25.2 Compliance: Anti-Hallucination Protocol (§ 0.0)
"""

import os
import re
import sys
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Product purpose registry
PRODUCT_REGISTRY = Path(__file__).parent / "PRODUCT_REGISTRY.yaml"


class ProductPurposeViolation(Exception):
    """Raised when code changes contradict stated product purpose"""
    pass


def load_product_registry() -> Dict:
    """Load product purpose definitions"""
    if not PRODUCT_REGISTRY.exists():
        return {}

    import yaml
    with open(PRODUCT_REGISTRY) as f:
        return yaml.safe_load(f) or {}


def detect_product_scope_change(changed_files: List[str], diff_content: str) -> Optional[str]:
    """
    Detect if changes are adding new product scope/infrastructure without
    updating product purpose documentation.

    Returns product name if drift detected, None otherwise.
    """

    # Pattern 1: Adding infrastructure for product X without product spec
    infrastructure_patterns = [
        (r'(monetization|pricing|tier|subscription).*engine', 'monetization_system'),
        (r'(lighthouse|wcag|accessibility|audit).*bot', 'mergeproof_ci'),
        (r'(experiment|ab_test|variant).*tracker', 'experiment_tracker'),
    ]

    for pattern, product_key in infrastructure_patterns:
        if re.search(pattern, diff_content, re.IGNORECASE):
            # Check if product purpose is defined
            registry = load_product_registry()
            if product_key not in registry:
                return product_key

            # Check if implementation matches stated purpose
            purpose = registry[product_key].get('purpose', '')
            implementation = registry[product_key].get('implementation_type', '')

            # Verify alignment
            if 'CI bot' in purpose and 'experiment_tracker' in implementation:
                return product_key  # DRIFT DETECTED

    return None


def validate_product_alignment(changed_files: List[str]) -> Tuple[bool, str]:
    """
    Main validation logic called by pre-commit hook.

    Returns (is_valid, error_message)
    """

    # Get git diff
    diff_cmd = "git diff --cached --unified=0"
    diff_output = os.popen(diff_cmd).read()

    # Detect scope changes
    drifted_product = detect_product_scope_change(changed_files, diff_output)

    if drifted_product:
        error_msg = f"""
╔═══════════════════════════════════════════════════════════════════════════╗
║  PRODUCT PURPOSE VIOLATION DETECTED                                       ║
╚═══════════════════════════════════════════════════════════════════════════╝

PRODUCT: {drifted_product}

VIOLATION: Code changes appear to be building infrastructure that does NOT
match the stated product purpose in PRODUCT_REGISTRY.yaml.

CRITICAL LESSON FROM MERGEPROOF DRIFT:
--------------------------------------
MergeProof was spec'd as "CI bot for accessibility audits"
→ Implementation became "monetization pricing tracker"
→ NO ONE CAUGHT THE DRIFT until post-mortem analysis

YOUR CHANGES:
-------------
{len(changed_files)} files changed with patterns suggesting:
- New infrastructure/feature scope
- Potential purpose misalignment

REQUIRED ACTION:
----------------
1. Read: .claude/guards/PRODUCT_REGISTRY.yaml
2. Verify: Does your implementation match stated purpose?
3. If YES: Update PRODUCT_REGISTRY.yaml to document the evolution
4. If NO: Revert changes that drift from product purpose

TO OVERRIDE (use with caution):
-------------------------------
git commit --no-verify  # ONLY if you understand the risk

GUARD: product_purpose_validator.py (SOP v25.2 § 0.0 Anti-Hallucination)
"""
        return (False, error_msg)

    return (True, "")


if __name__ == "__main__":
    # Get staged files
    staged_files = os.popen("git diff --cached --name-only").read().strip().split('\n')
    staged_files = [f for f in staged_files if f]  # Remove empty strings

    if not staged_files:
        sys.exit(0)  # No files to validate

    is_valid, error_msg = validate_product_alignment(staged_files)

    if not is_valid:
        print(error_msg, file=sys.stderr)
        sys.exit(1)

    sys.exit(0)
