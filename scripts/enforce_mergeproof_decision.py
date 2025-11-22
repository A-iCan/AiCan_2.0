#!/usr/bin/env python3
"""
Enforce MergeProof gate decision in CI.

This script lets GitHub Actions fail the job when MergeProof says "block".
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(path: str) -> int:
    p = Path(path)
    if not p.exists():
        print(f"[mergeproof] decision file not found: {p}", file=sys.stderr)
        return 1

    data = json.loads(p.read_text())

    allow = bool(data.get("allow", False))
    reason = data.get("reason", "No reason provided.")
    risk = float(data.get("risk_score", 0.0))

    print(f"[mergeproof] decision: allow={allow}, risk_score={risk:.2f}")
    print(f"[mergeproof] reason: {reason}")

    if not allow:
        print("[mergeproof] blocking CI per gate decision.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(
            "Usage: python scripts/enforce_mergeproof_decision.py <decision.json>",
            file=sys.stderr,
        )
        sys.exit(1)

    sys.exit(main(sys.argv[1]))

