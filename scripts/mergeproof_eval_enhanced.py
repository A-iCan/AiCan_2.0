#!/usr/bin/env python3
"""
MergeProof evaluation script (Enhanced for Case Study Data Collection).

Purpose: Evaluate PRs against MergeProof criteria, emit bus events, and post PR comments.

Usage:
    python3 scripts/mergeproof_eval.py \
        --pr-number 2419 \
        [--emit-bus-event] \
        [--post-pr-comment] \
        [--dry-run]

Enhancements for case study:
- Emits MERGEPROOF_EVAL events to bus via events_mergeproof_writer
- Posts PR comments with risk classification
- Collects data for H1-H4 hypotheses
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None

# Import bus event writer for case study data collection
try:
    from bus import events_mergeproof_writer
    BUS_AVAILABLE = True
except ImportError:
    BUS_AVAILABLE = False
    print("[WARN] bus.events_mergeproof_writer not available, bus events will not be emitted", file=sys.stderr)

# Import GitHub API helpers if available
GH_TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")


def get_pr_metadata(pr_number: int) -> Dict[str, Any]:
    """Get PR metadata via GitHub API."""
    if not GH_TOKEN:
        return {}
    
    try:
        result = subprocess.run(
            [
                "gh", "pr", "view", str(pr_number),
                "--json", "number,title,author,headRefName,baseRefName,state,additions,deletions,files",
                "--repo", "A-iCan/AiCan_2.0",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        pass
    
    return {}


def compute_risk_level(pr_metadata: Dict[str, Any], eval_result: Dict[str, Any]) -> str:
    """Compute risk level (low/medium/high) from PR metadata and eval result."""
    additions = pr_metadata.get("additions", 0)
    deletions = pr_metadata.get("deletions", 0)
    files_count = len(pr_metadata.get("files", []))
    
    issues_count = len(eval_result.get("issues_detected", []))
    
    # Simple heuristic
    if issues_count == 0 and (additions + deletions) < 100:
        return "low"
    elif issues_count <= 2 and (additions + deletions) < 500:
        return "medium"
    else:
        return "high"


def compute_mergeproof_score(pr_metadata: Dict[str, Any], eval_result: Dict[str, Any]) -> float:
    """Compute MergeProof score (0.0-1.0) from PR metadata and eval result."""
    issues_count = len(eval_result.get("issues_detected", []))
    files_count = len(pr_metadata.get("files", []))
    
    # Simple heuristic: fewer issues = higher score
    base_score = 1.0 - (issues_count * 0.1)
    base_score = max(0.0, min(1.0, base_score))
    
    # Penalty for large PRs
    if files_count > 10:
        base_score *= 0.9
    if files_count > 20:
        base_score *= 0.8
    
    return round(base_score, 2)


def evaluate_pr(pr_number: int, dry_run: bool = False) -> Dict[str, Any]:
    """Evaluate a PR against MergeProof criteria."""
    print(f"Evaluating PR #{pr_number}...")
    
    # Get PR metadata
    pr_metadata = get_pr_metadata(pr_number)
    if not pr_metadata:
        print(f"⚠️  Could not fetch PR #{pr_number} metadata", file=sys.stderr)
        # Return minimal eval result
        return {
            "pr_number": pr_number,
            "risk_level": "unknown",
            "mergeproof_score": 0.5,
            "issues_detected": [],
        }
    
    # Simple eval logic (can be enhanced)
    issues_detected = []
    
    # Check for common issues
    files = pr_metadata.get("files", [])
    for file_info in files:
        path = file_info.get("path", "")
        if any(pattern in path.lower() for pattern in [".env", "secret", "password", "api_key"]):
            issues_detected.append({
                "type": "security",
                "severity": "high",
                "file": path,
            })
    
    # Compute risk and score
    eval_result = {
        "pr_number": pr_number,
        "issues_detected": issues_detected,
    }
    
    risk_level = compute_risk_level(pr_metadata, eval_result)
    mergeproof_score = compute_mergeproof_score(pr_metadata, eval_result)
    
    eval_result.update({
        "risk_level": risk_level,
        "mergeproof_score": mergeproof_score,
        "pr_author": pr_metadata.get("author", {}).get("login", "unknown"),
        "branch": pr_metadata.get("headRefName", "unknown"),
        "files_changed": len(files),
        "lines_added": pr_metadata.get("additions", 0),
        "lines_removed": pr_metadata.get("deletions", 0),
        "ci_status": "unknown",  # Would need to check CI status
        "scientific_gate_status": "unknown",  # Would need to check Scientific Gate
    })
    
    return eval_result


def post_pr_comment(pr_number: int, eval_result: Dict[str, Any], dry_run: bool = False) -> bool:
    """Post MergeProof summary as PR comment."""
    if dry_run:
        print(f"[DRY-RUN] Would post PR comment to PR #{pr_number}")
        return True
    
    if not GH_TOKEN:
        print("⚠️  GH_TOKEN not available, skipping PR comment", file=sys.stderr)
        return False
    
    risk_level = eval_result.get("risk_level", "unknown")
    score = eval_result.get("mergeproof_score", 0.0)
    issues = eval_result.get("issues_detected", [])
    
    comment_body = f"""## 🔬 MergeProof Evaluation

