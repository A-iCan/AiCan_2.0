#!/usr/bin/env python3
"""
MergeProof CI Evaluator

Parses Cursor AI review output and PR metadata to enforce MergeProof gate.
Integrates with GitHub Actions to block PRs with critical issues or negative EV.

Usage:
    python scripts/mergeproof_ci.py \
        --repo "owner/repo" \
        --pr-number 123 \
        --pr-title "Title" \
        --pr-body "Body" \
        --summary-file "mergeproof_summary.txt" \
        --max-critical 0 \
        --min-ev 0
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, Optional, Tuple


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="MergeProof CI evaluator")
    p.add_argument("--repo", required=True)
    p.add_argument("--pr-number", required=True)
    p.add_argument("--pr-title", required=True)
    p.add_argument("--pr-body", required=True)
    p.add_argument("--summary-file", default="mergeproof_summary.txt")
    p.add_argument("--max-critical", default="0")
    p.add_argument("--min-ev", default="0")
    return p.parse_args()


def load_mergeproof_summary(path: str) -> Dict[str, Any]:
    """
    Parse the last line starting with 'MERGEPROOF_SUMMARY:' and decode JSON.
    If missing or malformed, return a conservative default.
    """
    if not os.path.exists(path):
        print(f"[mergeproof] summary file '{path}' not found; treating as no AI summary.", file=sys.stderr)
        return {"critical": None, "high": None, "medium": None, "low": None, "summary": None}

    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
        if not content:
            return {"critical": None, "high": None, "medium": None, "low": None, "summary": None}
        
        # Find last line starting with MERGEPROOF_SUMMARY:
        lines = content.split('\n')
        line = None
        for l in reversed(lines):
            if l.startswith("MERGEPROOF_SUMMARY:"):
                line = l
                break

    if not line:
        print(f"[mergeproof] summary line not found in file", file=sys.stderr)
        return {"critical": None, "high": None, "medium": None, "low": None, "summary": None}

    json_part = line[len("MERGEPROOF_SUMMARY:"):].strip()
    try:
        data = json.loads(json_part)
    except json.JSONDecodeError as e:
        print(f"[mergeproof] failed to parse JSON from summary line: {e}", file=sys.stderr)
        return {"critical": None, "high": None, "medium": None, "low": None, "summary": None}

    # Normalize keys
    for k in ["critical", "high", "medium", "low"]:
        if k in data and data[k] is not None:
            try:
                data[k] = int(data[k])
            except (ValueError, TypeError):
                data[k] = None

    return data


def extract_hypothesis_and_ev(pr_body: str) -> Tuple[Optional[str], Optional[float]]:
    """
    Very simple parser for:

    Hypothesis: ...
    EV: 1234
    or
    Expected Value: $1,234 / month
    """
    hypothesis = None
    ev_value: Optional[float] = None

    # Hypothesis line
    hyp_match = re.search(r"(?im)^hypothesis\s*:\s*(.+)$", pr_body)
    if hyp_match:
        hypothesis = hyp_match.group(1).strip()

    # EV line
    ev_match = re.search(r"(?im)^(ev|expected\s*value)\s*:\s*([^\n]+)$", pr_body)
    if ev_match:
        raw_ev = ev_match.group(2)
        # Extract numeric (allow $, commas, /month etc.)
        num_match = re.search(r"[-+]?\d[\d,]*\.?\d*", raw_ev)
        if num_match:
            num_str = num_match.group(0).replace(",", "")
            try:
                ev_value = float(num_str)
            except ValueError:
                ev_value = None

    return hypothesis, ev_value


def main() -> None:
    args = parse_args()

    max_critical = int(args.max_critical)
    min_ev = float(args.min_ev)

    summary = load_mergeproof_summary(args.summary_file)
    critical = summary.get("critical")
    high = summary.get("high")
    medium = summary.get("medium")
    low = summary.get("low")
    ai_summary = summary.get("summary")

    hypo, ev = extract_hypothesis_and_ev(args.pr_body or "")

    print("::group::MergeProof Evaluation Summary")
    print(f"[mergeproof] repo        : {args.repo}")
    print(f"[mergeproof] PR          : #{args.pr_number}")
    print(f"[mergeproof] title       : {args.pr_title}")
    print(f"[mergeproof] hypothesis  : {hypo or '(none detected)'}")
    print(f"[mergeproof] EV (numeric): {ev!r}")
    print(f"[mergeproof] AI counts   : critical={critical}, high={high}, medium={medium}, low={low}")
    print(f"[mergeproof] AI summary  : {ai_summary}")
    print("::endgroup::")

    # Decision logic (conservative but adjustable)
    block_reasons = []

    # 1) If AI found more critical issues than allowed, block.
    if critical is not None and critical > max_critical:
        block_reasons.append(
            f"{critical} critical issues found by MergeProof (max allowed {max_critical})"
        )

    # 2) If EV is provided and below threshold, block (you can relax this later).
    if ev is not None and ev < min_ev:
        block_reasons.append(
            f"Expected Value {ev} is below threshold {min_ev}"
        )

    # You can add more conditions later: missing hypothesis, missing tests, etc.

    block = bool(block_reasons)

    # Export environment variable for the next step
    env_file = os.environ.get("GITHUB_ENV")
    if env_file:
        with open(env_file, "a", encoding="utf-8") as f:
            f.write(f"MERGEPROOF_BLOCK={'true' if block else 'false'}\n")

    if block:
        print("::error::MergeProof blocking reasons:")
        for reason in block_reasons:
            print(f"::error::{reason}")
        # Non-zero exit code so the job fails
        sys.exit(1)

    # If not blocking, exit 0
    print("[mergeproof] Gate passed under current thresholds.")
    sys.exit(0)


if __name__ == "__main__":
    main()

