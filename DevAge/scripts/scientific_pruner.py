#!/usr/bin/env python3
"""
Scientific Pruner / NNP Hard-Gate
---------------------------------
This tool enforces the MergeProof scientific guardrails by inspecting the
experiment configuration plus the latest logged outcomes.  It exits with a
non-zero code whenever:
  • Experiments are missing
  • Required fields (status, nnp_score) are absent
  • NNP scores dip below the minimum threshold for their lifecycle stage
  • There is no recent evidence (contacted samples) to justify the status

Typical usage inside CI:
    python scripts/scientific_pruner.py --mode check-only --fail-on-low-nnp

For local backlog pruning:
    python scripts/scientific_pruner.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover - yaml is optional outside CI
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
PRIMARY_CONFIG = ROOT / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
SECONDARY_CONFIG = ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF_v2.yaml"
RESULTS_LOG = ROOT / "monetization" / "_generated" / "experiment_results.jsonl"
AUTO_MERGE_DOC_LABELS = {"auto-merge-ok", "chore(docs)", "docs-only"}

# Minimum NNP thresholds by lifecycle stage
NNP_THRESHOLDS = {
    "production": 0.70,
    "alpha": 0.60,
    "testing": 0.40,
    "candidate": 0.40,
    "running": 0.40,
    "idea": 0.30,
    "pruned": 0.00,
}

# Minimum evidence (contacted leads) required for lifecycle stage
EVIDENCE_REQUIREMENTS = {
    "production": 30,
    "alpha": 15,
    "testing": 5,
    "candidate": 1,
}


class PrunerError(Exception):
    """Raised when the scientific pruner detects a blocking issue."""


def read_structured_file(path: Path) -> Optional[dict]:
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return None
    # Try JSON first (primary config currently JSON-with-comments stripped)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    if yaml is None:
        raise PrunerError(f"Unable to parse non-JSON file (missing PyYAML): {path}")
    return yaml.safe_load(text)


def load_experiments() -> Tuple[List[dict], dict]:
    config = read_structured_file(PRIMARY_CONFIG)
    if not config:
        # Fall back to v2 YAML spec (guards for future schema)
        config = read_structured_file(SECONDARY_CONFIG)
        if not config:
            raise PrunerError(
                "Experiment config missing. Expected "
                f"{PRIMARY_CONFIG} or {SECONDARY_CONFIG}."
            )

    experiments: List[dict] = config.get("experiments", [])
    if not experiments:
        raise PrunerError("No experiments defined in configuration.")

    alias_map: Dict[str, str] = {}
    for exp in experiments:
        exp_id = exp.get("id")
        if not exp_id:
            raise PrunerError("Experiment missing 'id'.")
        alias_map[exp_id] = exp_id
        for alias in exp.get("aliases", []) or []:
            alias_map[alias] = exp_id
    return experiments, alias_map


def load_latest_results(alias_map: Dict[str, str]) -> Dict[str, dict]:
    latest: Dict[str, dict] = defaultdict(dict)
    if not RESULTS_LOG.exists():
        return {}

    with RESULTS_LOG.open("r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue

            exp_id = payload.get("experiment_id")
            canonical = alias_map.get(exp_id or "")
            if not canonical:
                continue

            ts = payload.get("ts")
            timestamp = None
            if ts:
                try:
                    timestamp = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except ValueError:
                    pass

            entry = latest.get(canonical)
            if not entry or (
                timestamp
                and datetime.fromisoformat(
                    entry["ts"].replace("Z", "+00:00") if entry.get("ts") else "1970-01-01T00:00:00+00:00"
                )
                < timestamp
            ):
                latest[canonical] = payload
    return latest


def evaluate_experiments(
    experiments: List[dict],
    latest_results: Dict[str, dict],
    *,
    dry_run: bool,
) -> Tuple[List[dict], List[str]]:
    blocking_issues: List[str] = []
    remediation_steps: List[dict] = []

    for exp in experiments:
        exp_id = exp["id"]
        status = (exp.get("status") or "idea").lower()
        nnp = exp.get("nnp_score")

        required_nnp = NNP_THRESHOLDS.get(status, 0.40)
        if nnp is None:
            blocking_issues.append(
                f"{exp_id}: missing nnp_score (required ≥ {required_nnp:.2f})"
            )
        else:
            if nnp < required_nnp:
                blocking_issues.append(
                    f"{exp_id}: NNP {nnp:.2f} < threshold {required_nnp:.2f} (status={status})"
                )

        # Evidence enforcement
        required_contacts = EVIDENCE_REQUIREMENTS.get(status, 0)
        evidence_contacted = 0.0
        latest = latest_results.get(exp_id)
        if latest:
            samples = latest.get("samples", {})
            evidence_contacted = float(samples.get("contacted", 0.0) or 0.0)

        if required_contacts and evidence_contacted < required_contacts:
            blocking_issues.append(
                f"{exp_id}: insufficient evidence ({evidence_contacted:.0f} < {required_contacts} contacted)"
            )

        remediation_steps.append(
            {
                "id": exp_id,
                "status": status,
                "nnp_score": nnp,
                "required_nnp": required_nnp,
                "evidence_contacted": evidence_contacted,
                "required_contacts": required_contacts,
            }
        )

    return remediation_steps, blocking_issues


def print_summary(remediation_steps: List[dict]):
    print("📊 Scientific Pruner Summary")
    print("─────────────────────────────────────────────────────────────")
    header = (
        f"{'Experiment':20s} {'Status':10s} {'NNP':>6s} "
        f"{'Req NNP':>8s} {'Contacts':>9s} {'Req Ct':>7s}"
    )
    print(header)
    print("-" * len(header))
    for step in remediation_steps:
        nnp = step["nnp_score"]
        print(
            f"{step['id']:20s} "
            f"{step['status'][:10]:10s} "
            f"{(f'{nnp:.2f}' if isinstance(nnp, (int, float)) else '—'):>6s} "
            f"{step['required_nnp']:>8.2f} "
            f"{step['evidence_contacted']:>9.1f} "
            f"{step['required_contacts']:>7.0f}"
        )
    print("")


def run_gh_json(args: List[str]) -> dict:
    """Execute a gh CLI command and parse its JSON output."""

    try:
        completed = subprocess.run(
            args,
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise PrunerError(
            "GitHub CLI (gh) must be installed for PR evaluation."
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip() or exc.stdout.strip()
        raise PrunerError(f"gh command failed: {stderr}") from exc

    try:
        return json.loads(completed.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise PrunerError("Unable to parse gh JSON output.") from exc


def evaluate_pull_request(pr_number: int) -> Tuple[dict, List[str]]:
    """Validate PR metadata against whitelist requirements."""

    data = run_gh_json(
        [
            "gh",
            "pr",
            "view",
            str(pr_number),
            "--json",
            "number,isDraft,title,body,labels,files",
        ]
    )
    violations: List[str] = []
    title = (data.get("title") or "").strip()
    body = data.get("body") or ""

    if data.get("isDraft"):
        violations.append("PR is still marked as draft.")
    if "WIP" in title.upper():
        violations.append("PR title contains 'WIP' indicator.")
    if "AGENT_META" not in body:
        violations.append("PR body missing AGENT_META metadata block.")

    file_entries = data.get("files") or []
    if not file_entries:
        violations.append("Unable to fetch PR file list (gh returned 0 files).")

    docs_only = bool(file_entries) and all(
        (entry.get("path") or "").lower().endswith(".md") for entry in file_entries
    )
    labels = {label.get("name", "").lower() for label in data.get("labels") or []}
    has_docs_label = any(label in AUTO_MERGE_DOC_LABELS for label in labels)

    if not docs_only and not has_docs_label:
        violations.append(
            "PR touches non-doc files and lacks a doc-safe label (auto-merge-ok / chore(docs))."
        )

    return data, violations


def ensure_auto_merge_allowed(
    best_nnp: float,
    args: argparse.Namespace,
    pr_violations: List[str],
):
    """Raise if whitelist rules are violated or threshold not met."""

    if pr_violations:
        formatted = "\n  • ".join(pr_violations)
        raise PrunerError(f"Pull request failed whitelist checks:\n  • {formatted}")

    if best_nnp < args.auto_merge_threshold:
        raise PrunerError(
            f"Highest experiment NNP {best_nnp:.2f} < auto-merge threshold "
            f"{args.auto_merge_threshold:.2f}."
        )


def auto_merge_pull_request(pr_number: int):
    """Trigger gh auto-merge for a whitelisted PR."""

    print(f"✅ Whitelisted PR #{pr_number} - triggering gh auto-merge.")
    try:
        subprocess.run(
            ["gh", "pr", "merge", str(pr_number), "--merge", "--auto"],
            cwd=ROOT,
            check=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise PrunerError(f"Failed to auto-merge PR #{pr_number}: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description="Scientific Pruner / NNP Gate")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report issues without modifying files (default for CI use).",
    )
    parser.add_argument(
        "--fail-on-low-nnp",
        action="store_true",
        help="Exit with non-zero code when blocking issues exist.",
    )
    parser.add_argument(
        "--mode",
        choices=["check-only", "auto"],
        default="check-only",
        help="Reserved for future automation. Only 'check-only' is implemented.",
    )
    parser.add_argument(
        "--pr",
        type=int,
        help="Optional pull request number (for logging compatibility).",
    )
    parser.add_argument(
        "--auto-merge",
        action="store_true",
        help="Merge the PR when whitelist rules pass (requires --pr).",
    )
    parser.add_argument(
        "--auto-merge-threshold",
        type=float,
        default=0.90,
        help="Minimum experiment NNP required to allow auto merge (default: 0.90).",
    )
    args = parser.parse_args()

    experiments, alias_map = load_experiments()
    latest_results = load_latest_results(alias_map)
    remediation_steps, blocking = evaluate_experiments(
        experiments, latest_results, dry_run=args.dry_run
    )
    print_summary(remediation_steps)

    best_nnp = max(
        [
            step["nnp_score"] or 0.0
            for step in remediation_steps
            if isinstance(step.get("nnp_score"), (int, float))
        ]
        or [0.0]
    )

    if blocking:
        print("🚨 Blocking issues detected:")
        for issue in blocking:
            print(f"  • {issue}")
        print("")
        if args.fail_on_low_nnp:
            raise PrunerError("Scientific pruner failed.")
    else:
        print("✅ Scientific pruner checks passed (NNP + evidence thresholds met).")

    if args.auto_merge and not args.pr:
        raise PrunerError("--auto-merge requires --pr to be specified.")

    if args.pr:
        print(f"\n🔍 Evaluating PR #{args.pr} for whitelist compliance...")
        _, violations = evaluate_pull_request(args.pr)
        ensure_auto_merge_allowed(best_nnp, args, violations)
        print(f"✅ PR #{args.pr} satisfies whitelist criteria.")
        if args.auto_merge:
            auto_merge_pull_request(args.pr)
        else:
            print("ℹ️ Auto-merge not requested (rerun with --auto-merge to merge).")


if __name__ == "__main__":
    try:
        main()
    except PrunerError as exc:
        sys.stderr.write(f"❌ {exc}\n")
        sys.exit(1)
    except Exception as exc:  # pragma: no cover - defensive
        sys.stderr.write(f"❌ Unexpected error: {exc}\n")
        sys.exit(1)

