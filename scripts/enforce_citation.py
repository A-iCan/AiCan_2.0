#!/usr/bin/env python3
"""
Enforce Citation Invariants (cite-primary)

Purpose:
- Ensure research/tutor/coach agents contain cite-primary invariant
- Block merges if invariant is missing or removed
- Prevent unsourced claims from research agents

SOP Compliance:
- Anti-Hallucination Protocol (SOP v25.2 § 0.0)
- Citation Invariants (docs/citation_invariants.md)

Usage:
    python scripts/enforce_citation.py
    # Returns 0 if all agents compliant, 1 if violations found
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Search directories for agent configs
SEARCH_DIRS = [
    ROOT / "configs",
    ROOT / "aican" / "agents",
    ROOT / "DevAge" / "agent_platform" / "manifests",
]

TOKEN = "cite-primary"

# Agent patterns that require citation invariants
REQUIRE_CITATION = [
    "research",
    "tutor",
    "coach",
    "advisor",
    "analyst",
]


def main() -> int:
    """Enforce citation invariants on research-style agents."""
    missing = []
    checked = []

    for base in SEARCH_DIRS:
        if not base.exists():
            continue
        
        # Search for YAML files
        for p in base.rglob("*.yaml"):
            # Check if this is a research-style agent
            name_lower = p.name.lower()
            if any(pattern in name_lower for pattern in REQUIRE_CITATION):
                checked.append(p)
                text = p.read_text(encoding="utf-8")
                
                if TOKEN not in text:
                    missing.append(p)

    if missing:
        sys.stderr.write(
            f"[enforce_citation] ❌ Missing `{TOKEN}` invariant in "
            f"{len(missing)} agent config(s):\n"
        )
        for p in missing:
            sys.stderr.write(f"  - {p.relative_to(ROOT)}\n")
        sys.stderr.write(
            f"\n[enforce_citation] Add `{TOKEN}` to system prompt or "
            f"document exemption in docs/citation_invariants.md\n"
        )
        return 1

    print(
        f"[enforce_citation] ✅ OK – all {len(checked)} targeted agents "
        f"contain `{TOKEN}` invariant."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
