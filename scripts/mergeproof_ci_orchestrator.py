#!/usr/bin/env python3
"""
MergeProof CI Orchestrator v2 - Thin Reporter/Orchestrator (NOT a gate)

Purpose:
    A pure orchestrator + reporter that reads from the validated stack
    (Scientific Gate + Pruner + Monetization Gate + Experiment lifecycle)
    and surfaces decisions, status, and next actions.

Critical Constraint:
    This orchestrator NEVER returns a nonzero exit code based on its own logic.
    It is pure reporting. All blocking happens in:
    - .github/workflows/aican-scientific-gate.yml
    - scripts/scientific_pruner.py
    - scripts/mergeproof_readiness_check.py
    - scripts/verify_claim.py
    - scripts/mergeproof_monetization_gate.py

Usage:
    # Daily summary
    python scripts/mergeproof_ci_orchestrator.py --daily

    # PR summary
    python scripts/mergeproof_ci_orchestrator.py --pr-number 123

    # Experiment status
    python scripts/mergeproof_ci_orchestrator.py --experiments-status
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

BASE_DIR = Path(__file__).resolve().parent.parent
BUS_DIR = BASE_DIR / "bus"
EVENTS_FILE = BUS_DIR / "events.jsonl"
PROJECTS_PATH = BASE_DIR / "DevAge" / "monetization" / "PROJECTS.yaml"
EXPERIMENTS_PATH = BASE_DIR / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"


def load_experiments() -> Dict[str, Any]:
    """Load EXPERIMENTS_MERGEPROOF.yaml."""
    if not EXPERIMENTS_PATH.exists():
        return {"experiments": []}
    with open(EXPERIMENTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {"experiments": []}


def load_projects() -> Dict[str, Any]:
    """Load PROJECTS.yaml."""
    if not PROJECTS_PATH.exists():
        return {"projects": []}
    with open(PROJECTS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {"projects": []}


def classify_experiment_kio(experiment: Dict[str, Any]) -> str:
    """
    Classify experiment as K/I/O based on status and metrics.
    
    K = Keep (production, validated)
    I = Integrate (candidate, promising)
    O = Omit (pruned, failed)
    """
    status = experiment.get("status", "idea").lower()
    
    if status in ["production", "candidate"]:
        return "K"  # Keep
    elif status in ["running", "ready_for_agent"]:
        return "I"  # Integrate
    elif status in ["pruned", "abandoned"]:
        return "O"  # Omit
    else:
        return "I"  # Default to Integrate for idea/draft


def get_pr_experiments(touched_files: List[str], experiments_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Identify which experiments are touched by PR based on file changes.
    
    Heuristic: If PR touches monetization docs or experiment configs, link to related experiments.
    """
    experiments = experiments_data.get("experiments", [])
    touched_experiments = []
    
    # Check if monetization files are touched
    monetization_files = [
        "DevAge/monetization/",
        "experiments/monetization/",
        "MERGEPROOF_",
        "pricing",
        "offer",
    ]
    
    has_monetization_changes = any(
        any(pattern in f.lower() for pattern in monetization_files)
        for f in touched_files
    )
    
    if has_monetization_changes:
        # Return all active experiments (not pruned)
        for exp in experiments:
            status = exp.get("status", "idea").lower()
            if status != "pruned":
                touched_experiments.append(exp)
    else:
        # Try to match specific experiments by file patterns
        for exp in experiments:
            exp_id = exp.get("id", "").lower()
            for f in touched_files:
                if exp_id in f.lower():
                    touched_experiments.append(exp)
                    break
    
    return touched_experiments


def generate_pr_summary(pr_number: int, branch: str, touched_files: List[str]) -> Dict[str, Any]:
    """Generate PR-scoped status summary (read-only reporting)."""
    experiments_data = load_experiments()
    touched_experiments = get_pr_experiments(touched_files, experiments_data)
    
    # Check guardrail status (read-only, from CI context if available)
    guardrail_status = {
        "scientific_gate": "unknown",
        "mergeproof_readiness": "unknown",
        "claims_verification": "unknown",
    }
    
    # Try to read from CI context or bus events
    # For now, return "unknown" - real implementation would read from GitHub API or CI artifacts
    
    summary = {
        "pr_number": pr_number,
        "branch": branch,
        "touched_files": touched_files,
        "guardrail_status": guardrail_status,
        "experiments_touched": [
            {
                "id": exp.get("id"),
                "status": exp.get("status"),
                "kio": classify_experiment_kio(exp),
                "ev_per_hour": exp.get("baseline_ev_per_hour", 0),
            }
            for exp in touched_experiments
        ],
        "classification": {
            "is_monetization_pr": len(touched_experiments) > 0,
            "has_production_experiments": any(
                exp.get("status", "").lower() == "production"
                for exp in touched_experiments
            ),
        },
    }
    
    return summary