**Risk Level:** {risk_level.upper()}
**MergeProof Score:** {score:.2f}/1.0
**Issues Detected:** {len(issues)}

"""
    
    if issues:
        comment_body += "### Issues:\n"
        for issue in issues:
            comment_body += f"- **{issue['type']}** ({issue['severity']}): `{issue['file']}`\n"
        comment_body += "\n"
    
    comment_body += "*This evaluation is part of the A-iCan_2.0 internal case study (Phase I).*\n"
    
    try:
        subprocess.run(
            [
                "gh", "pr", "comment", str(pr_number),
                "--body", comment_body,
                "--repo", "A-iCan/AiCan_2.0",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        print(f"✅ Posted PR comment to PR #{pr_number}")
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"⚠️  Failed to post PR comment: {e}", file=sys.stderr)
        return False


def emit_bus_event(eval_result: Dict[str, Any], dry_run: bool = False) -> bool:
    """Emit MERGEPROOF_EVAL event to bus."""
    if not BUS_AVAILABLE:
        print("⚠️  Bus not available, skipping event emission", file=sys.stderr)
        return False
    
    if dry_run:
        print(f"[DRY-RUN] Would emit MERGEPROOF_EVAL event for PR #{eval_result['pr_number']}")
        return True
    
    try:
        events_mergeproof_writer.emit_mergeproof_eval(
            pr_number=eval_result["pr_number"],
            pr_author=eval_result.get("pr_author", "unknown"),
            branch=eval_result.get("branch", "unknown"),
            risk_level=eval_result.get("risk_level", "unknown"),
            mergeproof_score=eval_result.get("mergeproof_score", 0.0),
            issues_detected=eval_result.get("issues_detected", []),
            files_changed=eval_result.get("files_changed", 0),
            lines_added=eval_result.get("lines_added", 0),
            lines_removed=eval_result.get("lines_removed", 0),
            ci_status=eval_result.get("ci_status", "unknown"),
            scientific_gate_status=eval_result.get("scientific_gate_status", "unknown"),
        )
        print(f"✅ Emitted MERGEPROOF_EVAL event for PR #{eval_result['pr_number']}")
        return True
    except Exception as e:
        print(f"⚠️  Failed to emit bus event: {e}", file=sys.stderr)
        return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate PRs against MergeProof criteria (Enhanced for Case Study)"
    )
    parser.add_argument("--pr-number", type=int, required=True, help="PR number to evaluate")
    parser.add_argument("--emit-bus-event", action="store_true", help="Emit bus event after evaluation")
    parser.add_argument("--post-pr-comment", action="store_true", help="Post PR comment with evaluation summary")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (no actual changes)")
    
    args = parser.parse_args()
    
    # Evaluate PR
    eval_result = evaluate_pr(args.pr_number, dry_run=args.dry_run)
    
    # Print evaluation result
    print("\n=== MergeProof Evaluation Result ===")
    print(json.dumps(eval_result, indent=2))
    print()
    
    # Emit bus event if requested
    if args.emit_bus_event:
        emit_bus_event(eval_result, dry_run=args.dry_run)
    
    # Post PR comment if requested
    if args.post_pr_comment:
        post_pr_comment(args.pr_number, eval_result, dry_run=args.dry_run)
    
    # Exit code based on risk level (non-blocking for case study)
    risk_level = eval_result.get("risk_level", "unknown")
    if risk_level == "high" and not args.dry_run:
        print("⚠️  High-risk PR detected (non-blocking for case study data collection)")
        return 0  # Non-blocking - just collect data
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

