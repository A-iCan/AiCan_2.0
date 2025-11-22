#!/usr/bin/env python3
"""
Scientific Pruner - MergeProof Agent Autonomy Updates

Purpose: Update agent autonomy matrix based on MergeProof experiment outcomes.

Design:
    - Reads experiment logs from DevAge/experiments/mergeproof/
    - Computes per-agent win/loss rates and EV
    - Updates AGENT_AUTONOMY_MATRIX.yaml with new readiness scores
    - Demotes failing agents (AUTO → SUPERVISED, SUPERVISED → DISABLED)
    - Promotes successful agents (SUPERVISED → AUTO)

Usage:
    python3 scripts/scientific_pruner_mergeproof.py [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None
    print("⚠️  PyYAML not installed. Install with: pip install PyYAML", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS_DIR = ROOT / "DevAge" / "experiments" / "mergeproof"
AUTONOMY_MATRIX_PATH = ROOT / "DevAge" / "assessment" / "AGENT_AUTONOMY_MATRIX.yaml"

# Thresholds for autonomy changes
READINESS_PROMOTE_THRESHOLD = 0.75  # Promote to AUTO if >= this
READINESS_DEMOTE_THRESHOLD = 0.50  # Demote if < this
WIN_RATE_PROMOTE_THRESHOLD = 0.80  # Promote if win rate >= this
WIN_RATE_DEMOTE_THRESHOLD = 0.50  # Demote if win rate < this


def load_experiment_logs(experiments_dir: Path = EXPERIMENTS_DIR) -> List[Dict[str, Any]]:
    """Load all experiment logs from directory."""
    logs = []
    if not experiments_dir.exists():
        return logs

    for log_file in experiments_dir.glob("*.json"):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                log_entry = json.load(f)
                logs.append(log_entry)
        except (json.JSONDecodeError, IOError):
            continue

    return logs


def compute_agent_stats(logs: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Compute per-agent statistics from experiment logs.

    Returns:
        Dictionary mapping agent_key to stats:
        {
            "agent_key": {
                "total": <int>,
                "wins": <int>,
                "losses": <int>,
                "blocked": <int>,
                "win_rate": <float>,
                "avg_pr_time_hours": <float>,
            }
        }
    """
    agent_stats: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "total": 0,
            "wins": 0,
            "losses": 0,
            "blocked": 0,
            "pr_numbers": [],
        }
    )

    for log_entry in logs:
        agent_key = log_entry.get("agent_key")
        if not agent_key:
            continue

        outcome = log_entry.get("outcome", "unknown")
        pr_number = log_entry.get("pr_number")

        stats = agent_stats[agent_key]
        stats["total"] += 1

        if outcome in ("done", "pass", "success"):
            stats["wins"] += 1
        elif outcome in ("fail", "blocked", "pruned"):
            if outcome == "blocked":
                stats["blocked"] += 1
            else:
                stats["losses"] += 1
        else:
            # Unknown outcome - don't count as win/loss
            pass

        if pr_number:
            stats["pr_numbers"].append(pr_number)

    # Compute derived stats
    for agent_key, stats in agent_stats.items():
        total = stats["total"]
        wins = stats["wins"]
        losses = stats["losses"]
        blocked = stats["blocked"]

        # Win rate = wins / (wins + losses) (exclude blocked from denominator)
        denominator = wins + losses
        if denominator > 0:
            stats["win_rate"] = wins / denominator
        else:
            stats["win_rate"] = 0.0

        stats["blocked_rate"] = blocked / total if total > 0 else 0.0

    return dict(agent_stats)


