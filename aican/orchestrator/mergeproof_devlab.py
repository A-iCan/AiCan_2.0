"""
MergeProof DevLab Orchestrator

Purpose: Orchestrate MergeProof development automation using autonomous agents
within safety guardrails (autonomy matrix + Scientific Gate).

Design:
    - Loads agent autonomy matrix
    - Loads MergeProof job queue
    - Assigns jobs to allowed DevLab agents
    - Creates PRs with MERGEPROOF_EXPERIMENT label
    - Integrates with Scientific Gate for validation
    - Logs outcomes for Scientific Pruner

Usage:
    from aican.orchestrator.mergeproof_devlab import run_mergeproof_cycle

    run_mergeproof_cycle()
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import yaml
except ImportError:
    yaml = None
    print("⚠️  PyYAML not installed. Install with: pip install PyYAML", file=sys.stderr)
    sys.exit(1)

from aican.agents.autonomy import (
    AGENT_REGISTRY,
    AgentMeta,
    AgentRole,
    AutonomyLevel,
    get_allowed_devlab_agents,
)
from aican.agents.autonomy_loader import apply_autonomy_matrix

ROOT = Path(__file__).resolve().parents[3]
AUTONOMY_MATRIX_PATH = ROOT / "DevAge" / "assessment" / "AGENT_AUTONOMY_MATRIX.yaml"
JOB_QUEUE_PATH = ROOT / "DevAge" / "mergeproof" / "JOB_QUEUE.yaml"
EXPERIMENTS_DIR = ROOT / "DevAge" / "experiments" / "mergeproof"


def load_job_queue(queue_path: Path = JOB_QUEUE_PATH) -> List[Dict[str, Any]]:
    """Load MergeProof job queue from YAML."""
    if not queue_path.exists():
        print(f"⚠️  Job queue not found: {queue_path}", file=sys.stderr)
        return []

    with open(queue_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return data.get("jobs", [])


def save_job_queue(jobs: List[Dict[str, Any]], queue_path: Path = JOB_QUEUE_PATH) -> None:
    """Save MergeProof job queue to YAML."""
    queue_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "version": "1.0",
        "last_updated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "jobs": jobs,
    }

    with open(queue_path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def assign_job_to_agent(job: Dict[str, Any], available_agents: Dict[str, AgentMeta]) -> Optional[str]:
    """
    Assign a job to the best available agent.

    Selection criteria:
    - Agent role must match job kind (devlab for all MergeProof jobs)
    - Agent autonomy must be SUPERVISED or AUTO
    - Prefer agents with higher readiness_score
    - Prefer agents with lower cost (if readiness similar)

    Returns:
        Agent key if assignment successful, None otherwise
    """
    if not available_agents:
        return None

    # For MergeProof jobs, all are DEVLAB role
    # Filter to devlab agents only
    devlab_agents = {
        key: meta
        for key, meta in available_agents.items()
        if meta.role == AgentRole.DEVLAB
        and meta.autonomy in {AutonomyLevel.SUPERVISED, AutonomyLevel.AUTO}
    }

    if not devlab_agents:
        return None

    # Sort by readiness_score (descending), then cost (ascending)
    sorted_agents = sorted(
        devlab_agents.items(),
        key=lambda x: (x[1].readiness_score, -x[1].max_cost_usd),
        reverse=True,
    )

    # Return highest-readiness agent
    best_agent_key, _ = sorted_agents[0]
    return best_agent_key


def create_experiment_log(
    job_id: str,
    job: Dict[str, Any],
    agent_key: str,
    pr_number: Optional[int] = None,
    outcome: Optional[str] = None,
) -> None:
    """
    Create experiment log entry for Scientific Pruner.

    Args:
        job_id: Job ID
        job: Job dictionary
        agent_key: Assigned agent key
        pr_number: PR number (if PR created)
        outcome: Outcome (pass, fail, blocked, etc.)
    """
    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)

    log_entry = {
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "job_id": job_id,
        "job_kind": job.get("kind"),
        "hypothesis": job.get("hypothesis"),
        "agent_key": agent_key,
        "pr_number": pr_number,
        "outcome": outcome,
        "success_criteria": job.get("success_criteria", []),
        "experiment_id": job.get("experiment_id"),
    }

    log_file = EXPERIMENTS_DIR / f"{job_id}.json"
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(log_entry, f, indent=2)


def run_mergeproof_cycle(
    autonomy_matrix_path: Optional[Path] = None,
    job_queue_path: Optional[Path] = None,
    dry_run: bool = False,
) -> None:
    """
    Run one MergeProof DevLab automation cycle.

    Steps:
    1. Load agent autonomy matrix
    2. Load MergeProof job queue
    3. Get allowed DevLab agents
    4. For each pending job:
       - Assign to best available agent
       - Mark job as in_progress
       - Log experiment entry
    5. Save updated job queue

    Args:
        autonomy_matrix_path: Path to AGENT_AUTONOMY_MATRIX.yaml (optional)
        job_queue_path: Path to JOB_QUEUE.yaml (optional)
        dry_run: If True, don't modify job queue (dry run mode)
    """
    if autonomy_matrix_path is None:
        autonomy_matrix_path = AUTONOMY_MATRIX_PATH

    if job_queue_path is None:
        job_queue_path = JOB_QUEUE_PATH

    print("=== MergeProof DevLab Cycle ===")
    print(f"Autonomy matrix: {autonomy_matrix_path}")
    print(f"Job queue: {job_queue_path}")
    print()

    # Step 1: Load autonomy matrix
    if autonomy_matrix_path.exists():
        print("Loading agent autonomy matrix...")
        apply_autonomy_matrix(str(autonomy_matrix_path))
        print(f"✅ Loaded {len(AGENT_REGISTRY)} agents from registry")
    else:
        print(f"⚠️  Autonomy matrix not found: {autonomy_matrix_path}")
        print("   Continuing with existing registry entries")
    print()

    # Step 2: Get allowed DevLab agents
    print("Filtering allowed DevLab agents...")
    allowed_agents = get_allowed_devlab_agents(min_readiness=0.5, min_autonomy=AutonomyLevel.SUPERVISED)
    print(f"✅ {len(allowed_agents)} agents available for DevLab automation:")
    for key, meta in sorted(allowed_agents.items(), key=lambda x: x[1].readiness_score, reverse=True):
        print(f"   - {key}: {meta.autonomy.value} ({meta.readiness_score:.2f})")
    print()

    if not allowed_agents:
        print("❌ No allowed DevLab agents found - cannot proceed")
        print("   Check AGENT_AUTONOMY_MATRIX.yaml for agent registrations")
        return

    # Step 3: Load job queue
    print("Loading MergeProof job queue...")
    jobs = load_job_queue(job_queue_path)
    print(f"✅ Loaded {len(jobs)} jobs from queue")
    print()

    # Step 4: Process pending jobs
    pending_jobs = [j for j in jobs if j.get("status") == "pending"]

    if not pending_jobs:
        print("ℹ️  No pending jobs - cycle complete")
        return

    print(f"Processing {len(pending_jobs)} pending jobs...")
    print()

    updated = False
    for job in pending_jobs:
        job_id = job.get("id")
        if not job_id:
            continue

        print(f"Job {job_id}: {job.get('hypothesis', 'N/A')[:60]}...")

        # Assign to best available agent
        agent_key = assign_job_to_agent(job, allowed_agents)
        if not agent_key:
            print(f"   ⚠️  No suitable agent available, skipping")
            continue

        print(f"   → Assigned to: {agent_key}")

        if dry_run:
            print(f"   [DRY RUN] Would mark as in_progress")
            create_experiment_log(job_id, job, agent_key, outcome="dry_run")
        else:
            # Mark as in_progress
            job["status"] = "in_progress"
            job["assigned_agent"] = agent_key
            job["updated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            updated = True

            # Create experiment log
            create_experiment_log(job_id, job, agent_key, outcome="in_progress")
            print(f"   ✅ Job marked as in_progress")
        print()

    # Step 5: Save updated job queue
    if updated and not dry_run:
        save_job_queue(jobs, job_queue_path)
        print(f"✅ Job queue saved: {job_queue_path}")

    print("=== Cycle Complete ===")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run MergeProof DevLab automation cycle")
    parser.add_argument(
        "--autonomy-matrix",
        type=Path,
        help="Path to AGENT_AUTONOMY_MATRIX.yaml",
    )
    parser.add_argument(
        "--job-queue",
        type=Path,
        help="Path to JOB_QUEUE.yaml",
    )
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (don't modify job queue)")
    args = parser.parse_args()

    run_mergeproof_cycle(
        autonomy_matrix_path=args.autonomy_matrix,
        job_queue_path=args.job_queue,
        dry_run=args.dry_run,
    )

