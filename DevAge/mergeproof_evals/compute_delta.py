#!/usr/bin/env python3
"""Compute before/after deltas for a MergeProof CI audit case study."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

METRIC_KEYS = [
    "total",
    "passed",
    "failed",
    "skipped",
    "errors",
    "import_errors",
    "runtime_seconds",
]


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute MergeProof deltas")
    parser.add_argument("--baseline", type=Path, required=True, help="Path to baseline JSON artifact")
    parser.add_argument("--post", type=Path, required=True, help="Path to post-sprint JSON artifact")
    args = parser.parse_args()

    baseline = load_json(args.baseline)
    post = load_json(args.post)

    print("# MergeProof Case Study Delta")
    print(f"baseline: {args.baseline}")
    print(f"post: {args.post}")
    print()

    for key in METRIC_KEYS:
        base_value = baseline.get(key)
        post_value = post.get(key)
        if base_value is None or post_value is None:
            print(f"- {key}: missing (baseline={base_value}, post={post_value})")
            continue
        try:
            delta = post_value - base_value
        except TypeError:
            print(f"- {key}: non-numeric values (baseline={base_value}, post={post_value})")
            continue
        print(f"- {key}: baseline={base_value}, post={post_value}, delta={delta}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