def update_autonomy_matrix(
    agent_stats: Dict[str, Dict[str, Any]],
    matrix_path: Path = AUTONOMY_MATRIX_PATH,
    dry_run: bool = False,
) -> None:
    """
    Update agent autonomy matrix based on experiment outcomes.

    Rules:
    - If agent win_rate >= WIN_RATE_PROMOTE_THRESHOLD and readiness >= READINESS_PROMOTE_THRESHOLD:
      - Promote: DISABLED → SUPERVISED, SUPERVISED → AUTO
    - If agent win_rate < WIN_RATE_DEMOTE_THRESHOLD:
      - Demote: AUTO → SUPERVISED, SUPERVISED → DISABLED
    - Update readiness_score based on win_rate (weighted average)
    """
    if not matrix_path.exists():
        print(f"⚠️  Autonomy matrix not found: {matrix_path}", file=sys.stderr)
        return

    with open(matrix_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    agents_config = data.get("agents", {})
    updated = 0

    for agent_key, stats in agent_stats.items():
        if agent_key not in agents_config:
            continue

        agent_config = agents_config[agent_key]
        current_autonomy = agent_config.get("autonomy", "disabled")
        current_readiness = float(agent_config.get("readiness_score", 0.0))

        win_rate = stats.get("win_rate", 0.0)
        total = stats.get("total", 0)

        # Update readiness score (weighted average: 70% current, 30% win_rate)
        new_readiness = 0.7 * current_readiness + 0.3 * win_rate
        new_readiness = max(0.0, min(1.0, new_readiness))  # Clamp to [0, 1]

        # Determine new autonomy level
        new_autonomy = current_autonomy

        # Promotion rules
        if (
            win_rate >= WIN_RATE_PROMOTE_THRESHOLD
            and new_readiness >= READINESS_PROMOTE_THRESHOLD
            and total >= 5  # Need at least 5 experiments for promotion
        ):
            if current_autonomy == "supervised":
                new_autonomy = "auto"
                print(f"✅ Promoting {agent_key}: SUPERVISED → AUTO (win_rate={win_rate:.2f}, readiness={new_readiness:.2f})")
            elif current_autonomy == "disabled":
                new_autonomy = "supervised"
                print(f"✅ Promoting {agent_key}: DISABLED → SUPERVISED (win_rate={win_rate:.2f}, readiness={new_readiness:.2f})")

        # Demotion rules
        elif win_rate < WIN_RATE_DEMOTE_THRESHOLD and total >= 3:  # Need at least 3 experiments for demotion
            if current_autonomy == "auto":
                new_autonomy = "supervised"
                print(f"⚠️  Demoting {agent_key}: AUTO → SUPERVISED (win_rate={win_rate:.2f})")
            elif current_autonomy == "supervised":
                new_autonomy = "disabled"
                print(f"⚠️  Demoting {agent_key}: SUPERVISED → DISABLED (win_rate={win_rate:.2f})")

        # Update config
        if new_autonomy != current_autonomy or abs(new_readiness - current_readiness) > 0.05:
            if not dry_run:
                agent_config["autonomy"] = new_autonomy
                agent_config["readiness_score"] = round(new_readiness, 2)
                updated += 1
            else:
                print(f"[DRY RUN] Would update {agent_key}: autonomy={new_autonomy}, readiness={new_readiness:.2f}")

    if updated > 0 and not dry_run:
        data["last_updated"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        with open(matrix_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)
        print(f"✅ Updated {updated} agents in autonomy matrix")
    elif dry_run:
        print(f"[DRY RUN] Would update autonomy matrix")


def main() -> int:
    parser = argparse.ArgumentParser(description="Update agent autonomy matrix from MergeProof experiments")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (don't modify matrix)")
    parser.add_argument(
        "--experiments-dir",
        type=Path,
        default=EXPERIMENTS_DIR,
        help="Path to experiments directory",
    )
    parser.add_argument(
        "--matrix-path",
        type=Path,
        default=AUTONOMY_MATRIX_PATH,
        help="Path to AGENT_AUTONOMY_MATRIX.yaml",
    )
    args = parser.parse_args()

    print("=== Scientific Pruner - MergeProof Autonomy Updates ===")
    print(f"Experiments dir: {args.experiments_dir}")
    print(f"Matrix path: {args.matrix_path}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print()

    # Load experiment logs
    logs = load_experiment_logs(args.experiments_dir)
    print(f"Loaded {len(logs)} experiment logs")
    print()

    if not logs:
        print("ℹ️  No experiment logs found - nothing to update")
        return 0

    # Compute agent stats
    agent_stats = compute_agent_stats(logs)
    print(f"Agent statistics:")
    for agent_key, stats in sorted(agent_stats.items()):
        win_rate = stats.get("win_rate", 0.0)
        total = stats.get("total", 0)
        wins = stats.get("wins", 0)
        losses = stats.get("losses", 0)
        print(f"  {agent_key}: {wins}W/{losses}L (win_rate={win_rate:.2f}, n={total})")
    print()

    # Update autonomy matrix
    update_autonomy_matrix(agent_stats, args.matrix_path, args.dry_run)

    print()
    print("=== Update Complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())