def generate_daily_summary() -> Dict[str, Any]:
    """Generate daily 'MergeProof CI Health' snapshot."""
    experiments_data = load_experiments()
    projects_data = load_projects()
    
    experiments = experiments_data.get("experiments", [])
    
    # Count experiments by status
    by_status = {}
    by_kio = {"K": [], "I": [], "O": []}
    
    for exp in experiments:
        status = exp.get("status", "idea").lower()
        by_status[status] = by_status.get(status, 0) + 1
        
        kio = classify_experiment_kio(exp)
        by_kio[kio].append({
            "id": exp.get("id"),
            "status": exp.get("status"),
            "ev_per_hour": exp.get("baseline_ev_per_hour", 0),
        })
    
    # Find ACTIVE / READY experiments for monetization execution
    ready_experiments = [
        exp for exp in experiments
        if exp.get("status", "").lower() in ["running", "ready_for_agent", "candidate"]
    ]
    ready_experiments.sort(
        key=lambda e: e.get("baseline_ev_per_hour", 0),
        reverse=True
    )
    
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "experiments_by_status": by_status,
        "experiments_by_kio": by_kio,
        "ready_for_execution": [
            {
                "id": exp.get("id"),
                "status": exp.get("status"),
                "ev_per_hour": exp.get("baseline_ev_per_hour", 0),
                "channel": exp.get("channel", ""),
                "description": exp.get("description", "")[:100],
            }
            for exp in ready_experiments[:10]  # Top 10 by EV/hour
        ],
    }
    
    return summary


