#!/usr/bin/env python
"""
[A]iCan Dev Scientific Method Framework

=======================================

This module implements a concrete, opinionated Scientific Method framework
for AiCan_2.0 that supports:

- Rapid, AI-speed experimentation via declarative YAML manifests.
- Strict guardrails to avoid regressions (tests + EV sanity + risk caps).
- Logging of experiment runs and outcomes for pruning and learning.
- A minimal "pruner" that can deactivate / down-rank bad experiments.

It is designed to be *dropped into CU* and then integrated incrementally
with existing components:

- Scientific Gate CI workflow: .github/workflows/aican-scientific-gate.yml
- Scientific Pruner:             scripts/scientific_pruner.py
- Monetization experiments:      experiments/monetization / bus/events.jsonl
- MergeProof harness:            scripts/mergeproof_test_harness.py, etc.

CRITICAL ADVERSARIAL NOTES
--------------------------

1. This framework does NOT, by itself, make MergeProof a fully productized SaaS.
   You still need:
   - Clear service definition (what's sold, at what price, to whom).
   - Stable Stripe/Billing + contracts + support.
   - SLOs, incident playbooks, observability, etc.

2. This framework DOES give you:
   - A unified way to declare experiments (hypotheses) in YAML.
   - A strict pre-merge gate: "no tests failing, no obviously negative EV,
     no crazy uplift assumptions."
   - A log of experiment runs suitable for scientific pruning.

3. You MUST wire it into CI and existing pruner scripts to actually enforce
   0-regression behavior.

USAGE OVERVIEW
--------------

1. Define experiments under `experiments/` in YAML:

   experiments/
     mergeproof/
       mp_ci_starter_399.yaml
       mp_outbound_pilot.yaml
     monetization/
       warm_outreach_001.yaml

   Each file follows the `ExperimentManifest` shape described below.

2. Run the *CI gate* in your Scientific Gate workflow:

   python -m aican.science.framework gate \
       --experiments-dir experiments \
       --changed-files-json "$CHANGED_FILES_JSON" \
       --pytest-cmd "pytest" \
       --output-json artifacts/science_gate_result.json

3. Run the *pruner* offline (e.g., nightly or via separate workflow):

   python -m aican.science.framework prune \
       --experiments-dir experiments \
       --runs-log DevAge/science/experiment_runs.jsonl \
       --output-json DevAge/science/pruner_decisions.json

4. Use the outputs:
   - `science_gate_result.json` in CI to ACCEPT/REJECT PRs.
   - `pruner_decisions.json` to update experiment statuses (e.g., mark as
     `pruned`, `promoted`, etc.) and guide GTM / product decisions.

This file is intentionally self-contained and uses only stdlib + PyYAML.
You may need to ensure `PyYAML` is installed (pip install pyyaml).

"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    print("ERROR: PyYAML is required. Install it with `pip install pyyaml`.", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# 1. Data Models
# ---------------------------------------------------------------------------


@dataclass
class EVModel:
    baseline_rate: float               # e.g., 0.05 → 5% reply rate
    expected_relative_uplift: float    # e.g., 0.2 → 20% relative uplift
    size_of_audience: int              # e.g., 50 prospects
    value_per_success: float           # e.g., 399.0 → $399 per sale
    cost_of_experiment: float          # total cost (time + infra) in $
    downside_cost: float = 0.0         # churn, unsubscribes, brand drag


@dataclass
class ManifestMetrics:
    primary_name: str
    target_relative_improvement: Optional[float] = None
    secondary: List[str] = dataclasses.field(default_factory=list)


@dataclass
class ExperimentManifest:
    """
    Declarative experiment manifest.

    This is meant to be authored by humans but enforced by machines.
    """
    id: str
    pr_number: Optional[int]
    title: str
    owner: str
    experiment_type: str              # outbound / pricing / infra / etc.
    profile: str                      # monetization / reliability / infra / dx_internal
    hypothesis: str
    metrics: ManifestMetrics
    instrumentation: List[str]
    ev_model: EVModel
    risk_notes: Optional[str] = None
    status: str = "idea"              # idea / running / completed / pruned

    @property
    def is_monetization(self) -> bool:
        return self.profile == "monetization"


@dataclass
class GatePolicy:
    """
    Policy for pre-merge gate to prevent regressions.
    """
    min_ev_usd: float = 0.0
    max_expected_relative_uplift: float = 1.0  # 100% cap on claims
    require_tests_pass: bool = True
    allow_negative_ev_labels: List[str] = dataclasses.field(default_factory=list)


@dataclass
class GateResult:
    ok: bool
    reason: str
    ev_usd: float
    pytest_exit_code: int
    manifest_id: Optional[str]
    profile: Optional[str]
    details: Dict[str, Any]


@dataclass
class ExperimentRun:
    """
    One realized experiment run (logged for pruning).
    """
    timestamp_utc: str
    manifest_id: str
    run_id: str
    profile: str
    sends: int
    successes: int
    revenue: float
    cost: float
    variant: Optional[str] = None

    @property
    def observed_rate(self) -> float:
        if self.sends <= 0:
            return 0.0
        return self.successes / float(self.sends)


# ---------------------------------------------------------------------------
# 2. Loading / Parsing Manifests
# ---------------------------------------------------------------------------


def _safe_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except Exception as exc:  # pragma: no cover
        raise ValueError(f"Field {field_name} must be a number, got {value!r}") from exc


def _safe_int(value: Any, field_name: str) -> int:
    try:
        iv = int(value)
    except Exception as exc:  # pragma: no cover
        raise ValueError(f"Field {field_name} must be an integer, got {value!r}") from exc
    if iv < 0:
        raise ValueError(f"Field {field_name} must be non-negative, got {iv}")
    return iv


def parse_ev_model(raw: Dict[str, Any]) -> EVModel:
    required = ["baseline_rate", "expected_relative_uplift", "size_of_audience",
                "value_per_success", "cost_of_experiment"]
    for key in required:
        if key not in raw:
            raise ValueError(f"ev_model missing required field: {key}")

    baseline_rate = _safe_float(raw["baseline_rate"], "ev_model.baseline_rate")
    if not (0.0 <= baseline_rate <= 1.0):
        raise ValueError(f"ev_model.baseline_rate must be within [0,1], got {baseline_rate}")

    expected_relative_uplift = _safe_float(raw["expected_relative_uplift"], "ev_model.expected_relative_uplift")
    size_of_audience = _safe_int(raw["size_of_audience"], "ev_model.size_of_audience")
    value_per_success = _safe_float(raw["value_per_success"], "ev_model.value_per_success")
    cost_of_experiment = _safe_float(raw["cost_of_experiment"], "ev_model.cost_of_experiment")
    downside_cost = _safe_float(raw.get("downside_cost", 0.0), "ev_model.downside_cost")

    return EVModel(
        baseline_rate=baseline_rate,
        expected_relative_uplift=expected_relative_uplift,
        size_of_audience=size_of_audience,
        value_per_success=value_per_success,
        cost_of_experiment=cost_of_experiment,
        downside_cost=downside_cost,
    )


def parse_metrics(raw: Dict[str, Any]) -> ManifestMetrics:
    if "primary" not in raw:
        raise ValueError("metrics.primary is required")

    primary = raw["primary"]
    if "name" not in primary:
        raise ValueError("metrics.primary.name is required")
    primary_name = str(primary["name"])
    tri = primary.get("target_relative_improvement")
    tri_val = None
    if tri is not None:
        tri_val = _safe_float(tri, "metrics.primary.target_relative_improvement")

    secondary = raw.get("secondary") or []
    if not isinstance(secondary, list):
        raise ValueError("metrics.secondary must be a list of strings")

    return ManifestMetrics(
        primary_name=primary_name,
        target_relative_improvement=tri_val,
        secondary=[str(x) for x in secondary],
    )


def load_manifest(path: Path) -> ExperimentManifest:
    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    required = ["id", "title", "owner", "experiment_type", "hypothesis",
                "metrics", "instrumentation", "ev_model"]
    for key in required:
        if key not in raw:
            raise ValueError(f"Manifest {path} missing required field: {key}")

    profile = raw.get("profile", "monetization")

    metrics = parse_metrics(raw["metrics"])
    ev_model = parse_ev_model(raw["ev_model"])

    instrumentation = raw.get("instrumentation") or []
    if not isinstance(instrumentation, list) or not instrumentation:
        raise ValueError(f"Manifest {path} must have non-empty instrumentation list")

    pr_num = raw.get("pr_number")
    if pr_num is not None:
        pr_num = _safe_int(pr_num, "pr_number")

    status = str(raw.get("status", "idea"))

    return ExperimentManifest(
        id=str(raw["id"]),
        pr_number=pr_num,
        title=str(raw["title"]),
        owner=str(raw["owner"]),
        experiment_type=str(raw["experiment_type"]),
        profile=str(profile),
        hypothesis=str(raw["hypothesis"]),
        metrics=metrics,
        instrumentation=[str(x) for x in instrumentation],
        ev_model=ev_model,
        risk_notes=raw.get("risk_notes"),
        status=status,
    )


def scan_experiments(experiments_dir: Path) -> List[Tuple[Path, ExperimentManifest]]:
    results: List[Tuple[Path, ExperimentManifest]] = []
    if not experiments_dir.is_dir():
        return results

    for path in experiments_dir.rglob("*.yaml"):
        try:
            manifest = load_manifest(path)
        except Exception as exc:  # pragma: no cover
            raise ValueError(f"Failed to parse manifest {path}: {exc}") from exc
        results.append((path, manifest))
    return results


# ---------------------------------------------------------------------------
# 3. Expected Value computation & gate
# ---------------------------------------------------------------------------


def compute_ev(ev: EVModel, policy: GatePolicy) -> Tuple[float, str]:
    """
    Compute EV (in USD) with simple sanity checks.
    """
    if abs(ev.expected_relative_uplift) > policy.max_expected_relative_uplift:
        raise ValueError(
            f"expected_relative_uplift={ev.expected_relative_uplift} exceeds "
            f"max_allowed={policy.max_expected_relative_uplift}"
        )

    expected_successes_baseline = ev.baseline_rate * ev.size_of_audience
    expected_successes_new = expected_successes_baseline * (1.0 + ev.expected_relative_uplift)
    delta_successes = expected_successes_new - expected_successes_baseline

    gross_gain = delta_successes * ev.value_per_success
    ev_usd = gross_gain - ev.cost_of_experiment - ev.downside_cost

    reason = (
        f"baseline_rate={ev.baseline_rate:.4f}, uplift={ev.expected_relative_uplift:.4f}, "
        f"audience={ev.size_of_audience}, value_per_success={ev.value_per_success:.2f}, "
        f"cost={ev.cost_of_experiment:.2f}, downside={ev.downside_cost:.2f}"
    )
    return ev_usd, reason


def run_pytest(pytest_cmd: str) -> int:
    """
    Run pytest (or arbitrary test command) and return exit code.
    """
    try:
        completed = subprocess.run(
            pytest_cmd,
            shell=True,
            stdout=sys.stdout,
            stderr=sys.stderr,
            check=False,
        )
        return int(completed.returncode)
    except Exception as exc:  # pragma: no cover
        print(f"ERROR running pytest command: {exc}", file=sys.stderr)
        return 1


def gate_experiment(
    manifest: ExperimentManifest,
    policy: GatePolicy,
    pytest_cmd: str,
    pr_labels: Optional[List[str]] = None,
) -> GateResult:
    pr_labels = pr_labels or []

    # 1. Run tests if required
    pytest_exit = 0
    if policy.require_tests_pass:
        pytest_exit = run_pytest(pytest_cmd)

    # 2. Compute EV
    ev_usd, ev_reason = compute_ev(manifest.ev_model, policy)

    # 3. Decision logic
    ok = True
    reasons: List[str] = []

    if policy.require_tests_pass and pytest_exit != 0:
        ok = False
        reasons.append(f"pytest_exit_code={pytest_exit} (tests failing)")

    if manifest.is_monetization:
        if ev_usd < policy.min_ev_usd:
            override_present = any(lbl in policy.allow_negative_ev_labels for lbl in pr_labels)
            if override_present:
                reasons.append(
                    f"EV {ev_usd:.2f} < threshold {policy.min_ev_usd:.2f} but override label present"
                )
            else:
                ok = False
                reasons.append(
                    f"EV {ev_usd:.2f} < threshold {policy.min_ev_usd:.2f} and no override label present"
                )
        else:
            reasons.append(f"EV {ev_usd:.2f} >= threshold {policy.min_ev_usd:.2f}")
    else:
        reasons.append(f"profile={manifest.profile} does not enforce EV threshold")

    reasons.append(f"EV details: {ev_reason}")

    return GateResult(
        ok=ok,
        reason="; ".join(reasons),
        ev_usd=ev_usd,
        pytest_exit_code=pytest_exit,
        manifest_id=manifest.id,
        profile=manifest.profile,
        details={
            "manifest_title": manifest.title,
            "manifest_owner": manifest.owner,
            "experiment_type": manifest.experiment_type,
        },
    )


# ---------------------------------------------------------------------------
# 4. Logging experiment runs & scientific pruner
# ---------------------------------------------------------------------------


def log_experiment_run(
    runs_log: Path,
    manifest: ExperimentManifest,
    run_id: str,
    sends: int,
    successes: int,
    revenue: float,
    cost: float,
    variant: Optional[str] = None,
) -> ExperimentRun:
    """
    Append one ExperimentRun to the JSONL log.
    """
    run = ExperimentRun(
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        manifest_id=manifest.id,
        run_id=run_id,
        profile=manifest.profile,
        sends=sends,
        successes=successes,
        revenue=revenue,
        cost=cost,
        variant=variant,
    )
    runs_log.parent.mkdir(parents=True, exist_ok=True)
    with runs_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dataclasses.asdict(run), sort_keys=True) + "\n")
    return run


def _iter_runs_from_log(runs_log: Path) -> Iterable[ExperimentRun]:
    if not runs_log.is_file():
        return []
    runs: List[ExperimentRun] = []
    with runs_log.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            raw = json.loads(line)
            runs.append(ExperimentRun(**raw))
    return runs


def _bayesian_rate_posterior(successes: int, sends: int, alpha_prior: float, beta_prior: float) -> Tuple[float, float, float]:
    """
    Simple Beta-binomial posterior for response rate.

    Returns (alpha_post, beta_post, mean_rate).
    """
    alpha_post = alpha_prior + successes
    beta_post = beta_prior + max(0, sends - successes)
    mean = alpha_post / (alpha_post + beta_post) if (alpha_post + beta_post) > 0 else 0.0
    return alpha_post, beta_post, mean


def prune_experiments(
    experiments_dir: Path,
    runs_log: Path,
    alpha_prior: float = 3.0,
    beta_prior: float = 1.0,
    min_samples: int = 30,
    min_rate_drop_for_prune: float = 0.05,
) -> Dict[str, Any]:
    """
    Scientific pruner: uses logged experiment runs to decide which experiments
    to keep, watch, or prune based on Bayesian-adjusted response rates.

    Strategy (adversarial, conservative):
    - For each experiment id, aggregate sends / successes.
    - Compute posterior mean response rate under Beta(prior).
    - If we have < min_samples, mark as INSUFFICIENT_DATA.
    - If posterior mean is significantly below baseline_rate in manifest,
      mark as PRUNE_CANDIDATE.
    """
    manifests = {m.id: m for _, m in scan_experiments(experiments_dir)}
    runs_by_id: Dict[str, List[ExperimentRun]] = {}
    for run in _iter_runs_from_log(runs_log):
        runs_by_id.setdefault(run.manifest_id, []).append(run)

    decisions: Dict[str, Dict[str, Any]] = {}

    for mid, manifest in manifests.items():
        runs = runs_by_id.get(mid, [])
        total_sends = sum(r.sends for r in runs)
        total_successes = sum(r.successes for r in runs)

        if total_sends < min_samples:
            decisions[mid] = {
                "decision": "INSUFFICIENT_DATA",
                "total_sends": total_sends,
                "total_successes": total_successes,
                "observed_rate": (total_successes / total_sends) if total_sends > 0 else 0.0,
                "posterior_mean_rate": None,
                "baseline_rate": manifest.ev_model.baseline_rate,
                "reason": f"Only {total_sends} sends (< {min_samples} threshold)",
            }
            continue

        alpha_post, beta_post, mean_rate = _bayesian_rate_posterior(
            total_successes, total_sends, alpha_prior, beta_prior
        )

        baseline = manifest.ev_model.baseline_rate
        drop = baseline - mean_rate

        if drop >= min_rate_drop_for_prune:
            decisions[mid] = {
                "decision": "PRUNE_CANDIDATE",
                "total_sends": total_sends,
                "total_successes": total_successes,
                "observed_rate": total_successes / total_sends,
                "posterior_mean_rate": mean_rate,
                "baseline_rate": baseline,
                "alpha_post": alpha_post,
                "beta_post": beta_post,
                "reason": f"Posterior mean rate {mean_rate:.4f} is {drop:.4f} below baseline {baseline:.4f}",
            }
        else:
            decisions[mid] = {
                "decision": "KEEP_OR_PROMOTE",
                "total_sends": total_sends,
                "total_successes": total_successes,
                "observed_rate": total_successes / total_sends,
                "posterior_mean_rate": mean_rate,
                "baseline_rate": baseline,
                "alpha_post": alpha_post,
                "beta_post": beta_post,
                "reason": f"Posterior mean rate {mean_rate:.4f} within {min_rate_drop_for_prune:.4f} of baseline {baseline:.4f}",
            }

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "alpha_prior": alpha_prior,
        "beta_prior": beta_prior,
        "min_samples": min_samples,
        "min_rate_drop_for_prune": min_rate_drop_for_prune,
        "decisions": decisions,
    }


# ---------------------------------------------------------------------------
# 5. CLI Entrypoints (for CI + offline pruner)
# ---------------------------------------------------------------------------


def cmd_gate(args: argparse.Namespace) -> int:
    experiments_dir = Path(args.experiments_dir)
    changed_files = json.loads(args.changed_files_json or "[]")
    if not isinstance(changed_files, list):
        raise SystemExit("ERROR: --changed-files-json must be a JSON list")

    # Heuristic: pick the first manifest in experiments_dir for now.
    manifests = scan_experiments(experiments_dir)
    if not manifests:
        print(f"No experiment manifests found under {experiments_dir}", file=sys.stderr)
        return 1

    # Optional: filter manifests by PR number or file location in the future.
    manifest_path, manifest = manifests[0]

    policy = GatePolicy(
        min_ev_usd=float(args.min_ev_usd),
        max_expected_relative_uplift=float(args.max_expected_relative_uplift),
        require_tests_pass=not args.skip_tests,
        allow_negative_ev_labels=list(args.allow_negative_ev_labels or []),
    )

    pr_labels = list(args.pr_labels or [])
    result = gate_experiment(
        manifest=manifest,
        policy=policy,
        pytest_cmd=args.pytest_cmd,
        pr_labels=pr_labels,
    )

    result_json = {
        "ok": result.ok,
        "reason": result.reason,
        "ev_usd": result.ev_usd,
        "pytest_exit_code": result.pytest_exit_code,
        "manifest_id": result.manifest_id,
        "profile": result.profile,
        "manifest_path": str(manifest_path),
        "details": result.details,
    }

    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(result_json, f, indent=2, sort_keys=True)

    print(
        f"Scientific gate {'PASSED' if result.ok else 'FAILED'} "
        f"for experiment {manifest.id} (profile={manifest.profile}): {result.reason}"
    )

    return 0 if result.ok else 1


def cmd_prune(args: argparse.Namespace) -> int:
    experiments_dir = Path(args.experiments_dir)
    runs_log = Path(args.runs_log)

    decisions = prune_experiments(
        experiments_dir=experiments_dir,
        runs_log=runs_log,
        alpha_prior=float(args.alpha_prior),
        beta_prior=float(args.beta_prior),
        min_samples=int(args.min_samples),
        min_rate_drop_for_prune=float(args.min_rate_drop_for_prune),
    )

    out_json = Path(args.output_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(decisions, f, indent=2, sort_keys=True)

    print(f"Pruner decisions written to {out_json}")
    return 0


def cmd_log_run(args: argparse.Namespace) -> int:
    experiments_dir = Path(args.experiments_dir)
    runs_log = Path(args.runs_log)

    manifests = {m.id: m for _, m in scan_experiments(experiments_dir)}
    manifest_id = args.manifest_id
    if manifest_id not in manifests:
        print(f"ERROR: manifest_id {manifest_id!r} not found in {experiments_dir}", file=sys.stderr)
        return 1

    manifest = manifests[manifest_id]
    run = log_experiment_run(
        runs_log=runs_log,
        manifest=manifest,
        run_id=args.run_id,
        sends=int(args.sends),
        successes=int(args.successes),
        revenue=float(args.revenue),
        cost=float(args.cost),
        variant=args.variant,
    )
    print(f"Logged experiment run: {run}")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="[A]iCan Dev Scientific Method Framework CLI"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gate = sub.add_parser("gate", help="Run Scientific Gate (CI guardrail)")
    p_gate.add_argument("--experiments-dir", default="experiments")
    p_gate.add_argument("--changed-files-json", default="[]",
                        help="JSON list of changed files (from CI).")
    p_gate.add_argument("--pytest-cmd", default="pytest",
                        help="Command to run tests (default: pytest).")
    p_gate.add_argument("--min-ev-usd", default="0.0")
    p_gate.add_argument("--max-expected-relative-uplift", default="1.0")
    p_gate.add_argument("--skip-tests", action="store_true")
    p_gate.add_argument("--allow-negative-ev-labels", nargs="*", default=[])
    p_gate.add_argument("--pr-labels", nargs="*", default=[])
    p_gate.add_argument("--output-json", default="")
    p_gate.set_defaults(func=cmd_gate)

    p_prune = sub.add_parser("prune", help="Run Scientific Pruner (offline)")
    p_prune.add_argument("--experiments-dir", default="experiments")
    p_prune.add_argument("--runs-log", default="DevAge/science/experiment_runs.jsonl")
    p_prune.add_argument("--output-json", default="DevAge/science/pruner_decisions.json")
    p_prune.add_argument("--alpha-prior", default="3.0")
    p_prune.add_argument("--beta-prior", default="1.0")
    p_prune.add_argument("--min-samples", default="30")
    p_prune.add_argument("--min-rate-drop-for-prune", default="0.05")
    p_prune.set_defaults(func=cmd_prune)

    p_log = sub.add_parser("log-run", help="Log one realized experiment run")
    p_log.add_argument("--experiments-dir", default="experiments")
    p_log.add_argument("--runs-log", default="DevAge/science/experiment_runs.jsonl")
    p_log.add_argument("--manifest-id", required=True)
    p_log.add_argument("--run-id", required=True)
    p_log.add_argument("--sends", required=True)
    p_log.add_argument("--successes", required=True)
    p_log.add_argument("--revenue", required=True)
    p_log.add_argument("--cost", required=True)
    p_log.add_argument("--variant", default=None)
    p_log.set_defaults(func=cmd_log_run)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