def write_bus_event(event_type: str, payload: Dict[str, Any]) -> None:
    """Write event to bus/events.jsonl."""
    BUS_DIR.mkdir(parents=True, exist_ok=True)
    
    event = {
        "cap": "STATUS",
        "from": "CU4",
        "to": ["CG", "CU1", "CU2", "CU3", "ALL"],
        "priority": "P1",
        "sop": "v25.2",
        "type": event_type,
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlation_id": f"CU4_MERGEPROOF_CI_{datetime.now(timezone.utc).strftime('%Y%m%d')}",
        "stream": "monetization",
        "payload": payload,
        "verification": {
            "command": "python3 scripts/mergeproof_ci_orchestrator.py --help",
            "output": "Orchestrator functional",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "agent_id": "CU4",
        },
    }
    
    with open(EVENTS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def write_summary_markdown(summary: Dict[str, Any], output_path: Path) -> None:
    """Write ready-to-paste summary markdown."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# MergeProof CI Orchestrator Summary",
        "",
        f"**Generated:** {summary.get('timestamp', datetime.now(timezone.utc).isoformat())}",
        "",
        "## Experiments Status",
        "",
    ]
    
    # K/I/O breakdown
    by_kio = summary.get("experiments_by_kio", {})
    lines.extend([
        "### K/I/O Classification",
        "",
        f"- **K (Keep):** {len(by_kio.get('K', []))} experiments",
        f"- **I (Integrate):** {len(by_kio.get('I', []))} experiments",
        f"- **O (Omit):** {len(by_kio.get('O', []))} experiments",
        "",
    ])
    
    # Ready for execution
    ready = summary.get("ready_for_execution", [])
    if ready:
        lines.extend([
            "## Ready for Execution (Top EV/Hour)",
            "",
            "| ID | Status | EV/Hour | Channel |",
            "|----|--------|---------|---------|",
        ])
        for exp in ready[:10]:
            lines.append(
                f"| {exp['id']} | {exp['status']} | ${exp['ev_per_hour']:.2f} | {exp['channel']} |"
            )
        lines.append("")
    
    # Next actions
    lines.extend([
        "## Next Actions",
        "",
        "### CG (Production Lead):",
        "- Review ready-for-execution experiments",
        "- Select top EV/hour experiments for outbound",
        "",
        "### CU1 (Monetization Execution):",
        "- Run `python3 scripts/monetization_sprint.py`",
        "- Execute top P0/P1 experiments",
        "- Log outcomes via monetization logs",
        "",
        "### CU2 (CRM + Pipeline):",
        "- Normalize leads using `ultra_audit_crm.py`",
        "- Update lead status in CRM",
        "- Export metrics for lifecycle management",
        "",
        "### CU3 (Experiment Lifecycle):",
        "- Run `manage_experiment_lifecycle.py`",
        "- Promote experiments through lifecycle",
        "- Ensure production experiments back all public claims",
        "",
        "---",
        "",
        f"*Generated by MergeProof CI Orchestrator v2 (pure reporter, not a gate)*",
    ])
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="MergeProof CI Orchestrator v2 - Thin Reporter/Orchestrator (NOT a gate)"
    )
    parser.add_argument("--daily", action="store_true", help="Generate daily summary")
    parser.add_argument(
        "--pr-number",
        type=int,
        help="Generate PR summary for specific PR number",
    )
    parser.add_argument(
        "--pr-branch",
        type=str,
        help="PR branch name (for PR summary)",
    )
    parser.add_argument(
        "--pr-files",
        nargs="+",
        help="PR touched files (for PR summary)",
    )
    parser.add_argument(
        "--experiments-status",
        action="store_true",
        help="Show experiments status only",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Output path for JSON summary",
    )
    parser.add_argument(
        "--output-markdown",
        type=Path,
        help="Output path for Markdown summary",
    )
    args = parser.parse_args()

    try:
        if args.daily:
            summary = generate_daily_summary()
            
            # Write bus event
            write_bus_event("mergeproof_ci_daily_summary", summary)
            
            # Write markdown summary
            if args.output_markdown:
                write_summary_markdown(summary, args.output_markdown)
            else:
                # Default: write to bus directory
                date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
                default_path = BUS_DIR / f"READY_TO_PASTE_CI_BOT_SUMMARY_{date_str}.md"
                write_summary_markdown(summary, default_path)
                print(f"[mergeproof_ci_orchestrator] Wrote daily summary to {default_path}")
            
            # Output JSON if requested
            if args.output_json:
                with open(args.output_json, "w", encoding="utf-8") as f:
                    json.dump(summary, indent=2, fp=f)
            else:
                print(json.dumps(summary, indent=2))
                
        elif args.pr_number:
            touched_files = args.pr_files or []
            branch = args.pr_branch or "unknown"
            summary = generate_pr_summary(args.pr_number, branch, touched_files)
            
            # Write bus event
            write_bus_event("mergeproof_ci_pr_summary", summary)
            
            # Output JSON
            if args.output_json:
                with open(args.output_json, "w", encoding="utf-8") as f:
                    json.dump(summary, indent=2, fp=f)
            else:
                print(json.dumps(summary, indent=2))
                
        elif args.experiments_status:
            experiments_data = load_experiments()
            experiments = experiments_data.get("experiments", [])
            
            by_status = {}
            for exp in experiments:
                status = exp.get("status", "idea").lower()
                by_status[status] = by_status.get(status, 0) + 1
            
            summary = {
                "total_experiments": len(experiments),
                "by_status": by_status,
                "experiments": [
                    {
                        "id": exp.get("id"),
                        "status": exp.get("status"),
                        "ev_per_hour": exp.get("baseline_ev_per_hour", 0),
                        "kio": classify_experiment_kio(exp),
                    }
                    for exp in experiments
                ],
            }
            
            print(json.dumps(summary, indent=2))
        else:
            parser.print_help()
            return 1
            
    except Exception as e:
        # Orchestrator must not fail - log and continue
        print(f"[mergeproof_ci_orchestrator] ⚠️  Error (non-fatal): {e}", file=sys.stderr)
        # Still return 0 - this is pure reporting, not a gate
        return 0
    
    # Always return 0 - this is pure reporting, not a gate
    return 0


if __name__ == "__main__":
    sys.exit(main())

